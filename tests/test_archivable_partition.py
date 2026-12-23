"""Direct unit tests for ``JSONLStorage.archivable_partition``.

The CLI ``dcat archive`` exercises these branches end-to-end, but the
skip-reason branches were not covered at the API level. Each test
below targets one branch and asserts the human-readable reason string.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from dogcat.models import DependencyType, Issue, LinkType, Status
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def storage(tmp_path: Path) -> JSONLStorage:
    """Fresh storage rooted at tmp_path/.dogcats."""
    return JSONLStorage(str(tmp_path / ".dogcats" / "issues.jsonl"), create_dir=True)


def _make(
    storage: JSONLStorage, issue_id: str, status: Status = Status.CLOSED, **kw: object
) -> Issue:
    issue = Issue(id=issue_id, title=f"Issue {issue_id}", status=status, **kw)  # type: ignore[arg-type]
    return storage.create(issue)


class TestArchivablePartitionSkipReasons:
    """One test per skip-reason branch in archivable_partition."""

    def test_skipped_for_open_children(self, storage: JSONLStorage) -> None:
        """Skipped for open children."""
        parent = _make(storage, "p1", status=Status.CLOSED)
        _make(storage, "c1", status=Status.OPEN, parent=parent.full_id)

        partition = storage.archivable_partition([parent])
        assert partition.archivable == []
        assert len(partition.skipped) == 1
        skipped_issue, reason = partition.skipped[0]
        assert skipped_issue.full_id == parent.full_id
        assert "open child" in reason

    def test_archivable_when_the_parent_stays(self, storage: JSONLStorage) -> None:
        """A closed child moves, and the parent that stays is counted."""
        parent = _make(storage, "p2", status=Status.OPEN)
        children = [_make(storage, f"c{n}", parent=parent.full_id) for n in range(2)]

        partition = storage.archivable_partition(children)

        assert partition.archivable == children
        assert partition.skipped == []
        assert [(p.full_id, n) for p, n in partition.kept_parents] == [
            (parent.full_id, 2)
        ]

    def test_no_kept_parent_when_the_parent_moves_too(
        self, storage: JSONLStorage
    ) -> None:
        """A parent archived with its children is not counted as staying."""
        parent = _make(storage, "p3")
        child = _make(storage, "c3", parent=parent.full_id)

        partition = storage.archivable_partition([parent, child])

        assert partition.archivable == [parent, child]
        assert partition.kept_parents == []

    def test_skipped_for_closed_child_outside_candidate_set(
        self, storage: JSONLStorage
    ) -> None:
        """A closed child that stays keeps its parent, or its parent id dangles."""
        parent = _make(storage, "p4")
        child = _make(storage, "c4", parent=parent.full_id)

        partition = storage.archivable_partition([parent])

        assert partition.archivable == []
        reason = partition.skipped[0][1]
        assert "closed child" in reason
        assert child.full_id in reason

    def test_skipping_a_candidate_skips_what_refers_to_it(
        self, storage: JSONLStorage
    ) -> None:
        """A skipped candidate stays, so its closed parent and its dependent stay."""
        live = _make(storage, "live", status=Status.OPEN)
        parent = _make(storage, "p5")
        child = _make(storage, "c5", parent=parent.full_id)
        dependent = _make(storage, "d5")
        storage.add_link(child.full_id, live.full_id, LinkType.RELATES_TO.value)
        storage.add_dependency(
            dependent.full_id, parent.full_id, DependencyType.BLOCKS.value
        )

        partition = storage.archivable_partition([parent, child, dependent])

        assert partition.archivable == []
        assert [i for i, _ in partition.skipped] == [parent, child, dependent]

    def test_skipped_for_dependency_outside_candidate_set(
        self, storage: JSONLStorage
    ) -> None:
        """Skipped for dependency outside candidate set."""
        a = _make(storage, "a", status=Status.CLOSED)
        b = _make(storage, "b", status=Status.OPEN)
        storage.add_dependency(a.full_id, b.full_id, DependencyType.BLOCKS.value)

        partition = storage.archivable_partition([a])
        assert partition.archivable == []
        reason = partition.skipped[0][1]
        assert "depends on non-archived" in reason
        assert b.full_id in reason

    def test_skipped_for_dependent_outside_candidate_set(
        self, storage: JSONLStorage
    ) -> None:
        """Skipped for dependent outside candidate set."""
        a = _make(storage, "aa", status=Status.OPEN)
        b = _make(storage, "bb", status=Status.CLOSED)
        storage.add_dependency(a.full_id, b.full_id, DependencyType.BLOCKS.value)

        partition = storage.archivable_partition([b])
        assert partition.archivable == []
        reason = partition.skipped[0][1]
        assert "depended on by non-archived" in reason
        assert a.full_id in reason

    def test_skipped_for_outgoing_link_to_open(self, storage: JSONLStorage) -> None:
        """Skipped for outgoing link to open."""
        a = _make(storage, "ax", status=Status.CLOSED)
        b = _make(storage, "bx", status=Status.OPEN)
        storage.add_link(a.full_id, b.full_id, LinkType.RELATES_TO.value)

        partition = storage.archivable_partition([a])
        assert partition.archivable == []
        reason = partition.skipped[0][1]
        assert "links to non-archived" in reason
        assert b.full_id in reason

    def test_skipped_for_incoming_link_from_open(self, storage: JSONLStorage) -> None:
        """Skipped for incoming link from open."""
        a = _make(storage, "ay", status=Status.OPEN)
        b = _make(storage, "by", status=Status.CLOSED)
        storage.add_link(a.full_id, b.full_id, LinkType.RELATES_TO.value)

        partition = storage.archivable_partition([b])
        assert partition.archivable == []
        reason = partition.skipped[0][1]
        assert "incoming links from non-archived" in reason
        assert a.full_id in reason

    def test_archivable_when_all_relations_inside_candidate_set(
        self, storage: JSONLStorage
    ) -> None:
        """Archivable when all dependencies and links are inside the candidate set."""
        a = _make(storage, "z1", status=Status.CLOSED)
        b = _make(storage, "z2", status=Status.CLOSED)
        storage.add_dependency(a.full_id, b.full_id, DependencyType.BLOCKS.value)
        storage.add_link(a.full_id, b.full_id, LinkType.RELATES_TO.value)

        partition = storage.archivable_partition([a, b])
        assert partition.skipped == []
        archived_ids = {i.full_id for i in partition.archivable}
        assert archived_ids == {a.full_id, b.full_id}

    def test_archivable_when_no_relations(self, storage: JSONLStorage) -> None:
        """Archivable when it has no dependencies or links."""
        a = _make(storage, "lone", status=Status.CLOSED)
        partition = storage.archivable_partition([a])
        assert partition.archivable == [a]
        assert partition.skipped == []


class TestPartitionArchivableInIsolation:
    """partition_archivable runs against a fake graph, no store or lock.

    partition_archivable was extracted in dogcat-27nu: JSONLStorage.archivable_partition
    only calls dogcat._archive.partition_archivable(candidates, self), which reads the
    graph through the ArchiveQueries protocol.
    """

    def test_fake_queries_split_open_child_from_clean(self) -> None:
        """A candidate with an open child is skipped; a clean one is archivable."""
        from dogcat._archive import partition_archivable

        clean = Issue(id="ok", title="clean", status=Status.CLOSED)
        blocked = Issue(id="blk", title="blocked", status=Status.CLOSED)
        open_child = Issue(id="ch", title="child", status=Status.OPEN)

        class FakeQueries:
            """Minimal ArchiveQueries: only 'blocked' has an open child."""

            def get(self, _issue_id: str) -> Issue | None:
                return None

            def get_children(self, issue_id: str) -> list[Issue]:
                return [open_child] if issue_id == blocked.full_id else []

            def get_dependencies(self, _issue_id: str) -> list[object]:
                return []

            def get_dependents(self, _issue_id: str) -> list[object]:
                return []

            def get_links(self, _issue_id: str) -> list[object]:
                return []

            def get_incoming_links(self, _issue_id: str) -> list[object]:
                return []

        partition = partition_archivable([clean, blocked], FakeQueries())  # type: ignore[arg-type]
        assert [i.full_id for i in partition.archivable] == [clean.full_id]
        assert len(partition.skipped) == 1
        skipped_issue, reason = partition.skipped[0]
        assert skipped_issue.full_id == blocked.full_id
        assert "open child" in reason
