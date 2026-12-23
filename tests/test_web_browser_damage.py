"""Tests for the warnings about damaged stores of ``dcat web`` in a browser."""

from __future__ import annotations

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


def test_repaired_file(page: Page, tmp_path: Path) -> None:
    store = StoreFile(tmp_path, "cellar")
    store.add("jars", "Count the jars")
    path = store.save("<<<<<<< HEAD", "=======")
    with running(Stores([("cellar", path)])) as address:
        page.goto(f"{address}/r/cellar")
        warnings = page.locator(".dmgs, .dmg, .rail .mk")
        expect(warnings).to_have_count(3)
        for warning in warnings.all():
            expect(warning).to_be_visible()
        store.save()
        page.reload()
        expect(page.locator(".dmg, .rail .mk")).to_have_count(0)
        expect(page.locator(".dmgs")).to_be_hidden()
        expect(page.locator(".mid .it")).to_have_count(1)


def test_the_warning_leads_to_the_repo(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/latest")
    page.locator(".dmgs a").click()
    expect(page.locator(".dmg")).to_contain_text("merge conflict markers")


def test_repos_tab_on_a_phone(page: Page, several_repos: str) -> None:
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(several_repos)
    expect(page.locator(".tab-repos .mk")).to_be_visible()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_accessibility(page: Page, tmp_path: Path, scheme: str) -> None:
    lines = StoreFile(tmp_path / "a", "cellar")
    lines.add("jars", "Count the jars")
    (tmp_path / "issues.jsonl").write_text("one\n")
    stores = Stores([("cellar", lines.save("=======")), ("attic", tmp_path)])
    page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
    with running(stores) as address:
        for path in ("/r/cellar", "/r/attic"):
            page.goto(address + path)
            check_accessibility(page)
