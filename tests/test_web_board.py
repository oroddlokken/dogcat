"""Tests for the board of ``dcat web``, without a browser."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from web_test_helpers import StoreFile, make_stores

from dogcat.models import Status
from dogcat.web.app import create_app
from dogcat.web.board import CLOSED_CARDS, Sort, build_columns, read_sort
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from flask.testing import FlaskClient


@pytest.fixture(scope="module")
def stores(tmp_path_factory: pytest.TempPathFactory) -> Stores:
    return Stores(make_stores(tmp_path_factory.mktemp("board")))


@pytest.fixture
def client(stores: Stores) -> FlaskClient:
    return create_app(stores).test_client()


def _html(client: FlaskClient, path: str) -> str:
    answer = client.get(path)
    assert answer.status_code == 200
    return answer.get_data(as_text=True)


def _column(html: str, key: str) -> str:
    return html.split(f'data-col="{key}"')[1].split("</section>", maxsplit=1)[0]


def test_every_state_has_a_column(stores: Stores) -> None:
    repo = stores.get("orchard")
    assert repo
    columns = build_columns([repo], name_epics=True)
    assert {c.key: [row.issue.id for row in c.rows] for c in columns[:-1]} == {
        "parked": ["drft", "dfrd", "snoz"],
        "blocked": ["pick", "hand"],
        "ready": ["pres", "epic", "same", "mark", "sort"],
        "doing": ["ladr"],
        "review": ["revw"],
    }
    assert columns[-1].key == "closed"
    assert (len(columns[-1].rows), columns[-1].count) == (CLOSED_CARDS, 247)
    assert sum(column.count for column in columns) == len(repo.issues)


def test_unknown_status_is_shown_and_named(tmp_path: Path) -> None:
    store = StoreFile(tmp_path, "shop")
    store.add("new1", "From a newer dcat")
    store.records[0]["status"] = "waiting_for_moon"
    client = create_app(Stores([("shop", store.save())])).test_client()
    column = _column(_html(client, "/"), "parked")
    assert "(1)" in column
    assert '<span class="w s-unknown">unknown</span>' in column


def test_empty_columns_are_strips(tmp_path: Path) -> None:
    store = StoreFile(tmp_path, "shop")
    store.add("one1", "One")
    client = create_app(Stores([("shop", store.save())])).test_client()
    html = _html(client, "/")
    assert len(re.findall(r'class="col[^"]* empty"', html)) == 5
    assert "<button" not in _column(html, "review")
    assert '<span class="strip"><span>In review</span><span>(0)</span>' in html
    assert 'aria-expanded="true"' in _column(html, "ready")


def test_all_repos_have_badges_and_one_repo_names_the_epic(client: FlaskClient) -> None:
    every = _html(client, "/")
    assert "lighthouse" in _column(every, "ready")
    assert 'class="rn ' in _column(every, "ready")
    assert "in Harvest the apples" not in every
    one = _html(client, "/board?repo=orchard")
    assert "in Harvest the apples" in _column(one, "doing")
    assert 'class="rn ' not in one
    assert "blocked by orchard-ladr" in _column(one, "blocked")


def test_repo_column_opens_boards_and_the_list_is_linked(client: FlaskClient) -> None:
    html = _html(client, "/board?repo=orchard")
    rail = html.split('<nav class="rail"')[1].split("</nav>")[0]
    assert 'href="/board?repo=lighthouse"' in rail
    assert re.search(r'repo=orchard" aria-current="page"', rail)
    switch = html.split('<nav class="sw"')[1].split("</nav>")[0]
    assert re.findall(r">(\w+)</a>", switch) == ["List", "Board", "Graph", "Metrics"]


def test_open_issue_and_closed_batches(client: FlaskClient) -> None:
    html = _html(client, "/board?repo=orchard")
    assert re.search(r'<section class="read"[^>]*></section>', html)
    html = _html(client, "/board?repo=orchard&open=orchard/orchard-pres&k=9")
    assert "<title>Clean the press · dogcat</title>" in html
    board = html.split('<section class="mid"')[1].split('<nav aria-label="Choose')
    cards = board[0] + board[1].split("</nav>")[1]
    assert cards.count('aria-current="true"') == 1
    assert _column(html, "closed").count('class="it"') == 247
    assert 'class="older"' not in html


def test_single_repo_starts_on_its_board(stores: Stores) -> None:
    repo = stores.get("orchard")
    assert repo
    client = create_app(Stores([("orchard", repo.path)], single=True)).test_client()
    html = _html(client, "/")
    assert re.search(r'href="/" aria-current="page"[^>]*><span[^>]*>Board', html)
    assert 'class="rn ' not in html
    assert "in Harvest the apples" in html


def test_unreadable_repo(tmp_path: Path) -> None:
    client = create_app(Stores([("gone", tmp_path / "gone")])).test_client()
    assert "cannot be read" in _html(client, "/board?repo=gone")
    _html(client, "/")


@pytest.mark.parametrize(
    ("cookie", "ids"),
    [
        ("", ["high", "newp", "oldp"]),
        ("-priority", ["oldp", "newp", "high"]),
        ("updated", ["newp", "high", "oldp"]),
        ("-updated", ["oldp", "high", "newp"]),
        ("created", ["newp", "oldp", "high"]),
        ("-created", ["high", "oldp", "newp"]),
        ("size", ["high", "newp", "oldp"]),
    ],
)
def test_orders_of_the_cards(tmp_path: Path, cookie: str, ids: list[str]) -> None:
    store = StoreFile(tmp_path, "shop")
    now = datetime.now(UTC)
    for name, priority, updated, created in (
        ("oldp", 2, 9, 20),
        ("newp", 2, 1, 30),
        ("high", 0, 5, 10),
    ):
        made = now - timedelta(days=created)
        store.add(name, name, priority=priority, days=updated, created_at=made)
    for number in (3, 1, 2):
        store.add(f"cls{number}", "Done", status=Status.CLOSED, days=number)
    stores = Stores([("shop", store.save())])
    columns = build_columns(stores.repos(), name_epics=False, sort=read_sort(cookie))
    shown = {column.key: [row.issue.id for row in column.rows] for column in columns}
    assert shown["ready"] == ids
    assert shown["closed"] == ["cls1", "cls2", "cls3"]
    client = create_app(stores).test_client()
    client.set_cookie("dcat_sort", cookie)
    html = _html(client, "/")
    assert re.findall(r"id=shop-(\w+)", _column(html, "ready")) == ids
    ages = {"high": "10d ago", "newp": "30d ago", "oldp": "20d ago"}
    if "created" in cookie:
        assert re.findall(r">(\w+ ago)<", _column(html, "ready")) == [
            ages[name].replace("30d", "1mo") for name in ids
        ]
        assert "1d ago" in _column(html, "closed")


def test_the_sort_menu_offers_the_other_direction(client: FlaskClient) -> None:
    def values() -> list[tuple[str, str]]:
        menu = _html(client, "/").split('class="view sort"')[1].split("</details>")[0]
        return re.findall(r'value="([\w-]+)" aria-pressed="(\w+)"', menu)

    assert values() == [
        ("-priority", "true"),
        ("updated", "false"),
        ("created", "false"),
    ]
    client.set_cookie("dcat_sort", "-updated")
    assert values() == [
        ("priority", "false"),
        ("updated", "true"),
        ("created", "false"),
    ]
    assert 'class="view sort"' not in _html(client, "/ready")
    assert read_sort("-updated") == Sort("updated", reverse=True)
