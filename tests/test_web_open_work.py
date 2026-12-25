"""Tests for Open work on the Metrics page of ``dcat web``, without a browser."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import pytest
from web_test_helpers import StoreFile

from dogcat.models import IssueType, Status
from dogcat.web.app import create_app
from dogcat.web.metrics import build_metrics
from dogcat.web.open_work import OpenWork, build_open_work
from dogcat.web.references import Key
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

NOW = datetime.now().astimezone()


def _ago(**time: float) -> datetime:
    return NOW - timedelta(**time)


@pytest.fixture
def shop(tmp_path: Path) -> StoreFile:
    return StoreFile(tmp_path / "shop", "shop")


def _open(store: StoreFile, short_id: str, days: float, **fields: Any) -> str:
    """Add an issue that was created ``days`` ago and not changed since."""
    times: dict[str, Any] = {
        "created_at": _ago(days=days),
        "updated_at": _ago(days=days),
    }
    return store.add(short_id, short_id, **(times | fields))


def _closed(
    store: StoreFile, short_id: str, days: float, hours: float = 1, **fields: Any
) -> str:
    """Add an issue that was in progress from its creation until it was closed."""
    created, closed = _ago(days=days, hours=hours), _ago(days=days)
    times: dict[str, Any] = {
        "created_at": created,
        "updated_at": closed,
        "closed_at": closed,
    }
    full_id = store.add(short_id, short_id, status=Status.CLOSED, **(times | fields))
    for when, old, new in (
        (created, None, "in_progress"),
        (closed, "in_progress", "closed"),
    ):
        store.records.append(
            {
                "record_type": "event",
                "event_type": "updated",
                "issue_id": full_id,
                "timestamp": when.isoformat(),
                "changes": {"status": {"old": old, "new": new}},
            }
        )
    return full_id


def _work(*stores: StoreFile, pairs: dict[Key, Key] | None = None) -> OpenWork:
    sources = [(x.namespace, x.save()) for x in stores]
    repos = Stores(sources).repos(history=True)
    return build_open_work(build_metrics(repos, pairs or {}, NOW), repos, {})


def _lists(work: OpenWork) -> dict[str, list[tuple[str, str]]]:
    return {x.title: [(row.issue.id, row.fact) for row in x.rows] for x in work.lists}


def test_open_issues_by_age_and_state(shop: StoreFile) -> None:
    """An age at a limit is in the group above it."""
    _open(shop, "new", 0.5)
    _open(shop, "work", 1, status=Status.IN_PROGRESS)
    late = _open(shop, "late", 400, status=Status.DEFERRED)
    shop.depend(_open(shop, "held", 400), late)
    shop.depend(_open(shop, "wait", 400), "shop-new")
    _open(shop, "zzz", 400, snoozed_until=NOW + timedelta(days=9))
    _closed(shop, "done", 400)
    ages = {x.text: (x.go, x.stop, x.later) for x in _work(shop).ages}
    assert ages["under 1 day"] == (1, 0, 0)
    assert ages["1-3 days"] == (1, 0, 0)
    # A deferred issue does not block.
    assert ages["over 180 days"] == (1, 1, 2)
    assert sum(sum(x) for x in ages.values()) == 6


def test_in_progress_too_long(shop: StoreFile) -> None:
    """Longer than 95% of the closed issues of the repo were."""
    for n in range(20):
        _closed(shop, f"c{n}", 1, hours=n + 1)
    _open(shop, "in", 19.5 / 24, status=Status.IN_PROGRESS)
    _open(shop, "out", 20.5 / 24, status=Status.IN_PROGRESS)
    _open(shop, "view", 3, status=Status.IN_REVIEW)
    assert _lists(_work(shop)) == {
        "In progress too long": [
            ("view", "in review for 3d"),
            ("out", "in progress for 20h"),
        ]
    }


def test_no_limit_with_few_closed_issues(shop: StoreFile) -> None:
    for n in range(19):
        _closed(shop, f"c{n}", 1)
    _open(shop, "a", 300, status=Status.IN_PROGRESS)
    _open(shop, "b", 80)
    assert _lists(_work(shop)) == {}
    _closed(shop, "one-more", 1)
    assert list(_lists(_work(shop))) == ["In progress too long", "Forgotten"]


def test_high_priority_that_waits(shop: StoreFile) -> None:
    """Something of a lower priority was closed after it was created."""
    _closed(shop, "low", 5, priority=2)
    _open(shop, "old", 6, priority=1)
    _open(shop, "new", 4, priority=0)
    _open(shop, "p2", 6, priority=2)
    _open(shop, "off", 6, priority=1, status=Status.DEFERRED)
    epic = _open(shop, "epic", 6, priority=1, issue_type=IssueType.EPIC)
    _open(shop, "part", 6, parent=epic, status=Status.IN_PROGRESS)
    assert _lists(_work(shop)) == {"P0 and P1, not started": [("old", "waited 6d")]}


def test_blockers(shop: StoreFile) -> None:
    """The number has those that wait indirectly, and only open ones."""
    a, b, c = (_open(shop, x, 2) for x in "abc")
    shop.depend(b, a)
    shop.depend(c, b)
    shop.depend(_closed(shop, "done", 1), a)
    shop.depend(_open(shop, "free", 2), "shop-done")
    assert _lists(_work(shop)) == {
        "Blockers": [
            ("a", "blocks 2, unchanged for 2d"),
            ("b", "blocks 1, unchanged for 2d"),
        ]
    }


def test_ended_snoozes(shop: StoreFile) -> None:
    """Not one that goes on, or one that was changed after it ended."""
    _open(shop, "past", 9, snoozed_until=_ago(days=2))
    _open(shop, "next", 9, snoozed_until=NOW + timedelta(days=2))
    _open(shop, "seen", 9, snoozed_until=_ago(days=2), updated_at=_ago(days=1))
    assert _lists(_work(shop)) == {"Snooze ended": [("past", "ended 2d ago")]}


def test_forgotten(shop: StoreFile) -> None:
    """More were closed since the last change than while 95% of the others waited."""
    for n in range(20):
        _closed(shop, f"c{n}", 20 - n)
    _open(shop, "one", 1.5)
    _open(shop, "none", 0.5)
    _open(shop, "off", 9.5, status=Status.DEFERRED)
    _open(shop, "zzz", 9.5, snoozed_until=NOW + timedelta(days=2))
    assert _lists(_work(shop)) == {
        "Forgotten": [
            ("off", "deferred, unchanged for 9d"),
            ("one", "unchanged for 1d"),
        ]
    }


def test_forgotten_after_90_days_in_a_quiet_repo(shop: StoreFile) -> None:
    """Nothing was closed, so no other issue has passed them."""
    _open(shop, "in", 89.9)
    _open(shop, "out", 90.1)
    _open(shop, "off", 200, status=Status.DEFERRED)
    _open(shop, "work", 200, status=Status.IN_PROGRESS)
    assert _lists(_work(shop)) == {
        "Forgotten": [
            ("off", "deferred, unchanged for 200d"),
            ("out", "unchanged for 90d"),
        ]
    }


def test_forgotten_is_the_last_list(shop: StoreFile) -> None:
    epic = _open(shop, "epic", 2, issue_type=IssueType.EPIC)
    _closed(shop, "part", 1, parent=epic)
    _open(shop, "old", 200)
    assert list(_lists(_work(shop))) == ["Epics nearly done", "Forgotten"]


def test_an_issue_in_another_list_is_not_forgotten_too(shop: StoreFile) -> None:
    for n in range(20):
        _closed(shop, f"c{n}", 20 - n)
    blocker = _open(shop, "a", 15)
    shop.depend(_open(shop, "b", 0.1), blocker)
    assert list(_lists(_work(shop))) == ["Blockers"]


def test_epics_nearly_done(shop: StoreFile) -> None:
    for name, closed, left in (("most", 3, 1), ("half", 2, 1), ("all", 1, 0)):
        epic = _open(shop, name, 2, issue_type=IssueType.EPIC)
        for n in range(closed):
            _closed(shop, f"{name}{n}", 1, parent=epic)
        for n in range(left):
            _open(shop, f"{name}-left{n}", 1, parent=epic)
    _open(shop, "none", 2, issue_type=IssueType.EPIC)
    assert _lists(_work(shop)) == {
        "Epics nearly done": [("all", "1 of 1 closed"), ("most", "3 of 4 closed")]
    }


def test_the_same_work_in_two_repos_is_one_issue(
    shop: StoreFile, tmp_path: Path
) -> None:
    """The limits still are from all issues of each repo."""
    barn = StoreFile(tmp_path / "barn", "barn")
    pairs: dict[Key, Key] = {}
    for n in range(20):
        _closed(shop, f"c{n}", 20 - n)
        _closed(barn, f"c{n}", 20 - n)
        named = Key("shop", f"shop-c{n}")
        pairs |= {named: named, Key("barn", f"barn-c{n}"): named}
    _open(shop, "same", 9.5)
    _open(barn, "same", 9.5)
    named = Key("shop", "shop-same")
    pairs |= {named: named, Key("barn", "barn-same"): named}
    _open(barn, "own", 9.5)
    rows = _work(shop, barn, pairs=pairs).lists[0].rows
    assert {(x.repo.name, x.issue.id) for x in rows} == {
        ("shop", "same"),
        ("barn", "own"),
    }


def test_page(shop: StoreFile) -> None:
    """The first five of a list are shown, and the rest are folded."""
    for n in range(7):
        _open(shop, f"n{n}", 9, snoozed_until=_ago(days=n + 1))
    source = ("shop", shop.save())
    for single in (False, True):
        client = create_app(Stores([source], single=single)).test_client()
        html = client.get("/metrics?view=open").text
        assert "Snooze ended (7)" in html
        shown, folded = html.split('<details class="shut"><summary>2 more')
        assert shown.count('class="ow-row"') == 5
        assert folded.count('class="ow-row"') == 2
        assert 'href="/i/shop?id=shop-n0"' in folded
        assert ('class="rn ' in shown) is not single


def test_page_without_open_issues(shop: StoreFile) -> None:
    _closed(shop, "a", 1)
    client = create_app(Stores([("shop", shop.save())])).test_client()
    html = client.get("/metrics?view=open").text
    assert "No open issues." in html
    assert "Open issues by age" not in html
