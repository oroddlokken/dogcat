"""A long-lived JSONLStorage must not write back state other processes changed.

The TUI uses one storage instance for as long as it runs. Before
dogcat-8cg1 every mutation computed its record from the memory loaded at
start (or last refresh) and appended it, so a field another process had
changed since was written back stale. Each test here opens two instances on
one file: ``stale`` loads first and stands in for the TUI, ``other`` stands
in for a ``dcat`` command run in another terminal.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import pytest

import dogcat.storage as storage_mod
from dogcat.models import DEP_TYPE_FIELD, Comment, Issue, Status
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from pathlib import Path


def _open(dogcats_dir: Path) -> JSONLStorage:
    return JSONLStorage(str(dogcats_dir / "issues.jsonl"), create_dir=True)


@pytest.fixture
def pair(temp_dogcats_dir: Path) -> tuple[JSONLStorage, JSONLStorage]:
    """Return (stale, other) instances over a store seeded with a and b."""
    seed = _open(temp_dogcats_dir)
    seed.create(Issue(id="a", namespace="t", title="A"))
    seed.create(Issue(id="b", namespace="t", title="B"))
    return _open(temp_dogcats_dir), _open(temp_dogcats_dir)


def _on_disk(dogcats_dir: Path, issue_id: str) -> Issue:
    issue = _open(dogcats_dir).get(issue_id)
    assert issue is not None
    return issue


class TestStaleInstanceKeepsExternalChanges:
    """Each mutator re-reads under the lock before computing its write."""

    def test_update_keeps_external_close(
        self, pair: tuple[JSONLStorage, JSONLStorage], temp_dogcats_dir: Path
    ) -> None:
        """Update keeps external close."""
        stale, other = pair
        other.close("t-a", reason="done elsewhere")

        stale.update("t-a", {"title": "A, edited in the TUI"})

        issue = _on_disk(temp_dogcats_dir, "t-a")
        assert issue.status == Status.CLOSED
        assert issue.closed_reason == "done elsewhere"
        assert issue.title == "A, edited in the TUI"

    def test_update_keeps_external_comment(
        self, pair: tuple[JSONLStorage, JSONLStorage], temp_dogcats_dir: Path
    ) -> None:
        """Update keeps external comment."""
        stale, other = pair
        other.update(
            "t-a",
            {"comments": [Comment(id="t-a-c1", issue_id="t-a", author="x", text="hi")]},
        )

        stale.update("t-a", {"priority": 4})

        issue = _on_disk(temp_dogcats_dir, "t-a")
        assert [c.text for c in issue.comments] == ["hi"]
        assert issue.priority == 4

    def test_update_keeps_external_tombstone(
        self, pair: tuple[JSONLStorage, JSONLStorage], temp_dogcats_dir: Path
    ) -> None:
        """Update does not undo an external deletion."""
        stale, other = pair
        other.delete("t-a", reason="dup")

        stale.update("t-a", {"priority": 4})

        issue = _on_disk(temp_dogcats_dir, "t-a")
        assert issue.status == Status.TOMBSTONE
        assert issue.deleted_reason == "dup"

    def test_delete_of_externally_deleted_issue_is_a_noop(
        self, pair: tuple[JSONLStorage, JSONLStorage], temp_dogcats_dir: Path
    ) -> None:
        """Delete of externally deleted issue is a noop."""
        stale, other = pair
        other.delete("t-a", reason="first", deleted_by="alice")
        size_after_first = (temp_dogcats_dir / "issues.jsonl").stat().st_size

        stale.delete("t-a", reason="second", deleted_by="bob")

        assert (temp_dogcats_dir / "issues.jsonl").stat().st_size == size_after_first
        issue = _on_disk(temp_dogcats_dir, "t-a")
        assert issue.deleted_reason == "first"
        assert issue.deleted_by == "alice"

    def test_delete_removes_dependency_added_externally(
        self, pair: tuple[JSONLStorage, JSONLStorage], temp_dogcats_dir: Path
    ) -> None:
        """Delete removes dependency added externally."""
        stale, other = pair
        other.add_dependency("t-b", "t-a", "blocks")

        stale.delete("t-a")

        assert _open(temp_dogcats_dir).all_dependencies == []

    def test_parent_cycle_check_reads_external_parent(
        self, pair: tuple[JSONLStorage, JSONLStorage], temp_dogcats_dir: Path
    ) -> None:
        """The parent-cycle check includes a parent set by another process."""
        stale, other = pair
        other.update("t-a", {"parent": "t-b"})

        with pytest.raises(ValueError, match="parent cycle"):
            stale.update("t-b", {"parent": "t-a"})

        assert _on_disk(temp_dogcats_dir, "t-b").parent is None

    def test_reopen_reads_external_close(
        self, pair: tuple[JSONLStorage, JSONLStorage], temp_dogcats_dir: Path
    ) -> None:
        """Reopen works on an issue closed by another process."""
        stale, other = pair
        other.close("t-a")

        stale.reopen("t-a")

        assert _on_disk(temp_dogcats_dir, "t-a").status == Status.OPEN

    def test_create_reads_externally_created_id(
        self, pair: tuple[JSONLStorage, JSONLStorage]
    ) -> None:
        """Create rejects an id already created by another process."""
        stale, other = pair
        other.create(Issue(id="c", namespace="t", title="C"))

        with pytest.raises(ValueError, match="already exists"):
            stale.create(Issue(id="c", namespace="t", title="C again"))

    def test_batch_keeps_external_change(
        self, pair: tuple[JSONLStorage, JSONLStorage], temp_dogcats_dir: Path
    ) -> None:
        """Batch keeps external change."""
        stale, other = pair
        other.update("t-b", {"title": "B renamed elsewhere"})

        with stale.batch():
            stale.update("t-b", {"priority": 0})
            stale.close("t-a")

        b = _on_disk(temp_dogcats_dir, "t-b")
        assert b.title == "B renamed elsewhere"
        assert b.priority == 0
        assert _on_disk(temp_dogcats_dir, "t-a").status == Status.CLOSED


class TestWriteDuringLoad:
    """A write that comes while another instance loads the file is not missed."""

    def test_update_keeps_a_close_made_during_the_load(
        self,
        pair: tuple[JSONLStorage, JSONLStorage],
        temp_dogcats_dir: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The fingerprint is of the file as it was before the read (dogcat-lwo8)."""
        _, other = pair
        real_precheck = storage_mod.precheck_issue_record
        closed: list[str] = []

        def close_once(data: dict[str, Any]) -> str:
            # The first record is parsed after the whole file has been read.
            if not closed:
                closed.append("t-a")
                other.close("t-a", reason="done elsewhere")
            return real_precheck(data)

        monkeypatch.setattr(storage_mod, "precheck_issue_record", close_once)
        loading = _open(temp_dogcats_dir)
        in_memory = loading.get("t-a")
        assert in_memory is not None
        assert in_memory.status == Status.OPEN

        loading.update("t-a", {"title": "Edited"})

        issue = _on_disk(temp_dogcats_dir, "t-a")
        assert issue.status == Status.CLOSED
        assert issue.title == "Edited"


class TestStaleCompaction:
    """A rewrite after a malformed line works from the file, never from stale memory."""

    def test_malformed_line_rewrite_keeps_external_create(
        self, temp_dogcats_dir: Path
    ) -> None:
        """Malformed line rewrite keeps external create."""
        seed = _open(temp_dogcats_dir)
        seed.create(Issue(id="a", namespace="t", title="A"))
        seed.create(Issue(id="b", namespace="t", title="B"))
        path = temp_dogcats_dir / "issues.jsonl"
        with path.open("ab") as f:
            f.write(b'{"record_type": "issue", "id": "broken\n')

        stale = _open(temp_dogcats_dir)
        assert stale._needs_compaction  # pyright: ignore[reportPrivateUsage]
        other = _open(temp_dogcats_dir)
        other.create(Issue(id="new", namespace="t", title="Created elsewhere"))
        other.close("t-a")

        stale.update("t-b", {"priority": 4})

        fresh = _open(temp_dogcats_dir)
        assert fresh.get("t-new") is not None
        assert _on_disk(temp_dogcats_dir, "t-a").status == Status.CLOSED
        assert _on_disk(temp_dogcats_dir, "t-b").priority == 4
        assert b"broken" not in path.read_bytes()
        assert fresh._needs_compaction is False  # pyright: ignore[reportPrivateUsage]

    def test_load_clears_needs_compaction(self, temp_dogcats_dir: Path) -> None:
        """Load clears needs compaction."""
        seed = _open(temp_dogcats_dir)
        seed.create(Issue(id="a", namespace="t", title="A"))
        path = temp_dogcats_dir / "issues.jsonl"
        good = path.read_bytes()
        path.write_bytes(good + b"{not json\n")
        stale = _open(temp_dogcats_dir)
        assert stale._needs_compaction  # pyright: ignore[reportPrivateUsage]

        path.write_bytes(good)
        stale.reload()

        assert stale._needs_compaction is False  # pyright: ignore[reportPrivateUsage]


class TestMemoryAfterFailedMutation:
    """A mutation that raises leaves memory matching the file."""

    def test_failed_validation_rolls_memory_back(self, storage: JSONLStorage) -> None:
        """Failed validation rolls memory back."""
        storage.create(Issue(id="a", namespace="t", title="A"))

        with pytest.raises(ValueError, match=r"(?i)title"):
            storage.update("t-a", {"title": "x" * 100_000})

        issue = storage.get("t-a")
        assert issue is not None
        assert issue.title == "A"


class TestReload:
    """reload() swaps in fresh state and never exposes a half-built store."""

    def test_reload_of_missing_file_gives_empty_store(
        self, storage: JSONLStorage
    ) -> None:
        """Reload of missing file gives empty store."""
        storage.create(Issue(id="a", namespace="t", title="A"))
        storage.path.unlink()

        storage.reload()

        assert storage.is_empty()

    def test_failed_read_keeps_previous_state(
        self, storage: JSONLStorage, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Failed read keeps previous state."""
        storage.create(Issue(id="a", namespace="t", title="A"))

        def fail(*_args: object, **_kwargs: object) -> None:
            msg = "transient"
            raise OSError(msg)

        monkeypatch.setattr(type(storage.path), "open", fail)
        with pytest.raises(RuntimeError):
            storage.reload()
        monkeypatch.undo()

        assert storage.get("t-a") is not None

    def test_reload_drops_branch_memo(self, storage: JSONLStorage) -> None:
        """Reload drops branch memo."""
        storage._default_branch_cache = True  # pyright: ignore[reportPrivateUsage]

        storage.reload()

        assert storage._default_branch_cache is None  # pyright: ignore[reportPrivateUsage]


@pytest.fixture
def storage(temp_dogcats_dir: Path) -> JSONLStorage:
    """Return a fresh storage instance on an empty temp store."""
    return _open(temp_dogcats_dir)


class TestUnknownStatusInEvents:
    """Events keep the raw string of a status this dcat does not recognize."""

    def test_close_event_records_raw_old_status(self, temp_dogcats_dir: Path) -> None:
        """Close of a 'paused' issue records 'paused' as the old status."""
        seed = _open(temp_dogcats_dir)
        seed.create(Issue(id="a", namespace="t", title="A"))
        path = temp_dogcats_dir / "issues.jsonl"
        record = json.loads(path.read_bytes().splitlines()[0])
        record["status"] = "paused"
        with path.open("ab") as f:
            f.write(json.dumps(record).encode() + b"\n")

        _open(temp_dogcats_dir).close("t-a")

        events = [
            json.loads(line)
            for line in path.read_bytes().splitlines()
            if json.loads(line).get("event_type") == "closed"
        ]
        assert events[-1]["changes"]["status"]["old"] == "paused"

    def test_remove_dependencies_keeps_other_unknown_type(
        self, temp_dogcats_dir: Path
    ) -> None:
        """Removing a dependency of one unknown type leaves a different unknown type."""
        seed = _open(temp_dogcats_dir)
        seed.create(Issue(id="a", namespace="t", title="A"))
        seed.create(Issue(id="b", namespace="t", title="B"))
        path = temp_dogcats_dir / "issues.jsonl"
        with path.open("ab") as f:
            for dep_type in ("tracks", "mirrors"):
                f.write(
                    json.dumps(
                        {
                            "record_type": "dependency",
                            "issue_id": "t-a",
                            "depends_on_id": "t-b",
                            "type": dep_type,
                            "created_at": "2026-01-01T00:00:00+00:00",
                        }
                    ).encode()
                    + b"\n"
                )
        store = _open(temp_dogcats_dir)
        tracks = [
            d
            for d in store.all_dependencies
            if d.unknown_values.get(DEP_TYPE_FIELD) == "tracks"
        ]
        assert len(tracks) == 1

        store.remove_dependencies(tracks)

        left = _open(temp_dogcats_dir).all_dependencies
        assert [d.unknown_values.get(DEP_TYPE_FIELD) for d in left] == ["mirrors"]
