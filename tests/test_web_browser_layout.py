"""Tests that the controls of ``dcat web`` stay in place, from 761 pixels wide."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

import pytest
from playwright.sync_api import expect
from web_test_helpers import StoreFile, running

from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator

    from playwright.sync_api import Page, Route

pytestmark = pytest.mark.browser

_WIDTHS = [1440, 1000]
_LONG_NAME = "maintenance-of-the-northern-greenhouses"
# The left edge and the top of each control. The numbers of the tabs are not in it.
_PLACES = """() => Object.fromEntries(
  [["tabs", ".top nav a:not(.ph)"], ["views", ".sw a"], ["field", ".mid .flt"]].map(
    ([name, selector]) => [name, [...document.querySelectorAll(selector)].map((x) => {
      const box = x.getBoundingClientRect();
      return [Math.round(box.left * 10) / 10, Math.round(box.top * 10) / 10];
    })]))"""
# What is on the page each time that the browser is about to draw it.
_RECORD = """
window.drawn = [];
(function record() {
  const rail = document.querySelector(".rail");
  const board = document.querySelector(".cols");
  const columns = [...document.querySelectorAll(".col")];
  if (document.querySelector(".read")) {
    window.drawn.push(JSON.stringify([
      rail?.scrollTop,
      board?.scrollLeft,
      columns.map((x) => Math.round(x.getBoundingClientRect().width)),
    ]));
  }
  requestAnimationFrame(record);
})();
"""


def _places(page: Page, address: str) -> dict[str, Any]:
    page.goto(address)
    expect(page.locator(".mid .flt")).to_be_visible()
    return page.evaluate(_PLACES)


@pytest.fixture(scope="module")
def long_name(tmp_path_factory: pytest.TempPathFactory) -> Generator[str]:
    """Serve a repo whose name needs two lines above the list."""
    folder = tmp_path_factory.mktemp("long")
    store = StoreFile(folder / "long", "north")
    first = store.add("door", "Repair the door")
    store.depend(store.add("lock", "Change the lock"), first)
    other = StoreFile(folder / "shed", "shed")
    other.add("rake", "Mend the rake")
    stores = [(_LONG_NAME, store.save()), ("shed", other.save())]
    with running(Stores(stores)) as address:
        yield address


@pytest.mark.parametrize("width", _WIDTHS)
class TestBetweenPages:
    """The same control is in the same place on every page that has it."""

    @pytest.fixture(autouse=True)
    def _size(self, page: Page, width: int) -> None:
        page.set_viewport_size({"width": width, "height": 800})

    def test_all_repos(self, page: Page, several_repos: str) -> None:
        """The tabs and the filter field."""
        paths = ["/", "/ready", "/latest", "/closed", "/?open=orchard/orchard-pres"]
        places = {path: _places(page, several_repos + path) for path in paths}
        assert all(x == places["/"] for x in places.values()), places

    def test_one_repo_of_several(self, page: Page, several_repos: str) -> None:
        """Also List, Board and Graph."""
        paths = [
            *("/r/orchard", "/board?repo=orchard", "/graph?repo=orchard"),
            "/i/orchard?id=orchard-pres",
            "/board?repo=orchard&open=orchard/orchard-pres",
            "/graph?repo=orchard&open=orchard/orchard-pres",
        ]
        places = {path: _places(page, several_repos + path) for path in paths}
        assert len(places["/r/orchard"]["views"]) == 3
        assert all(x == places["/r/orchard"] for x in places.values()), places
        assert _places(page, several_repos)["tabs"] == places["/r/orchard"]["tabs"]

    def test_a_long_name(self, page: Page, long_name: str) -> None:
        """It has the same lines above the board and the graph as above the list."""
        pages = ("r/", "board?repo=", "graph?repo=")
        paths = [f"/{x}{_LONG_NAME}" for x in pages]
        places = {path: _places(page, long_name + path) for path in paths}
        assert all(x == places[paths[0]] for x in places.values()), places

    def test_a_single_repo(self, page: Page, single_repo: str) -> None:
        """Without List, Board and Graph, which are tabs."""
        paths = ["/", "/issues", "/graph", "/latest", "/closed"]
        places = {path: _places(page, single_repo + path) for path in paths}
        assert all(x == places["/"] for x in places.values()), places

    @pytest.mark.parametrize("path", ["/", "/board?repo=orchard"])
    def test_opening_an_issue(
        self, page: Page, several_repos: str, width: int, path: str
    ) -> None:
        """The cards and the controls above them stay where they are."""
        measure = """() => [...document.querySelectorAll(
          ".mid .flt, .mid .view > summary, .sw a, .top nav a, .col h2")]
          .map((x) => x.getBoundingClientRect())
          .map((x) => [x.left, x.top, x.width, x.height].map(Math.round))"""
        page.goto(several_repos + path)
        before = page.evaluate(measure)
        page.locator("[data-col=ready] .it").first.click()
        expect(page.locator(".read h1")).to_be_visible()
        # The board can scroll sideways to keep the card in view.
        page.locator(".cols").evaluate("(x) => { x.scrollLeft = 0; }")
        assert page.evaluate(measure) == before, width


def _drawn_after(page: Page, address: str | None) -> list[str]:
    """Load a page, or this one again, and return what was drawn, without repeats.

    The scripts are slow, so that a page without them is drawn if it can be.
    """

    def later(route: Route) -> None:
        time.sleep(0.3)
        route.continue_()

    page.add_init_script(_RECORD)
    page.route("**/list.js", later)
    if address is None:
        page.reload()
    else:
        page.goto(address)
    page.wait_for_timeout(200)
    drawn: list[str] = page.evaluate("window.drawn")
    assert len(drawn) > 3
    return list(dict.fromkeys(drawn))


class TestFirstPaint:
    """What the scripts restore is in place before the page is drawn."""

    def test_the_left_column(self, page: Page, several_repos: str) -> None:
        """Its scroll position."""
        page.set_viewport_size({"width": 1440, "height": 300})
        page.goto(several_repos)
        page.locator(".rail").evaluate("(x) => { x.scrollTop = 60; }")
        drawn = _drawn_after(page, f"{several_repos}/ready")
        assert drawn == ["[60,null,[]]"]

    def test_folded_columns(self, page: Page, several_repos: str) -> None:
        """Their widths."""
        page.goto(several_repos)
        folds = '{"parked":false,"ready":true}'
        page.evaluate("(x) => localStorage.setItem('dcat_cols', x)", folds)
        assert len(_drawn_after(page, several_repos)) == 1

    def test_the_sideways_scroll(self, page: Page, several_repos: str) -> None:
        """Of the board, after Reload."""
        page.set_viewport_size({"width": 1000, "height": 800})
        page.goto(several_repos)
        page.locator(".cols").evaluate("(x) => { x.scrollLeft = 150; }")
        page.wait_for_timeout(100)
        drawn = _drawn_after(page, None)
        assert len(drawn) == 1
        assert ",150,[" in drawn[0]
