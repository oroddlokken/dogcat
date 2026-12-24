"""Tests for Enter in the Cmd+K field before the answer of the server."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect

if TYPE_CHECKING:
    from playwright.sync_api import Page, Route

pytestmark = pytest.mark.browser

_ORCHARD = "/r/orchard"
_PRESS = re.compile(r"/go\?.*q=press$")


def _type_and_enter(page: Page, address: str) -> list[Route]:
    """Press Enter before the answer for "press", and return the held request."""
    held: list[Route] = []
    page.route(_PRESS, held.append)
    page.goto(address + _ORCHARD)
    page.keyboard.press("Control+k")
    expect(page.locator(".goto li").first).to_have_text("Boardpage")
    with page.expect_request(_PRESS):
        page.get_by_role("combobox").fill("press")
    page.keyboard.press("Enter")
    page.wait_for_timeout(200)
    # The Board is the first match of the empty field.
    expect(page).to_have_url(address + _ORCHARD)
    assert len(held) == 1
    return held


def _answer(page: Page, held: list[Route]) -> None:
    with page.expect_response(_PRESS):
        held[0].continue_()


def test_enter_waits_for_the_answer(page: Page, several_repos: str) -> None:
    """It opens the first match of the text, not of the text before it."""
    held = _type_and_enter(page, several_repos)
    _answer(page, held)
    expect(page.locator(".read h1")).to_have_text("Clean the press")


def test_changed_text_drops_enter(page: Page, several_repos: str) -> None:
    held = _type_and_enter(page, several_repos)
    page.get_by_role("combobox").fill("lighthouse")
    expect(page.locator(".goto li").first).to_have_text("lighthouse3 open")
    _answer(page, held)
    page.wait_for_timeout(200)
    expect(page).to_have_url(several_repos + _ORCHARD)
    expect(page.locator(".goto")).to_be_visible()


def test_closing_drops_enter(page: Page, several_repos: str) -> None:
    held = _type_and_enter(page, several_repos)
    page.keyboard.press("Escape")
    expect(page.locator(".goto")).to_have_count(0)
    _answer(page, held)
    page.wait_for_timeout(200)
    expect(page).to_have_url(several_repos + _ORCHARD)


def test_enter_asks_again_after_a_broken_answer(page: Page, several_repos: str) -> None:
    held = _type_and_enter(page, several_repos)
    with page.expect_response(_PRESS):
        held[0].fulfill(body="broken")
    page.wait_for_timeout(200)
    expect(page).to_have_url(several_repos + _ORCHARD)
    page.unroute_all()
    page.keyboard.press("Enter")
    expect(page.locator(".read h1")).to_have_text("Clean the press")
