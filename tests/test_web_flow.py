"""Tests for Flow, a view of the metrics of ``dcat web``, without a browser."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from web_test_helpers import StoreFile

from dogcat.models import Status
from dogcat.web.app import create_app
from dogcat.web.flow import Flow, build_flow, duration
from dogcat.web.metrics import build_metrics
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

NOW = datetime.now(UTC).astimezone().replace(hour=12, minute=0)


@pytest.fixture
def shop(tmp_path: Path) -> StoreFile:
    return StoreFile(tmp_path / "shop", "shop")


def add_through(
    store: StoreFile, short_id: str, *steps: tuple[str, float], days: float = 1
) -> None:
    """Add an issue that had each status for some hours, and was closed ``days`` ago."""
    when = closed = NOW - timedelta(days=days)
    when -= timedelta(hours=sum(hours for _, hours in steps))
    full_id = store.add(
        short_id,
        f"Title {short_id}",
        status=Status.CLOSED,
        created_at=when,
        updated_at=closed,
        closed_at=closed,
    )
    old = None
    for status, hours in (*steps, ("closed", 0)):
        store.records.append(
            {
                "record_type": "event",
                "event_type": "updated" if old else "created",
                "issue_id": full_id,
                "timestamp": when.isoformat(),
                "changes": {"status": {"old": old, "new": status}},
            }
        )
        old = status
        when += timedelta(hours=hours)


def _flow(store: StoreFile) -> Flow:
    repos = Stores([("shop", store.save())]).repos(history=True)
    return build_flow(build_metrics(repos, {}, NOW), repos, {})


def _groups(flow: Flow) -> dict[str, dict[str, int]]:
    return {
        part.name: {x.text: x.issues for x in part.times if x.issues}
        for part in flow.parts
    }


def test_time_in_each_part(shop: StoreFile) -> None:
    """Two times in progress are added, and only those in review count there."""
    steps = [("in_progress", 0.4), ("in_review", 2), ("in_progress", 0.8)]
    add_through(shop, "a", ("open", 30), *steps)
    add_through(shop, "b", ("open", 0.01), ("in_progress", 0.1))
    assert _groups(_flow(shop)) == {
        "Before start": {"under 5 min": 1, "1-7 days": 1},
        "In progress": {"5-15 min": 1, "1-4 h": 1},
        "In review": {"1-4 h": 1},
    }


def test_issues_that_do_not_count(shop: StoreFile) -> None:
    """Never in progress, closed before these weeks, and still open."""
    add_through(shop, "a", ("open", 5))
    add_through(shop, "b", ("open", 5), ("in_progress", 1), days=91)
    shop.add("c", "c", status=Status.IN_PROGRESS)
    assert _flow(shop) == Flow([], [])


def test_the_longest_are_first_with_their_real_statuses(shop: StoreFile) -> None:
    for n in range(12):
        add_through(shop, f"i{n}", ("open", 500), ("in_progress", n + 1))
    add_through(shop, "x", ("in_progress", 0.5), ("deferred", 240), ("in_progress", 1))
    longest = _flow(shop).longest
    assert [x.issue.id for x in longest[:3]] == ["x", "i11", "i10"]
    assert len(longest) == 10
    assert longest[0].time == "10d"
    assert longest[0].split == [
        ("before start", "<1m"),
        ("in progress", "2h"),
        ("deferred", "10d"),
    ]


@pytest.mark.parametrize(
    ("hours", "text"),
    [
        (0, "<1m"),
        (0.5, "30m"),
        (0.999, "1h"),
        (23.4, "23h"),
        (23.6, "1d"),
        (240, "10d"),
    ],
)
def test_durations(hours: float, text: str) -> None:
    assert duration(hours) == text


def test_pages(shop: StoreFile, tmp_path: Path) -> None:
    """All repos have a badge, and one repo the ID."""
    add_through(shop, "a", ("open", 1), ("in_progress", 1))
    idle = StoreFile(tmp_path / "idle", "idle")
    idle.add("b", "b")
    sources = [("shop", shop.save()), ("idle", idle.save())]
    several = create_app(Stores(sources)).test_client()
    single = create_app(Stores(sources[:1], single=True)).test_client()
    every = several.get("/metrics?view=flow").text
    assert 'class="long" href="/i/shop?id=shop-a"' in every
    assert 'title="shop"' in every
    for html in (
        several.get("/metrics?view=flow&repo=shop").text,
        single.get("/metrics?view=flow").text,
    ):
        assert '<span class="iid">shop-a</span>' in html
        assert "In review" not in html
    empty = several.get("/metrics?view=flow&repo=idle").text
    assert "No closed issues that were in progress." in empty
