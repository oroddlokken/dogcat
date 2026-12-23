"""Tests for dependency tracking and ready work detection."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.deps import (
    detect_cycles,
    get_blocked_issues,
    get_ready_work,
    has_blockers,
    would_create_cycle,
)
from dogcat.merge_driver import merge_jsonl
from dogcat.models import Issue, LinkType, issue_to_dict
from dogcat.storage import JSONLStorage


@pytest.fixture
def storage_with_issues(temp_dogcats_dir: Path) -> JSONLStorage:
    """Create a storage with test issues."""
    storage_path = temp_dogcats_dir / "issues.jsonl"
    storage = JSONLStorage(str(storage_path))

    # Create test issues with explicit namespace
    for i in range(5):
        issue = Issue(id=f"i{i}", namespace="t", title=f"Issue {i}", priority=i)
        storage.create(issue)

    return storage


def _inject_cycle_via_jsonl(
    storage: JSONLStorage, edges: list[tuple[str, str]]
) -> JSONLStorage:
    """Append raw dependency records and re-load so storage contains a cycle.

    ``add_dependency`` rejects cycle-creating edges, so cycle-detection
    tests need a way to inject a malformed graph. Earlier the suite
    pushed Dependency objects onto ``storage._dependencies`` and called
    ``_rebuild_indexes`` — both private. The on-disk equivalent is to append dependency
    JSONL lines and reopen the storage; the same state is loaded via the public load
    path. (dogcat-308p)
    """
    with storage.path.open("a") as f:
        for issue_id, depends_on_id in edges:
            f.write(
                '{"record_type": "dependency", '
                f'"issue_id": "{issue_id}", '
                f'"depends_on_id": "{depends_on_id}", '
                '"type": "blocks", '
                '"created_at": "2026-04-25T12:00:00+00:00"}\n'
            )
    return JSONLStorage(str(storage.path))


class TestGetReadyWork:
    """Test ready work detection."""

    def test_ready_work_empty(self, storage_with_issues: JSONLStorage) -> None:
        """Test ready work on empty storage."""
        ready = get_ready_work(storage_with_issues)
        # All 5 issues have no dependencies
        assert len(ready) == 5

    def test_ready_work_with_blockers(self, storage_with_issues: JSONLStorage) -> None:
        """Test that issues blocked by a dependency are filtered out."""
        # t-i0 blocks t-i1
        storage_with_issues.add_dependency("t-i1", "t-i0", "blocks")

        ready = get_ready_work(storage_with_issues)

        # t-i1 should not be ready since it depends on t-i0
        assert len(ready) == 4
        assert all(i.id != "t-i1" for i in ready)

    def test_ready_work_sorted_by_priority(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that ready work is sorted by priority."""
        ready = get_ready_work(storage_with_issues)

        # Should be sorted by priority (0 < 1 < 2 < 3 < 4)
        for i in range(len(ready) - 1):
            assert ready[i].priority <= ready[i + 1].priority

    def test_ready_work_ignores_closed(self, storage_with_issues: JSONLStorage) -> None:
        """Test that closed issues are not in ready work."""
        storage_with_issues.close("t-i0")

        ready = get_ready_work(storage_with_issues)

        # t-i0 is closed, so it shouldn't be in ready work
        assert len(ready) == 4
        assert all(i.id != "t-i0" for i in ready)

    def test_ready_work_with_filter(self, storage_with_issues: JSONLStorage) -> None:
        """Test ready work with filters."""
        # Only get issues with priority > 2
        ready = get_ready_work(storage_with_issues, {"priority": 3})

        assert len(ready) == 1
        assert ready[0].full_id == "t-i3"

    def test_ready_work_excludes_children_of_deferred_parent(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that children of deferred parents are excluded from ready work."""
        # Create a deferred parent epic
        parent = Issue(id="epic1", namespace="t", title="Deferred Epic", priority=2)
        storage_with_issues.create(parent)
        storage_with_issues.update("t-epic1", {"status": "deferred"})

        # Create an open child under the deferred parent
        child = Issue(
            id="child1",
            namespace="t",
            title="Child Task",
            priority=2,
            parent="t-epic1",
        )
        storage_with_issues.create(child)

        ready = get_ready_work(storage_with_issues)

        # The child of the deferred parent should NOT be in ready work
        ready_ids = [i.full_id for i in ready]
        assert "t-child1" not in ready_ids
        # The deferred parent itself is also excluded (status != open/in_progress)
        assert "t-epic1" not in ready_ids

    def test_ready_work_excludes_grandchildren_of_deferred_parent(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that grandchildren of deferred parents are also excluded."""
        # Deferred grandparent
        grandparent = Issue(
            id="gp1",
            namespace="t",
            title="Deferred Grandparent",
            priority=2,
        )
        storage_with_issues.create(grandparent)
        storage_with_issues.update("t-gp1", {"status": "deferred"})

        # Open parent under deferred grandparent
        parent = Issue(
            id="p1",
            namespace="t",
            title="Parent Task",
            priority=2,
            parent="t-gp1",
        )
        storage_with_issues.create(parent)

        # Open grandchild
        grandchild = Issue(
            id="gc1",
            namespace="t",
            title="Grandchild Task",
            priority=2,
            parent="t-p1",
        )
        storage_with_issues.create(grandchild)

        ready = get_ready_work(storage_with_issues)

        ready_ids = [i.full_id for i in ready]
        assert "t-p1" not in ready_ids
        assert "t-gc1" not in ready_ids


class TestReadyWorkWithParentCycles:
    """get_ready_work returns when the store already contains a parent cycle.

    ``update`` refuses cycles, so these are injected through ``create``,
    standing in for a merge or a hand edit of ``issues.jsonl``.
    """

    @pytest.mark.timeout(10)
    def test_self_parent_does_not_hang(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """An issue that is its own parent is still ready work."""
        storage_with_issues.create(
            Issue(id="selfp", namespace="t", title="Self", parent="t-selfp"),
        )
        ready_ids = {i.full_id for i in get_ready_work(storage_with_issues)}
        assert "t-selfp" in ready_ids
        assert "t-i0" in ready_ids

    @pytest.mark.timeout(10)
    def test_two_issue_cycle_does_not_hang(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Two issues that are each other's parent are both ready work."""
        storage_with_issues.create(
            Issue(id="la", namespace="t", title="Loop A", parent="t-lb"),
        )
        storage_with_issues.create(
            Issue(id="lb", namespace="t", title="Loop B", parent="t-la"),
        )
        ready_ids = {i.full_id for i in get_ready_work(storage_with_issues)}
        assert {"t-la", "t-lb"} <= ready_ids

    @pytest.mark.timeout(10)
    def test_open_issue_in_cycle_with_deferred_issue_is_ready(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Issues in one cycle are not under each other, deferred or not."""
        storage_with_issues.create(
            Issue(id="da", namespace="t", title="Deferred", parent="t-db"),
        )
        storage_with_issues.create(
            Issue(id="db", namespace="t", title="Open", parent="t-da"),
        )
        storage_with_issues.update("t-da", {"status": "deferred"})
        ready_ids = {i.full_id for i in get_ready_work(storage_with_issues)}
        assert "t-db" in ready_ids
        assert "t-da" not in ready_ids

    @pytest.mark.timeout(10)
    @pytest.mark.parametrize("hangs_off", ["t-da", "t-db"])
    def test_issue_below_cycle_with_deferred_issue_is_not_ready(
        self,
        storage_with_issues: JSONLStorage,
        hangs_off: str,
    ) -> None:
        """An issue with its parent in the cycle is below the deferred issue in it."""
        storage_with_issues.create(
            Issue(id="da", namespace="t", title="Deferred", parent="t-db"),
        )
        storage_with_issues.create(
            Issue(id="db", namespace="t", title="Open", parent="t-da"),
        )
        storage_with_issues.create(
            Issue(id="tail", namespace="t", title="Tail", parent=hangs_off),
        )
        storage_with_issues.update("t-da", {"status": "deferred"})
        ready_ids = {i.full_id for i in get_ready_work(storage_with_issues)}
        assert "t-tail" not in ready_ids
        assert "t-db" in ready_ids


class TestGetBlockedIssues:
    """Test detection of issues blocked by a dependency."""

    def test_no_blocked_issues(self, storage_with_issues: JSONLStorage) -> None:
        """Test detection when no issues are blocked."""
        blocked = get_blocked_issues(storage_with_issues)
        assert len(blocked) == 0

    def test_single_blocked_issue(self, storage_with_issues: JSONLStorage) -> None:
        """Test detection of a single blocked issue."""
        storage_with_issues.add_dependency("t-i1", "t-i0", "blocks")

        blocked = get_blocked_issues(storage_with_issues)

        assert len(blocked) == 1
        assert blocked[0].issue_id == "t-i1"
        assert "t-i0" in blocked[0].blocking_ids

    def test_multiple_blockers(self, storage_with_issues: JSONLStorage) -> None:
        """Test issue blocked by multiple issues."""
        storage_with_issues.add_dependency("t-i2", "t-i0", "blocks")
        storage_with_issues.add_dependency("t-i2", "t-i1", "blocks")

        blocked = get_blocked_issues(storage_with_issues)

        blocked_issue = next(b for b in blocked if b.issue_id == "t-i2")
        assert len(blocked_issue.blocking_ids) == 2

    def test_blocked_by_closed_issue_not_blocking(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that issues blocked only by closed issues are not blocked."""
        storage_with_issues.add_dependency("t-i1", "t-i0", "blocks")
        storage_with_issues.close("t-i0")

        blocked = get_blocked_issues(storage_with_issues)

        # t-i1 should not be blocked since its blocker is closed
        assert len(blocked) == 0


class TestDetectCycles:
    """Test cycle detection."""

    def test_no_cycles(self, storage_with_issues: JSONLStorage) -> None:
        """Test detection when no cycles exist."""
        storage_with_issues.add_dependency("t-i1", "t-i0", "blocks")
        storage_with_issues.add_dependency("t-i2", "t-i1", "blocks")

        cycles = detect_cycles(storage_with_issues)

        assert len(cycles) == 0

    def test_simple_cycle_detected_in_preexisting_data(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test detection of a simple cycle in pre-existing data.

        Simulates data imported from external source that already has cycles.
        """
        storage_with_issues = _inject_cycle_via_jsonl(
            storage_with_issues,
            [("t-i0", "t-i1"), ("t-i1", "t-i0")],
        )

        cycles = detect_cycles(storage_with_issues)

        assert len(cycles) > 0

    def test_complex_cycle_detected_in_preexisting_data(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test detection of a complex cycle in pre-existing data.

        Simulates data imported from external source that already has cycles.
        """
        storage_with_issues = _inject_cycle_via_jsonl(
            storage_with_issues,
            [("t-i0", "t-i1"), ("t-i1", "t-i2"), ("t-i2", "t-i0")],
        )

        cycles = detect_cycles(storage_with_issues)

        assert len(cycles) > 0

    def test_no_duplicate_cycles(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that detect_cycles returns no duplicate cycle entries."""
        storage_with_issues = _inject_cycle_via_jsonl(
            storage_with_issues,
            [("t-i0", "t-i1"), ("t-i1", "t-i0")],
        )

        cycles = detect_cycles(storage_with_issues)

        # Convert to tuples for set-based dedup check
        cycle_tuples = [tuple(c) for c in cycles]
        assert len(cycle_tuples) == len(set(cycle_tuples))


class TestWouldCreateCycle:
    """Test that a dependency cycle is refused."""

    def test_self_dependency_creates_cycle(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that self-referential dependency is detected as cycle."""
        assert would_create_cycle(storage_with_issues, "t-i0", "t-i0")

    def test_direct_cycle_detected(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test detection of direct cycle (A->B, then B->A)."""
        storage_with_issues.add_dependency("t-i0", "t-i1", "blocks")

        # B->A would create a cycle
        assert would_create_cycle(storage_with_issues, "t-i1", "t-i0")

    def test_transitive_cycle_detected(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test detection of transitive cycle (A->B->C, then C->A)."""
        storage_with_issues.add_dependency("t-i0", "t-i1", "blocks")
        storage_with_issues.add_dependency("t-i1", "t-i2", "blocks")

        # C->A would create a cycle
        assert would_create_cycle(storage_with_issues, "t-i2", "t-i0")

    def test_no_cycle_for_valid_dependency(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that valid dependencies don't trigger cycle detection."""
        storage_with_issues.add_dependency("t-i0", "t-i1", "blocks")

        # C->B is fine, doesn't create a cycle
        assert not would_create_cycle(storage_with_issues, "t-i2", "t-i1")

    def test_add_dependency_rejects_cycle(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that add_dependency raises ValueError on cycle attempt."""
        storage_with_issues.add_dependency("t-i0", "t-i1", "blocks")

        with pytest.raises(ValueError, match="dependency cycle"):
            storage_with_issues.add_dependency("t-i1", "t-i0", "blocks")

    def test_add_dependency_rejects_transitive_cycle(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that add_dependency rejects transitive cycles."""
        storage_with_issues.add_dependency("t-i0", "t-i1", "blocks")
        storage_with_issues.add_dependency("t-i1", "t-i2", "blocks")

        with pytest.raises(ValueError, match="dependency cycle"):
            storage_with_issues.add_dependency("t-i2", "t-i0", "blocks")


class TestHasBlockers:
    """Test blocker detection."""

    def test_no_blockers(self, storage_with_issues: JSONLStorage) -> None:
        """Test issue with no blockers."""
        assert not has_blockers(storage_with_issues, "t-i0")

    def test_has_blockers(self, storage_with_issues: JSONLStorage) -> None:
        """Test issue with blockers."""
        storage_with_issues.add_dependency("t-i1", "t-i0", "blocks")

        assert has_blockers(storage_with_issues, "t-i1")
        assert not has_blockers(storage_with_issues, "t-i0")

    def test_blocker_closed_no_blockers(
        self,
        storage_with_issues: JSONLStorage,
    ) -> None:
        """Test that closed blockers don't count."""
        storage_with_issues.add_dependency("t-i1", "t-i0", "blocks")
        storage_with_issues.close("t-i0")

        assert not has_blockers(storage_with_issues, "t-i1")


class TestIntegrationDeps:
    """Integration tests for dependencies."""

    def test_dependency_workflow(self, storage_with_issues: JSONLStorage) -> None:
        """Test a complete dependency workflow."""
        # Create a scenario:
        # t-i0 (task 1)
        # t-i1 (task 2, depends on task 1)
        # t-i2 (task 3, depends on task 2)

        storage_with_issues.add_dependency("t-i1", "t-i0", "blocks")
        storage_with_issues.add_dependency("t-i2", "t-i1", "blocks")

        # All are open, so nothing is ready
        ready = get_ready_work(storage_with_issues)
        assert "t-i0" in [i.full_id for i in ready]
        assert "t-i1" not in [i.full_id for i in ready]

        # Close t-i0
        storage_with_issues.close("t-i0")

        # Now t-i1 should be ready
        ready = get_ready_work(storage_with_issues)
        assert "t-i1" in [i.full_id for i in ready]
        assert "t-i2" not in [i.full_id for i in ready]

        # Close t-i1
        storage_with_issues.close("t-i1")

        # Now t-i2 should be ready
        ready = get_ready_work(storage_with_issues)
        assert "t-i2" in [i.full_id for i in ready]


class TestDeepDependencyChain:
    """Cycle detection / reachability must handle deep chains.

    Regression for dogcat-1r7h: the recursive DFS hit Python's default
    1000-frame limit on a 1001-deep chain and crashed every subsequent
    dcat invocation. The iterative form scales to ~10k+ depth.
    """

    @staticmethod
    def _build_deep_chain(storage: JSONLStorage, depth: int) -> JSONLStorage:
        """Create ``depth`` issues with t-i{n} blocks t-i{n+1}.

        Drives the chain from real on-disk JSONL input: both the issue
        and the dependency records are written straight to the file, then
        re-loaded. Issue records go through ``issue_to_dict`` — the same
        serializer ``storage.create()`` uses — so the reloaded graph is
        indistinguishable from one built via the public API.

        Bypassing the public API here is what makes the setup usable:
        ``add_dependency`` pays an O(N) cycle check per call, so 10k of
        them is O(N²) (dogcat-308p), and ``create()`` fsyncs every append,
        costing ~40s for 10k issues. These tests target recursion depth in
        ``deps.py``, not ``create()`` throughput.
        """
        lines = [
            json.dumps(
                issue_to_dict(Issue(id=f"i{i}", namespace="t", title=f"Issue {i}"))
            )
            + "\n"
            for i in range(depth)
        ]
        lines += [
            '{"record_type": "dependency", '
            f'"issue_id": "t-i{i}", '
            f'"depends_on_id": "t-i{i + 1}", '
            '"type": "blocks", '
            '"created_at": "2026-04-25T12:00:00+00:00"}\n'
            for i in range(depth - 1)
        ]
        with storage.path.open("a") as f:
            f.writelines(lines)
        # Reload from disk to load the dep records.
        return JSONLStorage(str(storage.path))

    def test_detect_cycles_handles_10000_deep_chain(
        self, temp_dogcats_dir: Path
    ) -> None:
        """detect_cycles does not raise RecursionError on a 10k-deep chain."""
        storage = JSONLStorage(str(temp_dogcats_dir / "issues.jsonl"))
        storage = self._build_deep_chain(storage, 10000)
        cycles = detect_cycles(storage)
        # Linear chain has no cycle.
        assert cycles == []

    def test_would_create_cycle_handles_10000_deep_chain(
        self, temp_dogcats_dir: Path
    ) -> None:
        """would_create_cycle handles 10k-deep reachability."""
        storage = JSONLStorage(str(temp_dogcats_dir / "issues.jsonl"))
        storage = self._build_deep_chain(storage, 10000)
        # Adding t-i9999 -> t-i0 would close the chain into a cycle.
        assert would_create_cycle(storage, "t-i9999", "t-i0") is True
        # A side-edge between two non-related ids does not create a cycle.
        storage.create(
            Issue(id="other", namespace="t", title="Other"),
        )
        assert would_create_cycle(storage, "t-other", "t-i0") is False


_OLD_RECORDS = [
    {"record_type": "dependency", "issue_id": "t-i0", "depends_on_id": "t-i4"},
    {"record_type": "link", "from_id": "t-i1", "to_id": "t-i2"},
]


def _append_old_record(
    storage: JSONLStorage, base: dict[str, str], **extra: str
) -> JSONLStorage:
    """Append a record that only an older dcat could create, and load the store."""
    record = {**base, **extra, "created_at": "2026-04-25T12:00:00+00:00"}
    with storage.path.open("a") as f:
        f.write(json.dumps(record) + "\n")
    return JSONLStorage(str(storage.path))


class TestDependencyTypes:
    """Which dependency types can be created, and which ones block (dogcat-2924)."""

    def test_new_blocks_dependency_blocks(
        self, storage_with_issues: JSONLStorage
    ) -> None:
        """A new dependency of type blocks removes the issue from ready."""
        storage_with_issues.add_dependency("t-i0", "t-i4", "blocks")

        assert "t-i0" not in {i.full_id for i in get_ready_work(storage_with_issues)}
        assert [b.issue_id for b in get_blocked_issues(storage_with_issues)] == ["t-i0"]

    @pytest.mark.parametrize(
        ("dep_type", "command"),
        [
            ("related", "dcat link t-i0 add --related t-i4"),
            ("parent-child", "dcat update t-i0 --parent t-i4"),
        ],
    )
    def test_new_dependency_is_rejected(
        self, storage_with_issues: JSONLStorage, dep_type: str, command: str
    ) -> None:
        """The error names the replacement, and nothing is written."""
        before = storage_with_issues.path.read_bytes()

        with pytest.raises(ValueError, match="not accepted") as exc:
            storage_with_issues.add_dependency("t-i0", "t-i4", dep_type)

        assert command in str(exc.value)
        assert storage_with_issues.path.read_bytes() == before
        assert "t-i0" in {i.full_id for i in get_ready_work(storage_with_issues)}
        assert get_blocked_issues(storage_with_issues) == []

    @pytest.mark.parametrize("dep_type", ["blocks", "related", "parent-child"])
    def test_existing_record_blocks_and_survives_a_rewrite(
        self, storage_with_issues: JSONLStorage, dep_type: str
    ) -> None:
        """An existing record of any type keeps its type and keeps blocking."""
        storage = _append_old_record(
            storage_with_issues, _OLD_RECORDS[0], type=dep_type
        )
        storage._save()  # pyright: ignore[reportPrivateUsage]
        storage = JSONLStorage(str(storage.path))

        assert [d.dep_type.value for d in storage.get_dependencies("t-i0")] == [
            dep_type
        ]
        assert "t-i0" not in {i.full_id for i in get_ready_work(storage)}
        assert [b.issue_id for b in get_blocked_issues(storage)] == ["t-i0"]

        storage.remove_dependency("t-i0", "t-i4")
        assert JSONLStorage(str(storage.path)).get_dependencies("t-i0") == []


class TestLinkTypes:
    """Which link types can be created; none of them blocks (dogcat-5xir)."""

    @pytest.mark.parametrize(
        ("link_type", "command"),
        [
            ("blocks", "dcat update t-i2 --depends-on t-i1"),
            ("depends_on", "dcat update t-i1 --depends-on t-i2"),
        ],
    )
    def test_new_link_is_rejected(
        self, storage_with_issues: JSONLStorage, link_type: str, command: str
    ) -> None:
        """The error names the dependency in the right direction."""
        before = storage_with_issues.path.read_bytes()

        with pytest.raises(ValueError, match="not accepted") as exc:
            storage_with_issues.add_link("t-i1", "t-i2", link_type)
        with pytest.raises(ValueError, match="not accepted"):
            storage_with_issues.add_link("t-i1", "t-i2", LinkType(link_type))

        assert command in str(exc.value)
        assert storage_with_issues.path.read_bytes() == before

    @pytest.mark.parametrize("link_type", ["blocks", "depends_on"])
    def test_existing_link_survives_a_rewrite(
        self, storage_with_issues: JSONLStorage, link_type: str
    ) -> None:
        """An existing link keeps its type, does not block, and can be removed."""
        storage = _append_old_record(
            storage_with_issues, _OLD_RECORDS[1], link_type=link_type
        )
        storage._save()  # pyright: ignore[reportPrivateUsage]
        storage = JSONLStorage(str(storage.path))

        assert [link.link_type for link in storage.get_links("t-i1")] == [link_type]
        assert get_blocked_issues(storage) == []

        storage.remove_link("t-i1", "t-i2")
        assert JSONLStorage(str(storage.path)).get_links("t-i1") == []

    def test_custom_link_type_is_accepted(
        self, storage_with_issues: JSONLStorage
    ) -> None:
        """Any other word is still a valid link type."""
        link = storage_with_issues.add_link("t-i1", "t-i2", "mentions")
        assert link.link_type == "mentions"


class TestOldTypesMerge:
    """The merge driver keeps records of the rejected types."""

    def test_merge_keeps_old_records(self) -> None:
        """A dependency and a link from different branches are both in the result."""
        dep = {**_OLD_RECORDS[0], "type": "related", "created_at": "2026-04-25"}
        link = {**_OLD_RECORDS[1], "link_type": "blocks", "created_at": "2026-04-25"}

        merged = merge_jsonl([], [dep], [link])

        assert dep in merged
        assert link in merged


@pytest.mark.parametrize(
    ("args", "command"),
    [
        (
            ["dep", "t-i0", "add", "--depends-on", "t-i4", "--type", "related"],
            "dcat link t-i0 add --related t-i4",
        ),
        (
            ["dep", "t-i0", "add", "--depends-on", "t-i4", "--type", "parent-child"],
            "dcat update t-i0 --parent t-i4",
        ),
        (
            ["link", "t-i1", "add", "--related", "t-i2", "--type", "blocks"],
            "dcat update t-i2 --depends-on t-i1",
        ),
        (
            ["link", "t-i1", "add", "--related", "t-i2", "--type", "depends_on"],
            "dcat update t-i1 --depends-on t-i2",
        ),
    ],
)
def test_cli_rejects_type_and_replacement_works(
    storage_with_issues: JSONLStorage, args: list[str], command: str
) -> None:
    """The CLI exits 1 with one error line, and the command it names runs."""
    runner = CliRunner()
    where = ["--dogcats-dir", str(storage_with_issues.path.parent)]

    result = runner.invoke(app, [*args, *where])
    assert result.exit_code == 1
    assert command in result.stderr
    assert "Traceback" not in result.output

    assert runner.invoke(app, [*command.split()[1:], *where]).exit_code == 0
