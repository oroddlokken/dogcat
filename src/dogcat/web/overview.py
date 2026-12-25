"""What the Metrics page shows of the last 13 times 7 days."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from typing import TYPE_CHECKING, NamedTuple

from dogcat.web.metrics import end_of

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dogcat.web.metrics import Metrics

_COLUMNS = 13
_DAYS = 7

# The names of the groups, and the hours that each one ends at.
_TIMES = (
    ("under 5 min", 5 / 60),
    ("5-15 min", 15 / 60),
    ("15-60 min", 1),
    ("1-4 h", 4),
    ("4-24 h", 24),
    ("1-7 days", 7 * 24),
    ("longer", float("inf")),
)
# From how many closed issues a cell of the repos has the next darker colour.
_SHADES = (1, 5, 20, 50)


class Column(NamedTuple):
    """Seven days, with how many issues were created, closed, and open at the end."""

    first: date
    created: int
    closed: int
    open: int

    @property
    def last(self) -> date:
        """The last of the days."""
        return self.first + timedelta(days=_DAYS - 1)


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


def build_overview(metrics: Metrics) -> Overview:
    """Return what the page shows.

    The columns end today and not on a Sunday, so that each one has 7 days and the last
    can be compared with the others.
    """
    first = metrics.today - timedelta(days=_COLUMNS * _DAYS - 1)
    starts = [first + timedelta(days=n * _DAYS) for n in range(_COLUMNS)]
    times: Counter[str] = Counter()
    repos: dict[str, Counter[int]] = {}
    for timeline in metrics.timelines:
        if not timeline.closed or timeline.hours_to_close is None:
            continue
        day = timeline.closed.date()
        if not first <= day <= metrics.today:
            continue
        hours = timeline.hours_to_close
        times[next(text for text, end in _TIMES if hours < end)] += 1
        repo = repos.setdefault(timeline.key.repo, Counter())
        repo[(day - first).days // _DAYS] += 1
    return Overview(
        columns=[_column(metrics, start) for start in starts],
        times=[TimeGroup(text, times[text]) for text, _ in _TIMES] if times else [],
        repos=[
            RepoRow(name, [_cell(found[n]) for n in range(_COLUMNS)])
            for name, found in sorted(
                repos.items(), key=lambda x: (-x[1].total(), x[0].lower())
            )
        ],
    )


def _column(metrics: Metrics, first: date) -> Column:
    days = [first + timedelta(days=n) for n in range(_DAYS)]
    return Column(
        first,
        sum(metrics.created_by_day[day] for day in days),
        sum(metrics.closed_by_day[day] for day in days),
        metrics.open_at(min(end_of(days[-1]), metrics.now)),
    )


def _cell(count: int) -> Cell:
    return Cell(count, sum(count >= least for least in _SHADES))
