"""Metrics, Activity: when issues were closed."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from dogcat.web.metrics import SHADES, shade

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from dogcat.models import Issue
    from dogcat.web.metrics import Metrics
    from dogcat.web.stores import Repo

_MOST_WEEKS = 52
_PART = 13  # weeks beside each other on a phone
_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
# The numbers of each colour, from none to the darkest.
LEGEND = (
    "0",
    *(f"{a}-{b - 1}" for a, b in pairwise(SHADES)),
    f"{SHADES[-1]}+",
)
_MONTH_ROOM = 2  # columns that the name of a month needs


class DayCell(NamedTuple):
    """A day of the calendar, with how many issues were closed, and a shade 0 to 4."""

    day: date
    closed: int
    shade: int


class CalendarRow(NamedTuple):
    """A weekday. A cell is None for a day that is still to come."""

    weekday: str
    cells: Sequence[DayCell | None]


class CalendarPart(NamedTuple):
    """Some weeks of the calendar. ``months`` has a name or "" for each week."""

    months: Sequence[str]
    rows: Sequence[CalendarRow]


class ClosedRow(NamedTuple):
    """An issue that was closed on the chosen day."""

    repo: str
    issue: Issue
    at: datetime


@dataclass(frozen=True)
class Activity:
    """What the page shows.

    Attributes:
        parts: The calendar, oldest weeks first. Empty when nothing was closed.
        chosen: The day whose issues are listed.
        closed: The issues that were closed on that day, the last one first.
        before: The nearest earlier day with closed issues.
        after: The nearest later one.
        legend: The numbers of each colour.
    """

    parts: Sequence[CalendarPart] = ()
    chosen: date | None = None
    closed: Sequence[ClosedRow] = ()
    before: date | None = None
    after: date | None = None
    legend: Sequence[str] = LEGEND


def build_activity(
    metrics: Metrics, _repos: Sequence[Repo], asked: Mapping[str, str]
) -> Activity:
    """Return what the page shows.

    The calendar has the last 52 weeks, or fewer when the first issue was closed later.

    Args:
        metrics: The issues to count, one for each piece of work.
        asked: The parameters of the address. ``day`` is the day to list. Without one
            that has closed issues, it is the last day that has some.
    """
    today = metrics.today
    monday = today - timedelta(days=today.weekday())
    first = monday - timedelta(weeks=_MOST_WEEKS - 1)
    counts = Counter(
        {day: n for day, n in metrics.closed_by_day.items() if first <= day <= today}
    )
    if not counts:
        return Activity()
    days = sorted(counts)
    start = days[0] - timedelta(days=days[0].weekday())
    weeks = [start + timedelta(weeks=n) for n in range((monday - start).days // 7 + 1)]
    months = _month_names(weeks)
    try:
        chosen = date.fromisoformat(asked.get("day", ""))
    except ValueError:
        chosen = days[-1]
    if chosen not in counts:
        chosen = days[-1]
    place = days.index(chosen)
    closed = [
        ClosedRow(x.key.repo, x.issue, x.closed)
        for x in metrics.timelines
        if x.closed and x.closed.date() == chosen
    ]
    return Activity(
        parts=[
            CalendarPart(
                months[n : n + _PART], _rows(weeks[n : n + _PART], counts, today)
            )
            for n in range(0, len(weeks), _PART)
        ],
        chosen=chosen,
        closed=sorted(closed, key=lambda x: x.at, reverse=True),
        before=days[place - 1] if place else None,
        after=days[place + 1] if place + 1 < len(days) else None,
    )


def _rows(
    weeks: Sequence[date], counts: Mapping[date, int], today: date
) -> list[CalendarRow]:
    def cell(day: date) -> DayCell | None:
        if day > today:
            return None
        closed = counts.get(day, 0)
        return DayCell(day, closed, shade(closed))

    return [
        CalendarRow(name, [cell(week + timedelta(days=n)) for week in weeks])
        for n, name in enumerate(_WEEKDAYS)
    ]


def _month_names(weeks: Sequence[date]) -> list[str]:
    """Return the name of a month at the week that has its first day.

    The first week also has one, when the next name is not too close to it.
    """
    names = [
        f"{last:%b}" if (last := week + timedelta(days=6)).day <= 7 else ""
        for week in weeks
    ]
    if not any(names[:_MONTH_ROOM]):
        names[0] = f"{weeks[0]:%b}"
    return names
