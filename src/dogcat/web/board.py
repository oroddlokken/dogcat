"""The columns of the board."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from dogcat.web.filters import Filter
from dogcat.web.lists import ListRow
from dogcat.web.references import merge_pairs

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from dogcat.web.references import Key
    from dogcat.web.stores import Repo

CLOSED_CARDS = 30

# The key, the heading and the states of each column. A state in none of them, such as a
# status from a newer dcat, is in the first column, where the cards name the state.
_COLUMNS = (
    (
        "parked",
        "Deferred, snoozed, draft",
        ("deferred", "snoozed", "parent_deferred", "draft"),
    ),
    ("blocked", "Blocked", ("blocked",)),
    ("ready", "Ready", ("ready",)),
    ("doing", "In progress", ("in_progress",)),
    ("review", "In review", ("in_review",)),
    ("closed", "Closed", ("closed",)),
)


@dataclass
class Column:
    """One column.

    ``count`` includes the closed issues that are not shown yet, and ``hits`` is the
    number of closed issues that the filter field leaves.
    """

    key: str
    title: str
    rows: list[ListRow] = field(default_factory=list[ListRow])
    count: int = 0
    more: int = 0
    hits: int = 0


def build_columns(
    repos: Iterable[Repo],
    *,
    name_epics: bool,
    batches: int = 1,
    chosen: Filter | None = None,
    pairs: Mapping[Key, Key] | None = None,
) -> list[Column]:
    """Return the columns, with every issue in exactly one of them.

    Args:
        repos: The repos on the board.
        name_epics: Whether a card has the title of its parent.
        batches: How many batches of closed issues are shown.
        chosen: The filter in the address. Its text applies only to closed issues.
        pairs: The issues that are the same work, which are one card.
    """
    chosen = chosen or Filter()
    columns = {key: Column(key, title) for key, title, _ in _COLUMNS}
    place = {state: key for key, _, states in _COLUMNS for state in states}
    for repo in repos:
        states = repo.states()
        for full_id, issue in repo.issues.items():
            if not chosen.chooses(issue):
                continue
            key = place.get(states[full_id], "parked")
            parent = repo.issues.get(issue.parent or "") if name_epics else None
            columns[key].rows.append(
                ListRow(
                    repo,
                    issue,
                    states[full_id],
                    named_state=key == "parked",
                    epic=parent.title if parent else "",
                )
            )
    for column in columns.values():
        if column.key == "closed":
            column.rows.sort(key=_closed_at, reverse=True)
        else:
            column.rows.sort(key=_priority_then_newest)
        column.rows = merge_pairs(column.rows, pairs or {})
        column.count = len(column.rows)
    # A pair is at the place of its first row. In Ready the row that is shown decides.
    columns["ready"].rows.sort(key=_priority_then_newest)
    closed = columns["closed"]
    hits = [row for row in closed.rows if chosen.matches(row)]
    closed.hits = len(hits)
    closed.rows = hits[: CLOSED_CARDS * batches]
    closed.more = min(CLOSED_CARDS, closed.hits - len(closed.rows))
    return list(columns.values())


def _priority_then_newest(row: ListRow) -> tuple[int, float]:
    return row.issue.priority, -row.issue.updated_at.timestamp()


def _closed_at(row: ListRow) -> float:
    return (row.issue.closed_at or row.issue.updated_at).timestamp()
