"""Tests for the numbers on the Metrics page of ``dcat web``, without HTML."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

import pytest
from web_test_helpers import StoreFile

from dogcat.models import Status
from dogcat.web.metrics import (
    Metrics,
    Timeline,
    build_metrics,
    end_of,
    start_of,
)
from dogcat.web.references import Key
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

NOW = datetime(2026, 5, 20, 12).astimezone()


def _ago(**time: float) -> datetime:
    return NOW - timedelta(**time)


class History(StoreFile):
    """A store whose issues have events."""

    def event(self, issue_id: str, when: datetime, old: str | None, new: str) -> None:
        """Add the event of a changed status."""
        kind = "created" if old is None else "closed" if new == "closed" else "updated"
        self.records.append(
            {
                "record_type": "event",
                "event_type": kind,
                "issue_id": issue_id,
                "timestamp": when.isoformat(),
                "by": "Kim",
                "changes": {"status": {"old": old, "new": new}},
            }
        )

    def through(self, short_id: str, *steps: tuple[datetime, str], **more: Any) -> str:
        """Add an issue that got each status at a time, the first when created."""
        created, last = steps[0][0], steps[-1]
        closed = {"closed_at": last[0]} if last[1] == "closed" else {}
        fields: dict[str, Any] = {
            "created_at": created,
            "updated_at": last[0],
            "status": Status(last[1]),
            **closed,
            **more,
        }
        full_id = self.add(short_id, short_id, **fields)
        old = None
        for when, status in steps:
            self.event(full_id, when, old, status)
            old = status
        return full_id


@pytest.fixture
def shop(tmp_path: Path) -> History:
    return History(tmp_path / "shop", "shop")


def _metrics(*stores: StoreFile, pairs: dict[Key, Key] | None = None) -> Metrics:
    sources = [(x.namespace, x.save()) for x in stores]
    return build_metrics(Stores(sources).repos(history=True), pairs or {}, NOW)


def _only(store: StoreFile) -> Timeline:
    (timeline,) = _metrics(store).timelines
    return timeline


def _statuses(timeline: Timeline) -> list[str]:
    return [x.status for x in timeline.spans]


def test_statuses_over_time(shop: History) -> None:
    created, started, closed = _ago(hours=9), _ago(hours=3), _ago(hours=1)
    shop.through("a", (created, "open"), (started, "in_progress"), (closed, "closed"))
    issue = _only(shop)
    assert issue.spans == (
        ("open", created, started),
        ("in_progress", started, closed),
        ("closed", closed, None),
    )
    assert issue.hours_to_close == 8


def test_an_issue_without_events_was_open_until_it_was_closed(shop: History) -> None:
    shop.add(
        "a",
        "a",
        created_at=_ago(days=4),
        updated_at=_ago(days=1),
        closed_at=_ago(days=2),
        status=Status.CLOSED,
    )
    issue = _only(shop)
    assert _statuses(issue) == ["open", "closed"]
    assert issue.spans[1].start == _ago(days=2)
    assert issue.hours_to_close == 48


def test_a_deferred_issue_without_events_was_always_deferred(shop: History) -> None:
    shop.add("a", "a", status=Status.DEFERRED)
    assert _statuses(_only(shop)) == ["deferred"]


def test_a_status_without_an_event_is_from_the_last_update(shop: History) -> None:
    full_id = shop.add(
        "a",
        "a",
        created_at=_ago(days=4),
        updated_at=_ago(days=1),
        status=Status.IN_REVIEW,
    )
    shop.event(full_id, _ago(days=3), "open", "in_progress")
    issue = _only(shop)
    assert _statuses(issue) == ["open", "in_progress", "in_review"]
    assert issue.spans[-1].start == _ago(days=1)


def test_a_reopened_issue_was_closed_in_between(shop: History) -> None:
    shop.through(
        "a",
        (_ago(days=9), "open"),
        (_ago(days=6), "closed"),
        (_ago(days=4), "open"),
        (_ago(days=1), "closed"),
    )
    metrics = _metrics(shop)
    assert [metrics.open_at(_ago(days=n)) for n in (10, 8, 5, 3, 0)] == [0, 1, 0, 1, 0]
    assert metrics.closed_by_day == {_ago(days=1).date(): 1}
    assert metrics.timelines[0].hours_to_close == 8 * 24


def test_a_clock_that_was_wrong_gives_no_negative_time(shop: History) -> None:
    full_id = shop.add(
        "a",
        "a",
        created_at=_ago(days=2),
        updated_at=_ago(days=3),
        closed_at=_ago(days=3),
        status=Status.CLOSED,
    )
    shop.event(full_id, _ago(days=3), "open", "closed")
    issue = _only(shop)
    assert issue.hours_to_close == 0
    assert all(x.end is None or x.start <= x.end for x in issue.spans)


def test_created_and_closed_on_a_day(shop: History) -> None:
    for n in range(3):
        shop.through(f"a{n}", (_ago(days=n), "open"), (_ago(days=n), "closed"))
    shop.add("open", "open", created_at=_ago(days=1), updated_at=_ago(days=1))
    metrics = _metrics(shop)
    days = [_ago(days=n).date() for n in range(4)]
    assert [metrics.created_by_day[x] for x in days] == [1, 2, 1, 0]
    assert [metrics.closed_by_day[x] for x in days] == [1, 1, 1, 0]


def test_without_issues(shop: History) -> None:
    metrics = _metrics(shop)
    assert metrics.today == NOW.date()
    assert metrics.open_at(NOW) == 0


def test_the_same_work_in_two_repos_counts_once(shop: History, tmp_path: Path) -> None:
    barn = History(tmp_path / "barn", "barn")
    shop.add("a", "Mend the roof")
    barn.add("b", "Mend the roof", external_ref="shop-a")
    named, other = Key("shop", "shop-a"), Key("barn", "barn-b")
    pairs = {named: named, other: named}
    for stores in ((shop, barn), (barn, shop)):
        assert [x.key for x in _metrics(*stores, pairs=pairs).timelines] == [named]
    # The repo of the issue that is named is hidden.
    assert [x.key for x in _metrics(barn, pairs=pairs).timelines] == [other]


def test_timelines_are_kept_until_the_store_changes(shop: History) -> None:
    shop.add("a", "a")
    stores = Stores([("shop", shop.save())])
    before = stores.repos(history=True)[0].timelines
    assert stores.repos(history=True)[0].timelines is before
    shop.add("b", "b")
    shop.save()
    assert len(stores.repos(history=True)[0].timelines) == 2


def test_timelines_need_the_history(shop: History) -> None:
    shop.add("a", "a")
    repo = Stores([("shop", shop.save())]).repos()[0]
    with pytest.raises(RuntimeError, match="history=True"):
        _ = repo.timelines


def test_a_day_ends_when_the_next_one_starts() -> None:
    day = date(2026, 3, 29)  # shorter than 24 hours in most of Europe
    assert end_of(day) == start_of(day + timedelta(days=1))
    assert start_of(day).date() == day
