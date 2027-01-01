"""Tests for the issue list and the open issue of ``dcat web`` in a browser."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility

if TYPE_CHECKING:
    from playwright.sync_api import Page, Route

pytestmark = pytest.mark.browser

_ORCHARD = "/r/orchard"


def _row(page: Page, title: str) -> None:
    page.locator(".mid .it", has_text=title).first.click()


def _heading(page: Page, title: str) -> None:
    expect(page.locator(".read h1")).to_have_text(title)


def test_open_reload_and_back(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/latest")
    page.goto(several_repos + _ORCHARD)
    page.evaluate("window.same = true")
    _row(page, "Clean the press")
    _heading(page, "Clean the press")
    assert page.evaluate("window.same")  # the page was not loaded again
    expect(page).to_have_title("Clean the press · dogcat")
    expect(page.locator(".it[aria-current]")).to_have_count(1)
    assert page.url.endswith("?open=orchard-pres")
    page.reload()
    _heading(page, "Clean the press")
    page.locator(".aside .lnk", has_text="Wash the press").click()
    _heading(page, "Wash the press")
    page.go_back()
    _heading(page, "Clean the press")
    expect(page.locator(".it[aria-current] b")).to_have_text("Clean the press")


def test_the_last_of_two_quick_clicks(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _ORCHARD)
    held: list[Route] = []
    page.route(re.compile("id=orchard-pres"), held.append)
    _row(page, "Clean the press")
    _row(page, "Harvest the apples")
    _heading(page, "Harvest the apples")
    assert len(held) == 1
    with page.expect_response(re.compile("id=orchard-pres")):
        held[0].continue_()
    page.wait_for_timeout(100)
    _heading(page, "Harvest the apples")


def test_a_click_with_a_key_is_an_ordinary_link(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _ORCHARD)
    before = page.locator(".read h1").inner_text()
    with page.context.expect_page() as opened:
        page.locator(".mid .it", has_text="Clean the press").click(
            modifiers=["ControlOrMeta"]
        )
    expect(opened.value.locator(".read h1")).to_have_text("Clean the press")
    _heading(page, before)


def test_grouping_and_one_line_titles_are_kept(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _ORCHARD)
    _row(page, "Sort by size")
    page.locator(".topview summary").click()
    page.locator(".topview").get_by_label("By priority").check()
    expect(page.locator(".mid h2", has_text="P0 (1)")).to_be_visible()
    expect(page.locator(".it[aria-current] b")).to_have_text("Sort by size")
    row = page.locator(".mid .it", has_text="Clean the press")
    tall = row.bounding_box()
    page.locator(".topview").get_by_label("One line").check()
    page.reload()
    expect(page.locator(".mid h2", has_text="P0 (1)")).to_be_visible()
    short = row.bounding_box()
    assert tall
    assert short
    assert short["height"] < tall["height"]
    page.locator(".topview summary").click()
    expect(page.locator(".topview").get_by_label("One line")).to_be_checked()


def test_arrow_folds_and_title_opens(page: Page, several_repos: str) -> None:
    page.context.add_cookies(
        [{"name": "dcat_list", "value": "epics", "url": several_repos}]
    )
    page.goto(several_repos + _ORCHARD)
    epic = page.locator(".epic")
    below = page.locator(".epic .in .it").first
    expect(below).to_be_hidden()
    epic.locator("summary").click(position={"x": 14, "y": 18})
    expect(below).to_be_visible()
    _heading(page, "Repair the ladder")
    epic.locator("summary b").click()
    _heading(page, "Harvest the apples")
    expect(below).to_be_visible()


def test_closed_issues_load_while_scrolling(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _ORCHARD)
    rows = page.locator("[data-closed] .it")
    expect(rows).to_have_count(15)
    page.locator("[data-closed] summary").click()
    page.locator(".older").scroll_into_view_if_needed()
    expect(rows).not_to_have_count(15)
    links = rows.evaluate_all("(all) => all.map((x) => x.href)")
    assert len(links) == len(set(links))


def test_a_row_in_a_later_batch_is_selected_again(
    page: Page, several_repos: str
) -> None:
    page.goto(f"{several_repos}/closed")
    rows = page.locator(".mid .it")
    first = rows.count()
    page.locator(".older").scroll_into_view_if_needed()
    expect(rows).not_to_have_count(first)
    row = rows.nth(first + 5)
    following = rows.nth(first + 6).locator("b").inner_text()
    title = row.locator("b").inner_text()
    row.click()
    _heading(page, title)
    current = page.locator(".mid .it[aria-current]")
    page.reload()
    expect(current.locator("b")).to_have_text(title)
    expect(current).to_be_in_viewport()
    page.goto(f"{several_repos}/latest")
    page.go_back()
    expect(current.locator("b")).to_have_text(title)
    expect(current).to_be_in_viewport()
    page.keyboard.press("j")
    _heading(page, following)


def test_a_new_filter_starts_with_one_batch(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/closed?k=2")
    rows = page.locator(".mid .it")
    page.locator(".mid .flt").fill("e")
    expect(page).to_have_url(f"{several_repos}/closed?flt=e")
    page.reload()
    filtered = rows.count()
    page.goto(f"{several_repos}/closed?k=2&flt=e")
    assert rows.count() > filtered


def _view(page: Page, name: str) -> None:
    page.locator(".sw a", has_text=name).click()
    expect(page.locator(".sw a[aria-current=page]")).to_have_text(name)


def test_the_views_of_a_repo_keep_the_open_issue(
    page: Page, several_repos: str
) -> None:
    page.goto(several_repos + _ORCHARD)
    page.locator(".mid .flt").fill("e")
    _row(page, "Clean the press")
    _heading(page, "Clean the press")
    current = page.locator(".mid .it[aria-current]")
    for name in ("Board", "Graph", "List"):
        _view(page, name)
        _heading(page, "Clean the press")
        expect(current).to_have_count(1)
        expect(current).to_contain_text("Clean the press")
        expect(current).to_be_in_viewport()
        expect(page.locator(".mid .flt")).to_have_value("e")


def test_the_views_do_not_open_a_closed_issue(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _ORCHARD)
    _row(page, "Clean the press")
    _heading(page, "Clean the press")
    _view(page, "Board")
    _heading(page, "Clean the press")
    page.locator(".unread").click()
    _view(page, "Graph")
    expect(page.locator(".read h1")).to_have_count(0)
    assert "open=" not in page.url


def test_the_views_open_the_issue_of_an_issue_page(
    page: Page, several_repos: str
) -> None:
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    _view(page, "Board")
    _heading(page, "Clean the press")


def test_a_failed_load_leaves_the_button(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _ORCHARD)
    # An answer without rows. The browser logs an error for an aborted request, and the
    # page fixture fails a test for any error in the log.
    page.route(re.compile(r"[?&]k="), lambda route: route.fulfill(body="<p>Broken</p>"))
    rows = page.locator("[data-closed] .it")
    page.locator("[data-closed] summary").click()
    with page.expect_response(re.compile(r"[?&]k=")):
        page.locator(".older").scroll_into_view_if_needed()
    expect(page.locator(".older")).to_have_text("Show 15 more")
    expect(rows).to_have_count(15)
    page.unroute_all()
    page.locator(".older").click()
    expect(rows).not_to_have_count(15)


def test_copying_the_id(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    page.locator(".read .id").click()
    expect(page.get_by_role("status")).to_have_text("Copied orchard-pres")
    page.locator(".top input[type=search]").focus()
    page.keyboard.press("ControlOrMeta+v")
    expect(page.locator(".top input[type=search]")).to_have_value("orchard-pres")


def test_the_repo_in_the_id_opens_the_same_view(page: Page, several_repos: str) -> None:
    """From a list, a board and a graph, also for an issue that was clicked there."""
    link = page.locator(".read .sub a")
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    link.click()
    expect(page).to_have_url(f"{several_repos}/r/orchard")
    page.goto(several_repos)
    page.locator('.cards .it[href*="orchard-pres"]').first.click()
    expect(link).to_have_text("orchard")
    link.click()
    expect(page).to_have_url(f"{several_repos}/board?repo=orchard")
    page.goto(f"{several_repos}/graph?repo=orchard&open=orchard-pres")
    link.click()
    expect(page).to_have_url(f"{several_repos}/graph?repo=orchard")


def test_comments_fold_and_turn(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    first = page.locator(".cm .more").first
    first.click()
    expect(first).to_have_text("Show less")
    page.locator(".read .every").click()
    expect(page.locator(".read .every")).to_have_text("Show less")
    expect(page.locator(".cut:not(.all)")).to_have_count(0)
    page.get_by_role("button", name="Newest first").click()
    expect(page.locator(".cm").first).to_contain_text("Rinsed twice.")
    page.reload()
    expect(page.locator(".cm").first).to_contain_text("Rinsed twice.")


def test_printing_gives_only_the_issue(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    page.emulate_media(media="print")
    expect(page.locator(".read h1")).to_be_visible()
    for part in (".top", ".rail", ".mid"):
        expect(page.locator(part)).to_be_hidden()
    date = page.evaluate(
        "getComputedStyle(document.querySelector('.state time'), '::after').content"
    )
    assert re.search(r"\d{4}-\d\d-\d\d", date) or "attr(title)" in date


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_accessibility(page: Page, several_repos: str, scheme: str) -> None:
    page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    check_accessibility(page)


def test_closed_issues_on_latest(page: Page, several_repos: str) -> None:
    """The button shows them, keeps the focus, and the browser remembers the choice."""
    page.goto(f"{several_repos}/latest")
    crates = page.locator(".mid .it", has_text="Fill crate")
    button = page.locator(".shut-too")
    expect(button).to_have_text("Show closed")
    expect(crates).to_have_count(0)
    button.click()
    expect(button).to_have_text("Hide closed")
    expect(button).to_be_focused()
    expect(crates).not_to_have_count(0)
    page.reload()
    expect(button).to_have_text("Hide closed")
    button.click()
    expect(crates).to_have_count(0)
    page.locator(".mid .flt").fill("crate 199")
    expect(page.locator(".nohit")).to_be_visible()
    button.click()
    expect(crates).to_have_count(1)
    expect(page.locator(".nohit")).to_be_hidden()
