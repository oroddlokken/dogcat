"""Lookup indexes derived from issue/dependency/link source lists.

The indexes are *derived* state — every entry in them is reproducible from
``issues``, ``dependencies``, and ``links``. Any mutation of those lists
that should be reflected in lookups must be followed by a full rebuild via
:func:`rebuild_indexes`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from dogcat.models import Dependency, Link

if TYPE_CHECKING:
    from collections.abc import Iterable


@dataclass
class IssueIndexes:
    """Bundle of dict indexes for fast issue/dep/link lookups.

    All five maps are kept in one class because they are rebuilt as a unit and storage
    code needs them to agree with each other.
    """

    deps_by_issue: dict[str, list[Dependency]] = field(
        default_factory=dict[str, list[Dependency]],
    )
    deps_by_depends_on: dict[str, list[Dependency]] = field(
        default_factory=dict[str, list[Dependency]],
    )
    links_by_from: dict[str, list[Link]] = field(
        default_factory=dict[str, list[Link]],
    )
    links_by_to: dict[str, list[Link]] = field(
        default_factory=dict[str, list[Link]],
    )
    children_by_parent: dict[str, list[str]] = field(
        default_factory=dict[str, list[str]],
    )


def rebuild_indexes(
    issues: Iterable[tuple[str, str | None]],
    dependencies: Iterable[Dependency],
    links: Iterable[Link],
) -> IssueIndexes:
    """Compute a fresh :class:`IssueIndexes` from the given source lists.

    Args:
        issues: ``(full_id, parent)`` pairs — the indexes are built from only these two
            fields, and taking pairs instead of Issue objects lets the store's lazy map
            rebuild without materializing every record (see
            ``LazyIssueMap.iter_id_parent``).
        dependencies: Current dependencies.
        links: Current links.
    """
    indexes = IssueIndexes()
    for dep in dependencies:
        indexes.deps_by_issue.setdefault(dep.issue_id, []).append(dep)
        indexes.deps_by_depends_on.setdefault(dep.depends_on_id, []).append(dep)
    for link in links:
        indexes.links_by_from.setdefault(link.from_id, []).append(link)
        indexes.links_by_to.setdefault(link.to_id, []).append(link)
    for full_id, parent in issues:
        if parent:
            indexes.children_by_parent.setdefault(parent, []).append(full_id)
    return indexes
