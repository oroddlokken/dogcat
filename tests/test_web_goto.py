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


def _go(stores: Stores, query: str, repo: str = "") -> list[dict[str, Any]]:
    asked = {"repo": repo, "q": query}
    answer = create_app(stores).test_client().get("/go", query_string=asked)
    assert answer.status_code == 200
    return answer.get_json()


def test_without_words(sources: list[tuple[str, Path]], tmp_path: Path) -> None:
    """Pages and repos, but no issues."""
    found = _go(Stores([*sources, ("gone", tmp_path / "gone")]), "")
    names = ["Board", "Ready", "Latest", "Closed", "Metrics"]
    assert [x["text"] for x in found[:5]] == names
    repos = {x["text"]: x["note"] for x in found[5:]}
    assert repos.keys() == {"orchard", "lighthouse", "teapot", "cellar", "gone"}
    assert repos["teapot"] == "0 open"
    assert repos["gone"] == "cannot be read"


def test_pages_of_a_single_repo(sources: list[tuple[str, Path]]) -> None:
    found = _go(Stores(sources[:1], single=True), "")
    names = ["Board", "Issues", "Graph", "Latest", "Closed", "Metrics", "orchard"]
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


def _named(base: Path, *names: str) -> Stores:
    """Return repos with these names and one issue each."""
    found: list[tuple[str, Path]] = []
    for name in names:
        store = StoreFile(base / name, name)
        store.add("a1", "Something")
        found.append((name, store.save()))
    return Stores(found)


def _texts(found: list[dict[str, Any]]) -> list[str]:
    return [x["text"] for x in found]


@pytest.mark.parametrize("view", ["Board", "Graph", "Metrics"])
def test_board_and_graph_of_a_repo(
    sources: list[tuple[str, Path]], tmp_path: Path, view: str
) -> None:
    """The words can be in any order, and the repo can have the view in its name."""
    stores = Stores(sources)
    for query in (f"orchard {view.lower()}", f"{view[:3]} orch", f"orchard, {view}"):
        found = _go(stores, query)
        assert _texts(found) == [f"orchard, {view}"]
        page = create_app(stores).test_client().get(found[0]["url"])
        assert f"<title>orchard {view.lower()} " in page.text
    named = _named(tmp_path, f"dash{view.lower()}")
    assert f"dash{view.lower()}, {view}" in _texts(_go(named, f"dash {view}"))


def test_a_view_or_a_repo_alone(sources: list[tuple[str, Path]]) -> None:
    """One word does not give the views of every repo."""
    assert _texts(_go(Stores(sources), "board")) == ["Board"]
    assert _texts(_go(Stores(sources), "teapot"))[0] == "teapot"
    assert "teapot, Board" not in _texts(_go(Stores(sources), "teapot"))


def test_start_of_a_word_first(tmp_path: Path) -> None:
    """For pages and repos, also when more repos match than are shown."""
    others = [f"guitar{n}" for n in range(7)]
    found = _texts(_go(_named(tmp_path, *others, "archive", "my_arrow"), "ar"))
    assert set(found[:2]) == {"archive", "my_arrow"}
    assert found[2] == "Board"


def test_current_repo_first(sources: list[tuple[str, Path]], tmp_path: Path) -> None:
    """Its views need only the name of the view."""
    found = _go(Stores(sources), "board", "lighthouse")
    assert _texts(found) == ["lighthouse, Board", "Board"]
    stores = _named(tmp_path, "shop", "shop2", "shop3")
    for name in stores.names:
        assert _texts(_go(stores, "shop", name))[0] == name
        assert _texts(_go(stores, "shop graph", name))[0] == f"{name}, Graph"
        without_words = _texts(_go(stores, "", name))
        assert without_words[0] == "Board"
        assert without_words[5] == name
