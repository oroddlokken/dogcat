"""Tests for what Cmd+K finds in ``dcat web``, without a browser."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from web_test_helpers import StoreFile, make_stores

from dogcat.models import Status
from dogcat.web.app import create_app
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(scope="module")
def sources(tmp_path_factory: pytest.TempPathFactory) -> list[tuple[str, Path]]:
    return make_stores(tmp_path_factory.mktemp("goto"))


def _go(stores: Stores, query: str) -> list[dict[str, Any]]:
    answer = create_app(stores).test_client().get("/go", query_string={"q": query})
    assert answer.status_code == 200
    return answer.get_json()


def test_without_words(sources: list[tuple[str, Path]], tmp_path: Path) -> None:
    """Pages and repos, but no issues."""
    found = _go(Stores([*sources, ("gone", tmp_path / "gone")]), "")
    assert [x["text"] for x in found[:4]] == ["Board", "Ready", "Latest", "Closed"]
    repos = {x["text"]: x["note"] for x in found[4:]}
    assert repos.keys() == {"orchard", "lighthouse", "teapot", "cellar", "gone"}
    assert repos["teapot"] == "0 open"
    assert repos["gone"] == "cannot be read"


def test_pages_of_a_single_repo(sources: list[tuple[str, Path]]) -> None:
    found = _go(Stores(sources[:1], single=True), "")
    names = ["Board", "Issues", "Graph", "Latest", "Closed", "orchard"]
    assert [x["text"] for x in found] == names


def test_addresses_lead_to_pages(sources: list[tuple[str, Path]]) -> None:
    """One of each kind."""
    stores = Stores([("a&b c", sources[0][1])])
    client = create_app(stores).test_client()
    for query, note in (("board", "page"), ("a&b", "12 open"), ("ladder", "ladr")):
        found = _go(stores, query)[0]
        assert note in found["note"]
        assert client.get(found["url"]).status_code == 200


def test_order_of_issues(tmp_path: Path) -> None:
    """Open first, then matches at the start of a word, then the priority."""
    store = StoreFile(tmp_path, "shop")
    store.add("a1", "Report", status=Status.CLOSED, priority=0)
    store.add("a2", "Import apples", priority=0)
    store.add("a3", "Open the web_port", priority=3)
    store.add("a4", "Port of call", priority=2)
    store.add("a5", "Port closed", status=Status.CLOSED)
    store.add("a6", "Sell apples")
    found = _go(Stores([("shop", store.save())]), "PORT")
    ids = ["shop-a4", "shop-a3", "shop-a2", "closed, shop-a5", "closed, shop-a1"]
    assert [x["note"] for x in found] == ids


def test_every_word_and_the_id(sources: list[tuple[str, Path]]) -> None:
    stores = Stores(sources)
    assert [x["note"] for x in _go(stores, "press clean")] == ["orchard-pres"]
    assert _go(stores, "orchard-pres")[0]["text"] == "Clean the press"
    assert _go(stores, "press tractor") == []
    assert _go(stores, "tractor") == []  # deleted
    assert _go(stores, "(") == []


def test_twenty_in_all(sources: list[tuple[str, Path]]) -> None:
    """A page or a repo takes the place of an issue."""
    assert len(_go(Stores(sources), "crate")) == 20
    found = _go(Stores(sources), "orchard")
    assert len(found) == 20
    assert found[0]["text"] == "orchard"
