"""Tests for the filter field of ``dcat web`` in a browser."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from web_test_helpers import StoreFile, running, show_closed

from dogcat.models import Issue, Status
from dogcat.storage import JSONLStorage
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Locator, Page, Route

pytestmark = pytest.mark.browser

_LIST = "/r/orchard"
_BOARD = "/board?repo=orchard"


def _field(page: Page) -> Locator:
    return page.locator(".mid .flt")


def _rows(page: Page) -> Locator:
    """Return the rows that match; those in a folded column are included."""
    return page.locator(".mid .it:not([hidden])")


def _headings(page: Page) -> list[str]:
    texts = page.locator(".mid :is(.grp > h2, .grp > summary, .col h2)")
    return [" ".join(text.split()) for text in texts.all_text_contents()]


def test_counts_and_folds(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _LIST)
    before = _headings(page)
    closed = page.locator("[data-closed]")
    expect(closed).not_to_have_attribute("open", "")
    _field(page).press_sequentially("press")
    expect(_rows(page)).to_have_count(2)
    expect(closed).to_be_hidden()
    assert "Ready (2)" in _headings(page)
    _field(page).fill("prune")
    expect(_rows(page)).to_have_count(7)
    expect(closed).to_have_attribute("open", "")
    expect(closed.locator("summary")).to_have_text("Closed (7)")
    _field(page).fill("")
    expect(closed.locator("summary")).to_have_text("Closed (247)")
    expect(closed).not_to_have_attribute("open", "")
    assert _headings(page) == before
    assert "flt" not in page.url


def test_board_counts(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    before = _headings(page)
    _field(page).fill("crate")
    expect(page.locator("[data-col=closed] h2")).to_contain_text("(240)")
    expect(page.locator("[data-col=ready] h2")).to_contain_text("(1)")
    expect(page.locator("[data-col=review] h2")).to_contain_text("(1)")
    _field(page).fill("")
    expect(page.locator("[data-col=closed] h2")).to_contain_text("(247)")
    assert _headings(page) == before


def test_the_markdown_link_follows_the_text(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/ready?type=bug&flt=lamp")
    link = page.get_by_role("link", name="Markdown version")
    expect(link).to_have_attribute("href", "/ready.md?type=bug&flt=lamp")
    _field(page).fill("clean & press")
    expect(link).to_have_attribute("href", "/ready.md?type=bug&flt=clean+%26+press")
    _field(page).fill("")
    expect(link).to_have_attribute("href", "/ready.md?type=bug")


@pytest.mark.parametrize("path", [_LIST, _BOARD, "/"])
def test_a_closed_issue_that_is_not_loaded(
    page: Page, several_repos: str, path: str
) -> None:
    page.goto(several_repos + path)
    title = page.locator(".mid .it b", has_text="Fill crate 199")
    expect(title).to_have_count(0)
    _field(page).fill("crate 199")
    expect(title).to_be_visible()
    expect(_rows(page)).to_have_count(1)
    expect(page.locator(".nohit")).to_be_hidden()


@pytest.mark.parametrize("path", ["/latest", "/closed"])
def test_latest_and_closed(page: Page, several_repos: str, path: str) -> None:
    show_closed(page, several_repos)
    page.goto(several_repos + path)
    before = _headings(page)
    title = page.locator(".mid .it b", has_text="Fill crate 199")
    expect(title).to_have_count(0)
    _field(page).fill("crate 199")
    expect(title).to_be_visible()
    expect(_rows(page)).to_have_count(1)
    expect(page.locator(".mid .grp h2 small")).to_have_text(
        "1 closed" if path == "/closed" else "1 created"
    )
    page.reload()
    expect(_field(page)).to_have_value("crate 199")
    expect(_rows(page)).to_have_count(1)
    _field(page).fill("zebra")
    expect(page.locator(".nohit")).to_be_visible()
    expect(_rows(page)).to_have_count(0)
    _field(page).fill("")
    expect(page.locator(".nohit")).to_be_hidden()
    expect(page.locator(".mid .grp h2")).to_have_count(len(before))
    assert _headings(page) == before
    assert "flt" not in page.url


def test_more_matches_load_on_closed(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/closed")
    _field(page).fill("fill crate")
    expect(page.locator(".limit")).to_have_text("100 of 240")
    page.locator(".older").scroll_into_view_if_needed()
    expect(page.locator(".limit")).to_have_text("200 of 240")
    expect(_rows(page)).to_have_count(200)


def test_no_match_only_after_the_answer(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _LIST)
    held: list[Route] = []
    page.route(re.compile("flt="), held.append)
    _field(page).fill("zebra")
    expect(_rows(page)).to_have_count(0)
    page.wait_for_timeout(300)
    expect(page.locator(".nohit")).to_be_hidden()
    assert len(held) == 1
    held[0].continue_()
    expect(page.locator(".nohit")).to_be_visible()


def test_the_last_of_two_quick_texts(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _LIST)
    held: list[Route] = []
    first = re.compile(r"flt=crate\+1(&|$)")
    page.route(first, held.append)
    _field(page).fill("crate 1")
    page.wait_for_timeout(300)
    assert len(held) == 1
    _field(page).fill("crate 199")
    expect(_rows(page)).to_have_count(1)
    with page.expect_response(first):
        held[0].continue_()
    page.wait_for_timeout(100)
    expect(_rows(page)).to_have_count(1)
    expect(page.locator("[data-closed] summary")).to_have_text("Closed (1)")


def test_more_closed_matches_load(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _LIST)
    _field(page).fill("fill crate")
    closed = page.locator("[data-closed] summary")
    expect(closed).to_have_text("Closed (240)")
    page.locator(".older").scroll_into_view_if_needed()
    expect(page.locator("[data-closed] .it")).not_to_have_count(15)
    expect(closed).to_have_text("Closed (240)")


def test_reload_back_and_switching(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _LIST)
    _field(page).fill("press")
    expect(_rows(page)).to_have_count(2)
    page.locator(".mid .it", has_text="Wash the press").click()
    expect(page.locator(".read h1")).to_have_text("Wash the press")
    page.reload()
    expect(_field(page)).to_have_value("press")
    expect(_rows(page)).to_have_count(2)
    expect(page.locator(".read h1")).to_have_text("Wash the press")
    page.locator(".sw a", has_text="Board").click()
    expect(page.locator(".panes.board")).to_be_visible()
    expect(_field(page)).to_have_value("press")
    expect(_rows(page)).to_have_count(2)
    page.go_back()
    expect(page.locator(".panes.list")).to_be_visible()
    expect(_field(page)).to_have_value("press")
    expect(_rows(page)).to_have_count(2)


def test_board_and_ready_keep_the_text(page: Page, several_repos: str) -> None:
    page.goto(several_repos)
    _field(page).fill("lamp")
    page.locator(".top nav a", has_text="Ready").click()
    expect(page.locator(".panes.list")).to_be_visible()
    expect(_field(page)).to_have_value("lamp")
    expect(_rows(page)).to_have_count(1)
    _field(page).fill("")
    page.locator(".top nav a", has_text="Board").click()
    expect(page.locator(".panes.board")).to_be_visible()
    expect(_field(page)).to_have_value("")


@pytest.mark.parametrize("name", ["bug", "P3", "wood", "task"])
def test_filters_of_a_single_repo(page: Page, single_repo: str, name: str) -> None:
    page.goto(f"{single_repo}/issues")
    _field(page).fill("e")
    link = page.locator(".rail a").filter(has=page.get_by_text(name, exact=True))
    count = int(link.locator("span").last.inner_text())
    link.click()
    chosen = page.locator(".rail a[aria-current] span").first
    expect(chosen).to_have_text(name)
    expect(_field(page)).to_have_value("e")
    _field(page).fill("")
    rows = page.locator(".mid .grp:not([data-closed]) .it:not([hidden])")
    expect(rows).to_have_count(count)
    page.locator(".top nav a", has_text="Board").click()
    expect(page.locator(".panes.board")).to_be_visible()
    expect(chosen).to_have_text(name)
    expect(page.locator(".col:not([data-col=closed]) .it")).to_have_count(count)


def test_the_column_has_repos_or_filters(page: Page, several_repos: str) -> None:
    page.goto(several_repos)
    rail = page.locator(".rail")
    repo, bug = rail.locator("details a").first, rail.get_by_text("bug", exact=True)
    expect(repo).to_be_visible()
    expect(bug).to_be_hidden()
    rail.get_by_role("button", name="Filters").click()
    expect(repo).to_be_hidden()
    check_accessibility(page)
    bug.click()
    half = rail.get_by_role("button", name="bug")
    expect(half).to_have_attribute("aria-pressed", "true")
    expect(repo).to_be_hidden()  # remembered
    rail.get_by_role("button", name="Repos").click()
    expect(repo).to_be_visible()
    expect(page).to_have_url(re.compile("type=bug"))
    repo.click()
    expect(page).not_to_have_url(re.compile("type=bug"))
    expect(rail.get_by_role("button", name="Filters")).to_be_enabled()


def test_filters_of_several_repos_in_a_narrow_window(
    page: Page, several_repos: str
) -> None:
    page.set_viewport_size({"width": 1000, "height": 900})
    page.goto(several_repos)
    menu = page.locator(".mid .fm")
    menu.locator("summary").click()
    menu.get_by_text("bug", exact=True).click()
    expect(menu.locator("summary")).to_have_text("bug")
    page.locator(".drawer").click()
    expect(page.locator(".rail details a").first).to_be_visible()
    expect(page.locator(".halves")).to_be_hidden()


def test_filters_menu_in_a_narrow_window(page: Page, single_repo: str) -> None:
    page.set_viewport_size({"width": 1000, "height": 900})
    page.goto(f"{single_repo}/issues")
    menu = page.locator(".mid .fm")
    expect(menu.locator("summary")).to_have_text("Filters")
    menu.locator("summary").click()
    menu.get_by_text("bug", exact=True).click()
    expect(menu.locator("summary")).to_have_text("bug")
    expect(page.locator(".mid h2", has_text="Ready (1)")).to_be_visible()


def test_grouping_while_filtering(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _LIST)
    _field(page).fill("press")
    expect(_rows(page)).to_have_count(2)
    page.locator(".topview summary").click()
    page.locator(".topview").get_by_label("By priority").check()
    expect(page.locator(".mid h2", has_text="P0 (1)")).to_be_visible()
    expect(_rows(page)).to_have_count(2)
    expect(_field(page)).to_have_value("press")


def test_keys_skip_hidden_rows(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _LIST)
    _field(page).fill("press")
    expect(_rows(page)).to_have_count(2)
    page.keyboard.press("j")  # typed in the field
    expect(_field(page)).to_have_value("pressj")
    page.keyboard.press("Backspace")
    expect(_rows(page)).to_have_count(2)
    page.locator(".mid .it", has_text="Clean the press").click()
    expect(page.locator(".read h1")).to_have_text("Clean the press")
    page.keyboard.press("j")
    expect(page.locator(".read h1")).to_have_text("Wash the press")
    page.keyboard.press("k")
    expect(page.locator(".read h1")).to_have_text("Clean the press")


@pytest.mark.parametrize("path", ["/issues", "/"])
def test_accessibility(page: Page, single_repo: str, path: str) -> None:
    page.goto(f"{single_repo}{path}?type=bug&flt=press")
    check_accessibility(page)


@pytest.mark.parametrize("path", ["/r/farm", "/board?repo=farm"])
def test_a_change_by_an_agent(page: Page, tmp_path: Path, path: str) -> None:
    farm = StoreFile(tmp_path, "farm")
    farm.add("gate", "Mend the gate")
    farm.add("barn", "Paint the barn")
    for number in range(40):
        title = f"Close gate {number}"
        farm.add(f"c{number:02}", title, status=Status.CLOSED, days=5 + number)
    folder = farm.save()
    with running(Stores([("farm", folder)])) as address:
        page.goto(address + path)
        _field(page).press_sequentially("gate")
        closed = page.locator("[data-hits] > :is(h2, summary)")
        expect(closed).to_contain_text("(40)")
        page.evaluate("document.querySelector('.flt').setSelectionRange(1, 2)")
        store = JSONLStorage(str(folder / "issues.jsonl"))
        store.create(Issue(id="oil", title="Oil the gate", namespace="farm"))
        store.create(Issue(id="roof", title="Fix the roof", namespace="farm"))
        roof = page.locator(".mid .it", has_text="Fix the roof")
        expect(roof).to_have_count(1)
        expect(roof).to_be_hidden()
        expect(page.locator(".mid .it", has_text="Oil the gate")).to_be_visible()
        assert any("Ready" in x and "(2)" in x for x in _headings(page))
        expect(closed).to_contain_text("(40)")
        expect(_field(page)).to_be_focused()
        expect(_field(page)).to_have_value("gate")
        selection = _field(page).evaluate("(x) => [x.selectionStart, x.selectionEnd]")
        assert selection == [1, 2]
        _field(page).fill("")
        expect(roof).to_be_visible()
        assert any("Ready" in x and "(4)" in x for x in _headings(page))
        page.goto("about:blank")  # before the server stops
