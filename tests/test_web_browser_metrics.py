"""Tests for the Metrics page of ``dcat web`` in a browser."""

from __future__ import annotations

import itertools
import re
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from web_test_helpers import StoreFile, running

from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Page

pytestmark = pytest.mark.browser


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("path", ["/metrics", "/metrics?repo=orchard"])
def test_accessibility(page: Page, several_repos: str, theme: str, path: str) -> None:
    page.emulate_media(color_scheme="dark" if theme == "dark" else "light")
    page.goto(several_repos + path)
    expect(page.locator(".times")).to_be_visible()
    check_accessibility(page)


@pytest.mark.parametrize("width", [320, 390, 761, 820, 1081, 1440])
@pytest.mark.parametrize(("span", "least"), [("", 3), ("?span=3m", 5)])
def test_fits_the_window(
    page: Page, several_repos: str, width: int, span: str, least: int
) -> None:
    """Nothing scrolls sideways, and no date is on top of the next one."""
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(f"{several_repos}/metrics{span}")
    expect(page.locator(".times")).to_be_visible()
    assert page.evaluate(
        "[document.documentElement, document.querySelector('.mid')]"
        ".every((x) => x.scrollWidth <= x.clientWidth)"
    )
    for dates in (".numbers .date", ".weeks thead span"):
        places = page.evaluate(
            """(dates) => [...document.querySelectorAll(dates)]
              .filter((x) => getComputedStyle(x).opacity === "1")
              .map((x) => x.getBoundingClientRect()).map((x) => [x.left, x.right])""",
            dates,
        )
        assert len(places) >= least
        assert all(a[1] <= b[0] for a, b in itertools.pairwise(places)), places


def test_a_repo_and_back(page: Page, several_repos: str) -> None:
    """The left column stays on Metrics."""
    page.goto(f"{several_repos}/metrics")
    page.locator(".weeks a", has_text="orchard").click()
    expect(page).to_have_url(re.compile(r"/metrics\?repo=orchard$"))
    expect(page.locator(".hd .sw [aria-current]")).to_have_text("Metrics")
    page.locator(".rail a", has_text="lighthouse").click()
    expect(page).to_have_url(re.compile(r"/metrics\?repo=lighthouse$"))
    page.locator(".rail .every").click()
    expect(page).to_have_url(re.compile(r"/metrics$"))
    expect(page.locator(".rail .every")).to_have_attribute("aria-current", "page")


def test_a_change_is_shown(page: Page, tmp_path: Path) -> None:
    store = StoreFile(tmp_path / "shop", "shop")
    store.add("a1", "Something")
    with running(Stores([("shop", store.save())], single=True)) as address:
        page.goto(f"{address}/metrics")
        expect(page.locator("circle + text").last).to_have_text("1")
        store.add("a2", "Something else")
        store.save()
        expect(page.locator("circle + text").last).to_have_text("2")


@pytest.mark.parametrize("width", [320, 390, 1440])
def test_timespan_menu(page: Page, several_repos: str, width: int) -> None:
    """It fits in the window, and Esc or a click outside closes it."""
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(f"{several_repos}/metrics")
    menu = page.locator(".span nav")
    page.locator(".span summary").press("Enter")
    expect(menu).to_be_visible()
    box = menu.bounding_box()
    assert box
    assert box["x"] >= 0
    assert box["x"] + box["width"] <= width
    check_accessibility(page)
    page.keyboard.press("Escape")
    expect(menu).to_be_hidden()
    expect(page.locator(".span summary")).to_be_focused()
    page.locator(".span summary").click()
    page.locator(".times").click()
    expect(menu).to_be_hidden()
    page.locator(".span summary").click()
    menu.get_by_text("1 year").click()
    expect(page).to_have_url(re.compile(r"/metrics\?span=1y$"))
    expect(page.locator(".span summary")).to_contain_text("1 year")
    page.get_by_role("link", name="Flow").click()
    expect(page).to_have_url(re.compile(r"/metrics\?view=flow&span=1y$"))
