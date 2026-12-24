"""Tests for how the browser caches the static files of ``dcat web``."""

from __future__ import annotations

import re
import shutil
from collections import Counter
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
import web_test_helpers
from flask import Flask, Response, request
from web_test_helpers import make_stores, running

import dogcat.web.app
from dogcat.web.app import create_app
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from flask.testing import FlaskClient
    from playwright.sync_api import Page

_FOREVER = "max-age=31536000, immutable"
_PACKAGE = Path(dogcat.web.app.__file__).parent


@pytest.fixture
def code(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a copy of the templates and static files, which the app then uses."""
    copy = tmp_path / "code"
    for name in ("templates", "static"):
        shutil.copytree(_PACKAGE / name, copy / name)
    monkeypatch.setattr("dogcat.web.app.Flask", partial(Flask, root_path=str(copy)))
    return copy


@pytest.fixture
def stores(tmp_path: Path) -> Stores:
    """Return the shared stores."""
    return Stores(make_stores(tmp_path / "stores"))


def _addresses(client: FlaskClient, path: str = "/") -> dict[str, str]:
    """Return the addresses of the CSS, icon and scripts of a page, by file name."""
    html = client.get(path).get_data(as_text=True)
    head = html.partition("</head>")[0]
    found = re.findall(r'(?:href|src)="([^"]+)"', head)
    return {re.sub(r"^repos-.*", "repos.css", x.rpartition("/")[2]): x for x in found}


def _append(path: Path, text: str) -> None:
    path.write_text(path.read_text() + text)


class TestAddresses:
    """The version in the address, and the headers of the answer."""

    def test_every_file_of_a_page_is_cached(self, stores: Stores) -> None:
        """With the headers that every answer has."""
        client = create_app(stores).test_client()
        for page in ("/", "/r/orchard", "/graph?repo=orchard"):
            addresses = _addresses(client, page)
            assert {"ui.css", "repos.css", "icon.svg", "list.js"} <= set(addresses)
            for address in addresses.values():
                answer = client.get(address)
                assert answer.status_code == 200
                assert answer.headers["Cache-Control"] == _FOREVER
                assert answer.headers["X-Content-Type-Options"] == "nosniff"
                assert "default-src 'none'" in answer.headers["Content-Security-Policy"]
                assert client.head(address).headers["Cache-Control"] == _FOREVER

    def test_types(self, stores: Stores) -> None:
        """The browser refuses a script or style with another type, due to nosniff."""
        client = create_app(stores).test_client()
        addresses = _addresses(client)
        kinds = {x: client.get(addresses[x]).mimetype for x in ("ui.css", "ui.js")}
        assert kinds["ui.css"] == "text/css"
        assert kinds["ui.js"] in {"text/javascript", "application/javascript"}
        assert client.get(addresses["icon.svg"]).mimetype == "image/svg+xml"
        assert client.get(addresses["repos.css"]).mimetype == "text/css"

    def test_all_files_have_one_version(self, stores: Stores) -> None:
        """A relative import and the font are then at the address that is cached."""
        addresses = _addresses(create_app(stores).test_client())
        del addresses["repos.css"]
        assert len({x.rpartition("/")[0] for x in addresses.values()}) == 1

    @pytest.mark.parametrize("reload", [False, True])
    def test_another_version_is_not_cached(self, stores: Stores, reload: bool) -> None:
        """An open page from before an upgrade gets the file, but does not keep it."""
        client = create_app(stores, reload=reload).test_client()
        current = client.get(_addresses(client)["ui.css"]).data
        for address in ("/static/old/ui.css", "/repos-old.css"):
            answer = client.get(address)
            assert answer.status_code == 200
            assert answer.headers["Cache-Control"] == "no-store"
        assert client.get("/static/old/ui.css").data == current

    def test_other_answers_are_not_cached(self, stores: Stores) -> None:
        """Also an error below the address of the static files."""
        client = create_app(stores).test_client()
        folder = _addresses(client)["ui.css"].rpartition("/")[0]
        for address in ("/", "/version", "/nope"):
            assert client.get(address).headers["Cache-Control"] == "no-store"
        for name in ("nope.js", "../app.py", "%2e%2e/app.py", ""):
            answer = client.get(f"{folder}/{name}")
            assert answer.status_code == 404
            assert answer.headers["Cache-Control"] == "no-store"

    def test_the_colours_follow_the_repos(self, stores: Stores, tmp_path: Path) -> None:
        """Another number of repos has another address."""
        fewer = Stores(make_stores(tmp_path / "fewer")[:2])
        same = Stores(make_stores(tmp_path / "same"))
        first, second, third = (
            _addresses(create_app(x).test_client()) for x in (stores, fewer, same)
        )
        assert first["repos.css"] != second["repos.css"]
        assert first == third
        assert first["ui.css"] == second["ui.css"]


class TestChangedFiles:
    """An edit during development, and an upgrade."""

    @pytest.mark.parametrize("name", ["ui.css", "list.js", "font.woff2"])
    def test_an_edit_with_reload(self, code: Path, stores: Stores, name: str) -> None:
        """The next page has another version, and an undone edit the first one."""
        client = create_app(stores, reload=True).test_client()
        file = code / "static" / name
        before, original = _addresses(client)["ui.css"], file.read_bytes()
        file.write_bytes(original + b"\n")
        after = _addresses(client)["ui.css"]
        assert before != after
        answer = client.get(after.replace("ui.css", name))
        assert answer.data == original + b"\n"
        assert answer.headers["Cache-Control"] == _FOREVER

        # Asked for by the page from before the edit: the first version must not be
        # saved with the new text, since it is used again when the edit is undone.
        late = client.get(before.replace("ui.css", name))
        assert late.data == original + b"\n"
        assert late.headers["Cache-Control"] == "no-store"
        file.write_bytes(original)
        assert _addresses(client)["ui.css"] == before

    def test_a_template_edit_with_reload(self, code: Path, stores: Stores) -> None:
        """It is in the next page, and the static files stay cached."""
        client = create_app(stores, reload=True).test_client()
        before = _addresses(client)
        _append(code / "templates" / "frame.html", "<!-- edited -->")
        assert "<!-- edited -->" in client.get("/").get_data(as_text=True)
        assert _addresses(client) == before

    def test_an_upgrade(self, code: Path, stores: Stores) -> None:
        """A running server keeps its files. The next one has other addresses."""
        client = create_app(stores).test_client()
        before = _addresses(client)["ui.css"]
        original = client.get(before).data
        _append(code / "static" / "ui.css", "/* edited */")
        assert _addresses(client)["ui.css"] == before
        assert client.get(before).data == original

        upgraded = create_app(stores).test_client()
        after = _addresses(upgraded)["ui.css"]
        assert after != before
        assert upgraded.get(after).data == original + b"/* edited */"


@pytest.fixture
def asked(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Return the paths that the servers of this test answer, without /version."""
    paths: list[str] = []

    def recording(stores: Stores, *, reload: bool = True, **options: object) -> Flask:
        app = create_app(stores, reload=reload, **options)  # pyright: ignore[reportArgumentType]

        def record(response: Response) -> Response:
            if request.path != "/version":
                paths.append(request.path)
            return response

        app.after_request(record)
        return app

    monkeypatch.setattr(web_test_helpers, "create_app", recording)
    return paths


@pytest.mark.browser
@pytest.mark.parametrize("path", ["/", "/r/orchard", "/graph?repo=orchard"])
def test_the_second_load_asks_only_for_the_page(
    page: Page, stores: Stores, asked: list[str], path: str
) -> None:
    """And the first one loads each file once, so no module is there twice."""
    with running(stores) as address:
        page.goto(address + path)
        page.evaluate("document.fonts.ready")
        names = Counter(x.rpartition("/")[2] for x in asked)
        assert {"list.js", "morph.js", "font.woff2"} <= set(names)
        assert [name for name, times in names.items() if times > 1] == []
        asked.clear()
        page.goto(address + path)
        page.evaluate("document.fonts.ready")
        assert asked == [path.partition("?")[0]]


@pytest.mark.browser
def test_the_browser_uses_an_edited_file(
    page: Page, code: Path, stores: Stores, asked: list[str]
) -> None:
    """A stylesheet, a module that others import, and a template."""
    with running(stores) as address:
        page.goto(address)
        # dev.js would load the page again by itself.
        page.route("**/version", lambda route: route.abort())
        _append(code / "static" / "ui.css", "\nbody { outline: 3px solid red }")
        _append(code / "static" / "morph.js", "\ndocument.title = 'edited';")
        _append(code / "templates" / "frame.html", "<p id='new'></p>")
        asked.clear()
        page.goto(address)
        page.wait_for_function("document.title === 'edited'")
        outline = "getComputedStyle(document.body).outlineWidth"
        assert page.evaluate(outline) == "3px"
        assert page.locator("#new").count() == 1
        names = Counter(x.rpartition("/")[2] for x in asked)
        assert names["morph.js"] == names["ui.css"] == 1
