"""Unit tests for the compaction policy and index-rebuild helpers."""

from __future__ import annotations

from dogcat._compaction import (
    COMPACTION_MIN_SUPERSEDED_BYTES,
    COMPACTION_RATIO,
    RecordSizes,
    should_compact,
)
from dogcat._indexes import rebuild_indexes
from dogcat.models import Dependency, DependencyType, Issue, Link, LinkType


class TestShouldCompact:
    """Superseded bytes must exceed a minimum and a share of the compacted size."""

    def test_false_at_the_minimum(self) -> None:
        """A small store is not rewritten, however much of it is superseded."""
        size = COMPACTION_MIN_SUPERSEDED_BYTES
        assert not should_compact(size, size)
        assert should_compact(size + 1, size + 1)

    def test_false_at_the_ratio(self) -> None:
        """The share is of the compacted size, not of the whole file."""
        compacted = COMPACTION_MIN_SUPERSEDED_BYTES * 10
        limit = int(compacted * COMPACTION_RATIO)
        assert not should_compact(compacted + limit, limit)
        assert should_compact(compacted + limit + 1, limit + 1)


class TestRecordSizes:
    """Which bytes a compaction would remove."""

    def test_later_record_supersedes_the_earlier_one(self) -> None:
        """The size of the earlier record is superseded, not that of the later."""
        sizes = RecordSizes()
        sizes.add(("issue", "t-a"), 100)
        sizes.add(("issue", "t-b"), 10)
        sizes.add(("issue", "t-a"), 120)
        assert (sizes.total, sizes.superseded) == (230, 100)

    def test_remove_supersedes_itself_and_the_add(self) -> None:
        """Compaction drops both records of a removed dependency."""
        sizes = RecordSizes()
        key = ("dependency", "t-a", "t-b", "blocks")
        sizes.add(key, 100)
        sizes.add(key, 110, removes=True)
        assert (sizes.total, sizes.superseded) == (210, 210)

    def test_records_without_a_key_are_never_superseded(self) -> None:
        """Events and unknown record types only add to the total."""
        sizes = RecordSizes()
        sizes.add(None, 100)
        sizes.add(None, 100)
        assert (sizes.total, sizes.superseded) == (200, 0)


class TestRebuildIndexes:
    """Test that rebuild_indexes returns correctly-shaped maps."""

    def test_dependency_index_groups_by_issue(self) -> None:
        """Dependencies are grouped under both endpoints."""
        deps = [
            Dependency(
                issue_id="t-a",
                depends_on_id="t-b",
                dep_type=DependencyType.BLOCKS,
            ),
        ]
        idx = rebuild_indexes(issues=[], dependencies=deps, links=[])
        assert idx.deps_by_issue == {"t-a": deps}
        assert idx.deps_by_depends_on == {"t-b": deps}

    def test_link_index_groups_by_endpoint(self) -> None:
        """Links are grouped under both endpoints."""
        links = [Link(from_id="t-a", to_id="t-b", link_type=LinkType.RELATES_TO)]
        idx = rebuild_indexes(issues=[], dependencies=[], links=links)
        assert idx.links_by_from == {"t-a": links}
        assert idx.links_by_to == {"t-b": links}

    def test_children_index_skips_parentless_issues(self) -> None:
        """Only issues with a parent appear in children_by_parent."""
        i1 = Issue(id="root", namespace="t", title="root")
        i2 = Issue(id="child", namespace="t", title="child", parent="t-root")
        pairs = [(i.full_id, i.parent) for i in (i1, i2)]
        idx = rebuild_indexes(issues=pairs, dependencies=[], links=[])
        assert idx.children_by_parent == {"t-root": ["t-child"]}
