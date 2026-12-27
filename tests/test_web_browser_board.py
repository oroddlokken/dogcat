"""Tests for the board of ``dcat web`` in a browser."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from web_test_helpers import StoreFile, running

from dogcat.models import IssueType, Status
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Page, Route

pytestmark = pytest.mark.browser

_BOARD = "/board?repo=orchard"
_CHOICE = "Second click hides the issue"


def _close_with_a_click(page: Page) -> None:
    page.locator(".topview summary").click()
    page.locator(".topview").get_by_label(_CHOICE).check()
    page.keyboard.press("Escape")


def _card(page: Page, title: str) -> None:
    page.locator(".cards .it", has_text=title).first.click()
    expect(page.locator(".read h1")).to_have_text(title)


def test_folds_are_remembered(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    parked = page.locator("[data-col=parked] .it").first
    ready = page.locator("[data-col=ready] .it").first
    expect(parked).to_be_hidden()
    page.locator("[data-col=parked] h2 button").click()
    page.locator("[data-col=ready] h2 button").click()
    for _ in range(2):
        expect(parked).to_be_visible()
        expect(ready).to_be_hidden()
        button = page.locator("[data-col=ready] h2 button")
        expect(button).to_have_attribute("aria-expanded", "false")
        page.reload()


def test_deferred_is_open_when_it_is_alone(page: Page, tmp_path: Path) -> None:
    alone = StoreFile(tmp_path / "alone", "alone")
    alone.add("wait", "Wait for spring", status=Status.DEFERRED)
    alone.add("done", "Buy a rake", status=Status.CLOSED)
    more = StoreFile(tmp_path / "more", "more")
    more.add("wait", "Wait for summer", status=Status.DEFERRED)
    more.add("work", "Rake the leaves")
    stores = Stores([("alone", alone.save()), ("more", more.save())])
    parked = page.locator("[data-col=parked] .it")
    button = page.locator("[data-col=parked] h2 button")
    with running(stores) as address:
        page.goto(f"{address}/board?repo=more")
        expect(parked).to_be_hidden()
        folds = '{"parked":true,"closed":true}'
        page.evaluate("(x) => localStorage.setItem('dcat_cols', x)", folds)
        page.goto(f"{address}/board?repo=alone")
        expect(parked).to_be_visible()
        expect(button).to_have_attribute("aria-expanded", "true")
        expect(page.locator("[data-col=closed] .it")).to_be_hidden()
        button.click()
        expect(parked).to_be_hidden()
        assert page.evaluate("localStorage.getItem('dcat_cols')") == folds
        page.reload()
        expect(parked).to_be_visible()


def test_the_display_menu_covers_close(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    page.locator("[data-col=ready] .it").first.click()
    expect(page.locator(".unread")).to_be_visible()
    box = page.locator(".unread").bounding_box()
    assert box
    middle = [box["x"] + box["width"] / 2, box["y"] + box["height"] / 2]
    on_top = (
        "([x, y]) => document.elementFromPoint(x, y)"
        ".closest('.unread, .topview')?.className"
    )
    assert page.evaluate(on_top, middle) == "unread"
    page.locator(".topview summary").click()
    assert page.evaluate(on_top, middle) == "view topview"


@pytest.mark.parametrize("way", ["escape", "button", "between", "card"])
def test_open_and_close(page: Page, several_repos: str, way: str) -> None:
    page.goto(several_repos + _BOARD)
    if way == "card":
        _close_with_a_click(page)
    expect(page.locator(".read")).to_be_hidden()
    _card(page, "Clean the press")
    assert page.url.endswith("&open=orchard-pres")
    page.reload()
    expect(page.locator(".read h1")).to_have_text("Clean the press")
    if way == "escape":
        page.keyboard.press("Escape")
    elif way == "button":
        page.get_by_role("button", name="Close", exact=True).click()
    elif way == "card":
        page.locator(".it[aria-current]").click()
    else:
        page.locator(".mid header").click(position={"x": 200, "y": 5})
    expect(page.locator(".read")).to_be_hidden()
    assert page.url == several_repos + _BOARD
    expect(page).to_have_title("orchard board · dogcat")
    expect(page.locator(".it:focus b")).to_have_text("Clean the press")
    expect(page.locator(".it[aria-current]")).to_have_count(0)


def test_a_click_on_the_open_card_does_nothing_by_default(
    page: Page, several_repos: str
) -> None:
    page.goto(several_repos + _BOARD)
    choice = page.locator(".topview").get_by_label(_CHOICE)
    page.locator(".topview summary").click()
    expect(choice).not_to_be_checked()
    page.keyboard.press("Escape")
    _card(page, "Clean the press")
    address = page.url
    page.locator(".it[aria-current]").click()
    page.wait_for_timeout(200)
    expect(page.locator(".read h1")).to_have_text("Clean the press")
    expect(page.locator(".it[aria-current]")).to_have_count(1)
    assert page.url == address


def test_closing_with_a_click_is_remembered(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    _close_with_a_click(page)
    page.reload()
    page.locator(".topview summary").click()
    choice = page.locator(".topview").get_by_label(_CHOICE)
    expect(choice).to_be_checked()
    choice.uncheck()
    page.reload()
    page.locator(".topview summary").click()
    expect(choice).not_to_be_checked()


def test_a_click_while_the_issue_loads_cancels_it(
    page: Page, several_repos: str
) -> None:
    waiting: list[Route] = []
    page.goto(several_repos + _BOARD)
    _close_with_a_click(page)
    page.route("**/i/orchard?*", waiting.append)
    card = page.locator(".cards .it", has_text="Clean the press").first
    with page.expect_request("**/i/orchard?*"):
        card.click()
    expect(card).to_have_attribute("aria-current", "true")
    card.click()
    expect(page.locator(".it[aria-current]")).to_have_count(0)
    with page.expect_response("**/i/orchard?*") as answer:
        waiting[0].continue_()
    answer.value.finished()
    expect(page.locator(".read")).to_be_hidden()
    assert page.url == several_repos + _BOARD
    assert len(waiting) == 1


def test_a_double_click_is_one_click(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    _close_with_a_click(page)
    card = page.locator(".cards .it", has_text="Clean the press").first
    card.dblclick()
    expect(page.locator(".read h1")).to_have_text("Clean the press")
    card.dblclick()
    expect(page.locator(".read")).to_be_hidden()
    expect(page.locator(".it[aria-current]")).to_have_count(0)


def test_escape_closes_a_menu_first(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    _card(page, "Clean the press")
    page.locator(".topview summary").click()
    page.keyboard.press("Escape")
    expect(page.locator(".topview")).not_to_have_attribute("open", "")
    expect(page.locator(".read h1")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator(".read")).to_be_hidden()


def test_a_link_in_the_issue_and_back(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    page.evaluate("window.same = true")
    _card(page, "Clean the press")
    page.locator(".aside .lnk", has_text="Wash the press").click()
    expect(page.locator(".read h1")).to_have_text("Wash the press")
    expect(page.locator(".it[aria-current] b")).to_have_text("Wash the press")
    page.go_back()
    expect(page.locator(".read h1")).to_have_text("Clean the press")
    expect(page.locator(".it[aria-current] b")).to_have_text("Clean the press")
    page.go_forward()
    expect(page.locator(".read h1")).to_have_text("Wash the press")
    assert page.evaluate("window.same")


def test_an_id_that_two_repos_have(page: Page, tmp_path: Path) -> None:
    """The address names the repo, and the other scripts do not escape its slash."""
    folders: list[tuple[str, Path]] = []
    for name in ("one", "git/two"):
        store = StoreFile(tmp_path / name, "shop")
        store.add("same", f"Same in {name}", description="See shop-next.")
        store.add("next", f"Next in {name}")
        store.link("shop-same", "shop-next")
        folders.append((name, store.save()))
    heading = page.locator(".read h1")
    with running(Stores(folders)) as address:
        page.goto(f"{address}/board?repo=git/two")
        _card(page, "Same in git/two")
        expect(heading).to_have_text("Same in git/two")
        assert page.url.endswith("/board?repo=git/two&open=git/two/shop-same")
        page.locator(".aside .lnk", has_text="Next in").click()
        expect(heading).to_have_text("Next in git/two")
        page.go_back()
        expect(heading).to_have_text("Same in git/two")
        expect(page.locator(".it[aria-current] b")).to_have_text("Same in git/two")
        page.locator(".mid .flt").fill("same")
        expect(page).to_have_url(
            f"{address}/board?repo=git/two&open=git/two/shop-same&flt=same"
        )
        page.locator(".sw a", has_text="List").click()
        expect(page.locator(".panes.list")).to_be_visible()
        expect(heading).to_have_text("Same in git/two")
        assert "open=git/two/shop-same" in page.url


@pytest.mark.parametrize("width", [1700, 1440, 1000])
def test_columns_keep_their_widths(page: Page, several_repos: str, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(several_repos + _BOARD)
    measure = "(all) => all.map((x) => Math.round(x.getBoundingClientRect().width))"
    before = page.locator(".col").evaluate_all(measure)
    _card(page, "Clean the press")
    assert page.locator(".col").evaluate_all(measure) == before


# The cards with a part outside their edge.
_TOO_WIDE = """() => [...document.querySelectorAll(".col .it")]
  .filter((card) => card.checkVisibility())
  .filter((card) => {
    const edge = card.getBoundingClientRect();
    return [...card.querySelectorAll("b, small, .iid, .rn, .ln, .cc")]
      .map((x) => x.getBoundingClientRect())
      .some((x) => x.width && (x.left < edge.left || x.right > edge.right));
  })
  .map((card) => card.innerText)"""


@pytest.mark.parametrize("path", ["/", "/board?repo=nursery"])
@pytest.mark.parametrize("width", [1440, 1000])
def test_cards_stay_inside_their_edge(
    page: Page, tmp_path: Path, width: int, path: str
) -> None:
    """With normal and with one-line titles, also with long labels and epics."""
    store = StoreFile(tmp_path / "nursery", "nursery")
    epic = store.add(
        "epic",
        "Move the whole nursery to the field behind the old barn",
        issue_type=IssueType.EPIC,
    )
    states = [Status.OPEN, Status.IN_PROGRESS, Status.IN_REVIEW, Status.CLOSED]
    for number, state in enumerate(states * 2):
        store.add(
            f"job{number}",
            "Repair the greenhouse door before the frost comes",
            status=state,
            parent=epic if number % 2 else None,
            labels=["greenhouse-maintenance"],
            issue_type=IssueType.FEATURE,
        )
    page.set_viewport_size({"width": width, "height": 800})
    with running(Stores([("nursery", store.save()), _shed(tmp_path)])) as address:
        page.goto(address + path)
        expect(page.locator(".col .it").first).to_be_visible()
        assert page.evaluate(_TOO_WIDE) == []
        page.keyboard.press("d")
        expect(page.locator("html.one")).to_have_count(1)
        assert page.evaluate(_TOO_WIDE) == []


def _shed(tmp_path: Path) -> tuple[str, Path]:
    """Make a second repo, so that the pages for all repos differ from those of one."""
    store = StoreFile(tmp_path / "shed", "shed")
    store.add("rake", "Mend the rake")
    return ("shed", store.save())


def _wait_for(page: Page, script: str, value: object) -> None:
    """Poll from here: the policy of the page forbids Page.wait_for_function."""
    for _ in range(100):
        if page.evaluate(script) == value:
            return
        page.wait_for_timeout(50)
    assert page.evaluate(script) == value


def test_sideways_scroll_is_kept(page: Page, several_repos: str) -> None:
    page.set_viewport_size({"width": 1100, "height": 800})
    page.goto(several_repos + _BOARD)
    page.locator("[data-col=parked] h2 button").click()
    page.locator(".cols").evaluate("(x) => { x.scrollLeft = 150; }")
    _wait_for(page, "sessionStorage.getItem('dcat_board orchard')", "150")
    page.reload()
    _wait_for(page, "document.querySelector('.cols').scrollLeft", 150)
    page.goto(f"{several_repos}/latest")
    page.go_back()
    _wait_for(page, "document.querySelector('.cols').scrollLeft", 150)


def test_the_open_card_stays_in_view(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    page.locator("[data-col=closed] .it").first.click()
    expect(page.locator(".read h1")).to_be_visible()
    card = page.locator(".it[aria-current]").bounding_box()
    middle = page.locator(".mid").bounding_box()
    assert card
    assert middle
    assert card["x"] >= middle["x"]
    assert card["x"] + card["width"] <= middle["x"] + middle["width"]


def test_closed_cards_load_while_scrolling(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    cards = page.locator("[data-col=closed] .it")
    expect(cards).to_have_count(30)
    page.locator("[data-col=closed] .older").scroll_into_view_if_needed()
    expect(cards).not_to_have_count(30)
    top = page.locator("[data-col=closed] .cards").evaluate("(x) => x.scrollTop")
    assert top > 500


def test_sorting_and_reversing(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    menu = page.locator(".sort")
    ready = page.locator("[data-col=ready] .it b")
    expect(ready.first).to_have_text("Clean the press")
    menu.locator("summary").click()
    expect(menu.locator("summary")).to_have_accessible_name(
        "Sort: Priority highest first"
    )
    button = menu.get_by_role("button", name="Priority")
    button.click()
    expect(ready.first).to_have_text("Sort by size")
    expect(ready.last).to_have_text("Clean the press")
    expect(button).to_be_focused()
    expect(button).to_have_accessible_name("Priority lowest first")
    page.reload()
    expect(ready.first).to_have_text("Sort by size")
    expect(ready.last).to_have_text("Clean the press")
    menu.locator("summary").click()
    button.click()
    expect(ready.first).to_have_text("Clean the press")
    menu.get_by_role("button", name="Created").click()
    expect(menu.locator("summary b")).to_contain_text("Created")
    expect(menu).to_have_attribute("open", "")
    form = menu.locator("form").bounding_box()
    middle = page.locator(".mid").bounding_box()
    assert form
    assert middle
    assert form["x"] + form["width"] <= middle["x"] + middle["width"]
    check_accessibility(page)
    page.keyboard.press("Escape")
    expect(menu).not_to_have_attribute("open", "")


def test_two_quick_choices_reverse_twice(page: Page, several_repos: str) -> None:
    page.goto(several_repos + _BOARD)
    page.locator(".sort summary").click()
    button = page.locator(".sort button").first
    button.dblclick()
    expect(button).to_have_attribute("value", "-priority")
    cookies = {x.get("name"): x.get("value") for x in page.context.cookies()}
    assert cookies["dcat_sort"] == "priority"


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("path", ["/", f"{_BOARD}&open=orchard/orchard-pres"])
def test_accessibility(page: Page, several_repos: str, scheme: str, path: str) -> None:
    page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
    page.goto(several_repos + path)
    check_accessibility(page)
