"""Metrics, Overview: created, closed and open issues in a timespan."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from typing import TYPE_CHECKING, NamedTuple

from dogcat.web.metrics import TIMES, end_of, read_timespan, shade, time_group

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from dogcat.web.metrics import Metrics
    from dogcat.web.stores import Repo


class Column(NamedTuple):
    """Some days, with how many issues were created, closed, and open at the end."""

    first: date
    last: date
    created: int
    closed: int
    open: int


class TimeGroup(NamedTuple):
    """How many issues were closed within a time after they were created."""

    text: str
    issues: int


class Cell(NamedTuple):
    """How many issues a repo closed in a column, and how dark that is, 0 to 4."""

    issues: int
    shade: int


class RepoRow(NamedTuple):
    """A repo with a cell for each column."""

    name: str
    cells: Sequence[Cell]


@dataclass(frozen=True)
class Overview:
    """The numbers of one repo or of several.

    Attributes:
        columns: Oldest first. The last one ends today.
        times: The issues that were closed in these days, by the time it took.
        repos: The repos that closed something, the one that closed most first.
    """

    columns: Sequence[Column]
    times: Sequence[TimeGroup]
    repos: Sequence[RepoRow]

    @property
    def highest(self) -> int:
        """The highest number created or closed in a column, 0 when there is none."""
        return max(max(x.created, x.closed) for x in self.columns)

    @property
    def most_open(self) -> int:
        """The highest number of open issues at the end of a column."""
        return max(x.open for x in self.columns)


def build_overview(
    metrics: Metrics, _repos: Sequence[Repo], asked: Mapping[str, str]
) -> Overview:
    """Return what the page shows.

    The columns end today and not on a Sunday, so that each one has as many days and the
    last can be compared with the others.

    Args:
        metrics: The issues to count, one for each piece of work.
        asked: The parameters of the address. ``span`` is the timespan.
    """
    timespan = read_timespan(asked)
    size = timespan.column_days
    first = metrics.today - timedelta(days=timespan.days - 1)
    starts = [first + timedelta(days=n * size) for n in range(timespan.columns)]
    times: Counter[str] = Counter()
    repos: dict[str, Counter[int]] = {}
    for timeline in metrics.timelines:
        if not timeline.closed or timeline.hours_to_close is None:
            continue
        day = timeline.closed.date()
        if not first <= day <= metrics.today:
            continue
        hours = timeline.hours_to_close
        times[time_group(hours)] += 1
        repo = repos.setdefault(timeline.key.repo, Counter())
        repo[(day - first).days // size] += 1
    return Overview(
        columns=[_column(metrics, start, size) for start in starts],
        times=[TimeGroup(text, times[text]) for text, _ in TIMES] if times else [],
        repos=[
            RepoRow(name, [_cell(found[n]) for n in range(timespan.columns)])
            for name, found in sorted(
                repos.items(), key=lambda x: (-x[1].total(), x[0].lower())
            )
        ],
    )


def _column(metrics: Metrics, first: date, size: int) -> Column:
    days = [first + timedelta(days=n) for n in range(size)]
    return Column(
        first,
        days[-1],
        sum(metrics.created_by_day[day] for day in days),
        sum(metrics.closed_by_day[day] for day in days),
        metrics.open_at(min(end_of(days[-1]), metrics.now)),
    )


def _cell(count: int) -> Cell:
    return Cell(count, shade(count))
