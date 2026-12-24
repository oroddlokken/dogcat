"""Tests for the tabs of ``dcat web`` on a phone."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from web_test_helpers import StoreFile, running

from dogcat.models import Status
from dogcat.storage import JSONLStorage
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Locator, Page

pytestmark = pytest.mark.browser

_SCROLLED = "(y) => Math.abs(scrollY - y) < 3"


@pytest.fixture(autouse=True)
def _size(page: Page) -> None:
    page.set_viewport_size({"width": 390, "height": 600})


def _link(page: Page, name: str) -> Locator:
    return page.locator(".top nav a", has_text=name)


def _tab(page: Page, name: str, path: str) -> None:
    _link(page, name).click()
    page.wait_for_url(lambda url: url.split("?")[0].endswith(path))
    page.wait_for_load_state()


def _load_more(page: Page) -> int:
    """Load a second batch, and return a place in it."""
    rows = page.locator(".mid .it")
    before = rows.count()
    page.locator(".older").scroll_into_view_if_needed()
    expect(rows).not_to_have_count(before)
    rows.nth(before + 2).evaluate("(x) => x.scrollIntoView({ block: 'center' })")
    page.wait_for_timeout(100)
    place = page.evaluate("scrollY")
    assert place > 1000
    return place


def test_a_tab_returns_to_its_place(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/closed")
    place = _load_more(page)
    _tab(page, "Ready", "/ready")
    assert page.evaluate("scrollY") == 0
    _tab(page, "Closed", "/closed")
    page.wait_for_function(_SCROLLED, arg=place)


def test_the_tab_of_the_list_from_an_issue(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/closed")
    place = _load_more(page)
    page.locator(".mid .it").nth(102).click()
    expect(page.locator(".read h1")).to_be_visible()
    marked = page.locator(".top nav a[aria-current]")
    expect(marked).to_have_count(1)
    expect(marked).to_contain_text("Closed")
    _tab(page, "Closed", "/closed")
    page.wait_for_function(_SCROLLED, arg=place)


def test_the_current_tab_goes_to_the_top(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/closed")
    _load_more(page)
    page.evaluate("window.same = true")
    _link(page, "Closed").click()
    page.wait_for_function(_SCROLLED, arg=0)
    assert page.evaluate("window.same")
    page.reload()
    _tab(page, "Ready", "/ready")
    _tab(page, "Closed", "/closed")
    page.wait_for_timeout(200)
    assert page.evaluate("scrollY") == 0


def test_another_filter_starts_at_the_top(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/closed")
    _load_more(page)
    _tab(page, "Latest", "/latest")
    page.locator(".mid .flt").fill("e")
    expect(_link(page, "Closed")).to_have_attribute("href", "/closed?flt=e")
    _tab(page, "Closed", "/closed")
    page.wait_for_timeout(200)
    assert page.evaluate("scrollY") == 0


def test_a_tapped_tab_is_marked_before_the_answer(
    page: Page, several_repos: str
) -> None:
    page.goto(f"{several_repos}/closed")
    # Playwright cannot look at a page that waits for another one, so it does not leave.
    page.evaluate("addEventListener('click', (event) => event.preventDefault())")
    _link(page, "Latest").click()
    marked = page.locator(".top nav a[aria-current]")
    expect(marked).to_have_count(1)
    expect(marked).to_contain_text("Latest")


def test_no_tab_is_marked_for_a_pasted_address(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    expect(page.locator(".read h1")).to_be_visible()
    expect(page.locator(".top nav a[aria-current]")).to_have_count(0)


_TALL = {
    "Back": ".back",
    "the order of comments": ".ord button",
    "every comment": ".read .every",
    "one comment": ".cm .more",
    "History": ".hist summary",
    "a linked issue": ".lnk",
}


@pytest.mark.parametrize("name", _TALL)
def test_controls_of_an_issue_are_tall(
    page: Page, several_repos: str, name: str
) -> None:
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    controls = [x for x in page.locator(_TALL[name]).all() if x.is_visible()]
    assert controls
    for control in controls:
        box = control.bounding_box()
        assert box
        assert box["height"] >= 44


def test_links_to_the_views_are_tall(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/r/orchard")
    for link in page.locator(".sw a").all():
        box = link.bounding_box()
        assert box
        assert box["height"] >= 44


def test_a_pressed_row_and_tab_change(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/ready")
    for control in (page.locator(".mid .it").nth(1), _link(page, "Latest")):
        colour = "(x) => getComputedStyle(x).backgroundColor"
        control.hover()
        before = control.evaluate(colour)
        page.mouse.down()
        assert control.evaluate(colour) != before
        page.mouse.move(200, 5)
        page.mouse.up()


def test_back_is_always_in_view(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    height = page.evaluate("document.documentElement.scrollHeight")
    for place in range(0, 400, 20):
        page.evaluate("(y) => scrollTo(0, y)", place)
        page.wait_for_timeout(30)
        links = [x.bounding_box() for x in page.locator(".back").all()]
        shown = [x for x in links if x and x["y"] + x["height"] > 0]
        assert shown, place
        assert all(x["height"] >= 44 for x in shown)
        # The bar covers the page and moves nothing.
        assert page.evaluate("document.documentElement.scrollHeight") == height


def test_back_in_the_bar_returns_to_the_place(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/closed")
    place = _load_more(page)
    page.locator(".mid .it").nth(102).click()
    expect(page.locator(".read h1")).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 200})
    page.evaluate("scrollTo(0, 400)")
    page.locator(".bar .back").click()
    page.wait_for_url(lambda url: "/closed" in url)
    page.set_viewport_size({"width": 390, "height": 600})
    page.wait_for_function("(y) => Math.abs(scrollY - y) < 3", arg=place)


def test_back_leads_to_the_list_after_a_live_update(page: Page, tmp_path: Path) -> None:
    store = StoreFile(tmp_path, "farm")
    store.add("gate", "Mend the gate", status=Status.CLOSED)
    folder = store.save()
    with running(Stores([("farm", folder)])) as address:
        page.goto(f"{address}/closed")
        page.locator(".mid .it").click()
        link = page.locator(".read > .back")
        expect(link).to_have_attribute("href", "/closed")
        JSONLStorage(str(folder / "issues.jsonl")).update(
            "farm-gate", {"title": "Mend the big gate"}
        )
        expect(page.locator(".read h1")).to_have_text("Mend the big gate")
        expect(link).to_have_attribute("href", "/closed")
