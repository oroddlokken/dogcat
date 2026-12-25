"""Tests for Open work on the Metrics page of ``dcat web`` in a browser."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility

if TYPE_CHECKING:
    from playwright.sync_api import Page

pytestmark = pytest.mark.browser

_PATHS = ("/metrics?view=open", "/metrics?view=open&repo=orchard")


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("path", _PATHS)
def test_accessibility(page: Page, several_repos: str, theme: str, path: str) -> None:
    page.emulate_media(color_scheme="dark" if theme == "dark" else "light")
    page.goto(several_repos + path)
    expect(page.locator(".ow-row").first).to_be_visible()
    check_accessibility(page)


@pytest.mark.parametrize("width", [320, 390, 761, 1440])
def test_fits_the_window(page: Page, several_repos: str, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 900})
    for path in _PATHS:
        page.goto(several_repos + path)
        expect(page.locator(".ow-row").first).to_be_visible()
        assert page.evaluate(
            "[document.documentElement, document.querySelector('.mid')]"
            ".every((x) => x.scrollWidth <= x.clientWidth)"
        )


def test_a_row_opens_its_issue(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/metrics?view=open&repo=orchard")
    page.locator(".ow-row", has_text="Repair the ladder").first.click()
    expect(page).to_have_url(re.compile(r"/i/orchard\?id=orchard-ladr$"))
    expect(page.locator(".read h1")).to_have_text("Repair the ladder")
