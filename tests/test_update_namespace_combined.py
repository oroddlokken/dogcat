"""``dcat update --namespace`` together with other options (dogcat-5m17).

The command runs in one batch, so the field change was in memory only when the
namespace change reloaded the file, and the batch then wrote the issue back under its
old ID.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.models import Issue
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from pathlib import Path

    from typer.testing import Result


def _open(dogcats_dir: Path) -> JSONLStorage:
    return JSONLStorage(str(dogcats_dir / "issues.jsonl"), create_dir=True)


@pytest.fixture
def store(temp_dogcats_dir: Path) -> Path:
    """Return a store with issues bb-x and bb-y."""
    storage = _open(temp_dogcats_dir)
    storage.create(Issue(id="x", namespace="bb", title="Old title"))
    storage.create(Issue(id="y", namespace="bb", title="Y"))
    return temp_dogcats_dir


def _dcat(dogcats_dir: Path, *args: str) -> Result:
    return CliRunner().invoke(app, [*args, "--dogcats-dir", str(dogcats_dir)])


def _move(dogcats_dir: Path, *args: str) -> JSONLStorage:
    result = _dcat(dogcats_dir, "update", "bb-x", "--namespace", "aa", *args)
    assert result.exit_code == 0, result.output
    assert "aa-x" in result.stdout
    storage = _open(dogcats_dir)
    assert storage.get_issue_ids() == {"aa-x", "bb-y"}
    return storage


class TestNamespaceWithOtherOptions:
    """One issue is left, with the new ID and every change."""

    def test_with_title(self, store: Path) -> None:
        """The title change is kept under the new ID."""
        issue = _move(store, "--title", "New title").get("aa-x")
        assert issue is not None
        assert issue.title == "New title"

    def test_with_depends_on(self, store: Path) -> None:
        """The dependency is added from the new ID."""
        storage = _move(store, "--depends-on", "bb-y")
        deps = [(d.issue_id, d.depends_on_id) for d in storage.all_dependencies]
        assert deps == [("aa-x", "bb-y")]

    def test_with_blocks(self, store: Path) -> None:
        """The dependency is added to the new ID."""
        storage = _move(store, "--title", "New title", "--blocks", "bb-y")
        deps = [(d.issue_id, d.depends_on_id) for d in storage.all_dependencies]
        assert deps == [("bb-y", "aa-x")]

    def test_history_has_both_changes_under_the_new_id(self, store: Path) -> None:
        """Both events have the new ID."""
        _move(store, "--title", "New title")

        result = _dcat(store, "history", "-i", "aa-x", "--json")
        changed = {
            field
            for event in json.loads(result.stdout)
            if event["event_type"] == "updated"
            for field in event["changes"]
        }
        assert changed == {"title", "namespace"}

    def test_more_than_one_id_is_refused(self, store: Path) -> None:
        """Nothing is written when several IDs are given."""
        before = (store / "issues.jsonl").read_bytes()

        result = _dcat(
            store, "update", "bb-x", "bb-y", "--namespace", "aa", "--priority", "1"
        )

        assert result.exit_code == 1
        assert (store / "issues.jsonl").read_bytes() == before


class TestNamespaceChangeInABatch:
    """The storage methods inside ``batch()``."""

    def test_changes_to_other_issues_are_kept(self, store: Path) -> None:
        """A batch that also changes another issue writes both."""
        storage = _open(store)
        with storage.batch():
            storage.update("bb-y", {"title": "Y2"})
            storage.change_namespace("bb-x", "aa")
            storage.update("aa-x", {"priority": 0})

        fresh = _open(store)
        assert fresh.get_issue_ids() == {"aa-x", "bb-y"}
        moved, other = fresh.get("aa-x"), fresh.get("bb-y")
        assert moved is not None
        assert other is not None
        assert moved.priority == 0
        assert other.title == "Y2"

    def test_rename_namespace_keeps_earlier_changes(self, store: Path) -> None:
        """Renaming a whole namespace has the same guarantee."""
        storage = _open(store)
        with storage.batch():
            storage.update("bb-x", {"title": "New title"})
            storage.rename_namespace("bb", "aa")

        fresh = _open(store)
        assert fresh.get_issue_ids() == {"aa-x", "aa-y"}
        issue = fresh.get("aa-x")
        assert issue is not None
        assert issue.title == "New title"

    def test_rejected_by_the_hook_writes_nothing(
        self, store: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A rejection discards the title and the namespace change."""
        import dogcat.storage as storage_mod
        from dogcat.write_hook import WriteHookRejectedError

        payloads: list[bytes] = []

        def _reject(payload: bytes, _path: Path) -> None:
            payloads.append(payload)
            msg = "rejected"
            raise WriteHookRejectedError(msg)

        before = (store / "issues.jsonl").read_bytes()
        monkeypatch.setattr(storage_mod, "run_pre_write_hook", _reject)

        result = _dcat(
            store, "update", "bb-x", "--title", "New title", "--namespace", "aa"
        )

        assert result.exit_code == 1
        assert (store / "issues.jsonl").read_bytes() == before
        assert len(payloads) == 1
        assert b"New title" in payloads[0]
