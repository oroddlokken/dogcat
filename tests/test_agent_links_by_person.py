"""Tests for the agent links when a person changes a status in the TUI or dcat web."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from textual.app import App, ComposeResult
from textual.widgets import Input, Select
from tui_test_helpers import wait_for_workers, wait_until
from web_test_helpers import StoreFile

from dogcat.agent_links import AGENT_LINKS_FILENAME, announce, read_links
from dogcat.models import Issue, Status
from dogcat.storage import JSONLStorage
from dogcat.tui.dashboard import DogcatTUI
from dogcat.tui.detail_panel import IssueDetailPanel
from dogcat.web.app import create_app
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

ISSUE, OTHER = "shop-aaa1", "shop-aaa2"


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a store that a server shows, in a process started by an agent."""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "starter")
    store = StoreFile(tmp_path / "shop", "shop")
    store.add("aaa1", "Sell apples", status=Status.IN_PROGRESS)
    store.add("aaa2", "Sell pears", status=Status.IN_PROGRESS)
    store.add("aaa3", "Sell plums")
    folder = store.save()
    announce([folder])
    return folder


def _write_links(folder: Path) -> None:
    when = datetime.now(UTC).isoformat()
    lines = [
        json.dumps(
            {"harness": "claude-code", "session_id": "s", "issue_id": x, "when": when}
        )
        for x in (ISSUE, OTHER)
    ]
    (folder / AGENT_LINKS_FILENAME).write_text("\n".join(lines) + "\n")


def _linked(folder: Path) -> list[str]:
    return [link.issue_id for link in read_links(folder)]


def _saved(folder: Path, issue_id: str) -> Issue:
    issue = JSONLStorage(str(folder / "issues.jsonl")).get(issue_id)
    assert issue
    return issue


def _web_edit(folder: Path, issue_id: str, field: str, value: object) -> int:
    client = create_app(Stores([("shop", folder)])).test_client()
    return client.post(
        f"/edit/shop?id={issue_id}",
        json={"field": field, "value": value},
        headers={"Origin": "http://localhost"},
    ).status_code


class _PanelApp(App[None]):
    def __init__(self, issue: Issue, storage: JSONLStorage) -> None:
        super().__init__()
        self._issue = issue
        self._storage = storage
        self.saved: list[Issue] = []

    def compose(self) -> ComposeResult:
        yield IssueDetailPanel(self._issue, self._storage, id="panel")

    def on_issue_detail_panel_saved(self, event: IssueDetailPanel.Saved) -> None:
        self.saved.append(event.issue)


async def _tui_edit(
    folder: Path, issue_id: str, *, status: str | None = None, title: str | None = None
) -> None:
    storage = JSONLStorage(str(folder / "issues.jsonl"))
    issue = storage.get(issue_id)
    assert issue
    app = _PanelApp(issue, storage)
    async with app.run_test() as pilot:
        if status:
            app.query_one("#status-input", Select).value = status
        if title:
            app.query_one("#title-input", Input).value = title
        await pilot.press("ctrl+s")
        await wait_for_workers(app)
        await wait_until(pilot, lambda: bool(app.saved), "the save")


async def _tui_delete(folder: Path, issue_id: str) -> None:
    app = DogcatTUI(JSONLStorage(str(folder / "issues.jsonl")))
    async with app.run_test() as pilot:
        await pilot.pause()
        app._do_delete(issue_id)  # pyright: ignore[reportPrivateUsage]
        await wait_for_workers(app)
        await pilot.pause()


class TestWeb:
    """Changes on a page of ``dcat web``."""

    @pytest.mark.parametrize("status", ["in_review", "closed"])
    def test_another_status_removes_the_link(self, folder: Path, status: str) -> None:
        """The links of other issues stay."""
        _write_links(folder)
        assert _web_edit(folder, ISSUE, "status", status) == 200
        assert _linked(folder) == [OTHER]

    def test_in_progress_links_nothing(self, folder: Path) -> None:
        """The session that started the server did not start the issue."""
        assert _web_edit(folder, "shop-aaa3", "status", "in_progress") == 200
        assert _saved(folder, "shop-aaa3").status == Status.IN_PROGRESS
        assert not (folder / AGENT_LINKS_FILENAME).exists()

    def test_another_field_keeps_the_link(self, folder: Path) -> None:
        """Only a status removes links."""
        _write_links(folder)
        assert _web_edit(folder, ISSUE, "priority", 0) == 200
        assert _linked(folder) == [ISSUE, OTHER]

    def test_a_link_file_that_cannot_be_written(self, folder: Path) -> None:
        """The change is saved, and the page gets no error."""
        (folder / AGENT_LINKS_FILENAME).mkdir()
        assert _web_edit(folder, ISSUE, "status", "in_review") == 200
        assert _saved(folder, ISSUE).status == Status.IN_REVIEW


class TestTui:
    """Changes in the TUI."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("status", ["in_review", "closed"])
    async def test_another_status_removes_the_link(
        self, folder: Path, status: str
    ) -> None:
        """The links of other issues stay."""
        _write_links(folder)
        await _tui_edit(folder, ISSUE, status=status)
        assert _linked(folder) == [OTHER]

    @pytest.mark.asyncio
    async def test_in_progress_links_nothing(self, folder: Path) -> None:
        """The session that started the TUI did not start the issue."""
        await _tui_edit(folder, "shop-aaa3", status="in_progress")
        assert _saved(folder, "shop-aaa3").status == Status.IN_PROGRESS
        assert not (folder / AGENT_LINKS_FILENAME).exists()

    @pytest.mark.asyncio
    async def test_another_field_keeps_the_link(self, folder: Path) -> None:
        """Only a status removes links."""
        _write_links(folder)
        await _tui_edit(folder, ISSUE, title="Sell more apples")
        assert _saved(folder, ISSUE).title == "Sell more apples"
        assert _linked(folder) == [ISSUE, OTHER]

    @pytest.mark.asyncio
    async def test_delete_removes_the_link(self, folder: Path) -> None:
        """The links of other issues stay."""
        _write_links(folder)
        await _tui_delete(folder, ISSUE)
        assert _saved(folder, ISSUE).status == Status.TOMBSTONE
        assert _linked(folder) == [OTHER]

    @pytest.mark.asyncio
    async def test_a_link_file_that_cannot_be_written(self, folder: Path) -> None:
        """The save and the delete are both done."""
        (folder / AGENT_LINKS_FILENAME).mkdir()
        await _tui_edit(folder, ISSUE, status="in_review")
        await _tui_delete(folder, OTHER)
        assert _saved(folder, ISSUE).status == Status.IN_REVIEW
        assert _saved(folder, OTHER).status == Status.TOMBSTONE
