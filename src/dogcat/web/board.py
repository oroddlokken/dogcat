"""The columns of the board."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, NamedTuple

from dogcat.web.filters import Filter
from dogcat.web.lists import ListRow
from dogcat.web.references import merge_pairs

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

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


class SortOrder(NamedTuple):
    """An order of the cards, with the names of both directions."""

    title: str
    key: Callable[[ListRow], tuple[float, ...]]
    names: tuple[str, str]


class Sort(NamedTuple):
    """The chosen order, a key of ``SORT_ORDERS``, and whether it is reversed."""

    key: str = "priority"
    reverse: bool = False


def _by_priority(row: ListRow) -> tuple[float, ...]:
    return row.issue.priority, *_by_update(row)


def _by_update(row: ListRow) -> tuple[float, ...]:
    return (-row.issue.updated_at.timestamp(),)


def _by_creation(row: ListRow) -> tuple[float, ...]:
    return (row.issue.created_at.timestamp(),)


SORT_ORDERS = {
    "priority": SortOrder(
        "Priority",
        _by_priority,
        ("highest first", "lowest first"),
    ),
    "updated": SortOrder(
        "Updated",
        _by_update,
        ("newest first", "oldest first"),
    ),
    "created": SortOrder(
        "Created",
        _by_creation,
        ("oldest first", "newest first"),
    ),
}


def read_sort(value: str) -> Sort:
    """Return the order in a cookie: "updated", or "-updated" when reversed."""
    key = value.removeprefix("-")
    return Sort(key, value.startswith("-")) if key in SORT_ORDERS else Sort()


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
    sort: Sort | None = None,
) -> list[Column]:
    """Return the columns, with every issue in exactly one of them.

    Args:
        repos: The repos on the board.
        name_epics: Whether a card has the title of its parent.
        batches: How many batches of closed issues are shown.
        chosen: The filter in the address. Its text applies only to closed issues.
        pairs: The issues that are the same work, which are one card.
        sort: The order of the cards. The closed ones are always newest first.
    """
    chosen = chosen or Filter()
    sort = sort or Sort()
    order = SORT_ORDERS[sort.key].key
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
                    when=issue.created_at
                    if sort.key == "created" and key != "closed"
                    else None,
                )
            )
    for column in columns.values():
        if column.key == "closed":
            column.rows.sort(key=_closed_at, reverse=True)
        else:
            column.rows.sort(key=order, reverse=sort.reverse)
        column.rows = merge_pairs(column.rows, pairs or {})
        column.count = len(column.rows)
    # A pair is at the place of its first row. In Ready the row that is shown decides.
    columns["ready"].rows.sort(key=order, reverse=sort.reverse)
    closed = columns["closed"]
    hits = [row for row in closed.rows if chosen.matches(row)]
    closed.hits = len(hits)
    closed.rows = hits[: CLOSED_CARDS * batches]
    closed.more = min(CLOSED_CARDS, closed.hits - len(closed.rows))
    return list(columns.values())


def _closed_at(row: ListRow) -> float:
    return (row.issue.closed_at or row.issue.updated_at).timestamp()
