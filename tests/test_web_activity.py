"""Tests for the calendar on the Metrics page of ``dcat web``, without a browser."""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from web_test_helpers import StoreFile

from dogcat.models import Status
from dogcat.web.activity import LEGEND, Activity, DayCell, build_activity
from dogcat.web.app import create_app
from dogcat.web.metrics import build_metrics
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

NOW = datetime(2026, 5, 20, 12).astimezone()  # a Wednesday
TODAY = NOW.date()


def _closed(store: StoreFile, short_id: str, at: datetime, title: str = "") -> None:
    store.add(
        short_id,
        title or short_id,
        status=Status.CLOSED,
        created_at=at - timedelta(hours=1),
        closed_at=at,
        updated_at=at,
    )


@pytest.fixture
def shop(tmp_path: Path) -> StoreFile:
    return StoreFile(tmp_path / "shop", "shop")


def _activity(store: StoreFile, day: str = "") -> Activity:
    repos = Stores([("shop", store.save())]).repos(history=True)
    return build_activity(build_metrics(repos, {}, NOW), repos, {"day": day})


def _cells(activity: Activity) -> dict[date, DayCell]:
    return {
        cell.day: cell
        for part in activity.parts
        for row in part.rows
        for cell in row.cells
        if cell
    }


def test_calendar_from_the_first_closed_issue(shop: StoreFile) -> None:
    """Whole weeks, without the days to come."""
    _closed(shop, "a", NOW - timedelta(days=9))  # a Monday
    _closed(shop, "b", NOW)
    activity = _activity(shop)
    cells = _cells(activity)
    assert min(cells) == date(2026, 5, 11)
    assert max(cells) == TODAY
    assert len(cells) == 10
    assert {x.day for x in cells.values() if x.closed} == {date(2026, 5, 11), TODAY}
    for part in activity.parts:
        for n, row in enumerate(part.rows):
            assert all(cell.day.weekday() == n for cell in row.cells if cell)


def test_calendar_has_at_most_52_weeks(shop: StoreFile) -> None:
    _closed(shop, "old", NOW - timedelta(days=500))
    _closed(shop, "a", NOW - timedelta(days=355))
    _closed(shop, "b", NOW)
    activity = _activity(shop)
    assert [len(x.months) for x in activity.parts] == [13] * 4
    assert sum(x.closed for x in _cells(activity).values()) == 2
    names = [name for part in activity.parts for name in part.months if name]
    assert names == [
        *("Jun", "Jul", "Aug", "Sep", "Oct", "Nov"),
        *("Dec", "Jan", "Feb", "Mar", "Apr", "May"),
    ]


def test_shades(shop: StoreFile) -> None:
    for back, count in enumerate((1, 4, 5, 20, 50)):
        for n in range(count):
            _closed(shop, f"i{back}x{n}", NOW - timedelta(days=back))
    cells = _cells(_activity(shop))
    shades = [cells[TODAY - timedelta(days=n)].shade for n in range(5)]
    assert shades == [1, 1, 2, 3, 4]
    assert LEGEND == ("0", "1-4", "5-19", "20-49", "50+")


def test_issues_of_a_day(shop: StoreFile) -> None:
    """The last one first, with the nearest days that have any."""
    _closed(shop, "a", NOW - timedelta(days=9))
    _closed(shop, "b", NOW - timedelta(days=3, hours=2))
    _closed(shop, "c", NOW - timedelta(days=3))
    _closed(shop, "d", NOW)
    activity = _activity(shop, "2026-05-17")
    assert [x.issue.id for x in activity.closed] == ["c", "b"]
    assert (activity.before, activity.after) == (date(2026, 5, 11), TODAY)


@pytest.mark.parametrize(
    "day", ["", "<b>", "2026-13-01", "2026-05-18", "2020-01-01", "2030-01-01"]
)
def test_another_day_is_the_last_with_closed_issues(shop: StoreFile, day: str) -> None:
    """One that is not a date, has no closed issues, or is not in the calendar."""
    _closed(shop, "a", NOW - timedelta(days=9))
    _closed(shop, "b", NOW - timedelta(days=1))
    activity = _activity(shop, day)
    assert activity.chosen == date(2026, 5, 19)
    assert (activity.before, activity.after) == (date(2026, 5, 11), None)


def test_nothing_was_closed(shop: StoreFile) -> None:
    shop.add("a", "a")
    assert _activity(shop) == Activity()


def test_pages(shop: StoreFile, tmp_path: Path) -> None:
    """Links to days keep the repo, and only a page of several repos has badges."""
    now = datetime.now(UTC)
    _closed(shop, "a", now, "Paint <the> door")
    barn = StoreFile(tmp_path / "barn", "barn")
    barn.add("b", "Still open")
    sources = [("shop", shop.save()), ("barn", barn.save())]
    client = create_app(Stores(sources)).test_client()
    today = now.astimezone().date().isoformat()
    html = client.get("/metrics?view=activity").text
    assert f'href="/metrics?view=activity&amp;day={today}#day"' in html
    assert "Paint &lt;the&gt; door" in html
    assert re.search(r'class="done-at".*class="rn ', html)
    html = client.get("/metrics?view=activity&repo=shop").text
    assert f'href="/metrics?repo=shop&amp;view=activity&amp;day={today}#day"' in html
    assert re.search(r'class="done-at".*class="iid">shop-a<', html)
    html = client.get("/metrics?view=activity&repo=barn").text
    assert "No closed issues." in html
    client = create_app(Stores(sources[:1], single=True)).test_client()
    assert 'class="iid">shop-a<' in client.get("/metrics?view=activity").text
