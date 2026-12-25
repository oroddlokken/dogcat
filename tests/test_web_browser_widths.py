"""Tests for ``dcat web`` in a narrow window (900 pixels) and on a phone (390)."""

from __future__ import annotations

import itertools
from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from web_test_helpers import StoreFile, running, show_closed

from dogcat.models import Status
from dogcat.web.agents import Agents, Session
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Page

pytestmark = pytest.mark.browser

_NARROW = {"width": 900, "height": 800}
# The narrowest window with the layout of a window, and a tablet in portrait.
_NARROWEST = {"width": 761, "height": 800}
_TABLET = {"width": 820, "height": 1180}
_PHONE = {"width": 390, "height": 844}
_BOARD = "/board?repo=orchard"
_ISSUE = "/i/orchard?id=orchard-pres"
_FIRST_COLUMN = """() => {
  const left = document.querySelector(".cols").getBoundingClientRect().left;
  return [...document.querySelectorAll(".col")]
    .find((x) => x.getBoundingClientRect().left >= left)?.dataset.col;
}"""
# Left and right of what is drawn in each tab, without the text for screen readers.
_TAB_TEXTS = """() => [...document.querySelectorAll(".top nav a")].map((tab) => {
  const boxes = [...tab.querySelectorAll("svg")].map((x) => x.getBoundingClientRect());
  const texts = document.createTreeWalker(tab, NodeFilter.SHOW_TEXT);
  while (texts.nextNode()) {
    if (texts.currentNode.parentElement.closest(".vh, .agn")) continue;
    const range = document.createRange();
    range.selectNodeContents(texts.currentNode);
    boxes.push(range.getBoundingClientRect());
  }
  return [
    Math.min(...boxes.map((x) => x.left)),
    Math.max(...boxes.map((x) => x.right)),
  ];
})"""
_SIDEWAYS = "document.querySelector('.cols').scrollLeft"


def _wait_for(page: Page, script: str, value: object) -> None:
    """Poll from here: the policy of the page forbids Page.wait_for_function."""
    for _ in range(100):
        if page.evaluate(script) == value:
            return
        page.wait_for_timeout(50)
    assert page.evaluate(script) == value


def _tab(page: Page, name: str) -> None:
    page.locator(".top nav a", has_text=name).click()


@pytest.mark.parametrize("size", [_NARROW, _TABLET, _NARROWEST, _PHONE])
@pytest.mark.parametrize(
    "path",
    [
        *("/", "/latest", "/ready", "/closed", "/repos", "/search?q=crate"),
        *("/r/orchard", _BOARD, _ISSUE, "/i/lighthouse?id=lighthouse-stai"),
        "/r/cellar",
    ],
)
def test_no_sideways_scrolling(
    page: Page, several_repos: str, size: dict[str, int], path: str
) -> None:
    page.set_viewport_size({"width": size["width"], "height": size["height"]})
    page.goto(several_repos + path)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.parametrize("width", [761, 820, 861])
def test_the_top_bar_fits_with_every_tab(
    page: Page, web_stores: list[tuple[str, Path]], width: int
) -> None:
    """Also with the number of waiting agents, and without parts on top of others."""
    folder = web_stores[0][1].parent
    sessions = [
        Session(f"id-{n}", f"Agent {n}", folder, "waiting", ()) for n in range(12)
    ]
    agents = Agents(
        ["claude-code"],
        [(name, path.parent) for name, path in web_stores],
        web_stores,
        adapters={"claude-code": ("Claude Code", lambda: sessions)},
    )
    agents.poll()
    page.set_viewport_size({"width": width, "height": 800})
    with running(Stores(web_stores), agents) as address:
        page.goto(address)
        expect(page.locator(".top .tab-agents")).to_contain_text("12")
        boxes = page.evaluate(
            """() => [...document.querySelectorAll(
              ".drawer, .logo, .top nav a, .top form[role] input, .topview > summary"
            )].map((x) => x.getBoundingClientRect()).filter((x) => x.width)
              .map((x) => [x.left, x.right])"""
        )
        page.goto("about:blank")
    assert len(boxes) == 10
    assert all(right <= left for (_, right), (left, _) in itertools.pairwise(boxes))
    assert boxes[-1][1] <= width


@pytest.mark.parametrize("size", [_NARROW, _PHONE])
@pytest.mark.parametrize("path", ["/", "/repos", "/search?q=crate", _ISSUE])
def test_accessibility(
    page: Page, several_repos: str, size: dict[str, int], path: str
) -> None:
    page.set_viewport_size({"width": size["width"], "height": size["height"]})
    for scheme in ("light", "dark"):
        page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
        page.goto(several_repos + path)
        check_accessibility(page)


@pytest.mark.parametrize("size", [_NARROW, _TABLET, _NARROWEST, _PHONE])
@pytest.mark.parametrize("query", ["", "?type=bug", "?flt=zebra", "?label=nothing"])
def test_the_markdown_link_fits(
    page: Page, several_repos: str, size: dict[str, int], query: str
) -> None:
    """It is on one line in the list pane, between the filter field and the issues."""
    page.set_viewport_size({"width": size["width"], "height": size["height"]})
    page.goto(f"{several_repos}/ready{query}")
    link = page.get_by_role("link", name="Markdown version")
    box, pane = link.bounding_box(), page.locator(".mid").bounding_box()
    field = page.locator(".mid .flt").bounding_box()
    below = page.locator(".mid header ~ *:visible").first.bounding_box()
    assert box
    assert pane
    assert field
    assert below
    assert pane["x"] <= box["x"]
    assert box["x"] + box["width"] <= pane["x"] + pane["width"]
    assert field["y"] + field["height"] <= box["y"]
    assert box["y"] + box["height"] <= below["y"]
    phone = size["width"] <= 760
    assert box["height"] == 44 if phone else box["height"] < 30


class TestNarrow:
    """From 761 to 1080 pixels."""

    @pytest.fixture(autouse=True)
    def _size(self, page: Page) -> None:
        page.set_viewport_size({"width": 900, "height": 800})

    @pytest.mark.parametrize("way", ["escape", "outside", "button"])
    def test_repo_column(self, page: Page, several_repos: str, way: str) -> None:
        """It slides in over the list, with the focus on the chosen repo."""
        page.goto(f"{several_repos}/r/orchard")
        rail, button = page.locator(".rail"), page.locator(".drawer")
        expect(rail).to_be_hidden()
        button.click()
        expect(rail).to_be_visible()
        expect(page.locator(".rail a:focus")).to_contain_text("orchard")
        if way == "escape":
            page.keyboard.press("Escape")
            expect(button).to_be_focused()
        elif way == "outside":
            page.mouse.click(700, 700)
        else:
            button.click()
        expect(rail).to_be_hidden()
        expect(button).to_have_attribute("aria-expanded", "false")

    def test_one_line_rows(self, page: Page, several_repos: str) -> None:
        """The facts and the ID are below the title."""
        page.goto(f"{several_repos}/r/orchard")
        page.keyboard.press("d")
        row = page.locator(".mid .it", has_text="Clean the press")
        title = row.locator("b").bounding_box()
        assert title
        for part in ("small", ".iid"):
            box = row.locator(part).bounding_box()
            assert box
            assert box["y"] >= title["y"] + title["height"] - 1

    def test_filters_of_a_single_repo(self, page: Page, single_repo: str) -> None:
        """They are in a menu, which names the one in use."""
        page.goto(f"{single_repo}/issues")
        page.locator(".fm summary").click()
        page.locator(".fm nav a", has_text="tools").click()
        expect(page.locator(".fm summary")).to_have_text("tools")


class TestPhone:
    """Up to 760 pixels."""

    @pytest.fixture(autouse=True)
    def _size(self, page: Page) -> None:
        page.set_viewport_size({"width": 390, "height": 844})

    def test_tabs(self, page: Page, several_repos: str) -> None:
        """All seven are at the bottom, and each one works."""
        page.goto(several_repos)
        names = ["Board", "Ready", "Latest", "Closed", "Metrics", "Repos", "Search"]
        tabs = page.locator(".top nav a")
        assert [text.split()[0] for text in tabs.all_inner_texts()] == names
        for name in names:
            _tab(page, name)
            marked = page.locator(".top nav a[aria-current]")
            expect(marked).to_contain_text(name)
            box = marked.bounding_box()
            assert box
            assert round(box["y"] + box["height"]) == 844
        page.locator(".flt2").fill("press")
        page.keyboard.press("Enter")
        expect(page.locator(".mid .it")).to_have_count(2)

    @pytest.mark.parametrize("width", [320, 390])
    def test_agents_tab(
        self, page: Page, web_stores: list[tuple[str, Path]], width: int
    ) -> None:
        """It is an eighth tab without the number, and no tab touches the next one."""
        folder = web_stores[0][1].parent
        agents = Agents(
            ["claude-code"],
            [(name, path.parent) for name, path in web_stores],
            web_stores,
            adapters={
                "claude-code": (
                    "Claude Code",
                    lambda: [
                        Session(f"id-{n}", f"Agent {n}", folder, "waiting", ())
                        for n in range(12)
                    ],
                )
            },
        )
        agents.poll()
        page.set_viewport_size({"width": width, "height": 700})
        with running(Stores(web_stores), agents) as address:
            page.goto(address)
            _tab(page, "Agents")
            expect(page.locator(".top nav a[aria-current]")).to_contain_text("Agents")
            expect(page.locator(".agn")).to_be_hidden()
            expect(page.locator(".mid .ag")).to_have_count(12)
            texts = page.evaluate(_TAB_TEXTS)
            assert len(texts) == 8
            assert texts[0][0] >= 0
            assert texts[-1][1] <= width
            gaps = [b[0] - a[1] for a, b in itertools.pairwise(texts)]
            assert min(gaps) >= 4, gaps

    @pytest.mark.parametrize(
        "path", ["/", "/ready", "/latest", "/closed", "/repos", "/search"]
    )
    def test_controls_at_the_top(
        self, page: Page, several_repos: str, path: str
    ) -> None:
        """They have the same place and height on every page, and Display is last."""
        page.goto(several_repos + path)
        controls = page.locator(".mid").locator(
            ".flt, .flt2, .shut-too, .view > summary"
        )
        boxes = [x.bounding_box() for x in controls.all() if x.is_visible()]
        assert boxes
        pane = page.locator(".mid").bounding_box()  # below the line on damaged files
        assert pane
        for box in boxes:
            assert box
            assert (round(box["y"] - pane["y"]), round(box["height"])) == (12, 44)
        if path != "/search":
            display = page.locator(".mid .listview > summary").bounding_box()
            assert display
            assert display["x"] == max(box["x"] for box in boxes if box)

    @pytest.mark.parametrize("width", [320, 390])
    def test_tabs_stay_in_place(
        self, page: Page, several_repos: str, width: int
    ) -> None:
        """The chosen tab is bold, and the others do not move for it."""
        page.set_viewport_size({"width": width, "height": 700})
        page.goto(several_repos)
        places: list[list[float]] = []
        for name in [
            "Board",
            "Ready",
            "Latest",
            "Closed",
            "Metrics",
            "Repos",
            "Search",
        ]:
            _tab(page, name)
            expect(page.locator(".top nav a[aria-current]")).to_contain_text(name)
            tabs = page.locator(".top nav a").all()
            boxes = [box for tab in tabs if (box := tab.bounding_box())]
            places.append([round(box["x"], 1) for box in boxes])
        assert all(place == places[0] for place in places), places

    def test_tabs_of_a_single_repo(self, page: Page, single_repo: str) -> None:
        """Its own tabs, and Search."""
        page.goto(single_repo)
        names = ["Board", "Issues", "Graph", "Latest", "Closed", "Metrics", "Search"]
        assert page.locator(".top nav a").all_inner_texts() == names
        expect(page.locator(".fm summary")).to_be_visible()

    @pytest.mark.parametrize("path", ["/latest", "/closed", "/r/orchard"])
    @pytest.mark.parametrize("way", ["link", "browser"])
    def test_back_to_the_same_place(
        self, page: Page, several_repos: str, path: str, way: str
    ) -> None:
        """Also below rows that were loaded, and in a group that was opened."""
        show_closed(page, several_repos)
        page.goto(several_repos + path)
        if path == "/r/orchard":
            page.locator("[data-closed] summary").click()
        before = page.locator(".mid .it").count()
        page.locator(".older").last.scroll_into_view_if_needed()
        expect(page.locator(".mid .it")).not_to_have_count(before)
        loaded = page.locator(".mid .it").count()
        # In the middle, or the click would scroll it out from behind the tabs first.
        page.locator(".mid .it").nth(before + 2).evaluate(
            "(x) => x.scrollIntoView({ block: 'center' })"
        )
        page.wait_for_timeout(100)
        place = page.evaluate("scrollY")
        assert place > 400
        title = page.locator(".mid .it b").nth(before + 2).inner_text()
        page.locator(".mid .it").nth(before + 2).click()
        expect(page.locator(".read h1")).to_have_text(title)
        expect(page.locator(".mid")).to_be_hidden()
        if way == "link":
            page.locator(".read > .back").click()
        else:
            page.go_back()
        expect(page.locator(".mid")).to_be_visible()
        assert page.locator(".mid .it").count() >= loaded
        _wait_for(page, f"Math.abs(scrollY - {place}) < 3", True)

    def test_back_from_a_linked_issue(self, page: Page, several_repos: str) -> None:
        """The link leads to the list, also after a link in the issue."""
        page.goto(f"{several_repos}/ready")
        page.locator(".mid .it", has_text="Clean the press").click()
        page.locator(".lnk", has_text="Repair the ladder").click()
        expect(page.locator(".read h1")).to_have_text("Repair the ladder")
        page.locator(".read > .back").click()
        expect(page.locator(".mid .it").first).to_be_visible()
        assert page.url == f"{several_repos}/ready"

    def test_back_without_a_list(self, page: Page, several_repos: str) -> None:
        """An issue from a pasted address leads to its repo."""
        page.goto(several_repos + _ISSUE)
        page.locator(".read > .back").click()
        expect(page.locator(".mid h1")).to_have_text("orchard")

    def test_title_stays_at_the_top(self, page: Page, several_repos: str) -> None:
        """Back does too, from where the link above the title is out of view."""
        page.goto(several_repos + _ISSUE)
        bar = page.locator(".bar")
        expect(bar).to_be_hidden()
        page.evaluate("scrollTo(0, 500)")
        expect(bar).to_be_visible()
        expect(bar.locator("span")).to_have_text("Clean the press")
        expect(bar.locator("span")).to_be_visible()
        expect(page.locator(".read > .back")).not_to_be_in_viewport()
        page.evaluate("scrollTo(0, 0)")
        expect(bar).to_be_hidden()

    def test_board_starts_on_in_progress(self, page: Page, several_repos: str) -> None:
        """One column at a time, with the edge of the next one."""
        page.goto(several_repos + _BOARD)
        _wait_for(page, _FIRST_COLUMN, "doing")
        box = page.locator("[data-col=doing]").bounding_box()
        after = page.locator("[data-col=review]").bounding_box()
        assert box
        assert after
        assert box["width"] > 300
        assert 0 < after["x"] < 390

    def test_board_without_issues_in_progress(self, page: Page, tmp_path: Path) -> None:
        """It starts on Ready."""
        store = StoreFile(tmp_path, "attic")
        store.add("lamp", "Dust the lamp")
        store.add("rope", "Coil the rope", status=Status.BLOCKED)
        with running(Stores([("attic", store.save())])) as address:
            page.goto(address)
            _wait_for(page, _FIRST_COLUMN, "ready")

    def test_board_returns_to_the_column(self, page: Page, several_repos: str) -> None:
        """Reload and Back do. The tab starts over."""
        page.goto(several_repos + _BOARD)
        closed = page.locator("[data-col=closed]")
        closed.evaluate("(x) => x.scrollIntoView({ inline: 'start' })")
        page.wait_for_timeout(200)
        left = page.evaluate(_SIDEWAYS)
        assert left > 300
        page.reload()
        _wait_for(page, f"Math.abs({_SIDEWAYS} - {left}) < 3", True)
        closed.locator(".cards").evaluate("(x) => { x.scrollTop = 300; }")
        closed.locator(".it").nth(5).click()
        page.locator(".read > .back").click()
        expect(closed).to_be_visible()
        _wait_for(page, f"Math.abs({_SIDEWAYS} - {left}) < 3", True)
        down = "document.querySelector('[data-col=closed] .cards').scrollTop"
        _wait_for(page, down, 300)
        with page.expect_navigation():
            _tab(page, "Board")
        _wait_for(page, _FIRST_COLUMN, "doing")

    @pytest.mark.parametrize("path", ["/", "/repos", "/r/orchard", "/ready"])
    def test_display(self, page: Page, several_repos: str, path: str) -> None:
        """It fits in the window, and the menu in the top bar shows the same choice."""
        page.goto(several_repos + path)
        menu = page.locator(".mid .listview")
        menu.locator("summary").click()
        box = menu.locator("form").bounding_box()
        assert box
        assert box["x"] >= 0
        assert box["x"] + box["width"] <= 390
        menu.get_by_label("Dark").check()
        assert page.evaluate("document.documentElement.dataset.theme") == "dark"
        page.set_viewport_size({"width": 1440, "height": 900})
        page.locator(".topview summary").click()
        expect(page.locator(".topview").get_by_label("Dark")).to_be_checked()


def test_folded_column_in_a_low_window(page: Page, several_repos: str) -> None:
    page.set_viewport_size({"width": 1440, "height": 420})
    page.goto(several_repos + _BOARD)
    name, count = (
        page.locator("[data-col=parked] h2 span").nth(n).bounding_box() for n in (0, 1)
    )
    assert name
    assert count
    assert name["width"] < 25  # one line
    assert count["y"] - name["y"] - name["height"] < 15
