"""A new issue and its dependencies are saved together or not at all."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest
from textual.widgets import Input
from tui_test_helpers import wait_for_workers
from typer.testing import CliRunner

import dogcat.storage as storage_module
from dogcat.cli import app
from dogcat.models import Issue
from dogcat.storage import JSONLStorage
from dogcat.tui.dashboard import DogcatTUI
from dogcat.tui.detail_panel import IssueDetailPanel

if TYPE_CHECKING:
    from pathlib import Path

runner = CliRunner()


@pytest.fixture
def store(tmp_path: Path) -> Path:
    """Return a store where dc-c depends on dc-b, which depends on dc-a."""
    path = tmp_path / ".dogcats" / "issues.jsonl"
    storage = JSONLStorage(str(path), create_dir=True)
    for issue_id in ("a", "b", "c"):
        storage.create(Issue(id=issue_id, title=issue_id.upper()))
    storage.add_dependency("dc-b", "dc-a", "blocks")
    storage.add_dependency("dc-c", "dc-b", "blocks")
    return path


def _content(store: Path) -> bytes:
    return store.read_bytes()


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--depends-on", "dc-a", "--blocks", "dc-a"], "dependency cycle"),
        (["--depends-on", "dc-c", "--blocks", "dc-a"], "dependency cycle"),
        (["--depends-on", "dc-ghost"], "'dc-ghost' matched no issue"),
        (["--blocks", "dc-ghost"], "'dc-ghost' matched no issue"),
        (
            ["--depends-on", "dc-a", "--blocks", "dc-ghost"],
            "'dc-ghost' matched no issue",
        ),
    ],
)
def test_refused_dependency_leaves_the_store_unchanged(
    store: Path, args: list[str], message: str
) -> None:
    """The command exits 1 and writes nothing, so running it again is safe."""
    before = _content(store)
    result = runner.invoke(
        app, ["create", "New", *args, "--dogcats-dir", str(store.parent)]
    )
    assert result.exit_code == 1
    assert message in result.output
    assert _content(store) == before


def test_issue_and_dependencies_are_one_write(store: Path) -> None:
    """A successful create appends the issue and both dependencies at once."""
    with patch.object(
        storage_module,
        "append_jsonl_payload",
        wraps=storage_module.append_jsonl_payload,
    ) as append:
        result = runner.invoke(
            app,
            [
                "create",
                "New",
                "--depends-on",
                "dc-a",
                "--blocks",
                "dc-c",
                "--dogcats-dir",
                str(store.parent),
            ],
        )
    assert result.exit_code == 0, result.output
    assert append.call_count == 1

    storage = JSONLStorage(str(store))
    new = next(i for i in storage.list() if i.title == "New")
    assert [d.depends_on_id for d in storage.get_dependencies(new.full_id)] == ["dc-a"]
    assert {d.depends_on_id for d in storage.get_dependencies("dc-c")} == {
        "dc-b",
        new.full_id,
    }


@pytest.mark.asyncio
async def test_refused_dependency_in_the_tui_keeps_the_form(store: Path) -> None:
    """The form stays open with an error, and nothing is written."""
    before = _content(store)
    tui = DogcatTUI(JSONLStorage(str(store)))
    async with tui.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        tui.action_new_issue()
        await pilot.pause()
        panel = tui.screen.query_one(IssueDetailPanel)
        panel.query_one("#title-input", Input).value = "New"
        panel.query_one("#depends-on-input", Input).value = "dc-a"
        panel.query_one("#blocks-input", Input).value = "dc-a"
        with patch.object(panel, "notify") as notify:
            panel.do_save()
            await wait_for_workers(tui)
            await pilot.pause()
        assert "dependency cycle" in str(notify.call_args)
        assert panel.is_mounted
        assert panel.query_one("#title-input", Input).value == "New"
    assert _content(store) == before
