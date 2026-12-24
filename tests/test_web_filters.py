"""Tests for the filters of ``dcat web`` that the server applies."""

from __future__ import annotations

import re
from html import unescape
from typing import TYPE_CHECKING

import pytest
from web_test_helpers import StoreFile, make_stores

from dogcat.models import IssueType, Status
from dogcat.web.app import create_app
from dogcat.web.filters import Filter, filter_links, read_filter
from dogcat.web.lists import ListRow
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from flask.testing import FlaskClient

    from dogcat.web.stores import Repo


@pytest.fixture(scope="module")
def sources(tmp_path_factory: pytest.TempPathFactory) -> list[tuple[str, Path]]:
    return make_stores(tmp_path_factory.mktemp("filters"))


@pytest.fixture
def several(sources: list[tuple[str, Path]]) -> FlaskClient:
    return create_app(Stores(sources)).test_client()


@pytest.fixture
def single(sources: list[tuple[str, Path]]) -> FlaskClient:
    return create_app(Stores(sources[:1], single=True)).test_client()


@pytest.fixture
def orchard(sources: list[tuple[str, Path]]) -> Repo:
    repo = Stores(sources).get("orchard")
    assert repo
    return repo


def _html(client: FlaskClient, path: str) -> str:
    answer = client.get(path)
    assert answer.status_code == 200
    return answer.get_data(as_text=True)


def _rail(html: str) -> dict[str, tuple[str, str]]:
    """Return the name of each filter, with its count and address."""
    rail = html.split('<nav class="rail"')[1].split("</nav>", maxsplit=1)[0]
    links = re.findall(
        r'<a data-keep href="(.*?)".*?><span>(.*?)</span><span>(\d+)</span>', rail
    )
    return {unescape(name): (count, unescape(url)) for url, name, count in links}


def _marked(html: str) -> list[str]:
    rail = html.split('<nav class="rail"')[1].split("</nav>", maxsplit=1)[0]
    return re.findall(r'aria-current="true"><span>(.*?)</span>', rail)


class TestText:
    """What the filter field looks in."""

    @pytest.mark.parametrize(
        ("name", "text"),
        [
            ("pres", "PRESS clean"),
            ("pres", "orchard-pres"),
            ("pres", "bug p0"),
            ("ladr", "wood tools"),
            ("ladr", "in progress"),
            ("mark", "manual ready"),
            ("mark", '"every"</b>'),
        ],
    )
    def test_matches(self, orchard: Repo, name: str, text: str) -> None:
        """Every word, anywhere and in any order."""
        issue = orchard.issues[f"orchard-{name}"]
        row = ListRow(orchard, issue, orchard.states()[issue.full_id])
        assert Filter(text).matches([row.filter_text])
        assert not Filter(f"{text} zebra").matches([row.filter_text])

    @pytest.mark.parametrize("path", ["/r/orchard?", "/board?repo=orchard&"])
    def test_closed_issues_that_are_not_loaded(
        self, several: FlaskClient, path: str
    ) -> None:
        """The heading has the number of all, and the page the number of matches."""
        html = _html(several, f"{path}flt=crate+200")
        assert "Fill crate 200" in html
        assert "Fill crate 201" not in html
        assert 'data-hits="1"' in html
        assert 'data-count="247"' in html
        assert "Clean the press" in html  # the browser hides the open ones

    def test_no_closed_match_keeps_the_group(self, several: FlaskClient) -> None:
        """The browser needs its number when the text is removed."""
        html = _html(several, "/r/orchard?flt=zebra")
        assert "Closed (247)" in html
        assert 'data-hits="0"' in html

    def test_text_is_escaped_and_in_the_links(self, several: FlaskClient) -> None:
        """List and Board keep it, and so do the tabs for all repos."""
        html = _html(several, '/r/orchard?flt="><b>')
        assert 'value="&#34;&gt;&lt;b&gt;"' in html
        assert 'href="/board?repo=orchard&amp;flt=' in html
        for path in ("/", "/ready", "/latest", "/closed"):
            html = _html(several, f"{path}?flt=lamp")
            for tab in ("/", "/ready", "/latest", "/closed"):
                assert re.search(rf'href="{tab}\?flt=lamp"[^>]* data-keep', html)
        assert 'href="/ready"' in _html(several, "/r/orchard?flt=lamp")

    def test_latest_and_closed(self, several: FlaskClient) -> None:
        """Every issue is looked in, and the numbers are only of the matches."""
        html = _html(several, "/closed?flt=crate+200")
        assert re.findall(r"<b>(.*?)</b>", html.split('class="read"')[0]) == [
            "Fill crate 200"
        ]
        assert "<small>1 closed</small>" in html
        assert 'data-hits="1"' in html
        html = _html(several, "/closed?flt=fill+crate")
        assert "100 of 240" in html
        assert 'data-hits="240"' in html
        assert "Fill crate 200" not in _html(several, "/latest?flt=crate+200")
        several.set_cookie("dcat_closed", "show")
        html = _html(several, "/latest?flt=crate+200")
        rows = re.findall(r'<a class="it".*?</a>', html, re.DOTALL)
        assert ["Fill crate 200" in row for row in rows] == [True]

    @pytest.mark.parametrize("path", ["/latest", "/closed"])
    def test_no_match(self, several: FlaskClient, path: str) -> None:
        """The field stays, and the page does not say that there are no issues."""
        html = _html(several, f"{path}?flt=zebra")
        assert 'class="flt"' in html
        assert 'data-hits="0"' in html
        assert "issues.</p>" not in html.split('class="read"')[0]

    @pytest.mark.parametrize("path", ["/search?q=x", "/r/nope"])
    def test_pages_without_the_field(self, several: FlaskClient, path: str) -> None:
        """Search has its own field."""
        html = several.get(path).get_data(as_text=True)
        assert 'class="flt"' not in html
        assert "filter.js" not in html


class TestSingleRepo:
    """The left column of a single repo."""

    def test_sections_and_counts(self, single: FlaskClient, orchard: Repo) -> None:
        """The counts are of open issues."""
        links = _rail(_html(single, "/issues"))
        assert links["All open"] == (str(len(orchard.open)), "/issues")
        assert links["bug"] == ("1", "/issues?type=bug")
        assert links["P0"] == ("1", "/issues?pri=0")
        assert links["wood"] == ("1", "/issues?label=wood")
        titles = [title for title, _ in filter_links(enumerate(orchard.open), None)]
        assert titles == ["", "Type", "Priority", "Label"]

    @pytest.mark.parametrize(
        ("query", "name", "shown"),
        [
            ("type=bug", "bug", "Clean the press"),
            ("pri=3", "P3", "Sort by size"),
            ("label=wood", "wood", "Repair the ladder"),
        ],
    )
    @pytest.mark.parametrize("path", ["/issues", "/"])
    def test_choice(
        self, single: FlaskClient, path: str, query: str, name: str, shown: str
    ) -> None:
        """Only those issues, also among the closed ones, and the tabs keep it."""
        html = _html(single, f"{path}?{query}&flt=e")
        rows = re.findall(r'<a class="it.*?<b>(.*?)</b>', html, re.DOTALL)
        assert rows == [shown]
        assert _marked(html) == [name]
        assert f"<summary>{name}</summary>" in html
        tabs = html.split('aria-label="Pages"')[1].split("</nav>", maxsplit=1)[0]
        assert f'href="/issues?{query}&amp;flt=e"' in tabs
        assert f'href="/?{query}&amp;flt=e"' in tabs
        assert 'href="/latest?flt=e"' in tabs
        assert 'href="/closed?flt=e"' in tabs
        assert f'href="/graph?{query}&amp;flt=e"' in tabs
        assert tabs.count("data-keep") == 5

    def test_no_issue_is_left(self, single: FlaskClient) -> None:
        """The field stays, and the page says that the filter leaves no issues."""
        html = _html(single, "/issues?type=nope")
        assert "No open issues with this filter." in html
        assert 'class="flt"' in html

    def test_other_tabs_mark_none(self, single: FlaskClient) -> None:
        """Latest and Closed have the field, but not these filters."""
        for path in ("/latest", "/closed"):
            html = _html(single, f"{path}?type=bug")
            assert _marked(html) == []
            assert 'class="flt"' in html
            assert 'class="view fm"' not in html
            assert _html(single, path).count('class="it"') == html.count('class="it"')

    def test_one_at_a_time(self) -> None:
        """The type is preferred over a label."""
        address = {"type": "bug", "label": "wood", "flt": " a "}
        assert read_filter(address, choices=False) == Filter("a")
        assert read_filter(address, choices=True) == Filter("a", "type", "bug")


def _shown(html: str) -> int:
    """Return how many open rows or cards the page has."""
    if 'data-col="' in html:
        found = re.findall(r'data-col="(\w+)" data-count="(\d+)"', html)
        return sum(int(count) for column, count in found if column != "closed")
    groups = re.findall(r'class="(?:fold )?grp" data-count="(\d+)"([^>]*)', html)
    return sum(int(count) for count, rest in groups if "data-closed" not in rest)


class TestSeveralRepos:
    """The same filters, for all repos or the chosen one."""

    @pytest.mark.parametrize(
        "path", ["/", "/ready", "/r/orchard", "/board?repo=orchard"]
    )
    def test_counts_are_what_the_filter_shows(
        self, several: FlaskClient, path: str
    ) -> None:
        """Each link stays on the page, and leaves as many issues as it says."""
        links = _rail(_html(several, path))
        assert {"All open", "bug", "P0"} <= set(links)
        for name, (count, url) in links.items():
            assert url.startswith(path)
            html = _html(several, url)
            assert _shown(html) == int(count), name
            assert _marked(html) == [name]

    def test_tabs_keep_it_and_repos_do_not(self, several: FlaskClient) -> None:
        """Labels differ between repos, so another repo starts without a filter."""
        html = _html(several, "/?type=bug&flt=e")
        for url in (
            "/?type=bug&amp;flt=e",
            "/ready?type=bug&amp;flt=e",
            "/latest?flt=e",
        ):
            assert f'href="{url}" data-keep' in html or f'href="{url}" aria' in html
        assert 'href="/board?repo=orchard"' in html
        html = _html(several, "/r/orchard?type=bug")
        assert 'href="/board?repo=orchard&amp;type=bug"' in html  # List and Board

    def test_the_same_work_counts_once(self, tmp_path: Path) -> None:
        """It counts for the type of both issues, as either one matches a filter."""
        bakery, shop = (StoreFile(tmp_path / x, x) for x in ("bakery", "shop"))
        bakery.add("aaa1", "Fix the oven", issue_type=IssueType.BUG)
        shop.add("bbb2", "Fix the oven", external_ref="bakery-aaa1")
        stores = Stores([("bakery", bakery.save()), ("shop", shop.save())])
        client = create_app(stores).test_client()
        html = _html(client, "/")
        links = _rail(html)
        assert [links[x][0] for x in ("All open", "bug", "task")] == ["1", "1", "1"]
        assert re.search(r'class="every".*<span>All open</span><span>1</span>', html)
        client.set_cookie("dcat_pairs", "two")
        assert _rail(_html(client, "/"))["All open"][0] == "2"

    def test_the_side_is_remembered(self, several: FlaskClient) -> None:
        """Latest and Closed have no filters, so the column has the repos there."""
        chosen = '<nav class="rail filters"'
        assert chosen not in _html(several, "/")
        several.set_cookie("dcat_side", "filters")
        assert chosen in _html(several, "/")
        for path in ("/latest", "/closed", "/search?q=e", "/repos"):
            html = _html(several, path)
            assert chosen not in html
            assert 'aria-pressed="false" disabled>Filters</button>' in html

    def test_no_label(self, tmp_path: Path) -> None:
        """It is last, only there when it finds something, and not a label's name."""
        shop = StoreFile(tmp_path / "shop", "shop")
        shop.add("aaa1", "Sweep the floor")
        shop.add("bbb2", "Count the plates", labels=["No label", "1"])
        shop.add("ccc3", "Wash the plates", status=Status.CLOSED)
        path = shop.save()
        for stores in (Stores([("shop", path)], single=True), Stores([("shop", path)])):
            client = create_app(stores).test_client()
            html = _html(client, "/?nolabel=1")
            titles = re.findall(r'<a class="it.*?<b>(.*?)</b>', html, re.DOTALL)
            assert titles == ["Sweep the floor", "Wash the plates"]
            assert _marked(html) == ["No label"]
            assert "<summary>No label</summary>" in html
            rail = html.split('<nav class="rail"')[1].split("</nav>", maxsplit=1)[0]
            assert re.findall(r'data-keep href="(.*?)"', rail)[-1] == "/?nolabel=1"
            html = _html(client, "/?label=No+label")
            assert "Count the plates" in html
            assert "Sweep the floor" not in html
        labelled = StoreFile(tmp_path / "bakery", "bakery")
        labelled.add("aaa1", "Fix the oven", labels=["tools"])
        stores = Stores([("bakery", labelled.save())])
        assert "nolabel" not in _html(create_app(stores).test_client(), "/")

    def test_nothing_is_ready(self, several: FlaskClient) -> None:
        """The menu stays, so the filter can be changed."""
        html = _html(several, "/ready?type=nope")
        assert "No ready issues with this filter." in html
        assert 'class="view fm"' in html


def test_a_row_for_two_issues_matches_either(orchard: Repo) -> None:
    """The browser and the server both use this text."""
    states = orchard.states()
    first, second = (
        ListRow(orchard, orchard.issues[name], states[name])
        for name in ("orchard-pres", "orchard-ladr")
    )
    first.pair = [second]
    assert Filter("press").matches([first.filter_text])
    assert Filter("ladder").matches([first.filter_text])
    assert not Filter("zebra").matches([first.filter_text])
