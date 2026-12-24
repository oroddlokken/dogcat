"""Tests for the repos that are hidden in ``dcat web``, without a browser."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from web_test_helpers import make_stores

from dogcat.web.app import create_app
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from flask.testing import FlaskClient


@pytest.fixture(scope="module")
def sources(tmp_path_factory: pytest.TempPathFactory) -> list[tuple[str, Path]]:
    return make_stores(tmp_path_factory.mktemp("hidden"))


def _client(
    sources: list[tuple[str, Path]], hidden: str = "", *, single: bool = False
) -> FlaskClient:
    client = create_app(Stores(sources, single=single)).test_client()
    if hidden:
        client.set_cookie("dcat_hidden", hidden)
    return client


def _html(client: FlaskClient, path: str) -> str:
    answer = client.get(path)
    assert answer.status_code == 200
    return answer.get_data(as_text=True)


def _total(html: str) -> int:
    found = re.search(r"<span>All open</span><span>(\d+)</span>", html)
    assert found
    return int(found[1])


@pytest.mark.parametrize(
    "path", ["/", "/ready", "/latest", "/closed", "/search?q=e&inc=closed"]
)
def test_lists_leave_it_out(sources: list[tuple[str, Path]], path: str) -> None:
    before = _html(_client(sources), path)
    after = _html(_client(sources, "orchard"), path)
    assert 'data-r="orchard"' in before
    assert 'data-r="orchard"' not in after
    assert _total(after) < _total(before)


def test_column_and_checkboxes(sources: list[tuple[str, Path]]) -> None:
    """The repo is not a link any more, and has a checkbox without a check mark."""
    html = _html(_client(sources, "orchard|teapot"), "/")
    assert "<span>2 hidden</span>" in html
    assert 'href="/board?repo=orchard"' not in html
    assert 'href="/board?repo=lighthouse"' in html
    boxes = dict(re.findall(r'name="repo" value="(\w+)"( checked)?>', html))
    assert boxes == {
        "orchard": "",
        "teapot": "",
        "lighthouse": " checked",
        "cellar": " checked",
    }
    assert " hidden</span>" not in _html(_client(sources), "/")


def test_damaged_file_is_not_named(sources: list[tuple[str, Path]]) -> None:
    assert 'aria-label="Damaged files" hidden' in _html(_client(sources, "cellar"), "/")


def test_direct_links_open(sources: list[tuple[str, Path]]) -> None:
    client = _client(sources, "orchard")
    for path in ("/r/orchard", "/board?repo=orchard", "/graph?repo=orchard"):
        assert "Clean the press" in _html(client, path)
    for path in ("/i/orchard?id=orchard-pres", "/latest?open=orchard/orchard-pres"):
        assert "<h1>Clean the press</h1>" in _html(client, path)


def test_goto(sources: list[tuple[str, Path]]) -> None:
    client = _client(sources, "orchard")
    assert client.get("/go?q=orchard").get_json() == []
    assert client.get("/go?q=lighthouse").get_json()


def test_every_repo(sources: list[tuple[str, Path]]) -> None:
    client = _client(sources, "|".join(name for name, _ in sources))
    assert _total(_html(client, "/")) == 0
    for path in ("/ready", "/latest", "/closed"):
        assert "Every repo is hidden." in _html(client, path)


def test_names_with_other_characters(sources: list[tuple[str, Path]]) -> None:
    """As encodeURIComponent writes them. An unknown name changes nothing."""
    odd = [("a|b æ", sources[0][1]), sources[1]]
    html = _html(_client(odd, "a%7Cb%20%C3%A6|unknown"), "/")
    assert "<span>1 hidden</span>" in html
    assert 'data-r="a|b' not in html


def test_single_repo(sources: list[tuple[str, Path]]) -> None:
    """The cookie of a server with several repos does not hide the only one."""
    html = _html(_client(sources[:1], "orchard", single=True), "/")
    assert "Clean the press" in html
    assert "Choose repos" not in html
