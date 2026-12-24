"""Tests for issues in two repos in ``dcat web`` in a browser."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from web_test_helpers import StoreFile, running

from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from playwright.sync_api import Page

pytestmark = pytest.mark.browser

_TITLE = "Fix the oven"


@pytest.fixture
def town(tmp_path: Path) -> Generator[str]:
    """Return the address of two repos with the same work, and seven references."""
    bakery = StoreFile(tmp_path / "bakery", "bakery")
    bakery.add("aaa1", _TITLE)
    shop = StoreFile(tmp_path / "shop", "shop")
    shop.add("bbb2", _TITLE, external_ref="bakery-aaa1")
    for number in range(7):
        shop.add(f"n{number}xx", f"Step {number}", external_ref="bakery-aaa1")
    stores = Stores([("bakery", bakery.save()), ("shop", shop.save())])
    with running(stores) as address:
        yield address


@pytest.mark.parametrize("path", ["/", "/ready", "/latest", "/search?q=oven"])
def test_one_row_or_two(page: Page, town: str, path: str) -> None:
    page.goto(town + path)
    rows = page.locator(".mid .it", has_text=_TITLE)
    expect(rows).to_have_count(1)
    expect(rows.locator(".rn")).to_have_text(["bakery-aaa1", "shop-bbb2"])
    menu = page.locator(".topview")
    menu.locator("summary").click()
    menu.get_by_label("Two rows").check()
    expect(rows).to_have_count(2)
    expect(menu.get_by_label("Two rows")).to_be_focused()
    page.reload()
    expect(rows).to_have_count(2)


def test_the_title_is_beside_the_words_when_it_fits(page: Page, town: str) -> None:
    page.goto(f"{town}/i/shop?id=shop-bbb2")
    line = page.locator(".also")
    expect(line.locator("p")).to_have_text("External references")
    expect(line.locator("a").first).to_have_text(f"bakery-aaa1 {_TITLE}")

    def tops() -> list[float]:
        boxes = [line.locator(x).first.bounding_box() for x in ("p", "a")]
        return [box["y"] for box in boxes if box]

    words, title = tops()
    assert abs(words - title) < 5
    page.locator(".also a").first.evaluate("x => x.append(' and the door'.repeat(30))")
    words, title = tops()
    assert title > words + 15


def test_line_below_the_title(page: Page, town: str) -> None:
    page.goto(f"{town}/i/bakery?id=bakery-aaa1")
    line = page.locator(".also")
    expect(line.locator("a:visible")).to_have_count(5)
    line.get_by_text("3 more").click()
    expect(line.locator("a:visible")).to_have_count(8)
    check_accessibility(page)
    line.get_by_text("shop-n6xx").click()
    expect(page.locator(".read h1")).to_have_text("Step 6")
    expect(page).to_have_url(re.compile("/i/shop"))
