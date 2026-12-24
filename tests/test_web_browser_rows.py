"""Tests for how the facts of a row wrap on a phone in ``dcat web``."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from web_test_helpers import StoreFile, running

from dogcat.models import IssueType, Status
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from playwright.sync_api import Page

pytestmark = pytest.mark.browser

_LONG = "Repair the wooden bridge"
_SHORT = "Buy nails"

# The edges of a part of a row, without the space around it.
_EDGES = """(x) => {
  const { left, right, top, bottom } = x.getBoundingClientRect();
  return { left, right, top, bottom };
}"""
# The left edge of the facts, the count, and the end of the text before the count.
_COUNT = """(row) => {
  const count = row.querySelector(".cc");
  const before = document.createRange();
  before.setStart(row.querySelector("small"), 0);
  before.setEndAfter(row.querySelector(".lb"));
  const texts = [...before.getClientRects()].filter((x) => x.width > 5);
  const last = texts.at(-1);
  const at = count.getBoundingClientRect();
  return {
    wrapped: at.top > last.bottom - 5,
    start: row.querySelector("small").getBoundingClientRect().left,
    left: at.left,
    gap: at.left - last.right,
  };
}"""


@pytest.fixture
def town(tmp_path: Path) -> Generator[str]:
    """Return the address of two repos with the same two issues in both."""
    river = StoreFile(tmp_path / "river", "river")
    forest = StoreFile(tmp_path / "forest", "forest")
    facts: dict[str, Any] = {"issue_type": IssueType.FEATURE, "status": Status.CLOSED}
    labels = ["carpentry", "maintenance", "outdoors", "volunteers"]
    river.add("aaa1", _LONG, labels=labels, **facts)
    forest.add("bbb2", _LONG, labels=labels, external_ref="river-aaa1", **facts)
    river.add("ccc3", _SHORT, status=Status.CLOSED)
    forest.add("ddd4", _SHORT, status=Status.CLOSED, external_ref="river-ccc3")
    for n in range(12):
        river.add(f"p{n}", f"Plank {n}", labels=["x" * (n + 18)], comments=["Cut."])
    with running(Stores([("river", river.save()), ("forest", forest.save())])) as url:
        yield url


@pytest.mark.parametrize("width", [428, 390])
def test_two_badges_and_the_facts(page: Page, town: str, width: int) -> None:
    """Long facts wrap only at the whole width, with both badges on a line below."""
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(f"{town}/closed")

    def edges(title: str, part: str) -> dict[str, float]:
        row = page.locator(".mid .it", has_text=title)
        assert row.locator(".rn").count() == 2
        return row.locator(part).evaluate(_EDGES)

    title, facts, badges = (edges(_LONG, x) for x in ("b", "small", ".rns"))
    assert facts["top"] >= title["bottom"]
    one_line = facts["bottom"] - facts["top"] < 25
    whole = facts["right"] - facts["left"] > 0.9 * (title["right"] - title["left"])
    assert one_line or whole
    assert badges["top"] >= facts["bottom"]
    assert abs(badges["right"] - title["right"]) < 2
    title, facts, badges = (edges(_SHORT, x) for x in ("b", "small", ".rns"))
    assert facts["top"] >= title["bottom"]
    assert badges["top"] < facts["bottom"]
    assert facts["right"] <= badges["left"]


def test_a_wrapped_comment_count(page: Page, town: str) -> None:
    """It starts where the facts do, and beside them it has a gap."""
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(f"{town}/ready")
    rows = page.locator(".mid .it", has_text="Plank")
    found = [row.evaluate(_COUNT) for row in rows.all()]
    wrapped = [x for x in found if x["wrapped"]]
    beside = [x for x in found if not x["wrapped"]]
    assert wrapped
    assert beside
    assert all(abs(x["left"] - x["start"]) < 1 for x in wrapped), wrapped
    assert all(8 <= x["gap"] <= 10 for x in beside), beside
