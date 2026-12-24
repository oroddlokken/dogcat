"""Archive eligibility and partitioning for the issues store.

:func:`partition_archivable` decides which of a candidate set may move. It
reads the issue graph through the :class:`ArchiveQueries` protocol (satisfied by
``JSONLStorage``) so it can be exercised against a lightweight fake with no real
store or advisory lock. The lock-holding ``archive()`` orchestration and the in-memory
state mutation in ``remove_archived`` are in the storage class, which takes the lock and
updates the indexes.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from dogcat.models import Status

if TYPE_CHECKING:
    from dogcat.models import Dependency, Issue, Link


@dataclass(frozen=True)
class ArchivePartition:
    """Result of partitioning candidates into archivable + skipped sets.

    ``kept_parents`` pairs each parent that stays in the store, except a deleted
    one, with the number of its children in ``archivable``.
    """

    archivable: list[Issue]
    skipped: list[tuple[Issue, str]]
    kept_parents: list[tuple[Issue, int]]


class ArchiveQueries(Protocol):
    """The issue-graph reads :func:`partition_archivable` needs from a store."""

    def get(self, issue_id: str) -> Issue | None: ...
    def get_children(self, issue_id: str) -> list[Issue]: ...
    def get_dependencies(self, issue_id: str) -> list[Dependency]: ...
    def get_dependents(self, issue_id: str) -> list[Dependency]: ...
    def get_links(self, issue_id: str) -> list[Link]: ...
    def get_incoming_links(self, issue_id: str) -> list[Link]: ...


def _skip_reason(
    issue: Issue, moving_ids: set[str], queries: ArchiveQueries
) -> str | None:
    """Return why ``issue`` must stay when ``moving_ids`` move, or None."""

    def listed(ids: list[str]) -> str:
        return ", ".join(ids[:3])

    full_id = issue.full_id
    children = queries.get_children(full_id)
    open_children = [c.full_id for c in children if c.status != Status.CLOSED]
    if open_children:
        return f"has {len(open_children)} open child(ren): {listed(open_children)}"

    checks = (
        (
            "has closed child(ren) that are not being archived: ",
            [c.full_id for c in children],
        ),
        (
            "depends on non-archived issue(s): ",
            [d.depends_on_id for d in queries.get_dependencies(full_id)],
        ),
        (
            "is depended on by non-archived issue(s): ",
            [d.issue_id for d in queries.get_dependents(full_id)],
        ),
        (
            "has links to non-archived issue(s): ",
            [link.to_id for link in queries.get_links(full_id)],
        ),
        (
            "has incoming links from non-archived issue(s): ",
            [link.from_id for link in queries.get_incoming_links(full_id)],
        ),
    )
    for reason, related in checks:
        staying = [i for i in related if i not in moving_ids]
        if staying:
            return reason + listed(staying)
    return None


def partition_archivable(
    candidates: list[Issue], queries: ArchiveQueries
) -> ArchivePartition:
    """Split ``candidates`` into archivable issues and skipped-with-reason.

    An issue is archivable iff all its children are closed (deferred, blocked,
    draft and tombstone are not) and every child, dependency, dependent and link
    is archived with it. Its parent may stay: a live parent does not refer to its
    children, while a live child refers to its parent.

    A skipped candidate stays in the store, so the rest are checked again without
    it until a pass skips nothing. Otherwise a live record could refer to an
    archived issue, which ``dcat doctor`` reports.
    """
    moving = {i.full_id: i for i in candidates}
    reasons: dict[str, str] = {}
    while True:
        moving_ids = set(moving)
        newly_skipped = {
            full_id: reason
            for full_id, issue in moving.items()
            if (reason := _skip_reason(issue, moving_ids, queries)) is not None
        }
        if not newly_skipped:
            break
        reasons.update(newly_skipped)
        for full_id in newly_skipped:
            del moving[full_id]

    counts = Counter(
        i.parent for i in moving.values() if i.parent and i.parent not in moving
    )
    parents = ((queries.get(parent_id), n) for parent_id, n in counts.items())
    return ArchivePartition(
        archivable=list(moving.values()),
        skipped=[(i, reasons[i.full_id]) for i in candidates if i.full_id in reasons],
        kept_parents=[(p, n) for p, n in parents if p and not p.is_tombstone()],
    )
