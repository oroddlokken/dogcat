"""The numbers that ``dcat wrapped`` prints.

:func:`build` is arithmetic over issues and events that the caller already loaded, and
:func:`load_repo` reads them from one store. Nothing here renders, and nothing here
writes to a store or locks it.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from itertools import pairwise
from statistics import median
from typing import TYPE_CHECKING

from dogcat.archive_reader import StoreWithArchive, archive_files
from dogcat.constants import ISSUES_FILENAME
from dogcat.event_log import EventLog, EventRecord
from dogcat.models import IssueType, Status, enum_wire_value
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Mapping, Sequence
    from pathlib import Path

    from dogcat.models import Issue

TOP_N = 5
HOUR = 3600.0

# Persona thresholds. The hour and weekday ones are shares of all activity: an even
# spread has 7/24 = 29% in the night hours, 4/24 = 17% in the morning ones and
# 2/7 = 29% on a weekend. The others are shares of the closed issues.
NIGHT_HOURS = frozenset({22, 23, 0, 1, 2, 3, 4})
MORNING_HOURS = frozenset({5, 6, 7, 8})
NIGHT_SHARE = 0.35
MORNING_SHARE = 0.30
WEEKEND_SHARE = 0.40
DAILY_STREAK = 30
MIN_ISSUES = 10
"""With fewer closed issues, or opened ones, no persona is based on their shares."""
BUG_SHARE = 0.50
OPENED_PER_CLOSED = 1.5
ONE_REPO_SHARE = 0.70
MANY_REPOS = 20
MANY_REPOS_TOP_SHARE = 0.25
FAST_SHARE = 0.60


@dataclass(frozen=True)
class RepoData:
    """What :func:`build` needs from one store, archived issues included."""

    name: str
    issues: Sequence[Issue]
    events: Sequence[EventRecord]


@dataclass(frozen=True)
class Ranked:
    """A name in a top list, with its count and its share of the closed issues."""

    name: str
    count: int
    share: float


@dataclass(frozen=True)
class BusiestDay:
    """The day with the most closed issues, and the repo with most of them."""

    day: date
    closed: int
    opened: int
    repo: str


@dataclass(frozen=True)
class Span:
    """A run of days, both ends included."""

    start: date
    end: date

    @property
    def days(self) -> int:
        """The number of days."""
        return (self.end - self.start).days + 1


@dataclass(frozen=True)
class SlowestIssue:
    """The issue that was open the longest. No ID or title when repos are hidden."""

    repo: str
    seconds: float
    full_id: str | None
    title: str | None


@dataclass(frozen=True)
class OpenToClose:
    """How long the closed issues were open."""

    median_seconds: float
    within_hour: float
    slowest: SlowestIssue


@dataclass(frozen=True)
class Persona:
    """A name for the pattern in the numbers, and the number behind it."""

    name: str
    reason: str


@dataclass
class Stats:
    """Every number of the recap. An empty list or None means no data."""

    opened: int = 0
    closed: int = 0
    reopened: int = 0
    active_days: int = 0
    repos: list[Ranked] = field(default_factory=list[Ranked])
    n_repos: int = 0
    """How many repos have a closed issue, also those outside the top list."""
    types: list[Ranked] = field(default_factory=list[Ranked])
    bugs_per_feature: float | None = None
    labels: list[Ranked] = field(default_factory=list[Ranked])
    busiest: BusiestDay | None = None
    open_to_close: OpenToClose | None = None
    streak: Span | None = None
    longest_break: Span | None = None
    weekdays: dict[int, int] = field(default_factory=dict[int, int])
    """Activity by weekday, Monday 0."""
    hours: dict[int, int] = field(default_factory=dict[int, int])
    """Activity by local hour."""
    closers: list[Ranked] = field(default_factory=list[Ranked])


@dataclass(frozen=True)
class _Closed:
    repo: str
    issue: Issue
    at: datetime


def default_range(
    today: date,
    *,
    year: int | None = None,
    start: date | None = None,
    end: date | None = None,
) -> tuple[date, date]:
    """Return the first and last day to cover, both included.

    That is the 12 months ending on ``end`` or today, unless ``year`` or ``start`` says
    otherwise. The last day is never after today.

    Raises:
        ValueError: On a contradiction, or a range without a day in it.
    """
    if year is not None:
        if start or end:
            msg = "--year cannot be combined with --from or --to"
            raise ValueError(msg)
        if not 1 <= year <= today.year:
            msg = f"--year {year} is not a year up to {today.year}"
            raise ValueError(msg)
        start, end = date(year, 1, 1), date(year, 12, 31)
    last = min(end or today, today)
    if start is None:
        try:
            start = last.replace(year=last.year - 1)
        except ValueError:  # 29 February
            start = last.replace(year=last.year - 1, day=28)
        start += timedelta(days=1)
    if start > last:
        msg = f"the range starts on {start} and ends on {last}"
        raise ValueError(msg)
    return start, last


def load_repo(name: str, store: Path) -> RepoData:
    """Read the issues and events of a store and its archive files.

    A malformed line is skipped with a logged warning. An issue that is both in the
    store and in the archive is read from the store.

    Raises:
        RuntimeError, OSError, ValueError: The store or an archive file cannot be read.
    """
    storage = JSONLStorage(str(store / ISSUES_FILENAME))
    both = StoreWithArchive(storage)
    live = (storage.get(full_id) for full_id in storage.get_issue_ids())
    issues = [issue for issue in live if issue]
    # A merge can put archived lines back in the store, so an event can be in both.
    events: dict[tuple[str, str, str, str | None], EventRecord] = {}
    for path in (storage.path, *archive_files(store)):
        log = EventLog(store)
        log.path = path
        for event in log.read():
            key = (event.issue_id, event.event_type, event.timestamp, event.by)
            try:
                events[key] = event
            except TypeError:  # a malformed record, with a list or object as a value
                continue
    return RepoData(name, [*issues, *both.archived_issues], list(events.values()))


def build(
    repos: Iterable[RepoData],
    start: date,
    end: date,
    who: Collection[str] | None = None,
    *,
    hide_repos: bool = False,
) -> Stats:
    """Calculate the recap for the days from ``start`` to ``end``, both included.

    Args:
        repos: The stores to combine, each with a unique name.
        start: The first day, in local time.
        end: The last day, in local time.
        who: The names to count, combined. None counts everyone. An issue is opened by
            its ``created_by`` and closed by its ``closed_by``, and an event was made by
            its ``by``.
        hide_repos: Name the repos Repo 1, Repo 2 and so on, by closed issues, and leave
            out what else could name one: the ID and title of the slowest issue, and
            labels that contain a repo name or a namespace.
    """
    repos = list(repos)

    def counts(name: str | None) -> bool:
        return who is None or name in who

    def in_range(at: datetime | None) -> bool:
        return at is not None and start <= at.date() <= end

    opened: list[datetime] = []
    closed: list[_Closed] = []
    activity: list[datetime] = []
    reopened = 0
    for repo in repos:
        deleted = {i.full_id for i in repo.issues if i.is_tombstone()}
        logged: set[tuple[str, str]] = set()
        for event in repo.events:
            if event.issue_id in deleted:
                continue
            logged.add((event.issue_id, event.event_type))
            at = _parse_local(event.timestamp)
            if at is None or not in_range(at) or not counts(event.by):
                continue
            activity.append(at)
            reopened += _is_reopening(event)
        for issue in repo.issues:
            if issue.is_tombstone():
                continue
            at = _local(issue.created_at)
            if at is not None and in_range(at) and counts(issue.created_by):
                opened.append(at)
                # Issues from before dcat had an event log have no event for this.
                if (issue.full_id, "created") not in logged:
                    activity.append(at)
            at = _local(issue.closed_at)
            if (
                issue.status == Status.CLOSED
                and at is not None
                and in_range(at)
                and counts(issue.closed_by)
            ):
                closed.append(_Closed(repo.name, issue, at))
                if (issue.full_id, "closed") not in logged:
                    activity.append(at)

    per_repo = Counter(c.repo for c in closed)
    names = {
        name: f"Repo {number}" if hide_repos else name
        for number, (name, _) in enumerate(_by_count(per_repo), start=1)
    }
    secret = _repo_words(repos) if hide_repos else frozenset[str]()
    types = Counter(
        str(enum_wire_value(c.issue.issue_type, c.issue.unknown_values, "issue_type"))
        for c in closed
    )
    labels = Counter(
        label
        for c in closed
        for label in set(c.issue.labels)
        if not any(word in label.casefold() for word in secret)
    )
    features = types[IssueType.FEATURE.value]
    days = sorted({at.date() for at in activity})
    streak, longest_break = _streak_and_break(days)
    total = len(closed)
    return Stats(
        opened=len(opened),
        closed=total,
        reopened=reopened,
        active_days=len(days),
        repos=[
            Ranked(names[r.name], r.count, r.share)
            for r in _ranked(per_repo, total, TOP_N)
        ],
        n_repos=len(per_repo),
        types=_ranked(types, total),
        bugs_per_feature=types[IssueType.BUG.value] / features if features else None,
        labels=_ranked(labels, total, TOP_N),
        busiest=_busiest(closed, opened, names),
        open_to_close=_open_to_close(closed, names, hide=hide_repos),
        streak=streak,
        longest_break=longest_break,
        weekdays=dict(Counter(at.weekday() for at in activity)),
        hours=dict(Counter(at.hour for at in activity)),
        closers=_ranked(
            Counter(c.issue.closed_by for c in closed if c.issue.closed_by),
            total,
            TOP_N,
        ),
    )


def _local(at: datetime | None) -> datetime | None:
    """Convert to local time. A time without a timezone is taken as local."""
    try:
        return at.astimezone() if at else None
    except (OverflowError, OSError, ValueError):  # a year close to 1 or 9999
        return None


def _parse_local(text: object) -> datetime | None:
    if not isinstance(text, str):
        return None
    try:
        # Python 3.10 does not parse the Z.
        return _local(datetime.fromisoformat(text.replace("Z", "+00:00")))
    except ValueError:
        return None


def _is_reopening(event: EventRecord) -> bool:
    """Return whether the event moved a closed issue to another status.

    ``dcat update --status open`` writes an "updated" event, not a "reopened" one.
    """
    if event.event_type == "reopened":
        return True
    changes: object = event.changes
    status: object = changes.get("status") if isinstance(changes, dict) else None  # type: ignore[reportUnknownMemberType]
    return (
        event.event_type == "updated"
        and isinstance(status, dict)
        and status.get("old") == Status.CLOSED.value  # type: ignore[reportUnknownMemberType]
        and status.get("new") not in (Status.CLOSED.value, Status.TOMBSTONE.value)  # type: ignore[reportUnknownMemberType]
    )


def _repo_words(repos: Iterable[RepoData]) -> frozenset[str]:
    """Return the folder names and namespaces of the repos, in lower case."""
    words: set[str] = set()
    for repo in repos:
        words.add(repo.name.casefold())
        words.add(repo.name.rsplit("/", 1)[-1].casefold())
        words.update(issue.namespace.casefold() for issue in repo.issues)
    return frozenset(words - {""})


def _by_count(counts: Mapping[str, int]) -> list[tuple[str, int]]:
    """Sort by count, largest first, and by name where the counts are equal."""
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def _ranked(
    counts: Mapping[str, int], total: int, limit: int | None = None
) -> list[Ranked]:
    return [Ranked(name, n, n / total) for name, n in _by_count(counts)[:limit]]


def _busiest(
    closed: Sequence[_Closed], opened: Sequence[datetime], names: Mapping[str, str]
) -> BusiestDay | None:
    """Return the day with the most closed issues, the first one of equals."""
    if not closed:
        return None
    per_day = Counter(c.at.date() for c in closed)
    day = min(per_day, key=lambda d: (-per_day[d], d))
    main, _ = _by_count(Counter(c.repo for c in closed if c.at.date() == day))[0]
    return BusiestDay(
        day, per_day[day], sum(at.date() == day for at in opened), names[main]
    )


def _open_to_close(
    closed: Sequence[_Closed], names: Mapping[str, str], *, hide: bool
) -> OpenToClose | None:
    """Return how long the issues were open.

    An issue with a closed date before its created date is left out.
    """
    timed: list[tuple[float, _Closed]] = []
    for c in closed:
        created = _local(c.issue.created_at)
        if created is not None and c.at >= created:
            timed.append(((c.at - created).total_seconds(), c))
    if not timed:
        return None
    seconds, slowest = min(timed, key=lambda t: (-t[0], t[1].issue.full_id))
    return OpenToClose(
        median_seconds=median(s for s, _ in timed),
        within_hour=sum(s <= HOUR for s, _ in timed) / len(timed),
        slowest=SlowestIssue(
            names[slowest.repo],
            seconds,
            None if hide else slowest.issue.full_id,
            None if hide else slowest.issue.title,
        ),
    )


def _streak_and_break(days: Sequence[date]) -> tuple[Span | None, Span | None]:
    """Return the longest run of consecutive days, and the longest gap between two.

    ``days`` is sorted, without duplicates. The first of equals is returned. The time
    before the first day and after the last one is not a break.
    """
    if not days:
        return None, None
    best = run = Span(days[0], days[0])
    gap: Span | None = None
    for before, after in pairwise(days):
        if (after - before).days == 1:
            run = Span(run.start, after)
        else:
            run = Span(after, after)
            idle = Span(before + timedelta(days=1), after - timedelta(days=1))
            if gap is None or idle.days > gap.days:
                gap = idle
        if run.days > best.days:
            best = run
    return best, gap


def persona(stats: Stats) -> Persona | None:
    """Return the first persona that matches, or None when nothing happened."""
    if not (stats.active_days or stats.closed or stats.opened):
        return None
    return _from_rhythm(stats) or _from_issues(stats) or _STEADY


_STEADY = Persona("The Steady Closer", "No habit stood out. The issues kept closing.")


def _from_rhythm(stats: Stats) -> Persona | None:
    if total := sum(stats.hours.values()):
        night = sum(n for h, n in stats.hours.items() if h in NIGHT_HOURS) / total
        if night >= NIGHT_SHARE:
            return Persona(
                "The Night Owl",
                f"{night:.0%} of the activity was between 22:00 and 05:00.",
            )
        morning = sum(n for h, n in stats.hours.items() if h in MORNING_HOURS) / total
        if morning >= MORNING_SHARE:
            return Persona(
                "The Early Bird",
                f"{morning:.0%} of the activity was between 05:00 and 09:00.",
            )
    if total := sum(stats.weekdays.values()):
        weekend = (stats.weekdays.get(5, 0) + stats.weekdays.get(6, 0)) / total
        if weekend >= WEEKEND_SHARE:
            return Persona(
                "The Weekend Warrior",
                f"{weekend:.0%} of the activity was on a Saturday or Sunday.",
            )
    if stats.streak and stats.streak.days >= DAILY_STREAK:
        return Persona(
            "The Daily Driver", f"{stats.streak.days} days in a row without a day off."
        )
    return None


def _from_issues(stats: Stats) -> Persona | None:
    if stats.opened >= MIN_ISSUES and stats.opened >= OPENED_PER_CLOSED * stats.closed:
        return Persona(
            "The Idea Machine", f"{stats.opened:,} opened, {stats.closed:,} closed."
        )
    if stats.closed < MIN_ISSUES:
        return None
    bugs = next((t.share for t in stats.types if t.name == IssueType.BUG.value), 0.0)
    if bugs >= BUG_SHARE:
        return Persona(
            "The Exterminator", f"{bugs:.0%} of the closed issues were bugs."
        )
    top = stats.repos[0].share
    if stats.n_repos > 1 and top >= ONE_REPO_SHARE:
        return Persona(
            "The Monogamist", f"One repo had {top:.0%} of the closed issues."
        )
    if stats.n_repos >= MANY_REPOS and top < MANY_REPOS_TOP_SHARE:
        return Persona(
            "The Repo Hoarder",
            f"{stats.n_repos} repos, and none had a quarter of the closed issues.",
        )
    if stats.open_to_close and stats.open_to_close.within_hour >= FAST_SHARE:
        return Persona(
            "The Speedrunner",
            f"{stats.open_to_close.within_hour:.0%} were closed within an hour.",
        )
    return None
