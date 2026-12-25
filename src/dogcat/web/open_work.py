"""Metrics, Open work: which open issues are stuck, forgotten or old.

Each repo has its own limits, from its own closed issues: the value that 95% of them
were at or below. An issue is also forgotten after 90 days, whatever the repo closed
since.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import timedelta
from functools import cached_property
from typing import TYPE_CHECKING, NamedTuple, TypeVar

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence
    from datetime import datetime

    from dogcat.models import Issue
    from dogcat.web.metrics import Metrics, Timeline
    from dogcat.web.stores import Repo

_STARTED = ("in_progress", "in_review")
# The parts of a bar, and the states in each one.
_KINDS = {
    "go": ("ready", *_STARTED),
    "stop": ("blocked",),
    "later": ("deferred", "parent_deferred", "snoozed", "draft"),
}
_KIND_OF = {state: kind for kind, states in _KINDS.items() for state in states}
# The names of the ages, and the days that each one ends at.
_AGES = (
    ("under 1 day", 1),
    ("1-3 days", 3),
    ("3-7 days", 7),
    ("7-30 days", 30),
    ("30-90 days", 90),
    ("90-180 days", 180),
    ("over 180 days", float("inf")),
)
_SHARE = 0.95
_FEWEST_CLOSED = 20  # for a limit
_NEARLY_DONE = 0.75  # of the subtasks of an epic
_HIGH_PRIORITY = 1
# In a repo where little is closed, an issue would never be passed by enough others.
_FORGOTTEN_AFTER = timedelta(days=90)

_TOO_LONG = "In progress too long"
_NOT_STARTED = "P0 and P1, not started"
_BLOCKERS = "Blockers"
_SNOOZE_ENDED = "Snooze ended"
_FORGOTTEN = "Forgotten"
_NEARLY = "Epics nearly done"
# In the order of the page.
_LISTS = (_TOO_LONG, _NOT_STARTED, _BLOCKERS, _SNOOZE_ENDED, _NEARLY, _FORGOTTEN)

# How long, or how many others.
_Value = TypeVar("_Value", timedelta, int)


class AgeRow(NamedTuple):
    """How many open issues have an age: startable or started, blocked, and later."""

    text: str
    go: int
    stop: int
    later: int

    @property
    def issues(self) -> int:
        """All of them."""
        return self.go + self.stop + self.later


class WorkRow(NamedTuple):
    """An issue in a list, and what is said about it after its priority."""

    repo: Repo
    issue: Issue
    fact: str


class WorkList(NamedTuple):
    """The issues that have one thing in common, the most pressing first."""

    title: str
    rows: Sequence[WorkRow]


@dataclass(frozen=True)
class OpenWork:
    """What the page shows. ``lists`` has only those with an issue."""

    ages: Sequence[AgeRow]
    lists: Sequence[WorkList]


class _Pace:
    """What the closed issues of a repo say about how long is long.

    Attributes:
        started: How long an issue can be in progress or in review, None when too few
            issues have been.
        passed: How many others can be closed while an issue waits, None when too few
            issues are closed.
    """

    def __init__(self, timelines: Iterable[Timeline]) -> None:
        closed = [(x.closed, x) for x in timelines if x.closed]
        self._times = sorted(when for when, _ in closed)
        self._last_closed: dict[int, datetime] = {}  # by priority
        worked: list[timedelta] = []
        for when, timeline in closed:
            priority = timeline.issue.priority
            last = self._last_closed.get(priority, when)
            self._last_closed[priority] = max(last, when)
            starts = (x.start for x in timeline.spans if x.status in _STARTED)
            start = next(starts, None)
            if start and start <= when:
                worked.append(when - start)
        self.started = _limit(worked)
        self.passed = _limit(
            [
                bisect_left(self._times, when) - bisect_left(self._times, x.created)
                for when, x in closed
            ]
        )

    def closed_since(self, moment: datetime) -> int:
        """Return how many issues were closed after a time."""
        return len(self._times) - bisect_right(self._times, moment)

    def lower_closed_since(self, moment: datetime, priority: int) -> bool:
        """Return whether an issue of a lower priority was closed after a time."""
        return any(
            when > moment
            for other, when in self._last_closed.items()
            if other > priority
        )


class _Place(NamedTuple):
    """An issue's place in a list, the highest ``order`` first."""

    title: str
    order: float
    fact: str


@dataclass(frozen=True)
class _RepoNow:
    """What is asked about each issue of a repo, calculated once for a request."""

    repo: Repo
    now: datetime

    @cached_property
    def states(self) -> Mapping[str, str]:
        return self.repo.states()

    @cached_property
    def pace(self) -> _Pace:
        # From every issue of the repo, also those that the metrics have under another
        # repo, so that the limits are the same on the repo's own page.
        return _Pace(self.repo.timelines)

    @cached_property
    def waiting(self) -> Mapping[str, set[str]]:
        """Issue ID to the IDs of the open issues that wait for it, directly or not."""
        found: dict[str, set[str]] = defaultdict(set)
        for issue in self.repo.open:
            seen = {issue.full_id}  # two branches can make a cycle
            stack = list(self.repo.blockers.get(issue.full_id, ()))
            while stack:
                blocker = stack.pop()
                if blocker not in seen:
                    seen.add(blocker)
                    found[blocker].add(issue.full_id)
                    stack.extend(self.repo.blockers.get(blocker, ()))
        return found

    def places(self, timeline: Timeline) -> list[_Place]:
        """Return the lists that an open issue is in.

        One that is in another list is not among the forgotten ones too.
        """
        issue = timeline.issue
        subtasks = self.repo.subtasks(issue.full_id)
        # An epic is changed when one of its subtasks is.
        changed = max(x.updated_at.astimezone() for x in (issue, *subtasks))
        found = [
            *self._started(timeline),
            *self._not_started(timeline, subtasks),
            *self._blocks(issue, changed),
            *self._woken(issue),
            *_nearly_done(subtasks),
        ]
        return found or self._forgotten(issue, changed)

    def _started(self, timeline: Timeline) -> Iterator[_Place]:
        state = self.states[timeline.key.full_id]
        lasted = self.now - timeline.spans[-1].start
        limit = self.pace.started
        if state in _STARTED and limit is not None and lasted > limit:
            fact = f"{state.replace('_', ' ')} for {_written(lasted)}"
            yield _Place(_TOO_LONG, lasted.total_seconds(), fact)

    def _not_started(
        self, timeline: Timeline, subtasks: Sequence[Issue]
    ) -> Iterator[_Place]:
        priority = timeline.issue.priority
        begun = any(x.status.value in (*_STARTED, "closed") for x in subtasks)
        if (
            priority <= _HIGH_PRIORITY
            and self.states[timeline.key.full_id] in ("ready", "blocked")
            and not begun
            and self.pace.lower_closed_since(timeline.created, priority)
        ):
            waited = self.now - timeline.created
            yield _Place(
                _NOT_STARTED, waited.total_seconds(), f"waited {_written(waited)}"
            )

    def _blocks(self, issue: Issue, changed: datetime) -> Iterator[_Place]:
        if count := len(self.waiting.get(issue.full_id, ())):
            quiet = _written(self.now - changed)
            yield _Place(_BLOCKERS, count, f"blocks {count}, unchanged for {quiet}")

    def _woken(self, issue: Issue) -> Iterator[_Place]:
        until = issue.snoozed_until.astimezone() if issue.snoozed_until else None
        if until and issue.updated_at.astimezone() <= until <= self.now:
            ended = self.now - until
            fact = f"ended {_written(ended)} ago"
            yield _Place(_SNOOZE_ENDED, ended.total_seconds(), fact)

    def _forgotten(self, issue: Issue, changed: datetime) -> list[_Place]:
        state, limit = self.states[issue.full_id], self.pace.passed
        quiet = self.now - changed
        passed = limit is not None and self.pace.closed_since(changed) > limit
        if state not in ("ready", "deferred"):
            return []
        if not passed and quiet <= _FORGOTTEN_AFTER:
            return []
        word = "deferred, " if state == "deferred" else ""
        fact = f"{word}unchanged for {_written(quiet)}"
        return [_Place(_FORGOTTEN, quiet.total_seconds(), fact)]


def _nearly_done(subtasks: Sequence[Issue]) -> Iterator[_Place]:
    done = sum(x.status.value == "closed" for x in subtasks)
    if subtasks and done / len(subtasks) >= _NEARLY_DONE:
        left = len(subtasks) - done
        yield _Place(_NEARLY, -left, f"{done} of {len(subtasks)} closed")


def build_open_work(
    metrics: Metrics, repos: Sequence[Repo], _asked: Mapping[str, str]
) -> OpenWork:
    """Return what the page shows.

    Args:
        metrics: The issues to count, one for each piece of work.
        repos: The repos that are shown, with their history.
    """
    known = {repo.name: _RepoNow(repo, metrics.now) for repo in repos}
    ages: Counter[tuple[str, str]] = Counter()
    found: dict[str, list[tuple[float, WorkRow]]] = {title: [] for title in _LISTS}
    for timeline in metrics.timelines:
        if timeline.closed:
            continue
        name, full_id = timeline.key
        place = known[name]
        days = (metrics.now - timeline.created) / timedelta(days=1)
        age = next(text for text, end in _AGES if days < end)
        # An unknown status, written by a newer dcat, is with those for later.
        ages[age, _KIND_OF.get(place.states[full_id], "later")] += 1
        for title, order, fact in place.places(timeline):
            row = WorkRow(place.repo, timeline.issue, fact)
            found[title].append((order, row))
    rows = [AgeRow(text, *(ages[text, kind] for kind in _KINDS)) for text, _ in _AGES]
    lists = [
        WorkList(title, [row for _, row in sorted(x, key=lambda x: x[0], reverse=True)])
        for title, x in found.items()
        if x
    ]
    return OpenWork(rows if ages else [], lists)


def _limit(values: Sequence[_Value]) -> _Value | None:
    """Return the value that 95% are at or below, None when there are too few."""
    if len(values) < _FEWEST_CLOSED:
        return None
    return sorted(values)[min(len(values) - 1, int(_SHARE * len(values)))]


def _written(time: timedelta) -> str:
    """Write a time in its largest unit: 25m, 7h or 240d."""
    minutes = int(time.total_seconds() // 60)
    if minutes < 60:
        return f"{max(1, minutes)}m"
    return f"{minutes // 60}h" if minutes < 24 * 60 else f"{minutes // (24 * 60)}d"
