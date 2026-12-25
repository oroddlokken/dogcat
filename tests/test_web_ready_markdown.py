"""Tests for the ready issues as Markdown in ``dcat web``."""

from __future__ import annotations

import itertools
import re
import shlex
import subprocess
from datetime import datetime
from html import unescape
from typing import TYPE_CHECKING, Any

import pytest
from cli_test_helpers import runner
from markdown_it import MarkdownIt
from web_test_helpers import StoreFile, make_stores

from dogcat.cli import app as cli
from dogcat.models import IssueType, Status
from dogcat.web.app import create_app
from dogcat.web.config import Identity
from dogcat.web.ready_markdown import _shell_word
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from flask.testing import FlaskClient

BROWSER = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
HOSTILE = "# Big\n\n## Head\n- item\r\n1. one `tick` ``two`` [a](http://x.example) <b>"


@pytest.fixture(scope="module")
def sources(tmp_path_factory: pytest.TempPathFactory) -> list[tuple[str, Path]]:
    return make_stores(tmp_path_factory.mktemp("markdown"))


@pytest.fixture
def client(sources: list[tuple[str, Path]]) -> FlaskClient:
    return create_app(Stores(sources)).test_client()


def _text(client: FlaskClient, path: str = "/ready.md") -> str:
    answer = client.get(path)
    assert answer.status_code == 200
    assert answer.headers["Content-Type"] == "text/markdown; charset=utf-8"
    return answer.get_data(as_text=True)


def _entries(text: str) -> list[str]:
    """Return the lines of each issue."""
    issues = text.split("\n## Issues\n")[1]
    return re.findall(r"^- .*(?:\n  .*)+", issues, re.MULTILINE)


def _one(folder: Path, **fields: Any) -> list[str]:
    """Return the lines of the only issue, without their indentation."""
    s = StoreFile(folder / "shop", "shop")
    s.add("bell", "Fix the bell", **fields)
    client = create_app(Stores([("shop", s.save())])).test_client()
    (entry,) = _entries(_text(client))
    return [line.strip() for line in entry.splitlines()]


def _ids(text: str) -> list[str]:
    return [entry.split("`")[1] for entry in _entries(text)]


def _repos(text: str) -> list[str]:
    head = text.split("\n## Issues\n", maxsplit=1)[0]
    return re.findall(r"^- .*$", head, re.MULTILINE)


def _html_ids(html: str, words: str = "") -> list[str]:
    """Return the IDs of the rows that filter.js leaves for the words."""
    rows = re.findall(r'<a class="it"[^>]*id=([\w-]+)"[^>]* data-f="([^"]*)"', html)
    return [
        name for name, text in rows if all(x in unescape(text) for x in words.split())
    ]


class TestAccept:
    """Which requests for /ready get Markdown."""

    @pytest.mark.parametrize(
        "accept",
        [
            "text/markdown",
            "text/markdown, */*;q=0.1",
            "text/markdown, text/html;q=0.9",
            "text/markdown, text/html, */*",
        ],
    )
    def test_markdown(self, client: FlaskClient, accept: str) -> None:
        """Also when HTML is named too, unless it is preferred."""
        answer = client.get("/ready?type=bug", headers={"Accept": accept})
        assert answer.headers["Content-Type"] == "text/markdown; charset=utf-8"
        assert "Accept" in answer.vary
        assert _ids(answer.get_data(as_text=True)) == ["orchard-pres"]

    @pytest.mark.parametrize(
        "accept",
        [
            None,
            "*/*",
            "text/*",
            BROWSER,
            "text/html, text/markdown;q=0.5",
            "text/markdown;q=0",
        ],
    )
    def test_html(self, client: FlaskClient, accept: str | None) -> None:
        """A browser, curl, and a client that prefers HTML."""
        headers = {} if accept is None else {"Accept": accept}
        answer = client.get("/ready", headers=headers)
        assert answer.mimetype == "text/html"
        assert "Accept" in answer.vary


class TestLinks:
    """How the Ready page points to the Markdown."""

    @pytest.mark.parametrize(
        "query", ["", "?type=bug&flt=clean+%26+press", "?nolabel=1", "?flt=zebra"]
    )
    @pytest.mark.parametrize("single", [True, False])
    def test_both_keep_the_filter(
        self, sources: list[tuple[str, Path]], query: str, single: bool
    ) -> None:
        """They lead to the issues of the page, also when it has none."""
        shown = sources[:1] if single else sources
        client = create_app(Stores(shown, single=single)).test_client()
        head, body = client.get(f"/ready{query}").get_data(as_text=True).split("<body")
        tag = re.search(r'<link rel="alternate" type="text/markdown"[^>]*>', head)
        link = re.search(r'<a class="as-md" data-keep [^>]*>Markdown version</a>', body)
        assert tag
        assert link
        expected = _text(client, f"/ready.md{query}")
        for found in (tag, link):
            href = re.search(r'href="([^"]*)"', found[0])
            assert href
            assert href[1].startswith("/ready.md")
            assert _ids(_text(client, unescape(href[1]))) == _ids(expected)
            assert ("?" in href[1]) == bool(query)

    @pytest.mark.parametrize(
        "path",
        [
            *("/", "/latest", "/closed", "/repos", "/search?q=e", "/metrics"),
            *("/r/orchard", "/board?repo=orchard", "/graph?repo=orchard"),
            *("/i/orchard?id=orchard-pres", "/r/nothing"),
        ],
    )
    def test_only_on_ready(self, client: FlaskClient, path: str) -> None:
        """The other pages have no Markdown."""
        html = client.get(path).get_data(as_text=True)
        assert "ready.md" not in html
        assert "text/markdown" not in html


class TestIssues:
    """Which issues there are, and what is said about each."""

    @pytest.mark.parametrize(
        ("query", "words"),
        [
            ("", ""),
            ("type=bug", ""),
            ("pri=1", ""),
            ("label=fruit", ""),
            ("nolabel=1", ""),
            ("flt=THE+lamp", "the lamp"),
            ("flt=manual+p2", "manual p2"),
            ("type=task&flt=ladder", "ladder"),
            ("flt=zebra", "zebra"),
        ],
    )
    @pytest.mark.parametrize("single", [True, False])
    def test_same_as_the_page(
        self, sources: list[tuple[str, Path]], query: str, words: str, single: bool
    ) -> None:
        """The page has every row, and its script hides those without the words."""
        shown = sources[:1] if single else sources
        client = create_app(Stores(shown, single=single)).test_client()
        html = client.get(f"/ready?{query}").get_data(as_text=True)
        assert _ids(_text(client, f"/ready.md?{query}")) == _html_ids(html, words)

    def test_facts(self, tmp_path: Path) -> None:
        """The parts that an issue does not have are left out."""
        s = StoreFile(tmp_path / "shop", "till")
        epic = s.add("epic", "Open the shop", issue_type=IssueType.EPIC, days=3)
        s.add(
            "bell",
            "Fix the bell",
            parent=epic,
            priority=1,
            issue_type=IssueType.BUG,
            labels=["door", "front desk"],
            metadata={"manual": True},
            comments=["Rings twice.", "Still."],
            days=2,
        )
        client = create_app(Stores([("shop", s.save())], single=True)).test_client()
        assert _entries(_text(client)) == [
            (
                "- `till-bell` in `shop`: `Fix the bell`\n"
                "  P1, bug, manual (needs a person), updated 2d ago, "
                "labels `door` `front desk`, 2 comments, "
                "parent `till-epic` `Open the shop`\n"
                "  no description, no acceptance criteria"
            ),
            (
                "- `till-epic` in `shop`: `Open the shop`\n"
                "  P2, epic, updated 3d ago\n"
                "  no description, no acceptance criteria, 1 open subtask"
            ),
        ]

    def test_same_work_is_one_entry(self, tmp_path: Path) -> None:
        """Also when the browser has a row for each."""
        one = StoreFile(tmp_path / "mill", "mill")
        one.add("whel", "Oil the wheel")
        two = StoreFile(tmp_path / "farm", "farm")
        two.add("oil", "Oil the wheel", external_ref="mill-whel")
        sources = [("mill", one.save()), ("farm", two.save())]
        client = create_app(Stores(sources)).test_client()
        client.set_cookie("dcat_pairs", "two")
        text = _text(client)
        assert [entry.split("\n")[0] for entry in _entries(text)] == [
            (
                "- `mill-whel` in `mill`, same work as `farm-oil` in `farm`: "
                "`Oil the wheel`"
            )
        ]
        assert "\n1 ready issue at " in text
        assert all(line.endswith(", 1 issue") for line in _repos(text))


class TestEffort:
    """What tells how much work an issue is."""

    def test_short_description(self, tmp_path: Path) -> None:
        """The whole text is shown, and its length is that of the text as written."""
        text = "Climb the *ladder*.\n\nTurn the `screw`."
        assert _one(tmp_path, description=text, acceptance="It rings.")[2:] == [
            f"description {len(text)} characters, acceptance criteria",
            "> ``Climb the *ladder*. Turn the `screw`.``",
        ]

    def test_long_description_is_cut_after_a_word(self, tmp_path: Path) -> None:
        """Many lines give one line."""
        text = "Turn the screw.\n" * 100
        _, _, facts, quote = _one(tmp_path, description=text)
        assert facts.startswith("description 1599 characters, ")
        assert quote.endswith(" Turn the …`")
        assert 280 < len(quote) <= 300 + len("> ` …`")

    def test_long_word_is_cut(self, tmp_path: Path) -> None:
        """Text without a space, for example in Japanese."""
        assert _one(tmp_path, description="x" * 999)[3] == f"> `{'x' * 300} …`"

    @pytest.mark.parametrize("text", [None, "", " \n"])
    def test_no_description(self, tmp_path: Path, text: str | None) -> None:
        """It says so, and there is no quote."""
        assert _one(tmp_path, description=text)[2:] == [
            "no description, no acceptance criteria"
        ]

    @pytest.mark.parametrize(
        ("text", "found"),
        [
            ("Why.\n\n## Acceptance criteria\n- It rings.", True),
            ("Why.\nAcceptance: it rings.", True),
            ("Why.\n\n**Acceptance criteria:**\n- It rings.", True),
            ("The user's acceptance criteria are missing.", False),
            ("- Acceptance of cards is slow.", False),
        ],
    )
    def test_criteria_in_the_description(
        self, tmp_path: Path, text: str, found: bool
    ) -> None:
        """A heading or a label counts, since many issues have no separate field."""
        facts = _one(tmp_path, description=text)[2]
        assert facts.endswith(f", {'' if found else 'no '}acceptance criteria")

    def test_subtasks_and_blocked_issues(self, tmp_path: Path) -> None:
        """Only the open ones, and also for an issue that is not an epic."""
        s = StoreFile(tmp_path / "shop", "shop")
        bell = s.add("bell", "Fix the bell", priority=0)
        s.add("wire", "Buy wire", parent=bell)
        s.add("tape", "Buy tape", parent=bell, status=Status.CLOSED)
        for name, status in (
            ("open", Status.OPEN),
            ("sign", Status.DEFERRED),
            ("shut", Status.CLOSED),
            ("gone", Status.TOMBSTONE),
        ):
            s.depend(s.add(name, "Wait for the bell", status=status), bell)
        client = create_app(Stores([("shop", s.save())])).test_client()
        assert _entries(_text(client))[0].splitlines()[2] == (
            "  no description, no acceptance criteria, 1 open subtask, "
            "blocks `shop-open` `shop-sign`"
        )


class TestHead:
    """The text above the issues."""

    def test_count_time_filter_and_command(self, client: FlaskClient) -> None:
        """What is said before the lists."""
        text = _text(client, "/ready.md?type=bug&flt=press+clean")
        found = re.search(r"^1 ready issue at (\S+)\. (.*)$", text, re.MULTILINE)
        assert found
        age = datetime.now().astimezone() - datetime.fromisoformat(found[1])
        assert 0 <= age.total_seconds() < 180
        assert found[2] == "Filter: type `bug`, text `press clean`."
        assert "`dcat -C <folder> show <id>`" in text

    @pytest.mark.parametrize(
        ("query", "shown"),
        [
            ("", "none"),
            ("pri=1", "priority `P1`"),
            ("label=fruit", "label `fruit`"),
            ("nolabel=1", "no label"),
        ],
    )
    def test_filter(self, client: FlaskClient, query: str, shown: str) -> None:
        """Each kind of filter is named."""
        assert f" Filter: {shown}.\n" in _text(client, f"/ready.md?{query}")

    def test_a_repo_with_ready_issues_has_its_folder(
        self, sources: list[tuple[str, Path]], client: FlaskClient
    ) -> None:
        """Also one that the browser hides. The repos without an issue are counted."""
        client.set_cookie("dcat_hidden", "orchard|lighthouse")
        text = _text(client)
        folders = [str(path.parent) for name, path in sources if name != "teapot"]
        *repos, others = _repos(text)
        assert [line.split("`")[3] for line in repos] == folders
        assert repos[2].endswith("/cellar`, 1 issue, 4 lines cannot be read")
        assert others == "- 1 repo without an issue in this list"
        assert "orchard-pres" in _ids(text)

    def test_a_damaged_repo_is_listed_without_an_issue(
        self, client: FlaskClient
    ) -> None:
        """Its issues can be missing because of the damage."""
        text = _text(client, "/ready.md?flt=no-such-issue")
        assert [line.split("`")[1] for line in _repos(text)[:-1]] == ["cellar"]
        assert _repos(text)[0].endswith(", 0 issues, 4 lines cannot be read")

    def test_the_folder_works_with_dcat(self, tmp_path: Path) -> None:
        """With a .dogcatrc, the store is somewhere else and can have any name."""
        s = StoreFile(tmp_path / "data", "shop")
        full_id = s.add("bell", "Fix the bell")
        store = s.save().rename(tmp_path / "data" / "records")
        repo = tmp_path / "my shop"
        repo.mkdir()
        (repo / ".dogcatrc").write_text(f"{store}\n")
        stores = Stores([("my shop", store)], identities={"my shop": Identity(repo)})
        text = _text(create_app(stores).test_client())
        (folder,) = shlex.split(_repos(text)[0].split("`")[3])
        assert folder == str(repo)
        result = runner.invoke(cli, ["-C", folder, "show", full_id])
        assert result.exit_code == 0
        assert "Fix the bell" in result.stdout

    @pytest.mark.parametrize("single", [True, False])
    def test_no_ready_issue(self, tmp_path: Path, single: bool) -> None:
        """It says so."""
        s = StoreFile(tmp_path / "shop", "shop")
        s.add("bell", "Fix the bell", status=Status.CLOSED)
        client = create_app(Stores([("shop", s.save())], single=single)).test_client()
        text = _text(client)
        assert "\n0 ready issues at " in text
        assert text.endswith("\nNo ready issues.\n")
        assert _repos(text) == ["- 1 repo without an issue in this list"]
        for query in ("type=bug", "flt=bell"):
            text = _text(client, f"/ready.md?{query}")
            assert text.endswith("\nNo ready issues with this filter.\n")


class TestTextFromUsers:
    """It cannot add headings, list items or links."""

    def test_structure(self, tmp_path: Path) -> None:
        """Neither from a title, a label, a repo, a folder nor the filter."""
        s = StoreFile(tmp_path / "odd\n# `name`\n- x", "shop")
        epic = s.add("epic", HOSTILE, issue_type=IssueType.EPIC)
        s.add("bell", f"`{HOSTILE}`", parent=epic, labels=[HOSTILE, "`", "a\n- b"])
        s.add("till", "https://x.example www.x.example <https://x.example>")
        name = s.folder.name
        client = create_app(Stores([(name, s.save())])).test_client()
        answer = client.get("/ready.md", query_string={"flt": "\n# e\n- "})
        text = answer.get_data(as_text=True)
        # The same marks as in GitHub's Markdown, where a bare address is a link.
        tokens = MarkdownIt("gfm-like", {"linkify": False}).parse(text)
        headings = [
            after.content
            for token, after in itertools.pairwise(tokens)
            if token.type == "heading_open"
        ]
        assert headings == ["Ready issues", "Repos", "Issues"]
        shown = len(_entries(text))
        assert shown == 2
        assert [x.type for x in tokens].count("list_item_open") == 1 + shown
        inline = [child for x in tokens for child in x.children or ()]
        assert {x.type for x in inline} == {"text", "code_inline", "softbreak"}
        # An address is only in a code span, where GitHub makes no link of it.
        plain = [x.content for x in inline if x.type == "text"]
        assert not re.search(r"example|\[|<b>|name", "".join(plain))
        spans = [x.content for x in inline if x.type == "code_inline"]
        assert " ".join(HOSTILE.split()) in spans

    @pytest.mark.parametrize(
        "text",
        [
            HOSTILE,
            "# Why\n\nA text\n===\n\n---\n\n    code\n\n* a\n+ b\n\n| a |\n|---|",
            "```python\nprint()\n```\n\n~~~\nopen",
            "> quoted\n\nnot quoted\n\n[a]: https://x.example\n[a] ![b](c.png)",
            "```` a ``` b `` c ` d",
            "`" * 400,
            "<details>\n<!-- https://x.example www.x.example",
            "\\` a \\",
            "line\u2028# b\x0b- c\x85- d",
            f"{'word ' * 58}`code that is cut` and `` more",
        ],
    )
    def test_excerpt_is_one_quoted_paragraph(self, tmp_path: Path, text: str) -> None:
        """Nothing in it starts something else, and the next issue is outside it."""
        s = StoreFile(tmp_path / "shop", "shop")
        s.add("bell", "Fix the bell", description=text, priority=1)
        s.add("till", "Oil the till", description="It squeaks.")
        shop = create_app(Stores([("shop", s.save())])).test_client()
        tokens = MarkdownIt("gfm-like", {"linkify": False}).parse(_text(shop))
        issues = tokens[
            max(n for n, x in enumerate(tokens) if x.type == "heading_close") + 1 :
        ]
        paragraph = ["paragraph_open", "inline", "paragraph_close"]
        quote = ["blockquote_open", *paragraph, "blockquote_close"]
        item = ["list_item_open", *paragraph, *quote, "list_item_close"]
        assert [x.type for x in issues] == [
            *paragraph,
            "bullet_list_open",
            *item,
            *item,
            "bullet_list_close",
        ]
        excerpts = [
            after.children
            for token, after in itertools.pairwise(
                x for x in issues if x.type in {"blockquote_open", "inline"}
            )
            if token.type == "blockquote_open"
        ]
        for children in excerpts:
            assert [x.type for x in children or ()] == ["code_inline"]
        shown = (excerpts[0] or [])[0].content.removesuffix(" …")
        assert " ".join(text.split()).startswith(shown)

    def test_address_is_in_a_code_span(self, tmp_path: Path) -> None:
        """GitHub's Markdown makes a link of a bare address."""
        title = "See https://x.example"
        s = StoreFile(tmp_path / "shop", "shop")
        s.add("bell", title)
        client = create_app(Stores([("shop", s.save())])).test_client()
        assert f": `{title}`\n" in _text(client)

    @pytest.mark.parametrize(
        "path", ["/a/b", "/a b/it's", "/a\n# b", "/a\\b\t'c'\n9", "/a  b", "/æ\u20281"]
    )
    def test_path_is_one_word_for_the_shell(self, path: str) -> None:
        """Bash reads back the same path."""
        word = _shell_word(path)
        assert len(word.splitlines()) == 1
        script = f"printf %s {word}"
        result = subprocess.run(["bash", "-c", script], capture_output=True, check=True)
        assert result.stdout.decode() == path
