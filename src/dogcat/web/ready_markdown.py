"""The ready issues as Markdown, for an agent that gets the address of the Ready page.

Everything that a user wrote is in a code span on one line. It is shown as it was
written, and cannot add a heading, a list item or a link.
"""

from __future__ import annotations

import os
import re
import shlex
from collections import Counter
from datetime import datetime
from typing import TYPE_CHECKING

from dogcat.models import Status
from dogcat.web.damage import damage_summary
from dogcat.web.filters import NO_LABEL_KEY
from dogcat.web.text import time_ago

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence
    from pathlib import Path

    from werkzeug.datastructures import MIMEAccept

    from dogcat.web.filters import Filter
    from dogcat.web.lists import Group, ListRow
    from dogcat.web.stores import Repo

MARKDOWN_TYPE = "text/markdown"
_EXCERPT_LENGTH = 300
# The heading, or the words before a colon, of the criteria in a description.
_CRITERIA = re.compile(
    r"^[ \t#*_>-]*acceptance(?: criteria)?[*_]*[ \t]*(?::|$)",
    re.IGNORECASE | re.MULTILINE,
)


def prefers_markdown(accept: MIMEAccept) -> bool:
    """Return whether a request asks for Markdown and not for HTML.

    It has to name ``text/markdown``: browsers do not, and ``*/*`` gets HTML. Agents
    often name both types without a preference, and get Markdown.
    """
    named = any(value.lower() == MARKDOWN_TYPE for value in accept.values())
    quality = accept.quality(MARKDOWN_TYPE)
    return named and quality > 0 and quality >= accept.quality("text/html")


def ready_markdown(
    groups: Iterable[Group], folders: Sequence[tuple[Repo, Path]], asked: Filter
) -> str:
    """Return the ready issues as a Markdown document.

    Args:
        groups: What :func:`dogcat.web.latest.ready_groups` returned for ``asked``.
        folders: Every repo, with the folder that ``dcat -C`` needs.
        asked: The filter in the address. Its text is applied here, as the browser does
            on the HTML page.
    """
    rows = [
        row
        for group in groups
        for row in group.rows
        if asked.matches([row.filter_text])
    ]
    now = datetime.now().astimezone().isoformat(timespec="minutes")
    lines = [
        "# Ready issues",
        "",
        f"{_count(len(rows), 'ready issue')} at {now}. {_describe_filter(asked)}",
        "",
        (
            "To read an issue, run `dcat -C <folder> show <id>` with the folder of its "
            "repo."
        ),
        "",
        "## Repos",
        "",
        *_repo_lines(folders, rows),
        "",
        "## Issues",
        "",
    ]
    if rows:
        lines += ["By priority, and the most recently updated first in each.", ""]
        lines += [line for row in rows for line in _issue_lines(row)]
    else:
        lines.append(f"No ready issues{' with this filter' if asked.address else ''}.")
    return "\n".join(lines) + "\n"


def _describe_filter(asked: Filter) -> str:
    parts: list[str] = []
    if asked.key == NO_LABEL_KEY:
        parts.append("no label")
    elif asked.key:
        name = {"pri": "priority"}.get(asked.key, asked.key)
        parts.append(f"{name} {_code(asked.name)}")
    if asked.text:
        parts.append(f"text {_code(asked.text)}")
    return f"Filter: {', '.join(parts) or 'none'}."


def _repo_lines(
    folders: Iterable[tuple[Repo, Path]], rows: Sequence[ListRow]
) -> list[str]:
    """Return a line for each repo in ``rows`` or with damage, and count the rest."""
    counts = Counter(
        name for row in rows for name in {x.repo.name for x in (row, *row.pair)}
    )
    lines: list[str] = []
    others = 0
    for repo, folder in folders:
        count = counts[repo.name]
        if not count and not repo.damaged:
            others += 1
            continue
        damage = f", {damage_summary(repo)}" if repo.damaged else ""
        where = _code_span(_shell_word(str(folder)))
        lines.append(f"- {_code(repo.name)}: {where}, {_count(count, 'issue')}{damage}")
    if others:
        lines.append(f"- {_count(others, 'repo')} without an issue in this list")
    return lines


def _issue_lines(row: ListRow) -> list[str]:
    """Return the list item of an issue. Its lines after the first are indented."""
    issue = row.issue
    same = "".join(f", same work as {_place(other)}" for other in row.pair)
    facts = [f"P{issue.priority}", issue.issue_type.value]
    if row.manual:
        facts.append("manual (needs a person)")
    facts.append(f"updated {time_ago(issue.updated_at)}")
    if issue.labels:
        facts.append(f"labels {' '.join(map(_code, issue.labels))}")
    if issue.comments:
        facts.append(_count(len(issue.comments), "comment"))
    if issue.parent and row.epic:
        facts.append(f"parent {_code(issue.parent)} {_code(row.epic)}")
    excerpt = _excerpt(issue.description or "")
    return [
        f"- {_place(row)}{same}: {_code(issue.title)}",
        f"  {', '.join(facts)}",
        f"  {', '.join(_effort(row))}",
        *([f"  > {_code(excerpt)}"] if excerpt else []),
    ]


def _effort(row: ListRow) -> list[str]:
    """Return what tells how much work an issue is, for the agent to judge from."""
    issue, repo = row.issue, row.repo
    text = (issue.description or "").strip()
    has_criteria = (issue.acceptance or "").strip() or _CRITERIA.search(text)
    facts = [
        f"description {_count(len(text), 'character')}" if text else "no description",
        "acceptance criteria" if has_criteria else "no acceptance criteria",
    ]
    if subtasks := repo.count_open_subtasks(issue.full_id):
        facts.append(_count(subtasks, "open subtask"))
    blocked = [
        _code(x.full_id)
        for x in repo.needed_by(issue.full_id)
        if x.status != Status.CLOSED
    ]
    if blocked:
        facts.append(f"blocks {' '.join(blocked)}")
    return facts


def _excerpt(text: str) -> str:
    """Return the start of a text on one line, cut after a word."""
    line = " ".join(text.split())
    if len(line) <= _EXCERPT_LENGTH:
        return line
    start, space, _ = line[: _EXCERPT_LENGTH + 1].rpartition(" ")
    return f"{start if space else line[:_EXCERPT_LENGTH]} …"


def _place(row: ListRow) -> str:
    return f"{_code(row.issue.full_id)} in {_code(row.repo.name)}"


def _count(number: int, what: str) -> str:
    return f"{number} {what}{'' if number == 1 else 's'}"


def _code(text: str) -> str:
    """Return text from a user as a code span on one line."""
    return _code_span(" ".join(text.split()) or "(empty)")


def _code_span(line: str) -> str:
    """Return a line as a code span, with more backticks around it than in it."""
    longest = max(map(len, re.findall("`+", line)), default=0)
    space = " " if line.startswith("`") or line.endswith("`") else ""
    fence = "`" * (longest + 1)
    return f"{fence}{space}{line}{space}{fence}"


def _shell_word(path: str) -> str:
    """Return a path as one word for the shell, on one line."""
    if path.isprintable():
        return shlex.quote(path)

    def escaped(char: str) -> str:
        if char.isprintable():
            return f"\\{char}" if char in "\\'" else char
        return "".join(f"\\{byte:03o}" for byte in os.fsencode(char))

    return f"$'{''.join(map(escaped, path))}'"
