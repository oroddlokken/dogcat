"""The name saved on an issue, event, dependency or link by each kind of write.

The issue is edited by bob first. A write that passes no name to the store is then
saved under bob's name or without one, instead of the name of whoever made it.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import pytest
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.models import Issue
from dogcat.storage import JSONLStorage
from dogcat.tui.detail_panel import IssueDetailPanel, _DepPlan

if TYPE_CHECKING:
    from pathlib import Path

ME = "me@example.com"
MODULES = ("_cmd_comment", "_cmd_dep", "_cmd_rename_namespace", "_cmd_create")
runner = CliRunner()


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a store with issues dc-a, last edited by bob, and dc-b."""
    for module in MODULES:
        monkeypatch.setattr(f"dogcat.cli.{module}.get_default_operator", lambda: ME)
    monkeypatch.setattr("dogcat.cli._helpers.get_default_operator", lambda: ME)
    path = tmp_path / ".dogcats" / "issues.jsonl"
    storage = JSONLStorage(str(path), create_dir=True)
    storage.create(Issue(id="a", title="A"))
    storage.create(Issue(id="b", title="B"))
    storage.update("dc-a", {"title": "Edited", "updated_by": "bob"})
    return path


def _run(store: Path, *args: str) -> None:
    result = runner.invoke(app, [*args, "--dogcats-dir", str(store.parent)])
    assert result.exit_code == 0, result.output


def _last(store: Path, record_type: str) -> dict[str, Any]:
    """Return the last record of a type, without the markers of removed IDs."""
    records = [json.loads(line) for line in store.read_text().splitlines()]
    return [
        r
        for r in records
        if r.get("record_type") == record_type and r.get("event_type") != "removed"
    ][-1]


BY = pytest.mark.parametrize(
    ("by_args", "expected"), [((), ME), (("--by", "carol"), "carol")]
)


@BY
def test_comment_add_and_delete(
    store: Path, by_args: tuple[str, ...], expected: str
) -> None:
    """Both name who made the change. A comment change writes no event."""
    _run(store, "comment", "dc-a", "add", "-t", "hi", *by_args)
    assert _last(store, "issue")["updated_by"] == expected

    _run(store, "update", "dc-a", "--title", "Again", "--by", "bob")
    _run(store, "comment", "dc-a", "delete", "-c", "dc-a-c1", *by_args)
    assert _last(store, "issue")["updated_by"] == expected


@BY
def test_dep_and_link_add(store: Path, by_args: tuple[str, ...], expected: str) -> None:
    """The dependency and the link name who added them."""
    _run(store, "dep", "dc-a", "add", "--depends-on", "dc-b", *by_args)
    assert _last(store, "dependency")["created_by"] == expected
    _run(store, "link", "dc-a", "add", "--related", "dc-b", *by_args)
    assert _last(store, "link")["created_by"] == expected


@BY
def test_dependency_added_by_create(
    store: Path, by_args: tuple[str, ...], expected: str
) -> None:
    """A dependency of a new issue has the same author as the issue."""
    _run(store, "create", "New", "--depends-on", "dc-b", *by_args)
    assert _last(store, "dependency")["created_by"] == expected


@BY
def test_rename_namespace(store: Path, by_args: tuple[str, ...], expected: str) -> None:
    """The renamed issues and their events name who renamed the namespace."""
    _run(store, "rename-namespace", "dc", "zz", *by_args)
    assert _last(store, "issue")["updated_by"] == expected
    assert _last(store, "event")["by"] == expected


def _panel(store: Path) -> IssueDetailPanel:
    """Return a panel for dc-a without mounting it; its writes need no widgets."""
    storage = JSONLStorage(str(store))
    issue = storage.get("dc-a")
    assert issue is not None
    return IssueDetailPanel(issue, storage)


def _plan(**changes: list[str]) -> _DepPlan:
    empty: dict[str, list[str]] = {
        "add_deps": [],
        "rem_deps": [],
        "add_blks": [],
        "rem_blks": [],
    }
    return _DepPlan(**{**empty, **changes})


@pytest.mark.parametrize(
    "updates", [{"title": "Saved"}, {"metadata": {"manual": True}}]
)
def test_tui_edit(store: Path, updates: dict[str, Any]) -> None:
    """An edit in the detail panel names the operator, as does its dependency."""
    result = _panel(store)._commit_update("dc-a", updates, _plan(add_deps=["dc-b"]))
    assert result.error is None
    assert _last(store, "issue")["updated_by"] == ME
    assert _last(store, "event")["by"] == ME
    assert _last(store, "dependency")["created_by"] == ME


def test_tui_create(store: Path) -> None:
    """An issue created in the TUI names the operator."""
    fields = {"title": "New", "namespace": "dc"}
    result = _panel(store)._commit_create(fields, [], [])
    assert result.error is None
    assert _last(store, "issue")["created_by"] == ME
    assert _last(store, "event")["by"] == ME
