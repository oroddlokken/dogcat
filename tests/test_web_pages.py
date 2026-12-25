"""Tests for the frame of ``dcat web``: tabs, repo column, theme and escaping."""

from __future__ import annotations

import re
import struct
from html import unescape
from typing import TYPE_CHECKING

import pytest
from cli_test_helpers import _create_issue, _init_with_namespace

from dogcat.web.app import create_app
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from flask.testing import FlaskClient

_ODD_NAME = "a&b <i>"


@pytest.fixture
def open_client(tmp_path: Path) -> Callable[..., FlaskClient]:
    def make(*names: str, single: bool = False) -> FlaskClient:
        sources: list[tuple[str, Path]] = []
        for number, name in enumerate(names):
            store = tmp_path / f"folder{number}" / ".dogcats"
            store.parent.mkdir()
            _init_with_namespace(store, f"ns{number}")
            _create_issue(store, f"Title <b>{number}</b>", description="<img src=x>")
            sources.append((name, store))
        return create_app(Stores(sources, single=single)).test_client()

    return make


def _html(client: FlaskClient, path: str, status: int = 200) -> str:
    answer = client.get(path)
    assert answer.status_code == status
    return answer.get_data(as_text=True)


def _tabs(html: str) -> list[tuple[str, bool]]:
    """Return the tabs at the top, and whether each one is marked."""
    nav = html.split('<nav aria-label="Pages">')[1].split("</nav>", maxsplit=1)[0]
    links = re.findall(r"<a( class=.*?)? href=\"[^\"]*\"(.*?)>(.*?)</a>", nav)
    return [
        (re.sub(r"<[^>]+>", "", text), "aria-current" in marks)
        for cls, marks, text in links
        if not cls
    ]


def _marked_repos(html: str) -> list[str]:
    rail = html.split('<nav class="rail"')[1].split("</nav>", maxsplit=1)[0]
    return re.findall(r'aria-current="page"><span>(.*?)</span>', rail)


class TestTabs:
    """The tabs, and which one is marked."""

    @pytest.mark.parametrize(
        ("path", "tab"),
        [
            ("/", "Board"),
            ("/latest", "Latest"),
            ("/ready", "Ready"),
            ("/closed", "Closed"),
            ("/metrics", "Metrics"),
            ("/search?q=title", None),
        ],
    )
    def test_several_repos(
        self, open_client: Callable[..., FlaskClient], path: str, tab: str | None
    ) -> None:
        """The row for all repos is marked on their pages."""
        html = _html(open_client("shop", "bakery"), path)
        names = ["Board", "Ready", "Latest", "Closed", "Metrics"]
        assert _tabs(html) == [(name, name == tab) for name in names]
        assert _marked_repos(html) == ["All"]

    @pytest.mark.parametrize(
        "path", ["/r/shop", "/board?repo=shop", "/metrics?repo=shop"]
    )
    def test_repo_page_marks_the_repo_and_no_tab(
        self, open_client: Callable[..., FlaskClient], path: str
    ) -> None:
        """The repo is chosen in the column at the left."""
        html = _html(open_client("shop", "bakery"), path)
        assert not any(marked for _, marked in _tabs(html))
        assert _marked_repos(html) == ["shop"]

    def test_single_repo(self, open_client: Callable[..., FlaskClient]) -> None:
        """Its name is at the top left, and there is no repo column."""
        html = _html(open_client("shop", single=True), "/issues")
        assert _tabs(html) == [
            ("Board", False),
            ("Issues", True),
            ("Graph", False),
            ("Latest", False),
            ("Closed", False),
            ("Metrics", False),
        ]
        assert '<a class="logo" href="/">shop</a>' in html
        assert 'class="halves"' not in html


class TestFrame:
    """What every page has."""

    def test_theme_cookie(self, open_client: Callable[..., FlaskClient]) -> None:
        """The server uses the theme, and ignores a value that is not a theme."""
        client = open_client("shop")
        client.set_cookie("dcat_theme", "dark")
        assert 'data-theme="dark"' in _html(client, "/")
        client.set_cookie("dcat_theme", '"><script>')
        assert "data-theme" not in _html(client, "/")

    @pytest.mark.parametrize(
        "path", ["/r/nope", "/i/nope?id=x", "/board?repo=nope", "/metrics?repo=nope"]
    )
    def test_unknown_repo(
        self, open_client: Callable[..., FlaskClient], path: str
    ) -> None:
        """A page with the frame, and status 404."""
        html = _html(open_client("shop"), path, 404)
        assert "There is no repo called nope here." in html
        assert _marked_repos(html) == []

    def test_unknown_issue(self, open_client: Callable[..., FlaskClient]) -> None:
        """The ID comes from the address, so it is escaped."""
        html = _html(open_client("shop"), "/i/shop?id=<b>", 404)
        assert "&lt;b&gt; is not in shop." in html

    def test_names_and_texts_are_escaped(
        self, open_client: Callable[..., FlaskClient]
    ) -> None:
        """Also in the addresses, which still lead to the repo."""
        client = open_client(_ODD_NAME, "git/api")
        html = _html(client, "/")
        assert "Title &lt;b&gt;0&lt;/b&gt;" in html
        assert "a&amp;b &lt;i&gt;" in html
        assert "&lt;img src=x&gt;" in _html(client, "/latest")
        for wrong in ("<b>0", "<i>", "<img"):
            assert wrong not in html
        for address in re.findall(r'href="(/r/[^"]+)"', html):
            _html(client, unescape(address))

    def test_no_other_host_and_no_inline_code(
        self, open_client: Callable[..., FlaskClient]
    ) -> None:
        """The policy blocks both, so a page must not depend on them."""
        client = open_client("shop", "bakery")
        for path in ("/", "/r/shop", "/repos", "/nope/r"):
            html = client.get(path).get_data(as_text=True)
            assert "http" not in html
            assert " style=" not in html
            assert "<script>" not in html
        address = re.findall(r'href="(/static/.*?/)ui\.css"', _html(client, "/"))[0]
        css = _html(client, f"{address}ui.css")
        assert "http" not in css
        assert re.findall(r"url\((.*?)\)", css) == ['"font.woff2"']
        for name in ("font.woff2", "font-license.txt", "icon.svg", "ui.js"):
            assert client.get(f"{address}{name}").status_code == 200

    def test_home_screen_icon(self, open_client: Callable[..., FlaskClient]) -> None:
        """An iPhone takes a PNG of 180 pixels, and rounds the corners itself."""
        client = open_client("shop")
        html = _html(client, "/")
        assert '<meta name="apple-mobile-web-app-title" content="dogcat">' in html
        address = re.findall(r'<link rel="apple-touch-icon" href="(.*?)">', html)[0]
        answer = client.get(address)
        assert answer.mimetype == "image/png"
        assert answer.data[:8] == b"\x89PNG\r\n\x1a\n"
        width, height, _, colour = struct.unpack(">IIBB", answer.data[16:26])
        assert (width, height) == (180, 180)
        assert colour == 2, "it has transparent pixels, which are black on an iPhone"

    def test_repos_without_open_issues(self, tmp_path: Path) -> None:
        """An empty and an unreadable store have pages, not errors."""
        empty = tmp_path / "empty"
        empty.mkdir()
        (empty / "issues.jsonl").touch()
        stores = Stores([("empty", empty), ("gone", tmp_path / "gone")])
        client = create_app(stores).test_client()
        assert "No issues." in _html(client, "/r/empty")
        assert "cannot be read" in _html(client, "/r/gone")
        assert "No open issues" in _html(client, "/")
