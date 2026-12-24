"""Tests for the graph of ``dcat web`` in a browser."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from web_test_helpers import StoreFile, running

from dogcat.models import IssueType, Status
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from playwright.sync_api import Locator, Page

pytestmark = pytest.mark.browser

# How far each end of each arrow is from the edge of its card, across and down.
_ENDS = """() => [...document.querySelectorAll("path.arrow")].map((path) => {
  const area = path.ownerSVGElement.getBoundingClientRect();
  const box = (id) => document.querySelector(`.place .it[data-id="${id}"]`)
    .getBoundingClientRect();
  const from = box(path.dataset.from), to = box(path.dataset.to);
  const start = path.getPointAtLength(0);
  const end = path.getPointAtLength(path.getTotalLength());
  return [
    area.left + start.x - from.right, area.top + start.y - (from.top + from.bottom) / 2,
    to.left - (area.left + end.x), area.top + end.y - (to.top + to.bottom) / 2,
  ].map(Math.round);
})"""


def _make(folder: Path) -> StoreFile:
    s = StoreFile(folder, "ship")
    hull = s.add("hull", "Build the hull", issue_type=IssueType.EPIC, priority=1)
    wood = s.add("wood", "Buy wood", parent=hull)
    keel = s.add("keel", "Lay the keel", parent=hull)
    deck = s.add("deck", "Build the deck " + "of long planks " * 9, parent=hull)
    s.depend(keel, wood)
    s.depend(deck, keel)
    s.depend(deck, wood)
    s.add("tarr", "Boil tar", parent=hull)
    s.add("rope", "Buy rope", parent=hull, status=Status.CLOSED)
    sail = s.add("sail", "Sew the sail")
    mast = s.add("mast", "Raise the mast", status=Status.DEFERRED)
    s.depend(sail, deck)
    s.depend(s.add("flag", "Paint the flag"), mast)
    s.add("name", "Choose a name", issue_type=IssueType.QUESTION)
    s.add("crew", "Find a crew")
    return s


@pytest.fixture
def ship(tmp_path: Path) -> Generator[tuple[str, StoreFile]]:
    store = _make(tmp_path / "ship")
    with running(Stores([("ship", store.save())])) as address:
        yield f"{address}/graph?repo=ship", store


def _card(page: Page, short_id: str) -> Locator:
    return page.locator(f'.graph .it[data-id="ship-{short_id}"]')


def _opacity(card: Locator) -> str:
    return card.evaluate("(x) => getComputedStyle(x).opacity")


@pytest.mark.parametrize("one_line", [False, True])
def test_arrows_end_at_the_cards(
    page: Page, ship: tuple[str, StoreFile], *, one_line: bool
) -> None:
    page.goto(ship[0])
    if one_line:
        page.keyboard.press("d")
    ends = page.evaluate(_ENDS)
    assert len(ends) == 5
    assert ends == [[0, 0, 7, 0]] * 5
    # Every card has the same height, so the text of a long title must fit in it.
    spills = "(all) => all.filter((x) => x.scrollHeight > x.clientHeight + 1).length"
    assert page.locator(".graph .it").evaluate_all(spills) == 0


def test_selecting_marks_the_chain(page: Page, ship: tuple[str, StoreFile]) -> None:
    page.goto(ship[0])
    _card(page, "keel").click()
    expect(page.locator(".read h1")).to_have_text("Lay the keel")
    for name in ("wood", "keel", "deck", "sail"):
        assert _opacity(_card(page, name)) == "1"
    assert _opacity(_card(page, "tarr")) == "0.4"
    expect(page.locator("path.arrow.on")).to_have_count(3)
    page.reload()
    expect(page.locator(".read h1")).to_have_text("Lay the keel")
    expect(page.locator("path.arrow.on")).to_have_count(3)
    page.keyboard.press("Escape")
    expect(page.locator(".read h1")).to_have_count(0)
    expect(page.locator("path.arrow.on")).to_have_count(0)
    assert _opacity(_card(page, "tarr")) == "1"
    assert "open=" not in page.url


def test_the_filter_field_dims_connected_cards(
    page: Page, ship: tuple[str, StoreFile]
) -> None:
    page.goto(ship[0])
    page.locator(".mid .flt").fill("keel")
    assert _opacity(_card(page, "keel")) == "1"
    assert _opacity(_card(page, "wood")) == "0.3"
    expect(page.locator(".loose")).to_be_hidden()
    page.locator(".mid .flt").fill("crew")
    expect(_card(page, "crew")).to_be_visible()
    expect(_card(page, "name")).to_be_hidden()
    expect(page.locator(".loose h2")).to_have_text("Not connected (1)")
    page.locator(".mid .flt").fill("anchor")
    expect(page.locator(".nohit")).to_be_visible()


def test_a_change_moves_the_arrows(page: Page, ship: tuple[str, StoreFile]) -> None:
    url, store = ship
    page.goto(url)
    _card(page, "keel").click()
    expect(page.locator("path.arrow.on")).to_have_count(3)
    store.depend("ship-crew", "ship-sail")
    store.save()
    expect(page.locator("path.arrow")).to_have_count(6)
    expect(page.locator("path.arrow.on")).to_have_count(4)
    assert page.evaluate(_ENDS) == [[0, 0, 7, 0]] * 6
    expect(page.locator(".read h1")).to_have_text("Lay the keel")


def test_phone_has_every_issue_and_does_not_scroll_sideways(
    page: Page, ship: tuple[str, StoreFile]
) -> None:
    page.set_viewport_size({"width": 390, "height": 780})
    page.goto(ship[0])
    expect(page.locator(".drawing svg")).to_be_hidden()
    expect(page.locator(".graph .it")).to_have_count(10)
    expect(_card(page, "keel")).to_contain_text("blocked by ship-wood")
    sideways = "(x) => x.scrollWidth > x.clientWidth"
    assert not page.locator(".graph").evaluate(sideways)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_accessibility(page: Page, ship: tuple[str, StoreFile], scheme: str) -> None:
    page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
    page.goto(ship[0])
    check_accessibility(page)
