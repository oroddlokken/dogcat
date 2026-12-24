"""Rows, and the groups of a repo's issue list."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from dogcat.web.filters import Filter, filter_text
from dogcat.web.issue_view import is_manual
from dogcat.web.references import merge_pairs

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping
    from datetime import datetime

    from markupsafe import Markup

    from dogcat.models import Issue
    from dogcat.web.references import Key
    from dogcat.web.stores import ClosedIssue, Repo

GROUPINGS = {
    "state": "By state",
    "folded": "By state, folded",
    "named": "By state, with epic name",
    "epics": "By epic, folded",
    "epics-open": "By epic, unfolded",
    "priority": "By priority",
}
DEFAULT_GROUPING = "state"
CLOSED_BATCH = 15

_ACTIVE = ("in_progress", "in_review")
_PARKED = ("deferred", "parent_deferred", "snoozed")
_STATE_GROUPS = (
    ("Ready", ("ready",)),
    ("Blocked", ("blocked",)),
    ("Deferred, snoozed, draft", (*_PARKED, "draft")),
    ("Unknown status", ("unknown",)),
)
_MAX_INDENT = 3
_MAX_BLOCKERS = 2


@dataclass
class ListRow:
    """An issue in a list.

    Attributes:
        repo: The repo of the issue.
        issue: The issue.
        state: The state it is shown with.
        named_state: Whether the row says the state; not when the heading does.
        indent: How far it is moved to the right, below its parent.
        epic: The title of its parent, when the row names it.
        subtasks: The number of open subtasks, when the row counts them.
        below: The rows that fold below this one, in a list by epic.
        when: The time it shows, when that is not the closing or the last change.
        title: The title with the matches marked, in a search.
        excerpt: The text around the match, in a search.
        pair: The rows for the same work in other repos, which this row stands for.
    """

    repo: Repo
    issue: Issue
    state: str
    named_state: bool = True
    indent: int = 0
    epic: str = ""
    subtasks: int = 0
    below: list[ListRow] = field(default_factory=list["ListRow"])
    when: datetime | None = None
    title: Markup | None = None
    excerpt: Markup | None = None
    pair: list[ListRow] = field(default_factory=list["ListRow"])

    @property
    def badges(self) -> list[ListRow]:
        """The rows whose IDs are shown: this one, and one for each other repo."""
        first: dict[str, ListRow] = {}
        for row in (self, *self.pair):
            first.setdefault(row.repo.name, row)
        return list(first.values())

    @property
    def manual(self) -> bool:
        """Whether the issue needs a person."""
        return is_manual(self.issue)

    @property
    def blocked_by(self) -> str:
        """The IDs of the open blockers; more than two are counted."""
        if self.state in {"closed", "deleted"}:
            return ""
        ids = self.repo.blockers.get(self.issue.full_id, ())
        more = len(ids) - _MAX_BLOCKERS
        text = ", ".join(ids[:_MAX_BLOCKERS])
        return f"{text} and {more} more" if more > 0 else text

    @property
    def filter_text(self) -> str:
        """What the filter field looks in, in lower case, with that of its pair."""
        texts = [row.filter_text for row in self.pair]
        return " ".join([*texts, filter_text(self.issue, self.state)])

    def has(self, issue: Issue | None) -> bool:
        """Return whether an issue is this row or folds below it."""
        return issue is not None and (
            self.issue is issue or any(row.has(issue) for row in self.below)
        )


@dataclass
class Group:
    """Rows with a heading. ``title`` is "" for rows without one.

    ``hits`` is the number of closed issues that the filter field leaves.
    """

    title: str
    rows: list[ListRow]
    count: int = 0
    folds: bool = False
    closed: bool = False
    more: int = 0
    hits: int = 0

    def has(self, issue: Issue | None) -> bool:
        """Return whether an issue is in the group."""
        return any(row.has(issue) for row in self.rows)


@dataclass
class ClosedRows:
    """The first closed issues, newest first.

    ``count`` is the number of all of them, and ``hits`` of those that the text of the
    filter leaves. A pair is one. ``times`` has when each of the hits was closed, in the
    order of the rows, also for those that are not in ``rows``.
    """

    rows: list[ListRow]
    count: int
    hits: int
    times: list[float]


def closed_rows(
    repos: Iterable[Repo],
    limit: int,
    *,
    chosen: Filter | None = None,
    pairs: Mapping[Key, Key] | None = None,
) -> ClosedRows:
    """Return at most ``limit`` rows of closed issues, newest first.

    A row is built only for the issues that are shown: most issues are closed.
    """
    chosen = chosen or Filter()
    pairs = pairs or {}
    by_name = {repo.name: repo for repo in repos}
    closed = [
        x for repo in by_name.values() for x in repo.closed if chosen.chooses(x.issue)
    ]
    closed.sort(key=lambda x: x.at, reverse=True)
    groups: dict[Key, list[ClosedIssue]] = {}
    for x in closed:
        groups.setdefault(pairs.get(x.key, x.key), []).append(x)
    hits = [group for group in groups.values() if chosen.matches(x.text for x in group)]
    rows = [
        ListRow(by_name[x.key.repo], x.issue, "closed", named_state=False)
        for group in hits[:limit]
        for x in group
    ]
    times = [group[0].at for group in hits]
    return ClosedRows(merge_pairs(rows, pairs), len(groups), len(hits), times)


def urgency(row: ListRow) -> tuple[int, int, float]:
    """Order rows: in progress, in review, the others, deferred; then by priority."""
    place = {"in_progress": 0, "in_review": 1, "deferred": 3}.get(row.state, 2)
    return place, row.issue.priority, -row.issue.updated_at.timestamp()


def group_issues(
    repo: Repo, how: str, batches: int = 1, chosen: Filter | None = None
) -> list[Group]:
    """Return the issue list of a repo.

    Args:
        repo: The repo.
        how: A key of GROUPINGS.
        batches: How many batches of closed issues are shown.
        chosen: The filter in the address. Its text applies only to closed issues.
    """
    chosen = chosen or Filter()
    states = repo.states()
    rows = [
        ListRow(repo, issue, states[issue.full_id])
        for issue in repo.open
        if chosen.chooses(issue)
    ]
    active = sorted((row for row in rows if row.state in _ACTIVE), key=urgency)
    rest = [row for row in rows if row.state not in _ACTIVE]
    groups = [Group("In progress and in review", active, len(active))]
    if how != DEFAULT_GROUPING:
        _name_epics(active)
    if how.startswith("epics"):
        title = "Other open issues" if active else ""
        groups.append(Group(title, _by_epic(rest), len(rest)))
    elif how == "priority":
        groups += _by_priority(rest)
    else:
        groups += _by_state(rest, how)
    groups.append(_closed_group(repo, batches, chosen))
    return [group for group in groups if group.count]


def _name_epics(rows: Iterable[ListRow]) -> None:
    for row in rows:
        parent = row.repo.issues.get(row.issue.parent or "")
        row.epic = parent.title if parent else ""


def _by_state(rows: list[ListRow], how: str) -> list[Group]:
    groups: list[Group] = []
    for title, states in _STATE_GROUPS:
        chosen = [row for row in rows if row.state in states]
        for row in chosen:
            row.named_state = len(states) > 1
        if how == "named":
            chosen.sort(key=urgency)
            _name_epics(chosen)
        else:
            chosen = _indented(chosen, urgency)
        folds = how == "folded" and title != "Ready"
        groups.append(Group(title, chosen, len(chosen), folds=folds))
    return groups


def _by_priority(rows: list[ListRow]) -> list[Group]:
    rows = sorted(rows, key=_priority_first)
    started = [row for row in rows if row.state not in _PARKED]
    parked = [row for row in rows if row.state in _PARKED]
    groups: list[Group] = []
    for priority in sorted({row.issue.priority for row in started}):
        chosen = [row for row in started if row.issue.priority == priority]
        groups.append(Group(f"P{priority}", chosen, len(chosen)))
    return [*groups, Group("Deferred, snoozed", parked, len(parked))]


def _by_epic(rows: list[ListRow]) -> list[ListRow]:
    """Return the top rows, each with its subtasks among ``rows`` folded below it."""
    top: list[ListRow] = []
    for row in _indented(rows, urgency):
        if row.indent == 0:
            row.subtasks = row.repo.count_open_subtasks(row.issue.full_id)
            top.append(row)
        else:
            row.indent = 1
            top[-1].below.append(row)
    return sorted(top, key=_priority_first)


def _priority_first(row: ListRow) -> tuple[bool, int, int, float]:
    place = {"ready": 2, "blocked": 3, "draft": 4}.get(row.state, 5)
    updated = row.issue.updated_at.timestamp()
    return row.state in _PARKED, row.issue.priority, place, -updated


def _indented(
    rows: list[ListRow], key: Callable[[ListRow], tuple[int, int, float]]
) -> list[ListRow]:
    """Return the rows with each one after its parent, if that is among them."""
    ids = {row.issue.full_id for row in rows}
    children: dict[str | None, list[ListRow]] = {}
    for row in sorted(rows, key=key):
        parent = row.issue.parent if row.issue.parent in ids else None
        children.setdefault(parent, []).append(row)
    found: list[ListRow] = []
    seen: set[str] = set()

    def add(stack: list[tuple[ListRow, int]]) -> None:
        while stack:
            row, depth = stack.pop()
            if row.issue.full_id in seen:
                continue
            seen.add(row.issue.full_id)
            row.indent = min(depth, _MAX_INDENT)
            found.append(row)
            below = children.get(row.issue.full_id, [])
            stack += [(child, depth + 1) for child in reversed(below)]

    add([(row, 0) for row in reversed(children.get(None, []))])
    # Two branches can make a cycle of parents, which no row without a parent leads to.
    for row in sorted(rows, key=key):
        add([(row, 0)])
    return found


def _closed_group(repo: Repo, batches: int, chosen: Filter) -> Group:
    closed = closed_rows([repo], CLOSED_BATCH * batches, chosen=chosen)
    return Group(
        "Closed",
        closed.rows,
        closed.count,
        folds=True,
        closed=True,
        more=min(CLOSED_BATCH, closed.hits - len(closed.rows)),
        hits=closed.hits,
    )
