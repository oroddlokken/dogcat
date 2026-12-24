"""Tests for changing a part of a page of ``dcat web`` while a person reads it."""

from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.browser

_ISSUE = "/r/orchard?open=orchard/orchard-pres"

# An update at every step of the scroll, so the speed of the machine does not matter.
# The end is 30 frames without a step: a stopped scroll may send no "scrollend". It
# returns how far the part scrolled, and how many updates there were.
_SCROLL_DURING_UPDATES = """async (part) => {
  const beside = document.querySelector("script[src$='/live.js']").src;
  const { undisturbed } = await import(new URL("morph.js", beside).href);
  const frame = () => new Promise(requestAnimationFrame);
  part.scrollTop = 20;
  await frame();
  await frame();
  let updates = 0;
  part.addEventListener("scroll", () => { updates += 1; undisturbed(() => {}); });
  part.scrollBy({ top: 400, behavior: "smooth" });
  for (let still = 0, last = 20; still < 30; last = part.scrollTop) {
    await frame();
    still = part.scrollTop === last ? still + 1 : 0;
  }
  return [Math.round(part.scrollTop - 20), updates];
}"""

# The browser can also keep rows in place itself. This turns that off, to test the
# script.
_ADD_ABOVE = """async (part) => {
  const beside = document.querySelector("script[src$='/live.js']").src;
  const { undisturbed } = await import(new URL("morph.js", beside).href);
  part.style.overflowAnchor = "none";
  part.scrollTop = 200;
  const rows = [...part.querySelectorAll(".it")];
  const seen = rows.find((x) => x.getBoundingClientRect().top > 200);
  const before = seen.getBoundingClientRect().top;
  undisturbed(() => rows[0].before(rows[0].cloneNode(true)));
  return [seen.getBoundingClientRect().top - before, part.scrollTop - 200];
}"""


@pytest.fixture
def low_page(page: Page, several_repos: str) -> Page:
    """Return a page where the list and the issue are much longer than the window."""
    page.set_viewport_size({"width": 1440, "height": 300})
    page.goto(several_repos + _ISSUE)
    expect(page.locator(".read h1")).to_have_text("Clean the press")
    return page


@pytest.mark.parametrize("part", [".mid", ".read"])
def test_a_smooth_scroll_gets_its_full_distance(low_page: Page, part: str) -> None:
    moved, updates = low_page.locator(part).evaluate(_SCROLL_DURING_UPDATES)
    assert moved == 400
    assert updates > 1


def test_rows_stay_in_place_when_one_is_added_above(low_page: Page) -> None:
    shift, scrolled = low_page.locator(".mid").evaluate(_ADD_ABOVE)
    assert abs(shift) < 1
    assert scrolled > 20
