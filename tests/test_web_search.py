"""Tests for the search of ``dcat web``, without a browser."""

from __future__ import annotations

import re
from html import unescape
from typing import TYPE_CHECKING, Any

import pytest
from web_test_helpers import StoreFile

from dogcat.models import Status
from dogcat.web.app import create_app
from dogcat.web.search import SEARCH_BATCH, read_include, search_issues
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def farm(tmp_path: Path) -> StoreFile:
    return StoreFile(tmp_path / "farm", "farm")


def _stores(farm: StoreFile) -> Stores:
    return Stores([("farm", farm.save())])


def _found(farm: StoreFile, query: str, *include: str) -> dict[str, list[str]]:
    """Return the IDs below each heading."""
    results = search_issues(_stores(farm).repos(), query, include)
    return {
        f"{group.title} ({group.count})": [row.issue.id for row in group.rows]
        for group in results.groups
    }


def _page(farm: StoreFile, cookie: str = "", **query: str) -> str:
    client = create_app(_stores(farm)).test_client()
    if cookie:
        client.set_cookie("dcat_inc", cookie)
    answer = client.get("/search", query_string=query)
    assert answer.status_code == 200
    html = answer.get_data(as_text=True)
    return html.split('class="mid"')[1].split('<section class="read"')[0]


def _boxes(html: str) -> dict[str, bool]:
    found = re.findall(r'name="inc" value="\w+"( checked)?>(.*?)</label>', html)
    return {text: bool(checked) for checked, text in found}


class TestMatches:
    """Which issues match, and in which order."""

    def test_words_in_any_order(self, farm: StoreFile) -> None:
        """Each one has to match, in any text and case."""
        farm.add("both", "Paint the old barn")
        farm.add("text", "Paint", description="The BARN is red")
        farm.add("one", "Paint the fence")
        expected = {"In the title (1)": ["both"], "In the text (1)": ["text"]}
        assert _found(farm, "barn PAINT") == expected
        assert _found(farm, "  arn   ain ") == expected

    @pytest.mark.parametrize(
        "field", ["description", "acceptance", "design", "notes", "closed_reason"]
    )
    def test_every_text(self, farm: StoreFile, field: str) -> None:
        """Also the labels and the comments, below."""
        fields: dict[str, Any] = {field: "a tractor"}
        farm.add("aaa1", "Title", **fields)
        assert _found(farm, "tractor") == {"In the text (1)": ["aaa1"]}

    def test_comment_label_and_id(self, farm: StoreFile) -> None:
        """An ID counts as the title."""
        farm.add("aaa1", "Title", comments=["Nothing", "The tractor is here"])
        farm.add("bbb2", "Title", labels=["tractors"], days=2)
        assert _found(farm, "tractor") == {"In the text (2)": ["aaa1", "bbb2"]}
        assert _found(farm, "farm-aaa1") == {"In the title (1)": ["aaa1"]}

    @pytest.mark.parametrize("query", [".*", "[a", "(", "\\", "a+b", "$5", "^"])
    def test_signs_of_regular_expressions(self, farm: StoreFile, query: str) -> None:
        """They match only themselves."""
        farm.add("sign", f"Cost {query} today")
        farm.add("none", "Cost aab today")
        assert _found(farm, query) == {"In the title (1)": ["sign"]}

    def test_order(self, farm: StoreFile) -> None:
        """Matches at the start of a word are first, then the newest."""
        farm.add("mid1", "Import", days=1)
        farm.add("old1", "The port", days=9)
        farm.add("new1", "web_port", days=5)
        farm.add("mid2", "Title", notes="export", days=1)
        farm.add("old2", "Title", notes="port", days=9)
        farm.add("new2", "Title", notes="(ports)", days=5)
        assert _found(farm, "port") == {
            "In the title (3)": ["new1", "old1", "mid1"],
            "In the text (3)": ["new2", "old2", "mid2"],
        }


class TestInclude:
    """The checkboxes."""

    @pytest.fixture
    def states(self, farm: StoreFile) -> StoreFile:
        """Return a store with a match in most states."""
        farm.add("open", "Barn")
        farm.add("work", "Barn", status=Status.IN_PROGRESS)
        farm.add("newer", "Barn", status=Status.UNKNOWN)
        farm.add("dfrd", "Barn", status=Status.DEFERRED)
        farm.add("drft", "Barn", status=Status.DRAFT)
        farm.add("done", "Barn", status=Status.CLOSED)
        farm.add("gone", "Barn", status=Status.TOMBSTONE)
        return farm

    @pytest.mark.parametrize(
        ("include", "added"),
        [
            ("", set[str]()),
            ("parked", {"dfrd", "drft"}),
            ("closed", {"done"}),
            ("deleted", {"gone"}),
            ("parked.closed.deleted", {"dfrd", "drft", "done", "gone"}),
        ],
    )
    def test_each_checkbox(
        self, states: StoreFile, include: str, added: set[str]
    ) -> None:
        """Its number is the same whether it is checked or not."""
        html = _page(states, q="barn", inc=include)
        shown = set(re.findall(r'<a class="it"[^>]*id=farm-(\w+)"', html))
        assert shown == {"open", "work", "newer"} | added
        assert _boxes(html) == {
            "Deferred, snoozed, draft (2)": "parked" in include,
            "Closed (1)": "closed" in include,
            "Deleted (1)": "deleted" in include,
        }

    def test_cookie_and_address(self, states: StoreFile) -> None:
        """The address is preferred over the cookie, also when it chooses nothing."""
        assert _boxes(_page(states, cookie="closed", q="barn"))["Closed (1)"]
        assert not _boxes(_page(states, cookie="closed", q="barn", inc=""))[
            "Closed (1)"
        ]
        assert read_include('x.closed."<b>') == ("closed",)

    def test_a_checkbox_without_matches_is_left_out(self, farm: StoreFile) -> None:
        """Unless it is checked, so that it can be turned off."""
        farm.add("open", "Barn")
        assert _boxes(_page(farm, q="barn")) == {}
        assert _boxes(_page(farm, q="barn", inc="closed")) == {"Closed (0)": True}


class TestPage:
    """What the page shows."""

    def test_marks_and_excerpt(self, farm: StoreFile) -> None:
        """The text is shown only when the title does not match."""
        words = "word " * 40
        farm.add("aaa1", "Barn <b>door</b> & barn", description="barn")
        farm.add("bbb2", "Title", description=f"{words}the `barn` <i>x</i> {words}")
        html = _page(farm, q="barn <")
        barn, small = "<mark>Barn</mark>", "<mark>barn</mark>"
        titles = re.findall(r"<b>(.*?)</b><small>", html)
        assert titles == [
            f"{barn} <mark>&lt;</mark>b&gt;door<mark>&lt;</mark>/b&gt; &amp; {small}",
            "Title",
        ]
        (excerpt,) = re.findall(r'<span class="ex">(.*?)</span>', html)
        assert excerpt.startswith("…word word")
        assert excerpt.endswith("…")
        assert "the <mark>barn</mark> <mark>&lt;</mark>i&gt;x" not in excerpt
        assert "<mark>barn</mark> <mark>&lt;</mark>i x" in excerpt

    def test_overlapping_words(self, farm: StoreFile) -> None:
        """The same letters are marked once."""
        farm.add("aaa1", "Barnyard")
        assert "<b><mark>Barn</mark>yard</b>" in _page(farm, q="barn arn")

    def test_no_match(self, farm: StoreFile) -> None:
        """The words are repeated, as text."""
        farm.add("aaa1", "Title")
        text = unescape(_page(farm, q="<script>"))
        assert "No issues contain “<script>”." in text
        assert "<script>" not in _page(farm, q="<script>")
        assert "No issue contains all of “a zz”." in _page(farm, q="a zz")
        assert "closed</a>" not in _page(farm, q="zz")

    def test_only_closed_matches(self, farm: StoreFile) -> None:
        """A link adds them."""
        for number in range(5):
            farm.add(f"a{number}", "Barn & door", status=Status.CLOSED)
        html = _page(farm, q="barn &", inc="parked")
        assert "No issue contains all of “barn &amp;” with these choices." in html
        link = re.search(r'<a class="ref" href="(.*?)">Show 5 closed</a>', html)
        assert link
        client = create_app(_stores(farm)).test_client()
        answer = client.get(unescape(link[1])).get_data(as_text=True)
        assert "In the title (5)" in answer
        assert "parked" not in _boxes(answer)

    def test_no_words(self, farm: StoreFile) -> None:
        """Only the search field."""
        farm.add("aaa1", "Title")
        for query in ("", "  "):
            html = _page(farm, q=query)
            assert 'class="it' not in html
            assert "No " not in html

    def test_batches(self, farm: StoreFile) -> None:
        """Each group has its own."""
        for number in range(SEARCH_BATCH + 10):
            farm.add(f"t{number}", "Barn")
            farm.add(f"x{number}", "Title", notes="barn")
        html = _page(farm, q="barn")
        assert "In the title (50 of 60)" in html
        assert "In the text (50 of 60)" in html
        assert html.count("Show 10 more") == 2
        html = _page(farm, q="barn", kt="2")
        assert "In the title (50 of 60)" in html
        assert "In the text (60)" in html
