"""Tests for Flow, a view of the metrics of ``dcat web``, in a browser."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from test_web_flow import add_through
from web_test_helpers import StoreFile, running

from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from playwright.sync_api import Page

pytestmark = pytest.mark.browser


@pytest.fixture(scope="module")
def address(tmp_path_factory: pytest.TempPathFactory) -> Generator[str]:
    base = tmp_path_factory.mktemp("flow")
    sources: list[tuple[str, Path]] = []
    for name in ("shop", "warehouse_with_a_long_name"):
        store = StoreFile(base / name, name)
        for n in range(6):
            steps = [("in_progress", n + 0.1), ("in_review", 0.2)]
            add_through(store, f"i{n}{'x' * 5 * n}", ("open", 2), *steps)
        sources.append((name, store.save()))
    with running(Stores(sources)) as found:
        yield found


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("more", ["", "&repo=shop"])
def test_accessibility(page: Page, address: str, theme: str, more: str) -> None:
    page.emulate_media(color_scheme="dark" if theme == "dark" else "light")
    page.goto(f"{address}/metrics?view=flow{more}")
    expect(page.locator(".stages section")).to_have_count(3)
    check_accessibility(page)


@pytest.mark.parametrize("width", [320, 390, 761, 1440])
def test_fits_the_window(page: Page, address: str, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 900})
    for more in ("", "&repo=shop"):
        page.goto(f"{address}/metrics?view=flow{more}")
        expect(page.locator(".stages section")).to_have_count(3)
        assert page.evaluate(
            "[document.documentElement, document.querySelector('.mid')]"
            ".every((x) => x.scrollWidth <= x.clientWidth)"
        )


def test_an_issue_opens(page: Page, address: str) -> None:
    page.goto(f"{address}/metrics?view=flow&repo=shop")
    page.locator(".long").first.click()
    expect(page).to_have_url(re.compile(r"/i/shop\?id=shop-i5x+$"))
    expect(page.locator(".read h1")).to_contain_text("Title i5")
