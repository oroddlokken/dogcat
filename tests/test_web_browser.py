"""Tests for ``dcat web`` in a browser: the frame of every page.

docs/testing.md says how to install the browser, and how to run one test in a window.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import pytest
from playwright.sync_api import expect

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

pytestmark = pytest.mark.browser

_AXE = Path(__file__).parents[1] / "node_modules" / "axe-core" / "axe.min.js"
_LIGHT, _DARK, _WHITE, _BLACK = "light", "dark", "rgb(255, 255, 255)", "rgb(0, 0, 0)"


def check_accessibility(page: Page) -> None:
    """Fail with the rule and the element of each problem that axe-core finds."""
    if not _AXE.exists():
        message = "No axe-core. Run: pnpm install --frozen-lockfile"
        if os.environ.get("CI"):
            pytest.fail(message)
        pytest.skip(message)
    page.evaluate(_AXE.read_text())
    found = page.evaluate(
        "axe.run(document, { resultTypes: ['violations'] }).then((r) => r.violations"
        ".flatMap((v) => v.nodes.map((n) => `${v.id}: ${n.html.slice(0, 120)}`)))"
    )
    assert found == []


def _background(page: Page) -> str:
    return page.evaluate("getComputedStyle(document.body).backgroundColor")


@pytest.mark.parametrize("scheme", [_LIGHT, _DARK])
@pytest.mark.parametrize("path", ["/", "/r/orchard", "/repos", "/r/nope"])
def test_accessibility(page: Page, several_repos: str, scheme: str, path: str) -> None:
    page.emulate_media(color_scheme="dark" if scheme == _DARK else "light")
    page.goto(several_repos + path)
    assert _background(page) == (_BLACK if scheme == _DARK else _WHITE)
    check_accessibility(page)


@pytest.mark.parametrize("scheme", [_LIGHT, _DARK])
def test_accessibility_of_a_single_repo(
    page: Page, single_repo: str, scheme: str
) -> None:
    page.emulate_media(color_scheme="dark" if scheme == _DARK else "light")
    page.goto(f"{single_repo}/issues")
    check_accessibility(page)


def test_theme_is_used_at_once_and_kept(page: Page, several_repos: str) -> None:
    page.goto(several_repos)
    page.locator(".topview summary").click()
    page.locator(".topview").get_by_label("Dark").check()
    assert _background(page) == _BLACK
    page.goto(f"{several_repos}/latest")
    assert _background(page) == _BLACK
    page.locator(".topview summary").click()
    expect(page.locator(".topview").get_by_label("Dark")).to_be_checked()
    page.locator(".topview").get_by_label("System").check()
    assert _background(page) == _WHITE


def test_escape_or_a_click_closes_the_menu(page: Page, several_repos: str) -> None:
    page.goto(f"{several_repos}/latest")
    menu = page.locator("details.topview")
    summary = menu.locator("summary")
    summary.click()
    expect(menu).to_have_attribute("open", "")
    page.keyboard.press("Escape")
    expect(menu).not_to_have_attribute("open", "")
    expect(summary).to_be_focused()
    summary.click()
    page.locator(".read").click()
    expect(menu).not_to_have_attribute("open", "")


def test_the_first_repo_row_stays_in_view(page: Page, several_repos: str) -> None:
    page.set_viewport_size({"width": 1440, "height": 170})
    page.goto(several_repos)
    rail = page.locator(".rail")
    rail.evaluate("(node) => { node.scrollTop = node.scrollHeight; }")
    assert rail.evaluate("(node) => node.scrollTop") > 0
    expect(rail.locator(".every")).to_be_in_viewport()
    expect(rail.get_by_role("button", name="Filters")).to_be_in_viewport()


def _top(link: Locator) -> float:
    box = link.bounding_box()
    assert box
    return box["y"]


def test_a_clicked_repo_stays_under_the_mouse(page: Page, several_repos: str) -> None:
    page.set_viewport_size({"width": 1440, "height": 320})
    page.goto(several_repos)
    rail = page.locator(".rail")
    rail.evaluate("(node) => { node.scrollTop = 20; }")
    assert rail.evaluate("(node) => node.scrollTop") == 20
    link = rail.locator("details[open] a").nth(1)
    box = link.bounding_box()
    assert box
    # Not link.click(), which can scroll the column first.
    page.mouse.click(box["x"] + 20, box["y"] + box["height"] / 2)
    expect(link).to_have_attribute("aria-current", "page")
    page.wait_for_load_state()
    assert _top(link) == pytest.approx(box["y"], abs=1)


@pytest.mark.parametrize("remembered", [True, False])
def test_the_current_repo_is_scrolled_into_view(
    page: Page, several_repos: str, remembered: bool
) -> None:
    page.set_viewport_size({"width": 1440, "height": 320})
    page.goto(several_repos)
    rail = page.locator(".rail")
    links = rail.locator("details[open] a")
    first, last = links.first, links.last
    paths = [x.get_attribute("href") or "" for x in (first, last)]
    for link, path, end in ((last, paths[1], 0), (first, paths[0], 9999)):
        rail.evaluate("(node, top) => { node.scrollTop = top; }", end)
        if not remembered:
            page.add_init_script("sessionStorage.clear()")
        page.goto(several_repos + path)
        expect(link).to_have_attribute("aria-current", "page")
        expect(link).to_be_in_viewport(ratio=1)
        every = rail.locator(".every").bounding_box()
        assert every
        assert _top(link) >= every["y"] + every["height"]


def test_the_repos_without_open_issues_stay_unfolded(
    page: Page, several_repos: str
) -> None:
    page.set_viewport_size({"width": 1440, "height": 500})
    page.goto(several_repos)
    rail = page.locator(".rail")
    groups = rail.locator("details")
    busy, idle = groups.first, groups.last
    expect(idle).not_to_have_attribute("open", "")
    folded = rail.evaluate("(node) => node.scrollHeight - node.clientHeight")
    idle.locator("summary").click()
    rail.evaluate("(node, top) => { node.scrollTop = top; }", folded + 15)
    # Further down than a column with the group folded can be scrolled.
    assert rail.evaluate("(node) => node.scrollTop") > folded + 10
    link = busy.locator("a").last
    box, every = link.bounding_box(), rail.locator(".every").bounding_box()
    assert box
    assert every
    assert box["y"] > every["y"] + every["height"] + 6
    page.mouse.click(box["x"] + 20, box["y"] + box["height"] / 2)
    expect(link).to_have_attribute("aria-current", "page")
    page.wait_for_load_state()
    expect(idle).to_have_attribute("open", "")
    assert _top(link) == pytest.approx(box["y"], abs=1)
    idle.locator("summary").click()
    page.goto(several_repos)
    expect(idle).not_to_have_attribute("open", "")
    page.goto(f"{several_repos}/r/teapot")
    expect(idle).to_have_attribute("open", "")  # the current repo is in it


def test_repo_column_slides_in_on_a_narrow_window(
    page: Page, several_repos: str
) -> None:
    page.set_viewport_size({"width": 900, "height": 900})
    page.goto(f"{several_repos}/r/orchard")
    rail = page.locator(".rail")
    expect(rail).to_be_hidden()
    button = page.get_by_role("button", name="Repos")
    button.click()
    expect(rail).to_be_visible()
    expect(rail.locator("a[aria-current=page]")).to_be_focused()
    page.keyboard.press("Escape")
    expect(rail).to_be_hidden()
    expect(button).to_be_focused()


def test_choosing_repos(page: Page, several_repos: str) -> None:
    page.goto(several_repos)
    page.evaluate("window.same = true")
    cards = page.locator(".mid .it[data-r=orchard]", has_text="Clean the press")
    link = page.locator(".rail a", has_text="orchard")
    pick = page.locator(".rail .pick")
    expect(cards).to_be_visible()
    pick.click()
    expect(link).to_be_hidden()
    expect(page.locator(".rail .choose input").first).to_be_focused()
    page.locator(".rail").get_by_label("orchard").uncheck()
    expect(cards).to_have_count(0)
    page.locator(".rail").get_by_label("teapot").uncheck()
    expect(pick).to_have_text("Choose repos2 hidden")
    page.locator(".rail .done").click()
    expect(pick).to_be_focused()
    expect(link).to_have_count(0)
    assert page.evaluate("window.same")  # the page was not loaded again
    page.reload()
    expect(cards).to_have_count(0)
    pick.click()
    expect(page.locator(".rail").get_by_label("teapot")).not_to_be_checked()
    page.locator(".rail").get_by_label("orchard").check()
    expect(cards).to_be_visible()
    page.keyboard.press("Escape")
    expect(link).to_be_visible()
    expect(pick).to_be_focused()


def test_escape_while_choosing_keeps_the_issue_open(
    page: Page, several_repos: str
) -> None:
    page.goto(f"{several_repos}/?open=orchard/orchard-pres")
    page.locator(".rail .pick").click()
    page.locator(".rail .done").focus()
    page.keyboard.press("Escape")
    expect(page.locator(".rail .choose")).to_be_hidden()
    expect(page.locator(".read h1")).to_have_text("Clean the press")


def test_choosing_repos_on_a_phone(page: Page, several_repos: str) -> None:
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(f"{several_repos}/repos")
    page.locator(".mid .pick").click()
    expect(page.locator(".mid h2").first).to_be_hidden()
    page.locator(".mid").get_by_label("orchard").uncheck()
    page.locator(".mid .done").click()
    expect(page.locator(".mid .pick")).to_have_text("Choose repos1 hidden")
    expect(page.locator(".mid .rp", has_text="orchard")).to_have_count(0)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", [1440, 390])
def test_accessibility_of_choosing_repos(
    page: Page, several_repos: str, scheme: str, width: int
) -> None:
    page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(f"{several_repos}/repos")
    page.locator(".pick:visible").first.click()
    check_accessibility(page)


@pytest.mark.parametrize("motion", ["no-preference", "reduce"])
def test_repo_column_has_the_focus_as_soon_as_it_opens(
    page: Page, several_repos: str, motion: Literal["no-preference", "reduce"]
) -> None:
    """A hidden link cannot have the focus, so the column is visible at once."""
    page.emulate_media(reduced_motion=motion)
    page.set_viewport_size({"width": 900, "height": 900})
    page.goto(f"{several_repos}/r/orchard")
    expect(page.locator(".rail")).to_be_hidden()
    assert page.evaluate(
        """() => {
            document.querySelector(".drawer").click();
            return document.activeElement.matches(".rail a[aria-current=page]");
        }"""
    )


@pytest.mark.parametrize(
    ("path", "text", "target"),
    [("/", "Go to the cards", "#cards"), ("/latest", "Go to the issue", "#read")],
)
def test_keyboard_can_skip_the_navigation(
    page: Page, several_repos: str, path: str, text: str, target: str
) -> None:
    page.goto(several_repos + path)
    page.keyboard.press("Tab")
    expect(page.get_by_text(text)).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator(target)).to_be_focused()


@pytest.mark.parametrize("path", ["/", "/latest", "/r/lighthouse", "/repos"])
@pytest.mark.parametrize("width", [1440, 900, 390])
def test_nothing_is_wider_than_the_window(
    page: Page, several_repos: str, path: str, width: int
) -> None:
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(several_repos + path)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_links_work_without_javascript(page: Page, several_repos: str) -> None:
    browser = page.context.browser
    assert browser is not None
    with browser.new_context(java_script_enabled=False) as context:
        plain = context.new_page()
        plain.goto(several_repos)
        plain.get_by_role("link", name="Closed").click()
        expect(plain).to_have_url(re.compile("/closed$"))
        plain.locator(".mid .it").nth(3).click()
        expect(plain).to_have_url(re.compile(r"/i/.*\?id="))
        expect(plain.locator(".read h1")).not_to_be_empty()


def test_only_the_server_is_asked(page: Page, several_repos: str) -> None:
    asked: list[str] = []
    page.on("request", lambda request: asked.append(request.url))
    page.goto(f"{several_repos}/i/orchard?id=orchard-pres")
    page.wait_for_load_state("networkidle")
    assert len(asked) > 3
    assert [url for url in asked if not url.startswith(several_repos)] == []
