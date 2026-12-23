"""Changes to one list or dict field from several processes are all kept.

``dcat comment``, ``dcat label`` and ``dcat mark-manual`` change a part of a field that
``JSONLStorage.update`` replaces as a whole. They computed the new value before the lock
was taken, so parallel commands removed each other's changes (dogcat-4poi).
"""

from __future__ import annotations

import multiprocessing
from typing import TYPE_CHECKING, Any

import pytest
from typer.testing import CliRunner

import dogcat.cli._cmd_comment as comment_mod
import dogcat.cli._cmd_label as label_mod
import dogcat.cli._cmd_workflow as workflow_mod
from dogcat.cli import app
from dogcat.models import Comment, Issue
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from pathlib import Path
    from types import ModuleType

WRITERS = 6
ADDS_PER_WRITER = 5


def _open(dogcats_dir: Path) -> JSONLStorage:
    return JSONLStorage(str(dogcats_dir / "issues.jsonl"), create_dir=True)


def _issue(dogcats_dir: Path) -> Issue:
    issue = _open(dogcats_dir).get("t-a")
    assert issue is not None
    return issue


def _run(dogcats_dir: Path, *args: str) -> None:
    result = CliRunner().invoke(app, [*args, "--dogcats-dir", str(dogcats_dir)])
    assert result.exit_code == 0, result.output


@pytest.fixture
def store(temp_dogcats_dir: Path) -> Path:
    """Return a store with issue t-a, which has one label and one comment."""
    _open(temp_dogcats_dir).create(
        Issue(
            id="a",
            namespace="t",
            title="A",
            labels=["old"],
            comments=[Comment(id="t-a-c1", issue_id="t-a", author="x", text="old")],
        )
    )
    return temp_dogcats_dir


def _writer(dogcats_dir: Path, start: Any, command: str, writer: int) -> None:
    start.wait(timeout=20)
    for n in range(ADDS_PER_WRITER):
        flag = "--text" if command == "comment" else "--label"
        _run(dogcats_dir, command, "t-a", "add", flag, f"w{writer}-{n}")


def _run_writers(dogcats_dir: Path, command: str) -> None:
    ctx = multiprocessing.get_context("fork")
    start = ctx.Barrier(WRITERS)
    procs = [
        ctx.Process(target=_writer, args=(dogcats_dir, start, command, w))
        for w in range(WRITERS)
    ]
    for proc in procs:
        proc.start()
    for proc in procs:
        proc.join(timeout=25)
    assert [proc.exitcode for proc in procs] == [0] * WRITERS


EXPECTED = {f"w{w}-{n}" for w in range(WRITERS) for n in range(ADDS_PER_WRITER)}


class TestParallelProcesses:
    """Real processes add to one issue at the same time."""

    def test_all_comments_are_kept_with_unique_ids(self, store: Path) -> None:
        """No comment is lost and no comment ID is used twice."""
        _run_writers(store, "comment")

        comments = _issue(store).comments
        assert {c.text for c in comments} == EXPECTED | {"old"}
        assert len({c.id for c in comments}) == len(EXPECTED) + 1

    def test_all_labels_are_kept(self, store: Path) -> None:
        """No label is lost."""
        _run_writers(store, "label")

        assert set(_issue(store).labels) == EXPECTED | {"old"}


class TestChangeAfterTheCommandLoaded:
    """Another process writes between a command's load and its own write."""

    @pytest.fixture
    def write_after_load(self, monkeypatch: pytest.MonkeyPatch) -> Any:
        """Make a command's ``get_storage`` be followed by another process's write."""

        def _install(module: ModuleType, updates: dict[str, Any]) -> None:
            real = module.get_storage  # type: ignore[attr-defined]

            def _get_storage(dogcats_dir: str) -> JSONLStorage:
                storage: JSONLStorage = real(dogcats_dir)
                JSONLStorage(str(storage.path)).update("t-a", updates)
                return storage

            monkeypatch.setattr(module, "get_storage", _get_storage)

        return _install

    def test_comment_delete(self, store: Path, write_after_load: Any) -> None:
        """Deleting a comment keeps one added meanwhile."""
        old = _issue(store).comments
        new = Comment(id="t-a-c2", issue_id="t-a", author="y", text="new")
        write_after_load(comment_mod, {"comments": [*old, new]})

        _run(store, "comment", "t-a", "delete", "--comment-id", "t-a-c1")

        assert [c.text for c in _issue(store).comments] == ["new"]

    def test_label_remove(self, store: Path, write_after_load: Any) -> None:
        """Removing a label keeps one added meanwhile."""
        write_after_load(label_mod, {"labels": ["old", "new"]})

        _run(store, "label", "t-a", "remove", "--label", "old")

        assert _issue(store).labels == ["new"]

    def test_mark_manual(self, store: Path, write_after_load: Any) -> None:
        """Marking an issue manual keeps metadata written meanwhile."""
        write_after_load(workflow_mod, {"metadata": {"other": "kept"}})

        _run(store, "mark-manual", "t-a")

        assert _issue(store).metadata == {"other": "kept", "manual": True}


class TestUpdateWith:
    """The storage method behind these commands."""

    def test_none_writes_nothing(self, store: Path) -> None:
        """A compute function that returns None leaves the file as it was."""
        before = (store / "issues.jsonl").read_bytes()

        issue = _open(store).update_with("t-a", lambda _: None)

        assert issue.full_id == "t-a"
        assert (store / "issues.jsonl").read_bytes() == before

    def test_label_change_is_in_the_history(self, store: Path) -> None:
        """The event has the old and the new labels."""
        _run(store, "label", "t-a", "add", "--label", "new")

        result = CliRunner().invoke(
            app, ["history", "-i", "t-a", "--json", "--dogcats-dir", str(store)]
        )
        assert '"new":["old","new"]' in result.stdout.replace(" ", "")
