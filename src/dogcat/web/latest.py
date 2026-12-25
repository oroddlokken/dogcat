"""The rows of the Latest, Ready and Closed pages."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING

from dogcat.web.lists import Group, ListRow, closed_rows
from dogcat.web.references import merge_pairs
from dogcat.web.text import field_name

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from dogcat.web.filters import Filter
    from dogcat.web.references import Key
    from dogcat.web.stores import Change, Repo

LATEST_BATCH = 150
CLOSED_PAGE_BATCH = 100

_STATUS_WORDS = {
    "in_progress": "started",
    "in_review": "sent to review",
    "closed": "closed",
    "open": "set to open",
    "deferred": "deferred",
    "blocked": "set to blocked",
}
_COUNTED = {"created", "started", "closed", "commented", "reopened"}


@dataclass
class LatestRow(ListRow):
    """An issue at its last change.

    ``by`` is "" when the user made the change, or when no name is recorded for it.
    """

    at: datetime = datetime.min  # noqa: DTZ901 - always given
    what: str = ""
    by: str = ""


@dataclass
class Day(Group):
    """The issues last changed, or closed, on one day. ``counts`` has them by kind."""

    counts: str = ""


def latest_days(
    repos: Iterable[Repo],
    batches: int = 1,
    pairs: Mapping[Key, Key] | None = None,
    chosen: Filter | None = None,
    *,
    with_closed: bool = True,
) -> tuple[list[Day], int]:
    """Return each issue once, at its last change, by day, and how many rows remain.

    The counts of a day include the rows that are not shown yet. Issues that are the
    same work are one row when the same happened to both on one day. The text of
    ``chosen`` leaves out rows, also from the counts. So does ``with_closed=False``,
    for every issue that is closed now, whatever its last change was.
    """
    rows = [
        row
        for repo in repos
        for row in _last_changes(repo)
        if with_closed or row.state != "closed"
    ]
    rows.sort(key=lambda row: row.at, reverse=True)
    rows = merge_pairs(rows, pairs or {}, lambda row: (row.at.date(), row.what))
    for row in rows:
        times = [other.at for other in row.pair if isinstance(other, LatestRow)]
        row.at = max([row.at, *times])
    if chosen and chosen.text:
        rows = [row for row in rows if chosen.matches([row.filter_text])]
    counts: dict[date, Counter[str]] = {}
    for row in rows:
        kind = row.what if row.what in _COUNTED else "changed"
        counts.setdefault(row.at.date(), Counter())[kind] += 1
    shown = rows[: LATEST_BATCH * batches]
    days: dict[date, Day] = {}
    for row in shown:
        day = row.at.date()
        if day not in days:
            text = ", ".join(f"{n} {kind}" for kind, n in counts[day].most_common())
            days[day] = Day(_day_name(day), [], sum(counts[day].values()), counts=text)
        days[day].rows.append(row)
    return list(days.values()), len(rows) - len(shown)


def ready_groups(
    repos: Iterable[Repo],
    pairs: Mapping[Key, Key] | None = None,
    chosen: Filter | None = None,
) -> list[Group]:
    """Return what can be started, by priority and newest first in each.

    Only the type, priority or label of the filter is used here. The browser applies its
    text, and ``ready_markdown.py`` does so for the Markdown.
    """
    rows: list[ListRow] = []
    for repo in repos:
        states = repo.states()
        for issue in repo.open:
            if states[issue.full_id] != "ready":
                continue
            if chosen and not chosen.chooses(issue):
                continue
            row = ListRow(repo, issue, "ready")
            parent = repo.issues.get(issue.parent or "")
            row.epic = parent.title if parent else ""
            if issue.issue_type.value == "epic":
                row.subtasks = repo.count_open_subtasks(issue.full_id)
            rows.append(row)
    rows.sort(key=lambda x: (x.issue.priority, -x.issue.updated_at.timestamp()))
    rows = merge_pairs(rows, pairs or {})
    groups: list[Group] = []
    for priority in sorted({row.issue.priority for row in rows}):
        same = [row for row in rows if row.issue.priority == priority]
        groups.append(Group(f"P{priority}", same, len(same)))
    return groups


def closed_days(
    repos: Iterable[Repo],
    batches: int = 1,
    pairs: Mapping[Key, Key] | None = None,
    chosen: Filter | None = None,
) -> tuple[list[Day], int]:
    """Return the closed issues by day, newest first, and how many rows remain.

    The counts of a day include the rows that are not shown yet. The text of
    ``chosen`` leaves out rows, also from the counts.
    """
    closed = closed_rows(repos, CLOSED_PAGE_BATCH * batches, chosen=chosen, pairs=pairs)
    times = [datetime.fromtimestamp(x, UTC).astimezone() for x in closed.times]
    counts = Counter(time.date() for time in times)
    days: dict[date, Day] = {}
    for row, time in zip(closed.rows, times, strict=False):
        row.when = time
        day = time.date()
        if day not in days:
            count = counts[day]
            days[day] = Day(_day_name(day), [], count, counts=f"{count} closed")
        days[day].rows.append(row)
    return list(days.values()), closed.hits - len(closed.rows)


def _last_changes(repo: Repo) -> list[LatestRow]:
    states = repo.states()
    rows: dict[str, LatestRow] = {}
    for change in repo.changes:  # newest first
        if change.issue_id not in rows:
            rows[change.issue_id] = LatestRow(
                repo,
                repo.issues[change.issue_id],
                states[change.issue_id],
                at=change.when,
                what=_what(change),
                by="" if change.by is None or change.by in repo.me else change.by,
            )
    return list(rows.values())


def _what(change: Change) -> str:
    if change.kind != "updated":
        return change.kind
    status = change.fields.get("status", {}).get("new")
    if status in _STATUS_WORDS:
        return _STATUS_WORDS[status]
    return f"changed {' and '.join(map(field_name, change.fields))}".strip()


def _day_name(day: date) -> str:
    today = datetime.now().astimezone().date()
    past = (today - day).days
    if past in {0, 1}:
        return "Yesterday" if past else "Today"
    if 0 < past < 7:
        return f"{day:%A}"
    return f"{day.day} {day:%B}{'' if day.year == today.year else f' {day.year}'}"
