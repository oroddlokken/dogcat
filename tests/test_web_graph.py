"""Tests for the graph of ``dcat web``, without a browser."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from web_test_helpers import StoreFile, make_stores

from dogcat.models import IssueType, Status
from dogcat.web.app import create_app
from dogcat.web.filters import Filter
from dogcat.web.graph import Card, Graph, Line, build_graph
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from flask.testing import FlaskClient


@pytest.fixture
def shop(tmp_path: Path) -> StoreFile:
    return StoreFile(tmp_path / "shop", "shop")


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> FlaskClient:
    stores = make_stores(tmp_path_factory.mktemp("graph"))
    return create_app(Stores(stores)).test_client()


def _graph(store: StoreFile, chosen: Filter | None = None) -> Graph:
    return build_graph(Stores([("shop", store.save())]).repos()[0], chosen)


def _ids(line: Line) -> list[str]:
    return [card.row.issue.id if card else "" for card in line.cards]


def _cards(graph: Graph) -> dict[str, Card]:
    """Return every card by its short ID, and fail when an issue has two."""
    found = [*graph.loose]
    for box in graph.boxes:
        found += [box.head] if box.head else []
        found += [card for line in box.lines for card in line.cards if card]
    cards = {card.row.issue.id: card for card in found}
    assert len(cards) == len(found)
    return cards


def _arrows(graph: Graph) -> set[tuple[str, str]]:
    return {
        (x.blocker.removeprefix("shop-"), x.blocked.removeprefix("shop-"))
        for x in graph.arrows
    }


def test_blockers_are_to_the_left(shop: StoreFile) -> None:
    a, b, c, d = (shop.add(x, x) for x in ("aaaa", "bbbb", "cccc", "dddd"))
    shop.depend(b, a)
    shop.depend(c, a)
    shop.depend(d, b)
    shop.depend(d, a)
    graph = _graph(shop)
    assert [box.head for box in graph.boxes] == [None]
    assert [_ids(line) for line in graph.boxes[0].lines] == [
        ["aaaa", "bbbb", "dddd"],
        ["", "cccc"],
    ]
    assert _arrows(graph) == {
        ("aaaa", "bbbb"),
        ("aaaa", "cccc"),
        ("bbbb", "dddd"),
        ("aaaa", "dddd"),
    }
    assert {k: card.blocks for k, card in _cards(graph).items()} == {
        "aaaa": 3,
        "bbbb": 1,
        "cccc": 0,
        "dddd": 0,
    }


def test_epics_are_boxes_and_count_closed_subtasks(shop: StoreFile) -> None:
    epic = shop.add("epic", "Open the shop", issue_type=IssueType.EPIC)
    door = shop.add("door", "Paint the door", parent=epic)
    shop.add("knob", "Polish the knob", parent=door)
    shop.add("sign", "Hang the sign", parent=epic, status=Status.CLOSED)
    shop.add("lone", "Sweep")
    graph = _graph(shop)
    (box,) = graph.boxes
    assert box.head
    assert (box.head.row.issue.id, box.head.closed, box.head.subtasks) == ("epic", 1, 3)
    cards = _cards(graph)
    assert set(cards) == {"epic", "door", "knob", "lone"}
    assert (cards["door"].closed, cards["door"].subtasks) == (0, 1)
    assert cards["knob"].row.epic == "Paint the door"
    assert cards["door"].row.epic == ""
    assert [card.row.issue.id for card in graph.loose] == ["lone"]


def test_issues_without_arrows_are_below_those_with(shop: StoreFile) -> None:
    epic = shop.add("epic", "Epic")
    one, two = shop.add("one1", "One", parent=epic), shop.add("two2", "2", parent=epic)
    shop.depend(two, one)
    for number in range(5):
        shop.add(f"row{number}", "Row", parent=epic)
    lines = _graph(shop).boxes[0].lines
    assert _ids(lines[0]) == ["one1", "two2"]
    assert [(len(line.cards), line.apart) for line in lines] == [
        (2, False),
        (4, True),
        (1, False),
    ]


def test_deferred_blockers_have_another_arrow(shop: StoreFile) -> None:
    now, later = shop.add("now1", "Now"), shop.add("latr", "", status=Status.DEFERRED)
    task = shop.add("task", "Task")
    shop.depend(task, now)
    shop.depend(task, later)
    graph = _graph(shop)
    assert {x.blocker: x.active for x in graph.arrows} == {now: True, later: False}


def test_closed_blockers_have_no_arrow(shop: StoreFile) -> None:
    done = shop.add("done", "Done", status=Status.CLOSED)
    shop.depend(shop.add("task", "Task"), done)
    graph = _graph(shop)
    assert graph.boxes == []
    assert [card.row.issue.id for card in graph.loose] == ["task"]


def test_a_blocked_epic_names_its_blocker(shop: StoreFile) -> None:
    epic, task = shop.add("epic", "Epic"), shop.add("task", "Task")
    shop.add("part", "Part", parent=epic)
    shop.depend(epic, task)
    graph = _graph(shop)
    assert graph.arrows == []
    head = graph.boxes[0].head
    assert head
    assert not head.arrows
    assert head.row.blocked_by == "shop-task"
    assert set(_cards(graph)) == {"epic", "task", "part"}


def test_arrows_between_epics(shop: StoreFile) -> None:
    one, two = shop.add("ep11", "One"), shop.add("ep22", "Two")
    a = shop.add("aaaa", "A", parent=one)
    b = shop.add("bbbb", "B", parent=two)
    shop.depend(b, a)
    graph = _graph(shop)
    assert _arrows(graph) == {("aaaa", "bbbb")}
    lines = {box.head.row.issue.id: box.lines for box in graph.boxes if box.head}
    assert _ids(lines["ep11"][0]) == ["aaaa"]
    assert _ids(lines["ep22"][0]) == ["", "bbbb"]


def test_cycles(shop: StoreFile) -> None:
    a, b, c = (shop.add(x, x) for x in ("aaaa", "bbbb", "cccc"))
    shop.depend(a, b)
    shop.depend(b, c)
    shop.depend(c, a)
    shop.add("evee", "Eve", parent="shop-adam")
    shop.add("adam", "Adam", parent="shop-evee")
    graph = _graph(shop)
    cards = _cards(graph)
    assert set(cards) == {"aaaa", "bbbb", "cccc", "evee", "adam"}
    assert len(graph.arrows) == 2
    # The issue whose arrow is left out has its blocker as text.
    assert sorted(cards[x].arrows for x in ("aaaa", "bbbb", "cccc")) == [
        False,
        True,
        True,
    ]


def test_a_filter_dims_connected_issues_and_removes_the_others(shop: StoreFile) -> None:
    a = shop.add("aaaa", "A", issue_type=IssueType.BUG)
    shop.depend(shop.add("bbbb", "B"), a)
    shop.add("cccc", "C")
    shop.add("dddd", "D", issue_type=IssueType.BUG)
    graph = _graph(shop, Filter(key="type", value="bug"))
    dimmed = {k: card.dimmed for k, card in _cards(graph).items()}
    assert dimmed == {"aaaa": False, "bbbb": True, "dddd": False}


def test_empty_repo(shop: StoreFile) -> None:
    assert _graph(shop) == Graph()


def _html(client: FlaskClient, path: str) -> str:
    answer = client.get(path)
    assert answer.status_code == 200
    return answer.get_data(as_text=True)


def test_page_of_one_of_several_repos(client: FlaskClient) -> None:
    html = _html(client, "/graph?repo=orchard&open=orchard/orchard-pick")
    switch = html.split('<nav class="sw"')[1].split("</nav>")[0]
    assert re.findall(r">(\w+)</a>", switch) == ["List", "Board", "Graph", "Metrics"]
    assert re.search(r'repo=orchard" aria-current="page"[^>]*>Graph', switch)
    rail = html.split('<nav class="rail')[1].split("</nav>")[0]
    assert 'href="/graph?repo=lighthouse"' in rail
    assert "<title>Pick the upper branches · dogcat</title>" in html
    assert ", 7 of 10 closed" in html
    tabs = html.split('<nav aria-label="Pages">')[1].split("</nav>")[0]
    assert "Graph" not in tabs


def test_filter_links_stay_on_the_graph(client: FlaskClient) -> None:
    html = _html(client, "/graph?repo=orchard&type=bug")
    links = html.split('<div class="sections">')[1].split("</div>")[0]
    assert 'href="/graph?repo=orchard&amp;pri=0"' in links


def test_unknown_unreadable_and_empty_repos(
    client: FlaskClient, tmp_path: Path
) -> None:
    assert client.get("/graph?repo=nope").status_code == 404
    assert client.get("/graph").status_code == 404
    assert "No open issues." in _html(client, "/graph?repo=teapot")
    gone = create_app(Stores([("gone", tmp_path / "gone")])).test_client()
    html = _html(gone, "/graph?repo=gone")
    assert "cannot be read" in html
    assert 'class="graph' not in html


def test_tab_of_a_single_repo(shop: StoreFile) -> None:
    shop.add("task", "Task", issue_type=IssueType.BUG)
    client = create_app(Stores([("shop", shop.save())], single=True)).test_client()
    html = _html(client, "/graph?type=bug")
    assert re.search(
        r'href="/graph\?type=bug" aria-current="page"[^>]*><span[^>]*>Graph', html
    )
    assert 'class="sw"' not in html
