"""Tests for the calendar on the Metrics page of ``dcat web`` in a browser."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.browser

_PATHS = ("/metrics?view=activity", "/metrics?view=activity&repo=orchard")


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("path", _PATHS)
def test_accessibility(page: Page, several_repos: str, theme: str, path: str) -> None:
    page.emulate_media(color_scheme="dark" if theme == "dark" else "light")
    page.goto(several_repos + path)
    expect(page.locator(".cal table").first).to_be_visible()
    check_accessibility(page)


@pytest.mark.parametrize("width", [320, 390, 761, 1440])
def test_fits_the_window(page: Page, several_repos: str, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(several_repos + _PATHS[0])
    expect(page.locator(".cal table").first).to_be_visible()
    assert page.evaluate(
        "[document.documentElement, document.querySelector('.mid')]"
        ".every((x) => x.scrollWidth <= x.clientWidth)"
    )
    box = page.locator(".cal td a").first.bounding_box()
    assert box
    assert box["width"] >= 17
    assert abs(box["width"] - box["height"]) < 1


def test_choose_a_day(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _PATHS[1])
    # The first in the page is a Monday, and the first day has the lowest address.
    links = page.locator(".cal td a")
    addresses = [x.get_attribute("href") or "" for x in links.all()]
    day = links.nth(addresses.index(min(addresses)))
    label = (day.get_attribute("title") or "").split(":")[0]
    day.click()
    expect(page).to_have_url(re.compile(r"repo=orchard&view=activity&day=[\d-]+#day$"))
    expect(page.locator("#day h2")).to_contain_text(label)
    expect(page.locator(".cal [aria-current]")).to_have_count(1)
    expect(page.locator("#day [rel=prev]")).to_have_count(0)
    page.locator("#day [rel=next]").click()
    expect(page.locator("#day [rel=prev]")).to_contain_text(label)
    page.locator(".done-at").first.click()
    expect(page).to_have_url(re.compile(r"/i/orchard\?id="))
