"""Tests for editing the code of ``dcat web --reload`` while a page is open."""

from __future__ import annotations

import os
import shutil
import socket
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
import web_test_helpers
from flask import Flask
from playwright.sync_api import expect
from web_test_helpers import make_stores, running

import dogcat.web.app
from dogcat.web.app import create_app
from dogcat.web.reloader import _ErrorServer  # pyright: ignore[reportPrivateUsage]
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator

    from playwright.sync_api import Browser, Page

pytestmark = pytest.mark.browser

_LIST = "/r/orchard?open=orchard/orchard-pres"
_HIDE = """(hidden) => {
  Object.defineProperty(document, "hidden", { value: hidden, configurable: true });
  document.dispatchEvent(new Event("visibilitychange"));
}"""


@dataclass
class _Site:
    """A server with ``--reload``, and the copy of the templates and files it uses."""

    folder: Path
    address: str

    def edit(self, name: str, old: str, new: str) -> None:
        """Replace a text that must be in the file."""
        path = self.folder / name
        text = path.read_text()
        assert old in text
        path.write_text(text.replace(old, new, 1))

    def append(self, name: str, text: str) -> None:
        path = self.folder / name
        path.write_text(path.read_text() + text)


@pytest.fixture
def site(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[_Site]:
    folder = tmp_path / "code"
    for name in ("templates", "static"):
        shutil.copytree(Path(dogcat.web.app.__file__).parent / name, folder / name)
    monkeypatch.setattr("dogcat.web.app.Flask", partial(Flask, root_path=str(folder)))
    monkeypatch.setattr(
        web_test_helpers, "create_app", partial(create_app, reload=True)
    )
    with running(Stores(make_stores(tmp_path / "stores"))) as address:
        yield _Site(folder, address)


def _use(page: Page) -> None:
    """Scroll, fold, expand and type, as a person does."""
    page.set_viewport_size({"width": 1440, "height": 500})
    page.locator(".read .hist summary").click()
    page.locator(".read .every").click()
    page.locator(".mid").evaluate("(x) => { x.scrollTop = 150 }")
    page.locator(".read").evaluate("(x) => { x.scrollTop = 300 }")
    page.locator(".top input[type=search]").fill("half a wo")
    page.evaluate("window.same = true")


def _assert_undisturbed(page: Page) -> None:
    assert page.evaluate("window.same")
    assert page.locator(".mid").evaluate("(x) => x.scrollTop") == 150
    assert page.locator(".read").evaluate("(x) => x.scrollTop") == 300
    expect(page.locator(".read .hist")).to_have_attribute("open", "")
    assert page.locator(".read .cm .all").count() > 0
    field = page.locator(".top input[type=search]")
    expect(field).to_be_focused()
    expect(field).to_have_value("half a wo")
    expect(page.locator(".fresh")).to_have_count(0)


def test_an_edit_of_the_css(page: Page, site: _Site) -> None:
    page.goto(site.address + _LIST)
    page.evaluate("document.fonts.ready")
    _use(page)
    # Text without the stylesheet or its font has another width in some frame.
    page.evaluate("""() => {
      window.widths = new Set();
      const text = document.querySelector(".logo");
      const look = () => {
        window.widths.add(text.getBoundingClientRect().width);
        requestAnimationFrame(look);
      };
      look();
    }""")
    for width in (3, 5):
        site.append("static/ui.css", f"\n.logo {{ outline: {width}px solid red }}")
        expect(page.locator(".logo")).to_have_css("outline-width", f"{width}px")
    page.wait_for_timeout(300)
    assert page.evaluate("window.widths.size") == 1
    assert page.locator("link[href*='/ui.css']").count() == 1
    _assert_undisturbed(page)


def test_an_edit_of_the_css_and_then_of_a_template(page: Page, site: _Site) -> None:
    """The changed address of the stylesheet is not a changed head."""
    page.goto(site.address + _LIST)
    _use(page)
    site.append("static/ui.css", "\n.logo { outline: 3px solid red }")
    expect(page.locator(".logo")).to_have_css("outline-width", "3px")
    site.edit("templates/frame.html", "Go to the", "Move to the")
    expect(page.locator(".skip")).to_contain_text("Move to the")
    _assert_undisturbed(page)


def test_a_restart_changes_the_part_about_the_code(tmp_path: Path) -> None:
    """An edit of Python restarts the server, and dev.js then loads the page again."""
    stores = Stores(make_stores(tmp_path))
    first, second = (
        create_app(stores, reload=True)
        .test_client()
        .get("/version")
        .get_data(as_text=True)
        .split("-")
        for _ in range(2)
    )
    assert len(first) == 4
    assert first[1] != second[1]
    assert first[2:] == second[2:]


def test_a_rule_that_is_removed(page: Page, site: _Site) -> None:
    site.append("static/ui.css", "\n.logo { outline: 3px solid red }")
    page.goto(site.address)
    expect(page.locator(".logo")).to_have_css("outline-width", "3px")
    page.evaluate("window.same = true")
    site.edit("static/ui.css", "\n.logo { outline: 3px solid red }", "")
    expect(page.locator(".logo")).to_have_css("outline-style", "none")
    assert page.evaluate("window.same")


def test_an_edit_of_the_templates(page: Page, site: _Site) -> None:
    page.goto(site.address + _LIST)
    _use(page)
    site.edit("templates/frame.html", "Go to the", "Move to the")
    expect(page.locator(".skip")).to_contain_text("Move to the")
    site.append("templates/issue.html", "<p class='new'>In the issue</p>")
    expect(page.locator(".read .new")).to_have_text("In the issue")
    expect(page.locator(".read h1")).to_have_count(1)
    _assert_undisturbed(page)


def test_an_edit_while_cmd_k_is_open(page: Page, site: _Site) -> None:
    """The dialog is not in the server's HTML, and neither are its matches."""
    page.goto(site.address)
    page.keyboard.press("ControlOrMeta+k")
    field = page.locator("dialog.goto input")
    field.fill("lamp")
    expect(page.locator("#golist li").first).to_contain_text("lamp")
    site.edit("templates/frame.html", "Go to the", "Move to the")
    expect(page.locator(".skip")).to_contain_text("Move to the")
    expect(field).to_be_focused()
    expect(field).to_have_value("lamp")
    expect(page.locator("#golist li").first).to_contain_text("lamp")


def test_the_grip_keeps_its_width(page: Page, site: _Site) -> None:
    """The script writes the width of the list there, not the server."""
    page.goto(site.address + _LIST)
    grip = page.locator(".grip")
    grip.press("ArrowRight")
    now, most = (grip.get_attribute(f"aria-value{x}") for x in ("now", "max"))
    assert most
    site.edit("templates/frame.html", "Go to the", "Move to the")
    expect(page.locator(".skip")).to_contain_text("Move to the")
    expect(grip).to_have_attribute("aria-valuemax", most)
    expect(grip).to_have_attribute("aria-valuenow", now or "")


def test_an_edit_while_an_issue_opens(page: Page, site: _Site) -> None:
    """The issue that was clicked is shown, and then the edit too."""
    page.goto(site.address + _LIST)
    page.evaluate("window.same = true")
    page.route("**/i/orchard?id=orchard-revw", lambda _route: None, times=1)
    page.locator(".mid .it", has_text="Count the crates").click()
    site.edit("templates/frame.html", "Go to the", "Move to the")
    page.wait_for_timeout(1500)
    page.locator(".mid .it", has_text="Dig a well").click()
    expect(page.locator(".read h1")).to_contain_text("Dig a well")
    expect(page.locator(".skip")).to_contain_text("Move to the")
    expect(page.locator(".read h1")).to_contain_text("Dig a well")
    assert page.evaluate("window.same")


@pytest.mark.parametrize("change", ["script", "font", "head"])
def test_what_loads_the_page_again(page: Page, site: _Site, change: str) -> None:
    page.goto(site.address + _LIST)
    with page.expect_navigation():
        if change == "script":
            site.append("static/keys.js", "\ndocument.title = 'edited';")
        elif change == "font":
            font = site.folder / "static" / "font.woff2"
            os.utime(font, (font.stat().st_atime, font.stat().st_mtime + 60))
        else:
            meta = '<meta name="robots" content="none">\n</head>'
            site.edit("templates/frame.html", "</head>", meta)
    if change == "head":
        expect(page.locator("meta[name=robots]")).to_have_count(1)
    page.evaluate("window.same = true")
    page.wait_for_timeout(2300)
    assert page.evaluate("window.same")


def test_a_broken_template(web_browser: Browser, site: _Site) -> None:
    """The page has the traceback until the template is fixed."""
    # The browser logs an error for the status 500, so not the fixture "page".
    page = web_browser.new_page()
    try:
        page.goto(site.address + _LIST)
        site.append("templates/list.html", "{% if %}")
        expect(page.locator("pre")).to_contain_text("TemplateSyntaxError")
        page.wait_for_timeout(1200)  # until dev.js has asked for the version
        site.edit("templates/list.html", "{% if %}", "")
        expect(page.locator(".read h1")).to_contain_text("Clean the press")
    finally:
        page.close()


def test_one_request_per_second_and_none_while_hidden(page: Page, site: _Site) -> None:
    page.goto(site.address + _LIST)
    asked: list[str] = []
    page.on("request", lambda request: asked.append(request.url))
    page.wait_for_timeout(3300)
    assert 2 <= len(asked) <= 4
    page.evaluate(_HIDE, True)
    page.wait_for_timeout(200)
    asked.clear()
    site.append("static/ui.css", "\n.logo { outline: 3px solid red }")
    page.wait_for_timeout(1500)
    assert asked == []
    page.evaluate(_HIDE, False)
    expect(page.locator(".logo")).to_have_css("outline-width", "3px", timeout=900)


def test_the_page_of_code_that_cannot_start(web_browser: Browser) -> None:
    """It is from the parent process, and does not ask while it is hidden either."""
    page = web_browser.new_page()
    sock = socket.create_server(("127.0.0.1", 0))
    server = _ErrorServer(sock, None, "SyntaxError")
    try:
        page.goto(f"http://127.0.0.1:{sock.getsockname()[1]}/")
        expect(page.locator("pre")).to_have_text("SyntaxError")
        with page.expect_request("**/version"):
            pass
        page.evaluate(_HIDE, True)
        page.wait_for_timeout(200)
        asked: list[str] = []
        page.on("request", lambda request: asked.append(request.url))
        page.wait_for_timeout(1500)
        assert asked == []
    finally:
        page.close()
        server.close()
        sock.close()
