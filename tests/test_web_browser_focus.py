"""Tests for the keyboard focus of ``dcat web`` after a link has loaded another page."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.browser

_TAB = ".top nav a"
_REPO = ".rail > details a"
_VIEW = ".sw a"
_FILTER = ".rail > a"


def _enter(page: Page, selector: str, text: str) -> None:
    page.evaluate("window.old = true")
    page.locator(selector, has_text=text).first.focus()
    page.keyboard.press("Enter")
    page.wait_for_function("!window.old")


@pytest.mark.parametrize(
    ("path", "selector", "text"),
    [
        ("/", _TAB, "Latest"),
        ("/ready", _REPO, "lighthouse"),
        ("/r/orchard?open=orchard/orchard-pres", _VIEW, "Board"),
    ],
)
def test_a_link_keeps_the_focus(
    page: Page, several_repos: str, path: str, selector: str, text: str
) -> None:
    page.goto(several_repos + path)
    _enter(page, selector, text)
    link = page.locator(selector, has_text=text).first
    expect(link).to_be_focused()
    expect(link).to_have_attribute("aria-current", "page")
    page.reload()
    expect(page.locator("body")).to_be_focused()


def test_a_filter_keeps_the_focus(page: Page, single_repo: str) -> None:
    page.goto(f"{single_repo}/issues")
    for name in ("bug", "All open"):
        _enter(page, _FILTER, name)
        focused = page.locator(f"{_FILTER}[aria-current]:focus")
        expect(focused).to_contain_text(name)


def test_the_row_has_the_focus_without_the_link(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/r/orchard")
    page.evaluate(
        "document.querySelector('.rail').insertAdjacentHTML("
        "'beforeend', '<a href=\"/ready\">Not on the next page</a>')"
    )
    _enter(page, ".rail > a", "Not on the next page")
    expect(page.locator(".mid .it[aria-current]")).to_be_focused()


def test_a_click_with_the_mouse_leaves_no_focus(page: Page, several_repos: str) -> None:
    """Space then scrolls the open issue."""
    page.goto(several_repos)
    page.locator(_TAB, has_text="Latest").click()
    expect(page).to_have_url(f"{several_repos}/latest")
    page.wait_for_load_state()
    assert page.evaluate("document.activeElement === document.body")


def test_the_menu_of_a_narrow_window(page: Page, several_repos: str) -> None:
    """The column is closed on the next page, and its button has the focus."""
    page.set_viewport_size({"width": 900, "height": 700})
    page.goto(several_repos)
    page.locator(".drawer").click()
    _enter(page, _REPO, "lighthouse")
    expect(page.locator(".drawer")).to_be_focused()
