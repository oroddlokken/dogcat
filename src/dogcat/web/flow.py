"""Metrics, Flow: where the time of closed issues went."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, NamedTuple

from dogcat.models import Status
from dogcat.web.metrics import TIMES, read_timespan, time_group

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from dogcat.models import Issue
    from dogcat.web.metrics import Metrics, Timeline
    from dogcat.web.stores import Repo

_LONGEST = 10
_HOUR = 3600
_IN_PROGRESS = Status.IN_PROGRESS.value
_IN_REVIEW = Status.IN_REVIEW.value
_BEFORE = "before start"


class TimeGroup(NamedTuple):
    """How many issues had a status for a time."""

    text: str
    issues: int


class Part(NamedTuple):
    """A part of the way to closed, with the issues by how long it took."""

    name: str
    times: Sequence[TimeGroup]

    @property
    def most(self) -> int:
        """The highest number of a group."""
        return max(x.issues for x in self.times)


class Long(NamedTuple):
    """An issue that took long, with the time in each status as text."""

    repo: Repo
    issue: Issue
    time: str
    split: Sequence[tuple[str, str]]


@dataclass(frozen=True)
class Flow:
    """The issues that were in progress and closed in these days.

    Attributes:
        parts: Before start, in progress and in review, without one that no issue had.
        longest: Those with the longest time from in progress to closed.
    """

    parts: Sequence[Part]
    longest: Sequence[Long]


def build_flow(
    metrics: Metrics, repos: Sequence[Repo], asked: Mapping[str, str]
) -> Flow:
    """Return what the page shows.

    Args:
        metrics: The issues to count, one for each piece of work.
        repos: The repos that are shown, with their history.
        asked: The parameters of the address. ``span`` is the timespan.
    """
    first = metrics.today - timedelta(days=read_timespan(asked).days - 1)
    found = [
        (timeline, hours)
        for timeline in metrics.timelines
        if timeline.closed
        and first <= timeline.closed.date() <= metrics.today
        and (hours := _hours_by_status(timeline))
    ]
    by_name = {repo.name: repo for repo in repos}

    def since_start(hours: Mapping[str, float]) -> float:
        return sum(hours.values()) - hours[_BEFORE]

    longest = sorted(found, key=lambda x: -since_start(x[1]))[:_LONGEST]
    parts = [
        _part(name, [hours[key] for _, hours in found if key in hours])
        for name, key in (
            ("Before start", _BEFORE),
            ("In progress", _IN_PROGRESS),
            ("In review", _IN_REVIEW),
        )
    ]
    return Flow(
        parts=[part for part in parts if part.most],
        longest=[
            Long(
                by_name[timeline.key.repo],
                timeline.issue,
                duration(since_start(hours)),
                [
                    (key.replace("_", " "), duration(value))
                    for key, value in hours.items()
                ],
            )
            for timeline, hours in longest
        ],
    )


def _hours_by_status(timeline: Timeline) -> dict[str, float]:
    """Return the hours of a closed issue before its start and then in each status.

    Empty when it was never in progress.
    """
    spans = timeline.spans[:-1]  # the last one is "closed"
    start = next((x.start for x in spans if x.status == _IN_PROGRESS), None)
    if not start:
        return {}
    hours = {_BEFORE: (start - timeline.created).total_seconds() / _HOUR}
    for status, begin, end in spans:
        if begin >= start and end:
            time = (end - begin).total_seconds() / _HOUR
            hours[status] = hours.get(status, 0) + time
    return hours


def _part(name: str, hours: Sequence[float]) -> Part:
    found = Counter(time_group(x) for x in hours)
    return Part(name, [TimeGroup(text, found[text]) for text, _ in TIMES])


def duration(hours: float) -> str:
    """Write a time in its largest unit: 25m, 3h or 12d."""
    minutes = round(hours * 60)
    if minutes < 60:
        return f"{minutes}m" if minutes else "<1m"
    return f"{round(hours)}h" if round(hours) < 24 else f"{round(hours / 24)}d"
