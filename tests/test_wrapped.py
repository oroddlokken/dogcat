"""Tests for the numbers of ``dcat wrapped``."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

import pytest

from dogcat.event_log import EventRecord
from dogcat.models import Issue, IssueType, Status
from dogcat.wrapped import (
    OpenToClose,
    Ranked,
    RepoData,
    SlowestIssue,
    Span,
    Stats,
    build,
    default_range,
    load_repo,
    persona,
)

if TYPE_CHECKING:
    from pathlib import Path

START, END = date(2026, 1, 1), date(2026, 12, 31)
ANN, BOB = "ann@example.com", "bob"


def at(day: str, hour: int = 12) -> datetime:
    """Return a local time."""
    return datetime.fromisoformat(f"{day}T{hour:02d}:00:00").astimezone()


def issue(
    id_: str,
    created: str = "2026-03-02",
    closed: str | None = None,
    by: str = ANN,
    **fields: Any,
) -> Issue:
    values: dict[str, Any] = {
        "namespace": "ns",
        "created_at": at(created),
        "created_by": by,
    }
    if closed:
        values |= {
            "status": Status.CLOSED,
            "closed_at": at(closed, 13),
            "closed_by": by,
        }
    return Issue(id=id_, title=f"Title {id_}", **(values | fields))


def event(
    day: str,
    kind: str = "updated",
    by: str | None = ANN,
    id_: str = "ns-x",
    hour: int = 12,
    **changes: tuple[str, str],
) -> EventRecord:
    return EventRecord(
        kind,
        id_,
        at(day, hour).isoformat(),
        by,
        changes={k: {"old": old, "new": new} for k, (old, new) in changes.items()},
    )


def recap(
    issues: list[Issue], events: list[EventRecord] | None = None, *who: str
) -> Stats:
    repo = RepoData("repo", issues, events or [])
    return build([repo], START, END, frozenset(who) or None)


PEOPLE = (
    issue("a", closed="2026-03-02"),
    issue("b", closed="2026-03-03", by=BOB),
    issue("c", closed="2026-03-04", by="eve"),
    issue("d", closed="2026-03-05", closed_by=BOB),
)


@pytest.mark.parametrize(
    ("who", "opened", "closed"),
    [((ANN,), 2, 1), ((ANN, BOB), 3, 3), ((), 4, 4), (("nobody",), 0, 0)],
)
def test_identities_are_combined(
    who: tuple[str, ...], opened: int, closed: int
) -> None:
    stats = recap(list(PEOPLE), None, *who)
    assert (stats.opened, stats.closed) == (opened, closed)


def test_top_closers() -> None:
    stats = recap([*PEOPLE, issue("e", closed="2026-03-05", closed_by=None)])
    assert stats.closed == 5
    assert stats.closers == [
        Ranked(BOB, 2, 0.4),
        Ranked(ANN, 1, 0.2),
        Ranked("eve", 1, 0.2),
    ]


def test_events_count_by_who_made_them() -> None:
    events = [event("2026-05-01"), event("2026-05-02", by=BOB)]
    assert recap([], events, ANN).active_days == 1
    assert recap([], [*events, event("2026-05-03", by=None)]).active_days == 3


def test_deleted_issues_are_left_out() -> None:
    gone = issue("a", closed="2026-03-02", status=Status.TOMBSTONE)
    stats = recap([gone], [event("2026-03-02", "deleted", id_="ns-a")])
    assert stats == Stats()


def test_both_ends_of_the_range_are_included() -> None:
    days = ("2025-12-31", "2026-01-01", "2026-12-31", "2027-01-01")
    stats = recap([issue(d, created=d, closed=d) for d in days])
    assert (stats.opened, stats.closed, stats.active_days) == (2, 2, 2)


def test_a_reopened_issue() -> None:
    events = [
        event("2026-03-01", "reopened", status=("closed", "open")),
        event("2026-03-02", status=("closed", "in_progress")),
        event("2026-03-03", status=("closed", "tombstone")),
        event("2026-03-04", status=("open", "in_progress")),
    ]
    assert recap([], events).reopened == 2


def test_an_issue_without_events_is_still_activity() -> None:
    old = issue("a", closed="2026-03-04")
    assert recap([old]).active_days == 2
    logged = [event("2026-03-02", "created", id_="ns-a")]
    assert sum(recap([old], logged).hours.values()) == 2


def test_types_bugs_per_feature_and_labels() -> None:
    def closed(id_: str, kind: IssueType, *labels: str) -> Issue:
        return issue(id_, closed="2026-03-02", issue_type=kind, labels=[*labels])

    stats = recap(
        [
            closed("a", IssueType.BUG, "cli", "tui"),
            closed("b", IssueType.BUG, "cli"),
            closed("c", IssueType.BUG),
            closed("d", IssueType.FEATURE),
        ]
    )
    assert stats.types == [Ranked("bug", 3, 0.75), Ranked("feature", 1, 0.25)]
    assert stats.bugs_per_feature == 3
    assert stats.labels == [Ranked("cli", 2, 0.5), Ranked("tui", 1, 0.25)]
    assert recap([closed("a", IssueType.BUG)]).bugs_per_feature is None


def test_repos_and_the_busiest_day() -> None:
    one = [issue(i, closed="2026-03-02") for i in "abc"]
    two = [issue("d", closed="2026-03-02"), issue("e", closed="2026-03-03")]
    stats = build([RepoData("one", one, []), RepoData("two", two, [])], START, END)
    assert stats.repos == [Ranked("one", 3, 0.6), Ranked("two", 2, 0.4)]
    assert stats.n_repos == 2
    assert stats.busiest is not None
    assert stats.busiest.day == date(2026, 3, 2)
    assert (stats.busiest.closed, stats.busiest.opened) == (4, 5)
    assert stats.busiest.repo == "one"


def test_open_to_close() -> None:
    stats = recap(
        [
            issue("a", closed="2026-03-02"),
            issue("b", closed="2026-03-03"),
            issue("c", closed="2026-03-04"),
            issue("d", created="2026-03-09", closed="2026-03-01"),
        ]
    )
    assert stats.closed == 4
    assert stats.open_to_close == OpenToClose(
        median_seconds=25 * 3600,
        within_hour=1 / 3,
        slowest=SlowestIssue("repo", 49 * 3600, "ns-c", "Title c"),
    )


def test_hidden_repos_name_nothing() -> None:
    labels = ["orchard-api", "NS", "cli"]
    repo = RepoData(
        "work/orchard", [issue("a", closed="2026-03-02", labels=labels)], []
    )
    stats = build([repo], START, END, hide_repos=True)
    assert [r.name for r in stats.repos] == ["Repo 1"]
    assert [x.name for x in stats.labels] == ["cli"]
    assert stats.open_to_close is not None
    slowest = stats.open_to_close.slowest
    assert (slowest.repo, slowest.full_id, slowest.title) == ("Repo 1", None, None)


def test_streak_and_break() -> None:
    days = ("03-01", "03-02", "03-05", "03-06", "03-07", "03-20", "03-20")
    stats = recap([], [event(f"2026-{d}") for d in days])
    assert stats.active_days == 6
    assert stats.streak == Span(date(2026, 3, 5), date(2026, 3, 7))
    assert Span(date(2026, 3, 5), date(2026, 3, 7)).days == 3
    assert stats.longest_break == Span(date(2026, 3, 8), date(2026, 3, 19))


def test_the_first_of_equal_streaks_and_no_break() -> None:
    stats = recap([], [event("2026-03-01")])
    assert stats.streak == Span(date(2026, 3, 1), date(2026, 3, 1))
    assert stats.longest_break is None


def test_weekdays_and_hours_are_local() -> None:
    stats = recap([], [event("2026-03-02", hour=23), event("2026-03-03", hour=1)])
    assert stats.weekdays == {0: 1, 1: 1}
    assert stats.hours == {23: 1, 1: 1}


@pytest.mark.parametrize("text", ["", "yesterday", None, 5, "0001-01-01T00:00:00Z"])
def test_an_event_with_a_bad_time_is_skipped(text: Any) -> None:
    assert recap([], [EventRecord("updated", "ns-a", text, ANN)]) == Stats()


@pytest.mark.parametrize("changes", [None, [], {"status": None}, {"status": "x"}])
def test_bad_changes(changes: Any) -> None:
    record = event("2026-03-01")
    record.changes = changes
    stats = recap([], [record])
    assert (stats.active_days, stats.reopened) == (1, 0)


def test_times_without_a_timezone_are_local() -> None:
    naive = datetime(2026, 3, 2, 12)  # noqa: DTZ001
    old = issue(
        "a",
        created_at=naive,
        closed_at=naive + timedelta(hours=1),
        closed_by=ANN,
        status=Status.CLOSED,
    )
    record = EventRecord("updated", "ns-a", "2026-03-02T12:00:00", ANN)
    stats = recap([old], [record])
    assert (stats.opened, stats.closed) == (1, 1)
    assert stats.hours == {12: 2, 13: 1}


def test_a_closed_issue_without_a_closed_date_is_not_counted() -> None:
    assert recap([issue("a", status=Status.CLOSED)]).closed == 0


def test_nothing_in_the_range() -> None:
    stats = recap([issue("a", created="2020-01-01", closed="2020-01-02")])
    assert stats == Stats()
    assert persona(stats) is None


def issue_line(id_: str, **fields: Any) -> str:
    return json.dumps(
        {
            "record_type": "issue",
            "namespace": "ns",
            "id": id_,
            "title": id_,
            "status": "closed",
            "created_at": "2026-03-02T10:00:00+01:00",
            "updated_at": "2026-03-02T10:00:00+01:00",
            "closed_at": "2026-03-02T11:00:00+01:00",
            "closed_by": ANN,
            **fields,
        }
    )


def event_line(id_: str, **fields: Any) -> str:
    return json.dumps(
        {
            "record_type": "event",
            "event_type": "closed",
            "issue_id": f"ns-{id_}",
            "timestamp": "2026-03-02T11:00:00+01:00",
            "by": ANN,
            "changes": {},
            **fields,
        }
    )


def test_archive_and_malformed_lines(tmp_path: Path) -> None:
    store = tmp_path / ".dogcats"
    (store / "archive").mkdir(parents=True)
    live = [
        issue_line("a"),
        issue_line("both", status="open", closed_at=None),
        issue_line("gone", status="tombstone"),
        event_line("a"),
        event_line("both"),
        '{"record_type": "issue", "id": "no-title"}',
        event_line("a", by=["a list"]),
        "not json",
    ]
    archived = [
        issue_line("b"),
        issue_line("both"),
        issue_line("gone"),
        event_line("b"),
        event_line("both"),
        "{",
    ]
    (store / "issues.jsonl").write_text("\n".join(live) + "\n")
    (store / "archive" / "closed-1.jsonl").write_text("\n".join(archived) + "\n")
    before = {p: p.read_bytes() for p in store.rglob("*") if p.is_file()}

    repo = load_repo("repo", store)

    assert sorted(i.full_id for i in repo.issues) == [
        "ns-a",
        "ns-b",
        "ns-both",
        "ns-gone",
    ]
    assert sorted(e.issue_id for e in repo.events) == ["ns-a", "ns-b", "ns-both"]
    assert build([repo], START, END).closed == 2
    # Nothing is written, and no lock file is made.
    assert before == {p: p.read_bytes() for p in store.rglob("*") if p.is_file()}


def test_a_folder_without_a_file(tmp_path: Path) -> None:
    assert load_repo("repo", tmp_path) == RepoData("repo", [], [])


TODAY = date(2026, 12, 23)


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({}, (date(2025, 12, 24), TODAY)),
        ({"year": 2025}, (date(2025, 1, 1), date(2025, 12, 31))),
        ({"year": 2026}, (date(2026, 1, 1), TODAY)),
        ({"start": date(2026, 2, 1)}, (date(2026, 2, 1), TODAY)),
        ({"end": date(2024, 2, 29)}, (date(2023, 3, 1), date(2024, 2, 29))),
        ({"end": date(2030, 1, 1)}, (date(2025, 12, 24), TODAY)),
        ({"start": TODAY, "end": TODAY}, (TODAY, TODAY)),
    ],
)
def test_ranges(options: dict[str, Any], expected: tuple[date, date]) -> None:
    assert default_range(TODAY, **options) == expected


@pytest.mark.parametrize(
    "options",
    [
        {"year": 2027},
        {"year": 0},
        {"year": 2025, "start": date(2025, 1, 1)},
        {"start": date(2027, 1, 1)},
        {"start": date(2026, 2, 2), "end": date(2026, 2, 1)},
    ],
)
def test_contradictions(options: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match=r"year|range"):
        default_range(TODAY, **options)


def stats_with(**fields: Any) -> Stats:
    """Return numbers that match no persona but the last, except for ``fields``."""
    values: dict[str, Any] = {
        "opened": 20,
        "closed": 20,
        "active_days": 5,
        "hours": {12: 10},
        "weekdays": {0: 10},
        "repos": [Ranked("a", 10, 0.5)],
        "n_repos": 2,
    }
    return Stats(**(values | fields))


def fast(share: float) -> OpenToClose:
    return OpenToClose(60, share, SlowestIssue("a", 60, None, None))


@pytest.mark.parametrize(
    ("fields", "name"),
    [
        ({"hours": {23: 4, 12: 6}}, "The Night Owl"),
        ({"hours": {6: 3, 12: 7}}, "The Early Bird"),
        ({"weekdays": {5: 2, 6: 2, 0: 6}}, "The Weekend Warrior"),
        ({"streak": Span(date(2026, 1, 1), date(2026, 1, 30))}, "The Daily Driver"),
        ({"opened": 30}, "The Idea Machine"),
        ({"types": [Ranked("bug", 10, 0.5)]}, "The Exterminator"),
        ({"repos": [Ranked("a", 14, 0.7)]}, "The Monogamist"),
        ({"repos": [Ranked("a", 2, 0.1)], "n_repos": 20}, "The Repo Hoarder"),
        ({"open_to_close": fast(0.6)}, "The Speedrunner"),
        ({}, "The Steady Closer"),
        # Only one repo, and too few issues to say anything about their shares.
        ({"repos": [Ranked("a", 20, 1.0)], "n_repos": 1}, "The Steady Closer"),
        ({"closed": 9, "open_to_close": fast(1.0), "opened": 9}, "The Steady Closer"),
        # The first match is returned.
        ({"hours": {23: 1}, "weekdays": {6: 1}, "opened": 99}, "The Night Owl"),
    ],
)
def test_personas(fields: dict[str, Any], name: str) -> None:
    found = persona(stats_with(**fields))
    assert found is not None
    assert found.name == name
