"""Tests for search, Latest and Closed of ``dcat web`` in a browser."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from web_test_helpers import StoreFile, running, show_closed

from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from playwright.sync_api import Page

pytestmark = pytest.mark.browser


@pytest.fixture(scope="module")
def farm(tmp_path_factory: pytest.TempPathFactory) -> Generator[str]:
    """Return the address of a repo with more matches than a page shows."""
    folder: Path = tmp_path_factory.mktemp("farm")
    store = StoreFile(folder, "farm")
    for number in range(120):
        store.add(f"t{number}", f"Paint barn {number}", days=number / 10)
        store.add(f"x{number}", f"Fence {number}", notes="At the barn", days=number)
    with running(Stores([("farm", store.save())])) as address:
        yield address


def test_checkboxes(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/search?q=crate+7")
    rows = page.locator(".mid .it")
    expect(rows).to_have_count(0)
    closed = page.get_by_label(re.compile("^Closed"))
    closed.focus()
    page.keyboard.press("Space")
    expect(rows).not_to_have_count(0)
    expect(closed).to_be_checked()
    expect(closed).to_be_focused()
    expect(page.locator(".read h1")).to_contain_text("Fill crate")
    assert "inc=closed" in page.url
    page.reload()
    expect(closed).to_be_checked()
    page.goto(f"{several_repos}/search?q=crate+8")  # the cookie
    expect(closed).to_be_checked()
    closed.uncheck()
    expect(rows).to_have_count(0)


def test_show_more_matches_in_the_title(page: Page, farm: str) -> None:
    page.goto(f"{farm}/search?q=barn")
    title, text = page.locator(".grp").nth(0), page.locator(".grp").nth(1)
    more = title.locator(".older")
    more.scroll_into_view_if_needed()
    expect(more).to_have_text("Show 50 more")
    expect(title.locator(".it")).to_have_count(50)  # it does not load by itself
    more.focus()
    page.keyboard.press("Enter")
    expect(title.locator(".it")).to_have_count(100)
    expect(more).to_have_text("Show 20 more")
    expect(more).to_be_focused()
    page.keyboard.press("Enter")
    expect(title.locator(".it")).to_have_count(120)
    expect(title.locator(".it").nth(100)).to_be_focused()
    expect(title.locator("h2")).to_have_text("In the title (120)")
    expect(text.locator(".it")).to_have_count(50)
    text.locator(".older").scroll_into_view_if_needed()
    expect(text.locator(".it")).not_to_have_count(50)
    expect(title.locator(".it")).to_have_count(120)


def test_back_to_the_results(page: Page, several_repos: str) -> None:
    page.goto(several_repos)
    page.locator(".top input[type=search]").fill("press")
    page.keyboard.press("Enter")
    page.locator(".mid .it", has_text="Wash the press").click()
    expect(page.locator(".read h1")).to_have_text("Wash the press")
    page.locator(".aside .lnk").first.click()
    expect(page.locator(".read h1")).to_have_text("Clean the press")
    page.go_back()
    expect(page.locator(".mid h1")).to_have_text("Search")
    expect(page.locator(".read h1")).to_have_text("Wash the press")
    expect(page.locator(".top input[type=search]")).to_have_value("press")


@pytest.mark.parametrize("path", ["/latest", "/closed"])
def test_long_lists_load_while_scrolling(
    page: Page, several_repos: str, path: str
) -> None:
    show_closed(page, several_repos)
    page.goto(several_repos + path)
    rows = page.locator(".mid .it")
    before = rows.count()
    rows.nth(3).click()
    page.locator(".older").scroll_into_view_if_needed()
    expect(rows).not_to_have_count(before)
    links = rows.evaluate_all("(all) => all.map((x) => x.href)")
    assert len(links) == len(set(links))
    expect(page.locator(".it[aria-current]")).to_have_count(1)
    expect(rows.nth(3)).to_have_attribute("aria-current", "true")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("path", ["/latest", "/ready", "/closed", "/search?q=the"])
def test_accessibility(page: Page, several_repos: str, scheme: str, path: str) -> None:
    page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
    page.goto(several_repos + path)
    check_accessibility(page)
