"""Tests for the keyboard, Cmd+K and the width of the list in a browser."""

from __future__ import annotations

import re
from itertools import pairwise
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from web_test_helpers import StoreFile, running

from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Locator, Page

pytestmark = pytest.mark.browser

_ORCHARD = "/r/orchard"


def _heading(page: Page, title: str) -> None:
    expect(page.locator(".read h1")).to_have_text(title)


def _selected(page: Page) -> Locator:
    return page.locator(".mid .it[aria-current]")


def _width(page: Page) -> float:
    box = page.locator(".mid").bounding_box()
    assert box
    return box["width"]


class TestLetters:
    """The keys j, k, / and d."""

    def test_next_and_previous(self, page: Page, several_repos: str) -> None:
        """Rows in a folded group are skipped, and j and k stop at the ends."""
        page.goto(several_repos + _ORCHARD)
        _heading(page, "Repair the ladder")
        page.keyboard.press("k")
        page.keyboard.press("j")
        _heading(page, "Count the crates")
        expect(_selected(page)).to_be_focused()
        page.keyboard.press("k")
        _heading(page, "Repair the ladder")
        visible = page.locator(".mid .it:visible")
        for _ in range(visible.count() + 2):
            page.keyboard.press("j")
        expect(visible.last).to_have_attribute("aria-current", "true")
        _heading(page, visible.last.locator("b").inner_text())

    def test_on_the_board(self, page: Page, several_repos: str) -> None:
        """The first card opens when none is open, and Esc keeps the place."""
        page.goto(f"{several_repos}/board?repo=orchard")
        titles = page.locator(".cards .it:visible b").all_inner_texts()
        page.keyboard.press("j")
        _heading(page, titles[0])
        page.keyboard.press("j")
        _heading(page, titles[1])
        page.keyboard.press("Escape")
        expect(page.locator(".read h1")).to_have_count(0)
        page.keyboard.press("j")
        _heading(page, titles[2])

    def test_on_a_filtered_graph(self, page: Page, tmp_path: Path) -> None:
        """Dimmed cards are skipped. Without a filter every card opens."""
        store = StoreFile(tmp_path, "ship")
        titles = ["Buy oak planks", "Lay the keel", "Cut more planks", "Build the deck"]
        ids = [
            store.add(f"par{n}", title, priority=1 if "planks" in title else 2)
            for n, title in enumerate(titles)
        ]
        for blocker, blocked in pairwise(ids):
            store.depend(blocked, blocker)
        matches = (("j", titles[0]), ("j", titles[2]), ("k", titles[0]))
        with running(Stores([("ship", store.save())])) as address:
            page.goto(f"{address}/graph?repo=ship")
            for title in titles:
                page.keyboard.press("j")
                _heading(page, title)
            page.keyboard.press("Escape")
            expect(page.locator(".read h1")).to_have_count(0)
            page.locator(".mid .flt").fill("planks")
            page.keyboard.press("Escape")
            expect(page.locator(".graph .it:visible")).to_have_count(4)
            for key, title in matches:
                page.keyboard.press(key)
                _heading(page, title)
            # The filters in the left column dim cards in the server's HTML.
            page.goto(f"{address}/graph?repo=ship&pri=1")
            expect(page.locator(".graph .it.dim")).to_have_count(2)
            for key, title in matches:
                page.keyboard.press(key)
                _heading(page, title)

    def test_ignored_while_typing_or_with_another_key(
        self, page: Page, several_repos: str
    ) -> None:
        """The letters are typed, and / goes to the search field."""
        page.goto(several_repos + _ORCHARD)
        for key in ("Control+j", "Alt+j", "Meta+j"):
            page.keyboard.press(key)
        page.keyboard.press("/")
        field = page.locator(".top input[type=search]")
        expect(field).to_be_focused()
        page.keyboard.type("jkd/ ")
        expect(field).to_have_value("jkd/ ")
        _heading(page, "Repair the ladder")
        expect(page.locator("html.one")).to_have_count(0)

    def test_one_line_titles(self, page: Page, several_repos: str) -> None:
        """It is the same choice as under Display."""
        page.goto(several_repos + _ORCHARD)
        page.keyboard.press("d")
        expect(page.locator("html.one")).to_have_count(1)
        page.reload()
        expect(page.locator(".topview [name=rows][value=one]")).to_be_checked()
        page.keyboard.press("d")
        expect(page.locator("html.one")).to_have_count(0)


def test_scrolling_the_issue(page: Page, several_repos: str) -> None:
    page.set_viewport_size({"width": 1440, "height": 420})
    page.goto(f"{several_repos}{_ORCHARD}?open=orchard/orchard-pres")
    read = page.locator(".read")

    def top() -> float:
        return read.evaluate("(node) => node.scrollTop")

    for down, up in ((" ", "Shift+ "), ("PageDown", "PageUp")):
        page.keyboard.press(down)
        assert top() > 0
        page.keyboard.press(up)
        assert top() == 0
    page.locator(".rail a").first.focus()
    page.keyboard.press("PageDown")
    assert top() == 0


class TestEscape:
    """One step at a time."""

    def test_menu_field_and_issue(self, page: Page, several_repos: str) -> None:
        """On the board: first the menu, then the search field, then the issue."""
        page.goto(f"{several_repos}/board?repo=orchard&open=orchard/orchard-pres")
        field = page.locator(".top input[type=search]")
        menu = page.locator("details.topview")
        menu.locator("summary").click()
        page.keyboard.press("Escape")
        expect(menu).not_to_have_attribute("open", "")
        expect(menu.locator("summary")).to_be_focused()
        _heading(page, "Clean the press")
        field.fill("some text")
        page.keyboard.press("Escape")
        expect(field).to_have_value("some text")
        expect(_selected(page)).to_be_focused()
        _heading(page, "Clean the press")
        page.keyboard.press("Escape")
        expect(page.locator(".read h1")).to_have_count(0)

    def test_repo_column(self, page: Page, several_repos: str) -> None:
        """It closes before the issue, and its button has the focus again."""
        page.set_viewport_size({"width": 1000, "height": 800})
        page.goto(f"{several_repos}/board?repo=orchard&open=orchard/orchard-pres")
        page.locator(".drawer").click()
        expect(page.locator(".rail a[aria-current=page]")).to_be_focused()
        page.keyboard.press("Escape")
        expect(page.locator(".rail")).to_be_hidden()
        expect(page.locator(".drawer")).to_be_focused()
        _heading(page, "Clean the press")
        page.keyboard.press("Escape")
        expect(page.locator(".read h1")).to_have_count(0)


class TestGoTo:
    """Cmd+K."""

    @pytest.mark.parametrize("key", ["Control+k", "Meta+k"])
    def test_with_the_keyboard(self, page: Page, several_repos: str, key: str) -> None:
        """Enter opens the chosen match."""
        page.goto(several_repos + _ORCHARD)
        page.keyboard.press(key)
        rows = page.locator(".goto li")
        expect(rows.first).to_have_text("Boardpage")
        field = page.get_by_role("combobox")
        expect(field).to_be_focused()
        # One change, so one answer. A later one would select the first row again.
        field.fill("press")
        expect(rows).to_have_count(2)
        page.keyboard.press("ArrowDown")
        expect(rows.nth(1)).to_have_attribute("aria-selected", "true")
        expect(field).to_have_attribute("aria-activedescendant", "go1")
        page.keyboard.press("ArrowDown")
        expect(rows.nth(0)).to_have_attribute("aria-selected", "true")
        page.keyboard.press("Enter")
        _heading(page, "Clean the press")
        expect(page.locator(".goto")).to_have_count(0)

    def test_with_the_mouse(self, page: Page, several_repos: str) -> None:
        """The button is below the repos."""
        page.goto(several_repos + _ORCHARD)
        page.locator(".keygo").click()
        page.get_by_role("combobox").fill("lighthouse")
        page.locator(".goto li", has_text="3 open").click()
        expect(page).to_have_url(re.compile("/r/lighthouse$"))

    def test_closing(self, page: Page, several_repos: str) -> None:
        """The same keys, Esc or a click beside it; the focus returns."""
        page.goto(several_repos + _ORCHARD)
        page.keyboard.press("j")
        _heading(page, "Count the crates")
        field = page.locator(".goto")
        for close in ("Control+k", "Escape", None):
            page.keyboard.press("Control+k")
            expect(field).to_be_visible()
            page.keyboard.press("j")  # typed, and not the next issue
            if close:
                page.keyboard.press(close)
            else:
                page.mouse.click(5, 895)
            expect(field).to_have_count(0)
            expect(_selected(page)).to_be_focused()
        _heading(page, "Count the crates")

    @pytest.mark.parametrize("scheme", ["light", "dark"])
    def test_no_match_and_accessibility(
        self, page: Page, several_repos: str, scheme: str
    ) -> None:
        """Enter does nothing without a match."""
        page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
        page.goto(several_repos + _ORCHARD)
        page.keyboard.press("Control+k")
        expect(page.get_by_role("option").first).to_be_visible()
        check_accessibility(page)
        page.keyboard.type("no such thing")
        expect(page.get_by_role("option")).to_have_text(["No match"])
        check_accessibility(page)
        page.keyboard.press("Enter")
        page.keyboard.press("ArrowDown")
        expect(page.locator(".goto")).to_be_visible()
        expect(page).to_have_url(several_repos + _ORCHARD)

    @pytest.mark.parametrize(
        ("platform", "name"), [("MacIntel", "⌘ K"), ("Linux x86_64", "Ctrl K")]
    )
    def test_name_of_the_key(
        self, page: Page, several_repos: str, platform: str, name: str
    ) -> None:
        """It depends on the computer."""
        page.add_init_script(
            f"Object.defineProperty(navigator, 'platform', {{ value: '{platform}' }})"
        )
        page.goto(several_repos)
        assert page.locator(".keygo").inner_text() == f"{name} go to"


class TestWidth:
    """The line between the list and the issue."""

    def test_dragging(self, page: Page, several_repos: str) -> None:
        """It is remembered, and neither side disappears."""
        page.goto(several_repos + _ORCHARD)
        before = _width(page)
        for x, least, most in ((820, 595, 605), (1430, 780, 800), (230, 259, 261)):
            box = page.locator(".grip").bounding_box()
            assert box
            page.mouse.move(box["x"] + 4, 400)
            page.mouse.down()
            page.mouse.move(x, 400, steps=4)
            page.mouse.up()
            assert least <= _width(page) <= most
        page.reload()
        assert 259 <= _width(page) <= 261
        page.locator(".grip").dblclick()
        assert _width(page) == before
        page.reload()
        assert _width(page) == before

    def test_arrow_keys(self, page: Page, several_repos: str) -> None:
        """Home resets the width."""
        page.goto(several_repos + _ORCHARD)
        before = _width(page)
        grip = page.get_by_role("separator", name="Width of the list")
        grip.focus()
        page.keyboard.press("ArrowRight")
        page.keyboard.press("ArrowRight")
        assert _width(page) == before + 40
        expect(grip).to_have_attribute("aria-valuenow", str(round(before + 40)))
        page.reload()
        assert _width(page) == before + 40
        grip.focus()
        page.keyboard.press("ArrowLeft")
        assert _width(page) == before + 20
        page.keyboard.press("Home")
        assert _width(page) == before

    def test_a_wide_list_in_a_narrower_window(
        self, page: Page, several_repos: str
    ) -> None:
        """The issue stays at least 380 pixels wide."""
        page.goto(several_repos + _ORCHARD)
        page.locator(".grip").focus()
        for _ in range(25):
            page.keyboard.press("ArrowRight")
        for size in (1100, 1000, 780):
            page.set_viewport_size({"width": size, "height": 800})
            box = page.locator(".read").bounding_box()
            assert box
            assert box["width"] >= 379

    def test_no_line_on_the_board(self, page: Page, several_repos: str) -> None:
        """Its columns share the width."""
        page.goto(several_repos)
        expect(page.locator(".grip")).to_have_count(0)
