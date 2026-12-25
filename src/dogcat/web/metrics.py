"""Numbers about the issues of one repo or of several, without HTML.

:func:`read_timelines` turns the events of a store into the statuses that each issue has
had. It does not depend on the clock, so ``Repo.timelines`` keeps the answer until the
store changes. :class:`Metrics` counts them for one request.
"""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from functools import cached_property
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from dogcat.models import Status
from dogcat.web.references import Key

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence

    from dogcat.models import Issue
    from dogcat.web.stores import Change, Repo

_CLOSED = Status.CLOSED.value
_HOUR = 3600

# The names of the groups of times, and the hours that each one ends at.
TIMES = (
    ("under 5 min", 5 / 60),
    ("5-15 min", 15 / 60),
    ("15-60 min", 1),
    ("1-4 h", 4),
    ("4-24 h", 24),
    ("1-7 days", 7 * 24),
    ("longer", float("inf")),
)
# From how many closed issues a cell has the next darker colour.
SHADES = (1, 5, 20, 50)


class Timespan(NamedTuple):
    """How far back a view goes, and how the Overview divides it.

    ``key`` is None for the default, which the address does not have.
    """

    key: str | None
    name: str
    columns: int
    column_days: int

    @property
    def days(self) -> int:
        """All of its days, today included."""
        return self.columns * self.column_days


TIMESPANS = (
    Timespan(None, "7 days", 7, 1),
    Timespan("4w", "4 weeks", 14, 2),
    Timespan("3m", "3 months", 13, 7),
    Timespan("6m", "6 months", 13, 14),
    Timespan("1y", "1 year", 13, 28),
)


def read_timespan(asked: Mapping[str, str]) -> Timespan:
    """Return the timespan in an address, the default for an unknown one."""
    key = asked.get("span")
    default = next(x for x in TIMESPANS if x.key is None)
    return next((x for x in TIMESPANS if x.key == key), default)


class Span(NamedTuple):
    """A time in which an issue had one saved status. ``end`` is None until now."""

    status: str
    start: datetime
    end: datetime | None


@dataclass(frozen=True)
class Timeline:
    """An issue and the statuses it has had, oldest first.

    "Blocked by a dependency" is not a saved status, so its past is not known.
    """

    key: Key
    issue: Issue
    spans: tuple[Span, ...]

    @cached_property
    def created(self) -> datetime:
        """When it was created, in local time."""
        return self.issue.created_at.astimezone()

    @cached_property
    def closed(self) -> datetime | None:
        """When it was closed, None when it is open now.

        A reopened issue counts as closed only at its last close.
        """
        if self.issue.status != Status.CLOSED:
            return None
        return (self.issue.closed_at or self.issue.updated_at).astimezone()

    @cached_property
    def hours_to_close(self) -> float | None:
        """The hours from created to closed, None when it is open."""
        return _hours(self.created, self.closed) if self.closed else None


def read_timelines(
    repo: str,
    issues: Mapping[str, Issue],
    history: Callable[[str], Sequence[Change]],
) -> tuple[Timeline, ...]:
    """Return a timeline for each issue.

    Args:
        repo: The name of the repo.
        issues: The issues by full ID.
        history: Returns the changes to an issue, newest first.
    """
    return tuple(
        Timeline(Key(repo, full_id), issue, _spans(issue, history(full_id)))
        for full_id, issue in issues.items()
    )


def _spans(issue: Issue, history: Sequence[Change]) -> tuple[Span, ...]:
    created = issue.created_at.astimezone()
    now = issue.status.value
    changes = [
        (max(x.when, created), x.fields["status"].get("old"), new)
        for x in reversed(history)
        if "status" in x.fields
        and isinstance(new := x.fields["status"].get("new"), str)
    ]
    if changes and changes[0][1] is None:  # the event of its creation
        first = changes.pop(0)[2]
    elif changes:
        first = str(changes[0][1])
    else:
        first = Status.OPEN.value if now == _CLOSED else now
    points = [(created, first), *((when, new) for when, _, new in changes)]
    if points[-1][1] != now:  # changed without an event, by an old dcat
        when = (issue.closed_at if now == _CLOSED else None) or issue.updated_at
        points.append((max(when.astimezone(), points[-1][0]), now))
    ends = [*(after[0] for _, after in pairwise(points)), None]
    return tuple(
        Span(status, start, end)
        for (start, status), end in zip(points, ends, strict=True)
    )


@dataclass(frozen=True)
class Metrics:
    """The timelines of one repo or of several, and what is counted from them.

    Attributes:
        timelines: One for each piece of work.
        now: The time of the request, in local time.
    """

    timelines: Sequence[Timeline]
    now: datetime

    @property
    def today(self) -> date:
        """The date of the request."""
        return self.now.date()

    @cached_property
    def created_by_day(self) -> Counter[date]:
        """How many were created on each day."""
        return Counter(x.created.date() for x in self.timelines)

    @cached_property
    def closed_by_day(self) -> Counter[date]:
        """How many were closed on each day."""
        return Counter(x.closed.date() for x in self.timelines if x.closed)

    def open_at(self, moment: datetime) -> int:
        """Return how many were open at a time."""
        times, totals = self._open_totals
        place = bisect_right(times, moment)
        return totals[place - 1] if place else 0

    @cached_property
    def _open_totals(self) -> tuple[list[datetime], list[int]]:
        """The times when the number of open issues changed, and the new numbers."""
        steps: list[tuple[datetime, int]] = []
        for timeline in self.timelines:
            was = False
            for span in timeline.spans:
                is_open = span.status != _CLOSED
                if is_open != was:
                    steps.append((span.start, 1 if is_open else -1))
                was = is_open
        steps.sort(key=lambda x: x[0])
        totals: list[int] = []
        for _, step in steps:
            totals.append((totals[-1] if totals else 0) + step)
        return [when for when, _ in steps], totals


def build_metrics(
    repos: Iterable[Repo], pairs: Mapping[Key, Key], now: datetime | None = None
) -> Metrics:
    """Return the metrics of some repos, which need their history.

    Args:
        repos: The repos to count.
        pairs: What ``References.pairs`` returned. The same work in two repos counts
            once, also when the repo of the issue that is named is not in ``repos``.
        now: The time of the request in local time, the present when left out.
    """
    found: dict[Key, Timeline] = {}
    for repo in repos:
        for timeline in repo.timelines:
            shown = pairs.get(timeline.key, timeline.key)
            if shown == timeline.key or shown not in found:
                found[shown] = timeline
    return Metrics(tuple(found.values()), now or datetime.now().astimezone())


def time_group(hours: float) -> str:
    """Return the name of the group of a time."""
    return next(text for text, end in TIMES if hours < end)


def shade(closed: int) -> int:
    """Return how dark a cell is, 0 to 4, for a number of closed issues."""
    return sum(closed >= least for least in SHADES)


def start_of(day: date) -> datetime:
    """Return the start of a day in local time."""
    return datetime.combine(day, time()).astimezone()


def end_of(day: date) -> datetime:
    """Return the end of a day in local time, which is the start of the next one."""
    return start_of(day + timedelta(days=1))


def _hours(start: datetime, end: datetime) -> float:
    return max(0.0, (end - start).total_seconds() / _HOUR)
