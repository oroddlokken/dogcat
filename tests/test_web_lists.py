"""Tests for a repo's issue list in ``dcat web``, without a browser."""

from __future__ import annotations

import re
from html import unescape
from typing import TYPE_CHECKING

import pytest
from web_test_helpers import StoreFile, make_stores

from dogcat.models import IssueType, Status
from dogcat.web.app import create_app
from dogcat.web.latest import ready_groups
from dogcat.web.lists import CLOSED_BATCH, GROUPINGS, Group, group_issues
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from flask.testing import FlaskClient

    from dogcat.web.stores import Repo


@pytest.fixture(scope="module")
def stores(tmp_path_factory: pytest.TempPathFactory) -> Stores:
    return Stores(make_stores(tmp_path_factory.mktemp("lists")))


@pytest.fixture
def orchard(stores: Stores) -> Repo:
    repo = stores.get("orchard")
    assert repo
    return repo


@pytest.fixture
def client(stores: Stores) -> FlaskClient:
    return create_app(stores).test_client()


def _shape(groups: list[Group]) -> dict[str, list[str]]:
    """Return the headings, with the IDs below them; "+" is one step to the right."""
    return {
        f"{group.title} ({group.count})": [
            "+" * row.indent + row.issue.id for row in group.rows
        ]
        for group in groups
        if not group.closed
    }


def _facts(html: str, full_id: str) -> str:
    row = re.search(rf'<a class="it[^>]*id={full_id}".*?</a>', html, re.DOTALL)
    assert row
    text = re.sub(r"<[^>]+>", "", row[0].split("<small>")[1])
    return " ".join(unescape(text).split())


_ACTIVE = {"In progress and in review (2)": ["ladr", "revw"]}
_READY = {"Ready (5)": ["pres", "epic", "same", "mark", "sort"]}
_BLOCKED = {"Blocked (2)": ["pick", "hand"]}
_PARKED = {"Deferred, snoozed, draft (3)": ["drft", "snoz", "dfrd"]}
_BY_STATE = {**_ACTIVE, **_READY, **_BLOCKED, **_PARKED}
_BY_EPIC = {
    **_ACTIVE,
    "Other open issues (10)": [
        *("pres", "epic", "same", "mark"),
        *("hand", "drft", "dfrd", "snoz"),
    ],
}


class TestGroupings:
    """The groups that Display can choose."""

    @pytest.mark.parametrize(
        ("how", "expected"),
        [
            ("state", _BY_STATE),
            ("folded", _BY_STATE),
            ("named", _BY_STATE),
            ("epics", _BY_EPIC),
            ("epics-open", _BY_EPIC),
            (
                "priority",
                {
                    **_ACTIVE,
                    "P0 (1)": ["pres"],
                    "P1 (1)": ["epic"],
                    "P2 (5)": ["same", "mark", "pick", "hand", "drft"],
                    "P3 (1)": ["sort"],
                    "Deferred, snoozed (2)": ["dfrd", "snoz"],
                },
            ),
        ],
    )
    def test_groups(
        self, orchard: Repo, how: str, expected: dict[str, list[str]]
    ) -> None:
        """In progress and in review are first in all of them."""
        groups = _shape(group_issues(orchard, how))
        assert {title: sorted(ids) for title, ids in groups.items()} == {
            title: sorted(ids) for title, ids in expected.items()
        }
        assert list(groups) == list(expected)
        first = next(iter(groups.values()))
        assert first == ["ladr", "revw"]
        assert how in GROUPINGS

    def test_folds(self, orchard: Repo) -> None:
        """Closed issues are always folded; Ready never is."""
        folded = {g.title for g in group_issues(orchard, "folded") if g.folds}
        assert folded == {"Blocked", "Deferred, snoozed, draft", "Closed"}
        assert [g.title for g in group_issues(orchard, "state") if g.folds] == [
            "Closed"
        ]

    def test_epic_has_its_subtasks_below_it(self, orchard: Repo) -> None:
        """At every level. Its count has the one in progress too."""
        rows = group_issues(orchard, "epics")[1].rows
        epic = next(row for row in rows if row.issue.id == "epic")
        assert [row.issue.id for row in epic.below] == ["pick", "sort"]
        assert epic.subtasks == 3

    def test_an_epic_counts_its_started_subtasks_too(self, tmp_path: Path) -> None:
        """The count is the one on Ready, and the rows below are the others."""
        store = StoreFile(tmp_path, "shop")
        epic = store.add("epic", "Epic", issue_type=IssueType.EPIC)
        store.add("wait", "Waiting", parent=epic)
        store.add("work", "Started", parent=epic, status=Status.IN_PROGRESS)
        store.add("view", "In review", parent=epic, status=Status.IN_REVIEW)
        store.add("done", "Closed", parent=epic, status=Status.CLOSED)
        repo = Stores([("shop", store.save())]).get("shop")
        assert repo
        row = group_issues(repo, "epics")[1].rows[0]
        assert [x.issue.id for x in row.below] == ["wait"]
        ready = next(
            r for g in ready_groups([repo]) for r in g.rows if r.issue.id == "epic"
        )
        assert row.subtasks == ready.subtasks == 3

    def test_nested_subtasks_and_a_cycle(self, tmp_path: Path) -> None:
        """No issue is missing, also when two are the parent of each other."""
        store = StoreFile(tmp_path, "shop")
        top = store.add("top", "Top", days=1)
        middle = store.add("middle", "Middle", parent=top, days=2)
        store.add("low", "Low", parent=middle, days=3)
        store.add("ring1", "One", parent="shop-ring2", days=4)
        store.add("ring2", "Two", parent="shop-ring1", days=5)
        repo = Stores([("shop", store.save())]).get("shop")
        assert repo
        expected = {"Ready (5)": ["top", "+middle", "++low", "ring1", "+ring2"]}
        assert _shape(group_issues(repo, "state")) == expected


class TestRow:
    """The facts of a row."""

    @pytest.mark.parametrize(
        ("name", "how", "facts"),
        [
            ("ladr", "state", "in progress, P2, 2h ago, tools, wood"),
            ("ladr", "named", "in progress, P2, 2h ago, tools, woodin Harvest the"),
            ("pick", "state", "P2, 1d ago, fruitblocked by orchard-ladr"),
            ("pres", "state", "P0, bug, 1d ago 3 comments"),
            ("mark", "state", "P2, manual, 1d ago"),
            ("snoz", "state", "snoozed, P2, 1d ago"),
            ("epic", "epics", "P1, epic, 1d ago, 3 open subtasks"),
            ("row0", "state", "P2, 1d ago"),
        ],
    )
    def test_facts(self, client: FlaskClient, name: str, how: str, facts: str) -> None:
        """The state is left out when the heading says it."""
        client.set_cookie("dcat_list", how)
        html = client.get("/r/orchard").get_data(as_text=True)
        assert _facts(html, f"orchard-{name}").startswith(facts)

    def test_more_than_two_blockers_are_counted(self, tmp_path: Path) -> None:
        """The first two are named."""
        store = StoreFile(tmp_path, "shop")
        stuck = store.add("stuck", "Stuck")
        for number in range(4):
            store.depend(stuck, store.add(f"b{number}", "Blocker"))
        client = create_app(Stores([("shop", store.save())])).test_client()
        facts = _facts(client.get("/r/shop").get_data(as_text=True), stuck)
        assert facts.endswith("blocked by shop-b0, shop-b1 and 2 more")

    def test_badge_only_in_lists_that_mix_repos(self, client: FlaskClient) -> None:
        """Its colour is a class, since the policy forbids style attributes."""
        assert 'class="rn hue0"' in client.get("/").get_data(as_text=True)
        assert 'class="rn' not in client.get("/r/orchard").get_data(as_text=True)


class TestPage:
    """Which issue is open, and long lists."""

    def test_open_issue_in_the_address(self, client: FlaskClient) -> None:
        """Every list keeps it, and its folded group is open."""
        for path in ("/", "/latest", "/ready", "/closed", "/r/orchard"):
            answer = client.get(path, query_string={"open": "orchard-row3"})
            html = answer.get_data(as_text=True)
            assert "<title>Prune row 3 · dogcat</title>" in html
        assert re.search(r"<details[^>]*data-closed[^>]* open>", html)

    def test_address_of_the_open_issue(self, tmp_path: Path) -> None:
        """The name of the repo is there only for an ID that several repos have."""
        folders: list[tuple[str, Path]] = []
        for name in ("a", "b"):
            store = StoreFile(tmp_path / name, "shop")
            store.add("same", f"Same in {name}")
            store.add(f"only{name}", f"Only in {name}")
            folders.append((name, store.save()))
        client = create_app(Stores(folders)).test_client()
        for asked, title, value in (
            ("shop-onlyb", "Only in b", "shop-onlyb"),
            ("b/shop-onlyb", "Only in b", "shop-onlyb"),
            ("b/shop-same", "Same in b", "b/shop-same"),
            ("shop-same", "Same in a", "a/shop-same"),
        ):
            html = client.get(f"/ready?open={asked}").get_data(as_text=True)
            assert f"<h1>{title}</h1>" in html
            assert f'data-open="{value}"' in html

    @pytest.mark.parametrize(
        "value", ["x", "orchard/nope", "nope/orchard-row3", "/", "orchard/"]
    )
    def test_unknown_open_issue(self, client: FlaskClient, value: str) -> None:
        """The first issue is shown."""
        html = client.get("/r/orchard?open=" + value).get_data(as_text=True)
        assert "<h1>Repair the ladder</h1>" in html

    @pytest.mark.parametrize(
        ("batches", "rows", "more"),
        [("1", 15, 15), ("16", 240, 7), ("17", 247, 0), ("-1", 15, 15), ("²", 15, 15)],
    )
    def test_closed_issues_in_batches(
        self, client: FlaskClient, batches: str, rows: int, more: int
    ) -> None:
        """The heading has the number of all of them."""
        page = client.get("/r/orchard", query_string={"k": batches})
        html = page.get_data(as_text=True).split("data-closed")[1]
        html = html.split("</details>")[0]
        assert "Closed (247)" in html
        assert html.count('class="it') == rows
        assert (f"Show {more} more" in html) is (more > 0)
        assert CLOSED_BATCH == 15

    def test_empty_repo_and_no_open_issues(self, tmp_path: Path) -> None:
        """Both have a page that says so."""
        empty = StoreFile(tmp_path / "a", "empty").save()
        done = StoreFile(tmp_path / "b", "done")
        done.add("one", "One", status=Status.CLOSED)
        stores = Stores([("empty", empty), ("done", done.save())])
        client = create_app(stores).test_client()
        assert "No issues." in client.get("/r/empty").get_data(as_text=True)
        assert "No open issues." in client.get("/r/done").get_data(as_text=True)

    def test_unknown_grouping(self, client: FlaskClient) -> None:
        """A value that the cookie should not have gives the default."""
        client.set_cookie("dcat_list", "<b>")
        assert "Ready (5)" in client.get("/r/orchard").get_data(as_text=True)
