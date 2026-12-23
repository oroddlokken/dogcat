"""Tests for the board of ``dcat web`` in a browser."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.browser

_BOARD = "/board?repo=orchard"


def _card(page: Page, title: str) -> None:
    page.locator(".cards .it", has_text=title).first.click()
    expect(page.locator(".read h1")).to_have_text(title)


def test_folds_are_remembered(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    parked = page.locator("[data-col=parked] .it").first
    ready = page.locator("[data-col=ready] .it").first
    expect(parked).to_be_hidden()
    page.locator("[data-col=parked] h2 button").click()
    page.locator("[data-col=ready] h2 button").click()
    for _ in range(2):
        expect(parked).to_be_visible()
        expect(ready).to_be_hidden()
        button = page.locator("[data-col=ready] h2 button")
        expect(button).to_have_attribute("aria-expanded", "false")
        page.reload()


@pytest.mark.parametrize("way", ["escape", "button", "between"])
def test_open_and_close(page: Page, several_repos: str, way: str) -> None:
    page.goto(several_repos + _BOARD)
    expect(page.locator(".read")).to_be_hidden()
    _card(page, "Clean the press")
    assert page.url.endswith("&open=orchard%2Forchard-pres")
    page.reload()
    expect(page.locator(".read h1")).to_have_text("Clean the press")
    if way == "escape":
        page.keyboard.press("Escape")
    elif way == "button":
        page.get_by_role("button", name="Close", exact=True).click()
    else:
        page.locator(".mid header").click(position={"x": 200, "y": 5})
    expect(page.locator(".read")).to_be_hidden()
    assert page.url == several_repos + _BOARD
    expect(page).to_have_title("orchard board · dogcat")
    expect(page.locator(".it:focus b")).to_have_text("Clean the press")
    expect(page.locator(".it[aria-current]")).to_have_count(0)


def test_escape_closes_a_menu_first(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    _card(page, "Clean the press")
    page.locator(".topview summary").click()
    page.keyboard.press("Escape")
    expect(page.locator(".topview")).not_to_have_attribute("open", "")
    expect(page.locator(".read h1")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator(".read")).to_be_hidden()


def test_a_link_in_the_issue_and_back(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    page.evaluate("window.same = true")
    _card(page, "Clean the press")
    page.locator(".aside .lnk", has_text="Wash the press").click()
    expect(page.locator(".read h1")).to_have_text("Wash the press")
    expect(page.locator(".it[aria-current] b")).to_have_text("Wash the press")
    page.go_back()
    expect(page.locator(".read h1")).to_have_text("Clean the press")
    expect(page.locator(".it[aria-current] b")).to_have_text("Clean the press")
    page.go_forward()
    expect(page.locator(".read h1")).to_have_text("Wash the press")
    assert page.evaluate("window.same")


@pytest.mark.parametrize("width", [1700, 1440, 1000])
def test_columns_keep_their_widths(page: Page, several_repos: str, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(several_repos + _BOARD)
    measure = "(all) => all.map((x) => Math.round(x.getBoundingClientRect().width))"
    before = page.locator(".col").evaluate_all(measure)
    _card(page, "Clean the press")
    assert page.locator(".col").evaluate_all(measure) == before


def _wait_for(page: Page, script: str, value: object) -> None:
    """Poll from here: the policy of the page forbids Page.wait_for_function."""
    for _ in range(100):
        if page.evaluate(script) == value:
            return
        page.wait_for_timeout(50)
    assert page.evaluate(script) == value


def test_sideways_scroll_is_kept(page: Page, several_repos: str) -> None:
    page.set_viewport_size({"width": 1100, "height": 800})
    page.goto(several_repos + _BOARD)
    page.locator("[data-col=parked] h2 button").click()
    page.locator(".cols").evaluate("(x) => { x.scrollLeft = 150; }")
    _wait_for(page, "sessionStorage.getItem('dcat_board orchard')", "150")
    page.reload()
    _wait_for(page, "document.querySelector('.cols').scrollLeft", 150)
    page.goto(f"{several_repos}/latest")
    page.go_back()
    _wait_for(page, "document.querySelector('.cols').scrollLeft", 150)


def test_the_open_card_stays_in_view(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    page.locator("[data-col=closed] .it").first.click()
    expect(page.locator(".read h1")).to_be_visible()
    card = page.locator(".it[aria-current]").bounding_box()
    middle = page.locator(".mid").bounding_box()
    assert card
    assert middle
    assert card["x"] >= middle["x"]
    assert card["x"] + card["width"] <= middle["x"] + middle["width"]


def test_closed_cards_load_while_scrolling(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    cards = page.locator("[data-col=closed] .it")
    expect(cards).to_have_count(30)
    page.locator("[data-col=closed] .older").scroll_into_view_if_needed()
    expect(cards).not_to_have_count(30)
    top = page.locator("[data-col=closed] .cards").evaluate("(x) => x.scrollTop")
    assert top > 500


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("path", ["/", f"{_BOARD}&open=orchard/orchard-pres"])
def test_accessibility(page: Page, several_repos: str, scheme: str, path: str) -> None:
    page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
    page.goto(several_repos + path)
    check_accessibility(page)
