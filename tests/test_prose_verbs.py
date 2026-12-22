"""Fail on figurative verbs in prose; the rule is "Writing prose" in AGENTS.md."""

from __future__ import annotations

import ast
import fnmatch
import io
import re
import subprocess
import tokenize
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator

REPO_ROOT = Path(__file__).resolve().parents[1]

BANNED = re.compile(
    r"\b(holds?|holding|carr(?:y|ies|ied|ying)|lands|landed|sits?|sitting"
    r"|surfaced|surfacing|lives (?:in|on|under)|living (?:in|on)|serves? as"
    r"|stands? as|load-bearing|blast radius|seams?|gated|quietly|silently"
    r"|withh(?:olds?|olding|eld)|fan(?:s|ned)?[ -]out"
    r"|(?:takes?|took|taking) over|wins|winning|winners?|losers?|beats?"
    r"|dead|stalled|swallow(?:s|ed)?)\b",
    re.IGNORECASE,
)

EXCLUDED = (
    # Records: what they say was true when they were written.
    ".dogcats/*",
    "skill-reviews/*",
    "tests/fixtures/*",
    # Generated.
    "*.lock",
    "*-lock.yaml",
    # Lists the banned words.
    "tests/test_prose_verbs.py",
    # Deleted by epic dogcat-11ue (inbox, proposals and web form).
    "docs/web-ui.md",
    "src/dogcat/inbox.py",
    "src/dogcat/web/*",
    "src/dogcat/cli/_cmd_inbox.py",
    "src/dogcat/cli/_cmd_propose.py",
    "src/dogcat/cli/_cmd_web.py",
    "tests/test_inbox*.py",
    "tests/test_cmd_inbox.py",
    "tests/test_cmd_propose.py",
    "tests/test_web_propose.py",
)
# May match no tracked file: a run log is written only after a review, and this
# file is untracked until its first commit.
OPTIONAL_EXCLUDED = ("skill-reviews/*", "tests/test_prose_verbs.py")

HASH_COMMENT_SUFFIXES = (".toml", ".yml", ".yaml", ".sh")
HASH_COMMENT_NAMES = ("justfile", ".gitignore", ".gitattributes")


class Allowed(NamedTuple):
    """One literal use: where it is, the text it is in, and why it stays."""

    path_glob: str
    line_regex: str
    reason: str


class Hit(NamedTuple):
    """One banned word, with the prose line it is on."""

    path: str
    line_number: int
    word: str
    line: str


LOCK = "concurrency term: a process, thread or caller holds a lock"
TRUE = "a condition or guarantee that holds is true"
STALLED = "I/O or a command that does not return is stalled"
DEAD_CODE = "vulture's own term: dead code"

ALLOWLIST = [
    Allowed(
        "*",
        r"last-writer-wins",
        "merge rule: last-writer-wins is the name of the rule",
    ),
    Allowed(
        "*",
        r"(?i)\bh(old|olds|olding) (the |a |that |the store's |the inbox file )"
        r"(advisory )?(lock|flock)\b",
        LOCK,
    ),
    Allowed("docs/testing.md", r"^holds the advisory lock from the test", LOCK),
    Allowed("src/dogcat/_archive.py", r"lock-holding", LOCK),
    Allowed("src/dogcat/_jsonl_io.py", r"Callers already hold the$", LOCK),
    Allowed("src/dogcat/cli/_cmd_docs.py", r"same lock path, so holding it", LOCK),
    Allowed("src/dogcat/locking.py", r"usually dcat, holds it: wait", LOCK),
    Allowed("src/dogcat/storage.py", r"aborts at 30s while we hold it", LOCK),
    Allowed("src/dogcat/tui/detail_panel.py", r"worker either holds the adv", LOCK),
    Allowed("tests/test_archive.py", r"asserting the archive holds the$", LOCK),
    Allowed("tests/test_tui_concurrency.py", r"^hold for up to the lock", LOCK),
    Allowed("tests/test_tui_correctness.py", r"the lock a save would hold", LOCK),
    Allowed(
        "docs/write-hooks.md",
        r"processes holding its stderr open",
        "a process holds a file descriptor open",
    ),
    Allowed("src/dogcat/merge_driver.py", r"Invariants that hold across", TRUE),
    Allowed("src/dogcat/models.py", r"already hold against that single", TRUE),
    Allowed("tests/test_git_rebase.py", r"only holds if this caller", TRUE),
    Allowed("tests/test_storage.py", r"^Byte-equality holds for", TRUE),
    Allowed("tests/tui_test_helpers.py", r"``condition\(\)`` holds", TRUE),
    Allowed("docs/sharing-a-database.md", r"a stalled NFS", STALLED),
    Allowed("src/dogcat/_branch.py", r"a stalled HOME", STALLED),
    Allowed("src/dogcat/git.py", r"Without a timeout, a stalled$", STALLED),
    Allowed("tests/test_git.py", r"a stalled NFS HOME", STALLED),
    Allowed(
        "scripts/release-prep",
        r"how v0\.14\.2 stalled",
        "a release that stopped before it was finished stalled",
    ),
    Allowed("justfile", r"find dead code with vulture", DEAD_CODE),
    Allowed("src/dogcat/deps.py", r"rather than dead code", DEAD_CODE),
    Allowed("vulture_whitelist.py", r"flagged as dead code", DEAD_CODE),
]


def blank(match: re.Match[str]) -> str:
    """Replace a span with nothing but the newlines inside it."""
    return "\n" * match.group().count("\n")


def markdown_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield each prose line without its code spans and quoted spans.

    A span may wrap onto the next line, so spans are removed per block: a
    paragraph, a list item, a heading or a table row.
    """
    block: list[str] = []
    start = 1
    fence = ""

    def flush() -> Iterator[tuple[int, str]]:
        joined = re.sub(
            r"(`+)(?!`).+?(?<!`)\1(?!`)", blank, "\n".join(block), flags=re.DOTALL
        )
        joined = re.sub(r'"[^"]*"|“[^”]*”', blank, joined)
        yield from enumerate(joined.split("\n"), start)

    for number, line in enumerate(text.split("\n"), 1):
        marker = re.match(r"\s*(?:[-*>] |\d+\. )?\s*(`{3,}|~{3,})", line)
        if fence:
            if marker and marker.group(1).startswith(fence):
                fence = ""
            continue
        if marker or not line.strip() or re.match(r"\s*([-*+>|#]|\d+\.)", line):
            yield from flush()
            block = []
        if marker:
            fence = marker.group(1)
        elif line.strip():
            if not block:
                start = number
            block.append(line)
    yield from flush()


def unreleased(text: str) -> str:
    """Return the changelog up to the first released version; the rest is history."""
    released = re.search(r"^## \d", text, flags=re.MULTILINE)
    return text[: released.start()] if released else text


def python_lines(text: str, *, strings: bool) -> Iterator[tuple[int, str]]:
    """Yield the comments and docstrings of a Python file.

    With ``strings``, also yield every string of two or more words: the help
    text, the messages and the guides that dcat prints.
    """
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            yield token.start[0], token.string
    documented = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    tree = ast.parse(text)
    docstrings = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, documented)
        and node.body
        and isinstance(node.body[0], ast.Expr)
    }
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        if id(node) in docstrings or (strings and re.search(r"\w\s+\w", node.value)):
            yield from enumerate(node.value.split("\n"), node.lineno)


def comment_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield the lines that are ``#`` comments from their first character."""
    for number, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("#") and not line.startswith("#!"):
            yield number, line


def prose_lines(path: str, text: str) -> Iterator[tuple[int, str]]:
    """Yield the (line number, prose) pairs of one file, chosen by its type."""
    file = Path(path)
    shebang = text.split("\n", 1)[0] if text.startswith("#!") else ""
    if file.name == "CHANGELOG.md":
        yield from markdown_lines(unreleased(text))
    elif file.suffix == ".md":
        yield from markdown_lines(text)
    elif file.suffix == ".py" or "python" in shebang:
        yield from python_lines(text, strings=path.startswith("src/"))
    elif (
        file.suffix in HASH_COMMENT_SUFFIXES
        or file.name in HASH_COMMENT_NAMES
        or shebang
    ):
        yield from comment_lines(text)


def find_hits(root: Path, paths: list[str]) -> list[Hit]:
    """Return every banned word in the files, sorted by path and line."""
    hits: set[Hit] = set()
    for path in paths:
        file = root / path
        # A tracked file can be deleted and not yet committed.
        if any(fnmatch.fnmatch(path, g) for g in EXCLUDED) or not file.is_file():
            continue
        try:
            text = file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for number, prose in prose_lines(path, text):
            for match in BANNED.finditer(prose):
                hits.add(Hit(path, number, match.group(), prose.strip()))
    return sorted(hits)


def is_allowed(hit: Hit, entry: Allowed) -> bool:
    """Say whether one allowlist entry covers a hit."""
    return fnmatch.fnmatch(hit.path, entry.path_glob) and bool(
        re.search(entry.line_regex, hit.line)
    )


def rejected(hits: list[Hit], allowlist: list[Allowed]) -> list[Hit]:
    """Return the hits that no allowlist entry covers."""
    return [hit for hit in hits if not any(is_allowed(hit, e) for e in allowlist)]


def stale(hits: list[Hit], allowlist: list[Allowed]) -> list[Allowed]:
    """Return the allowlist entries that cover no hit."""
    return [entry for entry in allowlist if not any(is_allowed(h, entry) for h in hits)]


@pytest.fixture(scope="module")
def tracked() -> list[str]:
    """List the files git tracks."""
    listed = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return listed.stdout.rstrip("\0").split("\0")


@pytest.fixture(scope="module")
def repo_hits(tracked: list[str]) -> list[Hit]:
    """Scan every tracked file once for the repository tests."""
    return find_hits(REPO_ROOT, tracked)


def test_prose_has_no_figurative_verbs(repo_hits: list[Hit]) -> None:
    """Report every hit at once, not only the first."""
    if bad := rejected(repo_hits, ALLOWLIST):
        report = [f"{h.path}:{h.line_number}: {h.word}: {h.line}" for h in bad]
        pytest.fail(
            "\n".join([*report, 'See "Writing prose" in AGENTS.md.']), pytrace=False
        )


def test_every_allowlist_entry_matches_a_line(repo_hits: list[Hit]) -> None:
    """Remove an entry once the line it allowed is gone."""
    assert stale(repo_hits, ALLOWLIST) == []


def test_every_exclusion_matches_a_file(tracked: list[str]) -> None:
    """Remove an exclusion once its files are deleted."""
    unused = [g for g in EXCLUDED if not any(fnmatch.fnmatch(p, g) for p in tracked)]
    assert [g for g in unused if g not in OPTIONAL_EXCLUDED] == []


def scan(tmp_path: Path, name: str, text: str) -> list[tuple[int, str]]:
    """Write one file and return its (line number, word) hits."""
    file = tmp_path / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text)
    return [(hit.line_number, hit.word) for hit in find_hits(tmp_path, [name])]


def test_every_hit_in_a_file_is_reported(tmp_path: Path) -> None:
    text = "# Title\n\nThis file holds it.\nThe merge lands here.\n"
    assert scan(tmp_path, "a.md", text) == [(3, "holds"), (4, "lands")]


@pytest.mark.parametrize(
    "text",
    [
        "The word `load-bearing` is listed.\n",
        'The word "load-bearing" is listed.\n',
        'The word "it is\nload-bearing" wraps.\n',
        "Text.\n\n```\nkey holds it\n```\n",
        "- Item\n  ```sh\n  # key holds it\n  ```\n",
    ],
)
def test_markdown_code_and_quotes_are_skipped(tmp_path: Path, text: str) -> None:
    assert scan(tmp_path, "a.md", text) == []


def test_released_changelog_sections_are_skipped(tmp_path: Path) -> None:
    text = "## [Unreleased]\n\n- A key holds it.\n\n## 1.0.0\n\n- A key holds it.\n"
    assert scan(tmp_path, "CHANGELOG.md", text) == [(3, "holds")]


def test_python_comments_and_docstrings_are_scanned(tmp_path: Path) -> None:
    text = '"""A key holds it."""\n\nx = 1  # it lands here\n'
    assert scan(tmp_path, "tests/a.py", text) == [(1, "holds"), (3, "lands")]


def test_printed_strings_are_scanned_in_src_only(tmp_path: Path) -> None:
    text = 'holds = 1\nhelp = "it lands here"\nmsg = f"{holds} wins again"\n'
    assert scan(tmp_path, "src/a.py", text) == [(2, "lands"), (3, "wins")]
    assert scan(tmp_path, "tests/a.py", text) == []


def test_comments_are_scanned_by_file_type(tmp_path: Path) -> None:
    text = "#!/usr/bin/env bash\n# it lands here\necho 'it lands here'\n"
    assert scan(tmp_path, "tool", text) == [(2, "lands")]
    assert scan(tmp_path, "a.toml", "# it lands here\nk = 'holds'\n") == [(1, "lands")]


def test_an_allowlisted_line_passes_and_a_stale_entry_is_reported() -> None:
    hit = Hit("a.md", 1, "holds", "a process holds the lock")
    used = Allowed("*.md", "process holds", LOCK)
    unused = Allowed("*.md", "no such line", "matches nothing")
    assert rejected([hit], [used]) == []
    assert rejected([hit], [unused]) == [hit]
    assert stale([hit], [used, unused]) == [unused]
