"""Tests that every control of ``dcat web`` answers the pointer."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

import pytest

if TYPE_CHECKING:
    from playwright.sync_api import Locator, Page

pytestmark = pytest.mark.browser

_OPEN = "open=orchard/orchard-pres"
_PAGES = [
    f"/?{_OPEN}",
    f"/ready?{_OPEN}",
    f"/latest?{_OPEN}",
    f"/closed?{_OPEN}",
    f"/r/orchard?{_OPEN}",
    f"/graph?repo=orchard&{_OPEN}",
]
# One of each kind of control in view: the same tag and class in the same place.
# "Show more" is not in it, since rows replace it when it is scrolled into view. Nor is
# the button for the title, which only the keyboard can reach: the title itself is.
_MARK = """() => {
  const seen = new Set();
  for (const x of document.querySelectorAll("button, summary, a, h1:has(+ .retitle)")) {
    const kind = [x, x.parentElement, x.closest("details, section, nav, aside")]
      .map((y) => y?.tagName + "." + y?.className).join(" ");
    const chosen = x.matches("[aria-current], [aria-pressed=true], :disabled");
    const other = x.querySelector(".it[aria-current]")
      || x.closest(".logo, .skip, .older, .retitle");
    if (chosen || other || seen.has(kind) || !x.checkVisibility()) continue;
    seen.add(kind);
    x.dataset.kind = kind;
  }
  return [...seen];
}"""
_LOOK = """(x) => JSON.stringify([x, ...x.querySelectorAll("*")].map((y) => {
  const s = getComputedStyle(y);
  return [s.backgroundColor, s.boxShadow, s.outline, s.borderColor, s.color,
    s.textDecoration];
}))"""


def _looks(page: Page, control: Locator) -> tuple[str, str, str]:
    """Return how a control looks at rest, under the pointer and when pressed."""
    control.scroll_into_view_if_needed()
    page.mouse.move(0, 0)
    rest = control.evaluate(_LOOK)
    control.hover()
    over = control.evaluate(_LOOK)
    page.mouse.down()
    pressed = control.evaluate(_LOOK)
    # Released somewhere else, so that nothing is opened.
    page.mouse.move(0, 0)
    page.mouse.up()
    return rest, over, pressed


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("path", _PAGES)
def test_every_control_answers(
    page: Page, several_repos: str, path: str, scheme: Literal["light", "dark"]
) -> None:
    page.set_viewport_size({"width": 1440, "height": 900})
    page.emulate_media(color_scheme=scheme)
    page.goto(several_repos + path)
    kinds = page.evaluate(_MARK)
    assert len(kinds) > 8
    wrong: list[str] = []
    for kind in kinds:
        rest, over, pressed = _looks(page, page.locator(f'[data-kind="{kind}"]'))
        if over == rest:
            wrong.append(f"no hover: {kind}")
        if pressed == over:
            wrong.append(f"no press: {kind}")
    assert not wrong


def test_a_hovered_row_is_not_like_the_selected_one(
    page: Page, several_repos: str
) -> None:
    page.goto(f"{several_repos}/ready?{_OPEN}")
    colour = "(x) => getComputedStyle(x).backgroundColor"
    row = page.locator(".mid .it:not([aria-current])").first
    row.hover()
    selected = page.locator(".mid .it[aria-current]").first
    assert row.evaluate(colour) != selected.evaluate(colour)


def test_a_hovered_card_of_the_graph_does_not_look_ready(
    page: Page, several_repos: str
) -> None:
    """A bar at the left of a card there means that the issue is ready."""
    page.goto(f"{several_repos}/graph?repo=orchard")
    card = page.locator(".graph .place .it:not(.s-ready, [aria-current])").first
    shadow = "(x) => getComputedStyle(x).boxShadow"
    before = card.evaluate(shadow)
    card.hover()
    assert card.evaluate(shadow) == before
    assert card.evaluate("(x) => getComputedStyle(x).outlineWidth") == "2px"
