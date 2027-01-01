"""Tests for the issue page of ``dcat web``, without a browser."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from html import unescape
from typing import TYPE_CHECKING, Any

import pytest

from dogcat.models import Comment, Issue, IssueType, Status
from dogcat.storage import JSONLStorage
from dogcat.web.app import create_app
from dogcat.web.stores import Stores
from dogcat.web.text import describe_changes

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

NOW = datetime.now(UTC)


class _Shop:
    """A store with invented issues, and the pages that show it."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.store = JSONLStorage(str(folder / "issues.jsonl"), create_dir=True)

    def add(self, name: str, **fields: Any) -> None:
        values: dict[str, Any] = {
            "title": f"Title of {name}",
            "namespace": "shop",
            **fields,
        }
        self.store.create(Issue(id=name, **values))

    def page(self, name: str, order: str = "", client_at: str = "127.0.0.1") -> str:
        client = create_app(Stores([("shop", self.folder)])).test_client()
        client.environ_base["REMOTE_ADDR"] = client_at
        if order:
            client.set_cookie("dcat_order", order)
        answer = client.get("/i/shop", query_string={"id": f"shop-{name}"})
        assert answer.status_code == 200
        html = answer.get_data(as_text=True)
        return html.split('<section class="read"')[1]


@pytest.fixture
def shop(tmp_path: Path) -> _Shop:
    return _Shop(tmp_path / ".dogcats")


def _plain(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def _headings(html: str) -> list[str]:
    return [_plain(text) for text in re.findall(r"<h2>(.*?)</h2>", html, re.DOTALL)]


def _section(html: str, heading: str) -> str:
    return _plain(html.split(f"<h2>{heading}")[1].split("<h2>", maxsplit=1)[0])


class TestTop:
    """The ID, the title and the line below it."""

    def test_facts(self, shop: _Shop) -> None:
        """State, priority, type, manual, labels and both dates."""
        shop.add(
            "aaa1",
            priority=1,
            issue_type=IssueType.BUG,
            labels=["till", "paint"],
            metadata={"manual": True},
            created_at=NOW - timedelta(days=130),
            updated_at=NOW - timedelta(days=65),
        )
        # This client may not edit, so the line has no menus.
        html = shop.page("aaa1", client_at="192.0.2.1")
        facts = _plain(html.split('<p class="state">')[1].split("</p>")[0])
        assert facts == (
            "ready P1 bug manual till, paint created 4mo ago , updated 2mo ago"
        )
        assert 'value="shop-aaa1"' in html
        assert "lengthy" not in html

    def test_id(self, shop: _Shop) -> None:
        """The namespace is a link to the repo, and the rest copies the whole ID."""
        shop.add("aaa1")
        line = shop.page("aaa1").split('<p class="sub">')[1].split("</p>")[0]
        assert re.search(r'<a class="ns" href="/r/shop"[^>]*>shop</a><button', line)
        assert re.search(r'<button[^>]* value="shop-aaa1"[^>]*>-aaa1</button>', line)

    def test_id_with_another_namespace(self, tmp_path: Path) -> None:
        """The repo's name is a link before the ID, also when the ID starts with it."""
        shop = _Shop(tmp_path / ".dogcats")
        shop.add("aaa1", namespace="shop-web")
        client = create_app(Stores([("shop", shop.folder)])).test_client()
        html = client.get("/i/shop?id=shop-web-aaa1").get_data(as_text=True)
        line = html.split('<p class="sub">')[1].split("</p>")[0]
        assert re.search(r'<a [^>]*href="/r/shop"[^>]*>shop</a>, <button', line)
        assert ">shop-web-aaa1</button>" in line

    def test_id_in_a_single_repo(self, shop: _Shop) -> None:
        """There is no other repo, so the ID has no link."""
        shop.add("aaa1")
        client = create_app(Stores([("shop", shop.folder)], single=True)).test_client()
        html = client.get("/i/shop?id=shop-aaa1").get_data(as_text=True)
        line = html.split('<p class="sub">')[1].split("</p>")[0]
        assert "<a" not in line
        assert ">shop-aaa1</button>" in line

    def test_one_date_for_one_day(self, shop: _Shop) -> None:
        """A new issue has only the date when it was created."""
        shop.add("aaa1", created_at=NOW, updated_at=NOW)
        html = shop.page("aaa1")
        assert "created <time" in html
        assert "updated" not in html

    def test_long_title(self, shop: _Shop) -> None:
        """More than 90 characters are smaller."""
        shop.add("aaa1", title="x" * 91)
        assert '<h1 class="lengthy">' in shop.page("aaa1")

    def test_snoozed(self, shop: _Shop) -> None:
        """The date it returns is shown, with the year when it is another one."""
        until = NOW + timedelta(days=800)
        shop.add("aaa1", snoozed_until=until)
        local = until.astimezone()
        date = f"snoozed until {local.day} {local:%B %Y}"
        assert date in shop.page("aaa1")


class TestMain:
    """The column with the text."""

    def test_nothing_that_the_issue_does_not_have(self, shop: _Shop) -> None:
        """No headings, and the history is below the text."""
        shop.add("aaa1")
        html = shop.page("aaa1")
        assert "No description." in html
        assert _headings(html) == []
        assert "aside" not in html
        assert "History (1)" in html

    def test_texts(self, shop: _Shop) -> None:
        """Every text, in this order."""
        shop.add(
            "aaa1",
            description="One",
            acceptance="Two",
            design="Three",
            notes="Four",
            status=Status.CLOSED,
            closed_reason="Five",
        )
        html = shop.page("aaa1")
        names = ["Close reason", "Acceptance criteria", "Design", "Notes"]
        assert _headings(html) == names
        assert "No description." not in html

    def test_blocked(self, shop: _Shop) -> None:
        """Open blockers are above the text, closed ones in the right column."""
        shop.add("aaa1")
        shop.add("bbb2")
        shop.add("ccc3", status=Status.CLOSED)
        shop.store.add_dependency("shop-aaa1", "shop-bbb2", "blocks")
        shop.store.add_dependency("shop-aaa1", "shop-ccc3", "blocks")
        html = shop.page("aaa1")
        assert "shop-bbb2" in _section(html, "Blocked by")
        assert "shop-ccc3 Title of ccc3 closed" in _section(html, "Also depends on")
        assert _headings(shop.page("bbb2")) == ["Blocks"]
        assert _headings(shop.page("ccc3")) == ["Needed by"]

    def test_blocked_without_open_blockers(self, shop: _Shop) -> None:
        """The status is blocked, but the issue has no dependencies."""
        shop.add("aaa1", status=Status.BLOCKED)
        assert "No open blockers" in _section(shop.page("aaa1"), "Blocked by")

    def test_comments(self, shop: _Shop) -> None:
        """Long ones are folded, but never the newest."""
        texts = ["first " * 200, "short", "third " * 200, "last " * 200]
        comments = [
            Comment(id=f"c{n}", issue_id="shop-aaa1", author="kim", text=text)
            for n, text in enumerate(texts)
        ]
        shop.add("aaa1", comments=comments)
        html = shop.page("aaa1")
        shown = re.findall(r'<div class="md( cut)?"><p>(\w+)', html)
        assert [name for _, name in shown] == ["first", "short", "third", "last"]
        assert [name for fold, name in shown if fold] == ["first", "third"]
        assert html.count('class="more"') == 2
        assert html.count('class="every"') == 1
        newest = shop.page("aaa1", order="newest")
        turned = re.findall(r'<div class="md( cut)?"><p>(\w+)', newest)
        assert turned == shown[::-1]


class TestSide:
    """The right column."""

    @pytest.mark.parametrize(("closed", "folded"), [(5, False), (6, True)])
    def test_subtasks(self, shop: _Shop, closed: int, folded: bool) -> None:
        """More than five closed ones are folded."""
        shop.add("aaa1", issue_type=IssueType.EPIC)
        shop.add("open", parent="shop-aaa1")
        for number in range(closed):
            shop.add(f"don{number}", parent="shop-aaa1", status=Status.CLOSED)
        html = shop.page("aaa1")
        assert f"Subtasks {closed} of {closed + 1} closed" in _headings(html)
        assert ('<details class="shut">' in html) is folded
        assert "shop-aaa1 Title of aaa1" in _section(shop.page("open"), "Parent")

    def test_deleted_parent(self, shop: _Shop) -> None:
        """It is still a link, and is marked as deleted."""
        shop.add("aaa1")
        shop.add("bbb2", parent="shop-aaa1")
        shop.store.delete("shop-aaa1")
        html = shop.page("bbb2")
        assert "shop-aaa1 Title of aaa1 deleted" in _section(html, "Parent")
        assert "deleted" in _plain(shop.page("aaa1"))

    def test_related_and_duplicates(self, shop: _Shop) -> None:
        """A duplicate is not repeated under Related."""
        for name in ("aaa1", "bbb2", "ccc3"):
            shop.add(name, duplicate_of="shop-aaa1" if name == "bbb2" else None)
        shop.store.add_link("shop-aaa1", "shop-bbb2")
        shop.store.add_link("shop-ccc3", "shop-aaa1")
        html = shop.page("aaa1")
        assert _headings(html) == ["Related", "Duplicates"]
        assert "shop-bbb2" not in _section(html, "Related")
        assert _headings(shop.page("bbb2")) == ["Duplicate of"]

    @pytest.mark.parametrize(
        ("reference", "link"),
        [
            ("https://example.org/7?a=1&b=2", True),
            ("javascript:alert(1)", False),
            ("bug <b>7</b>", False),
        ],
    )
    def test_external_reference(self, shop: _Shop, reference: str, link: bool) -> None:
        """Only http and https become links."""
        shop.add("aaa1", external_ref=reference)
        html = shop.page("aaa1").split('<p class="ext">')[1].split("</p>")[0]
        assert ("href" in html) is link
        assert unescape(re.sub(r"<[^>]+>", "", html)) == reference

    def test_history(self, shop: _Shop) -> None:
        """The old and the new value, and only the name of a long text."""
        shop.add("aaa1", priority=1)
        shop.store.update("shop-aaa1", {"priority": 2, "description": "New text"})
        history = _plain(shop.page("aaa1").split('<details class="hist">')[1])
        assert "priority P1 → P2" in history
        assert "added description" in history
        assert "New text" not in history


class TestText:
    """Markdown and links on issue IDs."""

    @pytest.fixture
    def text(self, shop: _Shop) -> Callable[[str], str]:
        """Return a function that gives a description as it is shown."""
        shop.add("bbb2", title='A "quoted" <title>', status=Status.CLOSED)

        def render(description: str) -> str:
            shop.add("aaa1", description=description)
            return shop.page("aaa1").split('<section class="txt">')[1]

        return render

    def test_html_is_text(self, text: Callable[[str], str]) -> None:
        """A script in a description does not run."""
        html = text("<script>alert(1)</script>\n\nand <img src=x onerror=alert(1)>")
        assert "<script>alert" not in html
        assert "<img" not in html
        assert "&lt;script&gt;" in html

    def test_script_links(self, text: Callable[[str], str]) -> None:
        """An address with javascript: or data: does not become a link."""
        html = text("[a](javascript:alert(1)) [b](JaVaScRiPt:alert(1)) <data:x,y>")
        assert "<a" not in html.split("</section>")[0]

    def test_ids(self, text: Callable[[str], str]) -> None:
        """Known IDs become links, but not in code blocks, links or its own ID."""
        html = text(
            "See shop-bbb2, `shop-bbb2` and shop-zzz9 or shop-aaa1.\n\n"
            "[shop-bbb2](https://example.org)\n\n    shop-bbb2\n"
        ).split("</section>")[0]
        link = (
            '<a class="ref shut" href="/i/shop?id=shop-bbb2" '
            'title="A &#34;quoted&#34; &lt;title&gt; (closed)">shop-bbb2</a>'
        )
        assert html.count(link) == 2
        assert html.count("<a ") == 3
        assert '<pre tabindex="0"><code>shop-bbb2' in html

    def test_tables_and_tasks(self, text: Callable[[str], str]) -> None:
        """Both are used in acceptance criteria."""
        html = text("| a |\n|---|\n| b |\n\n- [ ] one\n- [x] two\n")
        assert "<td>b</td>" in html
        assert '<li><input type="checkbox" aria-label="Done" disabled>one' in html
        assert (
            '<li><input type="checkbox" aria-label="Done" checked disabled>two' in html
        )


@pytest.mark.parametrize(
    ("field", "old", "new", "expected"),
    [
        ("priority", 0, 2, "priority P0 → P2"),
        ("labels", ["a", "b"], ["b", "ux"], "labels + ux, − a"),  # noqa: RUF001
        ("labels", None, ["ux"], "labels + ux"),
        ("description", "a", "b", "changed description"),
        ("acceptance", "a", None, "removed acceptance criteria"),
        ("status", "open", "in_progress", "status open → in progress"),
        (
            "snoozed_until",
            None,
            "2030-01-05T12:00:00+00:00",
            "snoozed until 2030-01-05",
        ),
        ("snoozed_until", "2030-01-05T12:00:00+00:00", None, "removed snoozed until"),
        ("metadata.manual", None, True, "manual"),
        ("owner", "kim", None, "removed owner kim"),
    ],
)
def test_describe_changes(field: str, old: Any, new: Any, expected: str) -> None:
    text = describe_changes({field: {"old": old, "new": new}})
    assert text == expected or text.startswith(f"{expected} 2030")
