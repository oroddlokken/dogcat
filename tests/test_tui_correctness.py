"""TUI correctness: crashes, which views a refresh updates, unsaved edits, list drift.

Covers dogcat-6912, dogcat-4r6t, dogcat-28kk and the TUI half of
dogcat-2ag1. Every test drives the real app over a real ``JSONLStorage`` in a temp
store, because the bugs are in how the dashboard, the panel and the store interact.
"""

from __future__ import annotations

import asyncio
import fcntl
import json
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import patch

import pytest
from textual.widgets import Button, Input, OptionList, Select, Static
from tui_test_helpers import wait_for_workers, wait_until
from typer.testing import CliRunner

from dogcat.cli import app as cli_app
from dogcat.constants import LOCK_FILENAME
from dogcat.locking import LOCK_TIMEOUT_ENV_VAR
from dogcat.models import Comment, Issue, Status
from dogcat.storage import JSONLStorage
from dogcat.tui.confirm import ConfirmDiscardScreen
from dogcat.tui.dashboard import ConfirmDeleteScreen, DogcatTUI
from dogcat.tui.detail_panel import IssueDetailPanel, ParentPickerScreen
from dogcat.tui.editor import IssueEditorScreen
from dogcat.tui.shared import (
    make_issue_label,
    priority_sort_key,
    select_options_with_current,
    storage_write_lock,
)

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from textual.pilot import Pilot

SPLIT = (220, 50)
NARROW = (80, 24)


def _store(tmp_path: Path) -> JSONLStorage:
    return JSONLStorage(str(tmp_path / ".dogcats" / "issues.jsonl"), create_dir=True)


def _other_process(storage: JSONLStorage) -> JSONLStorage:
    """Open a second handle on the same file, standing in for another dcat."""
    return JSONLStorage(str(storage.path))


def _messages(app: DogcatTUI) -> list[str]:
    return [str(n.message) for n in app._notifications]  # pyright: ignore[reportPrivateUsage]


def _list_ids(app: DogcatTUI) -> list[str]:
    option_list = app.query_one("#issue-list", OptionList)
    return [
        app._resolve_full_id_from_prompt(option_list.get_option_at_index(i).prompt)  # pyright: ignore[reportPrivateUsage]
        or ""
        for i in range(option_list.option_count)
    ]


def _append_raw(storage: JSONLStorage, full_id: str, **overrides: Any) -> None:
    """Append a copy of the issue's last record with *overrides* applied.

    Stands in for a record written by a newer dcat; a test fixture may write
    the temp store directly (AGENTS.md).
    """
    last: dict[str, Any] | None = None
    for line in storage.path.read_text().splitlines():
        rec = json.loads(line)
        if rec.get("record_type", "issue") != "issue":
            continue
        if f"{rec.get('namespace')}-{rec.get('id')}" == full_id:
            last = rec
    assert last is not None
    last.update(overrides)
    with storage.path.open("a") as f:
        f.write(json.dumps(last) + "\n")


async def _settle(app: DogcatTUI, pilot: Pilot[Any], n: int = 5) -> None:
    await asyncio.wait_for(wait_for_workers(app), timeout=10)
    for _ in range(n):
        await pilot.pause()
    await asyncio.wait_for(wait_for_workers(app), timeout=10)


def _highlight(app: DogcatTUI, full_id: str) -> None:
    app._highlight_issue(app.query_one("#issue-list", OptionList), full_id)  # pyright: ignore[reportPrivateUsage]


def _panel(app: DogcatTUI) -> IssueDetailPanel:
    return app.query_one("#detail-panel", IssueDetailPanel)


async def _open_edit(app: DogcatTUI, pilot: Pilot[Any]) -> None:
    """Edit the highlighted issue, inline or full screen depending on the size."""
    await _settle(app, pilot)
    await pilot.press("e")
    await _settle(app, pilot)
    assert app._is_panel_editing()  # pyright: ignore[reportPrivateUsage]


@contextmanager
def _hold_store_lock(storage: JSONLStorage) -> Generator[None]:
    """Hold the store's advisory flock the way a concurrent dcat does."""
    lock_fd = (storage.dogcats_dir / LOCK_FILENAME).open("w")
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        lock_fd.close()


# ---------------------------------------------------------------- dogcat-6912


class TestParentPickerStaysInPicker:
    """Picker OptionList/Input messages must not be handled by the dashboard."""

    @pytest.mark.asyncio
    async def test_split_pick_sets_field_and_keeps_edit(self, tmp_path: Path) -> None:
        """Split pick sets field and keeps edit."""
        storage = _store(tmp_path)
        child = storage.create(Issue(id="kid1", title="Child"))
        storage.create(Issue(id="mom1", title="Mother"))
        storage.create(Issue(id="dad1", title="Father"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, child.full_id)
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            panel.query_one("#title-input", Input).value = "UNSAVED"
            await _settle(app, pilot)

            panel.action_pick_parent()
            await _settle(app, pilot)
            assert isinstance(app.screen, ParentPickerScreen)
            # Moving the picker highlight used to swap the split-pane panel.
            await pilot.press("down")
            await pilot.press("down")
            await _settle(app, pilot)
            assert _panel(app) is panel
            app.screen.query_one("#parent-picker-search", Input).focus()
            await pilot.press(*"mom1")
            await pilot.press("enter")
            await _settle(app, pilot)

            assert app.is_running
            assert not isinstance(app.screen, ParentPickerScreen)
            assert _panel(app) is panel
            assert not panel.is_view_mode
            assert panel.query_one("#title-input", Input).value == "UNSAVED"
            assert str(panel.query_one("#parent-input", Button).label) == "dc-mom1"
            assert app._get_selected_issue_id() == child.full_id  # pyright: ignore[reportPrivateUsage]

    @pytest.mark.asyncio
    async def test_narrow_pick_does_not_push_second_editor(
        self, tmp_path: Path
    ) -> None:
        """Narrow pick does not push second editor."""
        storage = _store(tmp_path)
        child = storage.create(Issue(id="kid1", title="Child"))
        storage.create(Issue(id="mom1", title="Mother"))

        app = DogcatTUI(storage)
        async with app.run_test(size=NARROW) as pilot:
            await _settle(app, pilot)
            _highlight(app, child.full_id)
            await pilot.press("e")
            await _settle(app, pilot)
            editor = app.screen
            assert isinstance(editor, IssueEditorScreen)
            editor.query_one("#editor-panel", IssueDetailPanel).action_pick_parent()
            await _settle(app, pilot)
            # Down from the search box moves into the list; Enter there picks.
            await pilot.press("down")
            await _settle(app, pilot)
            assert isinstance(app.focused, OptionList)
            await pilot.press("enter")
            await _settle(app, pilot)

            editors = [s for s in app.screen_stack if isinstance(s, IssueEditorScreen)]
            assert editors == [editor]
            assert app.screen is editor
            label = editor.query_one("#parent-input", Button).label
            assert str(label) == "dc-mom1"

    @pytest.mark.asyncio
    async def test_enter_in_picker_search_picks_highlighted(
        self, tmp_path: Path
    ) -> None:
        """Enter in picker search picks highlighted."""
        storage = _store(tmp_path)
        child = storage.create(Issue(id="kid1", title="Child"))
        storage.create(Issue(id="mom1", title="Mother"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, child.full_id)
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            panel.action_pick_parent()
            await _settle(app, pilot)
            await pilot.press(*"Moth")
            await pilot.press("enter")
            await _settle(app, pilot)
            assert not isinstance(app.screen, ParentPickerScreen)
            assert str(panel.query_one("#parent-input", Button).label) == "dc-mom1"


class TestUnrecognisedValuesRender:
    """Values this dcat cannot model render as raw text instead of crashing."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("size", [SPLIT, NARROW])
    @pytest.mark.parametrize(
        ("overrides", "select_id", "expected"),
        [
            ({"status": "paused"}, "#status-input", "unknown"),
            ({"issue_type": "spike"}, "#type-input", "unknown"),
            ({"priority": 9}, "#priority-input", 9),
        ],
    )
    async def test_issue_with_unknown_value_opens(
        self,
        tmp_path: Path,
        size: tuple[int, int],
        overrides: dict[str, Any],
        select_id: str,
        expected: object,
    ) -> None:
        """Issue with unknown value opens."""
        storage = _store(tmp_path)
        issue = storage.create(Issue(id="odd1", title="Odd"))
        _append_raw(storage, issue.full_id, **overrides)
        storage = _other_process(storage)

        app = DogcatTUI(storage)
        async with app.run_test(size=size) as pilot:
            await _settle(app, pilot)
            _highlight(app, issue.full_id)
            await _settle(app, pilot)
            if size == NARROW:
                await pilot.press("enter")
                await _settle(app, pilot)
                host = app.screen
                assert isinstance(host, IssueEditorScreen)
                panel = host.query_one("#editor-panel", IssueDetailPanel)
            else:
                panel = _panel(app)
            select = cast("Select[Any]", panel.query_one(select_id, Select))
            assert select.value == expected
            assert app.is_running

    @pytest.mark.asyncio
    async def test_saving_other_field_leaves_unknown_status_alone(
        self, tmp_path: Path
    ) -> None:
        """Saving other field leaves unknown status alone."""
        storage = _store(tmp_path)
        issue = storage.create(Issue(id="odd1", title="Odd"))
        _append_raw(storage, issue.full_id, status="paused")
        storage = _other_process(storage)

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, issue.full_id)
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            panel.query_one("#title-input", Input).value = "Odd renamed"
            panel.do_save()
            await _settle(app, pilot, 10)
            assert app.is_running
        fresh = _other_process(storage).get(issue.full_id)
        assert fresh is not None
        assert fresh.title == "Odd renamed"

    def test_non_int_priority_sorts_and_labels(self) -> None:
        """Non int priority sorts and labels."""
        issues = [
            Issue(id="b", title="B", priority=1),
            Issue(id="a", title="A", priority="high"),  # pyright: ignore[reportArgumentType]
            Issue(id="c", title="C", priority=0),
        ]
        ordered = sorted(issues, key=lambda i: priority_sort_key(i.priority))
        assert [i.id for i in ordered] == ["c", "b", "a"]
        assert "[high]" in make_issue_label(issues[1]).plain

    @pytest.mark.asyncio
    async def test_non_int_priority_does_not_crash_startup(
        self, tmp_path: Path
    ) -> None:
        """Non int priority does not crash startup."""
        storage = _store(tmp_path)
        good = storage.create(Issue(id="ok1", title="Fine"))
        bad = storage.create(Issue(id="bad1", title="Bad"))
        loaded = storage.get(bad.full_id)
        assert loaded is not None
        loaded.priority = "high"  # pyright: ignore[reportAttributeAccessIssue]

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            assert _list_ids(app) == [good.full_id, bad.full_id]
            _highlight(app, bad.full_id)
            await _settle(app, pilot)
            priority = cast("Select[Any]", _panel(app).query_one("#priority-input"))
            assert priority.value == "high"

    def test_select_options_append_raw_value(self) -> None:
        """Select options append raw value."""
        opts, value = select_options_with_current([("Open", "open")], Status.UNKNOWN)
        assert value == "unknown"
        assert opts[-1] == ("unknown (unrecognised)", "unknown")
        opts, value = select_options_with_current([("Open", "open")], "open")
        assert (opts, value) == ([("Open", "open")], "open")


class TestMarkupIsEscaped:
    """User text in the detail panel is shown literally."""

    @pytest.mark.asyncio
    async def test_markup_in_comments_and_children(self, tmp_path: Path) -> None:
        """Markup in comments and children."""
        storage = _store(tmp_path)
        parent = storage.create(Issue(id="par1", title="Parent"))
        storage.create(
            Issue(id="kid1", title="Kid [/broken] [b]bold", parent=parent.full_id)
        )
        comment = Comment(
            id="c1",
            issue_id=parent.full_id,
            author="[red]mallory",
            text="see [/x] and [b]this[/b]",
        )
        storage.update(parent.full_id, {"comments": [comment]})

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, parent.full_id)
            await _settle(app, pilot)
            assert app.is_running
            texts = [str(s.render()) for s in _panel(app).query(Static) if s.id is None]
            joined = "\n".join(texts)
            assert "Kid [/broken] [b]bold" in joined
            assert "[red]mallory" in joined
            assert "see [/x] and [b]this[/b]" in joined


class TestMissingStore:
    """dcat tui without a store exits with a clean error (dogcat-6912)."""

    def test_tui_without_store_prints_clean_error(self, tmp_path: Path) -> None:
        """Tui without store prints clean error."""
        result = CliRunner().invoke(
            cli_app, ["tui", "--dogcats-dir", str(tmp_path / "nowhere")]
        )
        assert result.exit_code == 1
        assert "dcat init" in result.output
        assert "Traceback" not in result.output
        assert not isinstance(result.exception, ValueError)


# ---------------------------------------------------------------- dogcat-4r6t


class TestRefreshUpdatesScreen:
    """Refresh updates whatever the user is looking at (dogcat-4r6t)."""

    @pytest.mark.asyncio
    async def test_r_in_search_types_and_ctrl_r_refreshes(self, tmp_path: Path) -> None:
        """R in search types and ctrl r refreshes."""
        storage = _store(tmp_path)
        storage.create(Issue(id="one1", title="Rover"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            search = app.query_one("#dashboard-search", Input)
            search.focus()
            await pilot.press("r")
            await _settle(app, pilot)
            assert search.value == "r"
            assert app.check_action("start_refresh", ()) is False
            assert app.check_action("refresh_from_search", ()) is True

            _other_process(storage).create(Issue(id="two2", title="Ranger"))
            await pilot.press("ctrl+r")
            await _settle(app, pilot)
            assert "dc-two2" in _list_ids(app)
            assert search.value == "r"
            assert "Refreshed" in _messages(app)

    @pytest.mark.asyncio
    async def test_escape_in_search_clears_instead_of_quitting(
        self, tmp_path: Path
    ) -> None:
        """Escape in search clears instead of quitting."""
        storage = _store(tmp_path)
        storage.create(Issue(id="one1", title="Alpha"))
        storage.create(Issue(id="two2", title="Beta"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            search = app.query_one("#dashboard-search", Input)
            search.focus()
            await pilot.press(*"beta")
            await _settle(app, pilot)
            assert _list_ids(app) == ["dc-two2"]
            await pilot.press("escape")
            await _settle(app, pilot)
            assert app.is_running
            assert search.value == ""
            assert isinstance(app.focused, OptionList)
            assert len(_list_ids(app)) == 2

    @pytest.mark.asyncio
    async def test_refresh_rerenders_full_screen_view(self, tmp_path: Path) -> None:
        """Refresh rerenders full screen view."""
        storage = _store(tmp_path)
        issue = storage.create(Issue(id="one1", title="Before"))

        app = DogcatTUI(storage)
        async with app.run_test(size=NARROW) as pilot:
            await _settle(app, pilot)
            await pilot.press("enter")
            await _settle(app, pilot)
            screen = app.screen
            assert isinstance(screen, IssueEditorScreen)

            from dogcat.models import UpdateRequest

            _other_process(storage).update(
                issue.full_id, UpdateRequest.from_dict({"title": "After"})
            )
            await pilot.press("r")
            await _settle(app, pilot)
            assert app.screen is screen
            assert screen.query_one("#title-input", Input).value == "After"

    @pytest.mark.asyncio
    async def test_refresh_closes_full_screen_view_of_deleted_issue(
        self, tmp_path: Path
    ) -> None:
        """Refresh closes full screen view of deleted issue."""
        storage = _store(tmp_path)
        issue = storage.create(Issue(id="one1", title="Doomed"))
        storage.create(Issue(id="two2", title="Other"))

        app = DogcatTUI(storage)
        async with app.run_test(size=NARROW) as pilot:
            await _settle(app, pilot)
            _highlight(app, issue.full_id)
            await pilot.press("enter")
            await _settle(app, pilot)
            assert isinstance(app.screen, IssueEditorScreen)

            _other_process(storage).delete(issue.full_id)
            await pilot.press("r")
            await _settle(app, pilot)
            assert not isinstance(app.screen, IssueEditorScreen)
            assert any("no longer exists" in m for m in _messages(app))
            assert issue.full_id not in _list_ids(app)

    @pytest.mark.asyncio
    async def test_cancel_without_highlight_leaves_edit_mode(
        self, tmp_path: Path
    ) -> None:
        """Cancel without highlight leaves edit mode."""
        storage = _store(tmp_path)
        storage.create(Issue(id="one1", title="Alpha"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            await _settle(app, pilot)
            # Filter the row away so nothing is highlighted.
            app.query_one("#dashboard-search", Input).value = "zzz"
            await _settle(app, pilot)
            assert app._get_selected_issue_id() is None  # pyright: ignore[reportPrivateUsage]

            _panel(app).query_one("#cancel-btn", Button).press()
            await _settle(app, pilot)
            assert not app._is_panel_editing()  # pyright: ignore[reportPrivateUsage]
            assert app.check_action("quit", ()) is True

    @pytest.mark.asyncio
    async def test_no_changes_save_leaves_edit_mode(self, tmp_path: Path) -> None:
        """No changes save leaves edit mode."""
        storage = _store(tmp_path)
        storage.create(Issue(id="one1", title="Alpha"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            app.query_one("#dashboard-search", Input).value = "zzz"
            await _settle(app, pilot)
            _panel(app).do_save()
            await _settle(app, pilot)
            assert not app._is_panel_editing()  # pyright: ignore[reportPrivateUsage]

    @pytest.mark.asyncio
    async def test_refresh_reports_issue_closed_elsewhere(self, tmp_path: Path) -> None:
        """Refresh reports issue closed elsewhere."""
        storage = _store(tmp_path)
        storage.create(Issue(id="aaa1", title="First"))
        mid = storage.create(Issue(id="bbb2", title="Second"))
        storage.create(Issue(id="ccc3", title="Third"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, mid.full_id)
            await _settle(app, pilot)
            _other_process(storage).close(mid.full_id)
            await pilot.press("r")
            await _settle(app, pilot)
            assert any(
                mid.full_id in m and "no longer listed" in m for m in _messages(app)
            )
            # The cursor moves to the row that took its place, and the panel shows that
            # row's issue.
            assert app._get_selected_issue_id() == "dc-ccc3"  # pyright: ignore[reportPrivateUsage]
            assert _panel(app).issue.full_id == "dc-ccc3"


# ---------------------------------------------------------------- dogcat-28kk


class TestUnsavedEditsAreGuarded:
    """Open edits are not dropped or raced (dogcat-28kk)."""

    @pytest.mark.asyncio
    async def test_list_highlight_move_keeps_edit(self, tmp_path: Path) -> None:
        """List highlight move keeps edit."""
        storage = _store(tmp_path)
        first = storage.create(Issue(id="aaa1", title="First"))
        storage.create(Issue(id="bbb2", title="Second"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, first.full_id)
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            panel.query_one("#title-input", Input).value = "UNSAVED"
            await _settle(app, pilot)

            app.query_one("#issue-list", OptionList).highlighted = 1
            await _settle(app, pilot)
            assert _panel(app) is panel
            assert panel.query_one("#title-input", Input).value == "UNSAVED"
            assert app._get_selected_issue_id() == first.full_id  # pyright: ignore[reportPrivateUsage]
            assert any("Save or cancel" in m for m in _messages(app))

    @pytest.mark.asyncio
    async def test_delete_blocked_during_edit(self, tmp_path: Path) -> None:
        """Delete blocked during edit."""
        storage = _store(tmp_path)
        first = storage.create(Issue(id="aaa1", title="First"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            await _settle(app, pilot)
            assert app.check_action("delete_issue", ()) is False
            assert app.check_action("edit_issue", ()) is False
            app.query_one("#issue-list", OptionList).focus()
            await pilot.press("d")
            await _settle(app, pilot)
            assert not isinstance(app.screen, ConfirmDeleteScreen)
            # A confirmed delete queued before the edit is refused too.
            app._do_delete(first.full_id)  # pyright: ignore[reportPrivateUsage]
            await _settle(app, pilot)
        assert _other_process(storage).get(first.full_id) is not None

    @pytest.mark.asyncio
    @pytest.mark.parametrize("size", [SPLIT, NARROW])
    @pytest.mark.parametrize("key", ["q", "escape", "ctrl+q"])
    @pytest.mark.parametrize("answer", ["y", "n", "escape", "q", "enter"])
    async def test_quit_during_edit_asks_first(
        self, tmp_path: Path, size: tuple[int, int], key: str, answer: str
    ) -> None:
        """Each quit key asks; y quits, and the other answers keep the edit."""
        storage = _store(tmp_path)
        first = storage.create(Issue(id="aaa1", title="First"))

        app = DogcatTUI(storage)
        async with app.run_test(size=size) as pilot:
            await _open_edit(app, pilot)
            title = app.screen.query_one("#title-input", Input)
            title.value = "UNSAVED"
            if key == "q":
                # A focused text field inserts q, so press it from a button.
                app.screen.query_one("#cancel-btn", Button).focus()
            await _settle(app, pilot)
            focused = app.focused

            await pilot.press(key)
            await _settle(app, pilot)
            assert isinstance(app.screen, ConfirmDiscardScreen)

            await pilot.press(answer)
            if answer == "y":
                await pilot.pause()
                assert app._exit  # pyright: ignore[reportPrivateUsage]
            else:
                await _settle(app, pilot)
                assert not app._exit  # pyright: ignore[reportPrivateUsage]
                assert app._is_panel_editing()  # pyright: ignore[reportPrivateUsage]
                assert app.screen.query_one("#title-input", Input) is title
                assert title.value == "UNSAVED"
                assert app.focused is focused
        fresh = _other_process(storage).get(first.full_id)
        assert fresh is not None
        assert fresh.title == "First"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("size", [SPLIT, NARROW])
    async def test_q_in_a_text_field_is_typed(
        self, tmp_path: Path, size: tuple[int, int]
    ) -> None:
        """A focused text field inserts q, and no dialog opens."""
        storage = _store(tmp_path)
        storage.create(Issue(id="aaa1", title="First"))

        app = DogcatTUI(storage)
        async with app.run_test(size=size) as pilot:
            await _open_edit(app, pilot)
            title = app.screen.query_one("#title-input", Input)
            title.value = ""
            await pilot.press("q")
            await _settle(app, pilot)
            assert title.value == "q"
            assert not isinstance(app.screen, ConfirmDiscardScreen)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("size", [SPLIT, NARROW])
    async def test_second_ctrl_q_does_not_open_a_second_dialog(
        self, tmp_path: Path, size: tuple[int, int]
    ) -> None:
        """Pressing ctrl+q with the dialog open leaves one dialog."""
        storage = _store(tmp_path)
        storage.create(Issue(id="aaa1", title="First"))

        app = DogcatTUI(storage)
        async with app.run_test(size=size) as pilot:
            await _open_edit(app, pilot)
            await pilot.press("ctrl+q", "ctrl+q")
            await _settle(app, pilot)
            dialogs = [
                s for s in app.screen_stack if isinstance(s, ConfirmDiscardScreen)
            ]
            assert len(dialogs) == 1
            assert not app._exit  # pyright: ignore[reportPrivateUsage]

    @pytest.mark.asyncio
    async def test_quit_during_a_save_waits(self, tmp_path: Path) -> None:
        """A running save is reported, because it can no longer be discarded."""
        storage = _store(tmp_path)
        first = storage.create(Issue(id="aaa1", title="First"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _open_edit(app, pilot)
            app.screen.query_one("#title-input", Input).value = "Renamed"
            lock = storage_write_lock(storage)
            lock.acquire()
            try:
                await pilot.press("ctrl+s")
                await pilot.press("ctrl+q")
                await pilot.pause()
                assert not isinstance(app.screen, ConfirmDiscardScreen)
                assert not app._exit  # pyright: ignore[reportPrivateUsage]
                assert "Save in progress" in _messages(app)
            finally:
                lock.release()
            await _settle(app, pilot)
        fresh = _other_process(storage).get(first.full_id)
        assert fresh is not None
        assert fresh.title == "Renamed"

    @pytest.mark.asyncio
    async def test_storage_workers_are_serialised(self, tmp_path: Path) -> None:
        """Storage workers are serialised."""
        storage = _store(tmp_path)
        doomed = storage.create(Issue(id="aaa1", title="First"))
        storage.create(Issue(id="bbb2", title="Second"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            lock = storage_write_lock(storage)
            lock.acquire()
            try:
                app._do_delete(doomed.full_id)  # pyright: ignore[reportPrivateUsage]
                for _ in range(5):
                    await pilot.pause()
                # The delete worker waits for the lock a save would hold.
                fresh = _other_process(storage).get(doomed.full_id)
                assert fresh is not None
                assert not fresh.is_tombstone()
            finally:
                lock.release()
            await _settle(app, pilot)
        fresh = _other_process(storage).get(doomed.full_id)
        assert fresh is None or fresh.is_tombstone()

    @pytest.mark.asyncio
    async def test_save_finishing_after_panel_swap_updates_list(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A save that completes after a panel swap updates the list."""
        monkeypatch.setenv(LOCK_TIMEOUT_ENV_VAR, "5")
        storage = _store(tmp_path)
        first = storage.create(Issue(id="aaa1", title="First"))
        second = storage.create(Issue(id="bbb2", title="Second"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, first.full_id)
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            panel.query_one("#title-input", Input).value = "First renamed"
            with _hold_store_lock(storage):
                panel.do_save()
                await pilot.pause()
                await panel.load_issue(second)
            await _settle(app, pilot, 10)
            await wait_until(
                pilot,
                lambda: any("First renamed" in str(o.prompt) for o in _options(app)),
                "list label refresh",
            )
            assert any(m == f"Saved {first.full_id}" for m in _messages(app))

    @pytest.mark.asyncio
    async def test_save_finishing_after_panel_removed_updates_list(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A save that completes after the panel is removed updates the list."""
        monkeypatch.setenv(LOCK_TIMEOUT_ENV_VAR, "5")
        storage = _store(tmp_path)
        first = storage.create(Issue(id="aaa1", title="First"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            panel.query_one("#title-input", Input).value = "First renamed"
            with _hold_store_lock(storage):
                panel.do_save()
                await pilot.pause()
                await app._clear_detail_panel()  # pyright: ignore[reportPrivateUsage]
            await asyncio.wait_for(wait_for_workers(app), timeout=10)
            await wait_until(
                pilot,
                lambda: any("First renamed" in str(o.prompt) for o in _options(app)),
                "list label refresh",
            )
            assert any(m == f"Saved {first.full_id}" for m in _messages(app))


def _options(app: DogcatTUI) -> list[Any]:
    option_list = app.query_one("#issue-list", OptionList)
    return [option_list.get_option_at_index(i) for i in range(option_list.option_count)]


# ---------------------------------------------------------------- dogcat-2ag1


class TestListStateConsistency:
    """List, search and selection stay in step (dogcat-2ag1)."""

    @pytest.mark.asyncio
    async def test_save_keeps_search_filter(self, tmp_path: Path) -> None:
        """Save keeps search filter."""
        storage = _store(tmp_path)
        alpha = storage.create(Issue(id="aaa1", title="Alpha"))
        storage.create(Issue(id="bbb2", title="Beta"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            app.query_one("#dashboard-search", Input).value = "alpha"
            await _settle(app, pilot)
            assert _list_ids(app) == [alpha.full_id]
            panel = _panel(app)
            panel.enter_edit()
            panel.query_one("#title-input", Input).value = "Alpha two"
            panel.do_save()
            await _settle(app, pilot, 10)
            assert _list_ids(app) == [alpha.full_id]
            assert app.query_one("#dashboard-search", Input).value == "alpha"

    @pytest.mark.asyncio
    async def test_refresh_with_filter_keeps_highlight_and_panel(
        self, tmp_path: Path
    ) -> None:
        """Refresh with filter keeps highlight and panel."""
        storage = _store(tmp_path)
        storage.create(Issue(id="aaa1", title="Task one"))
        second = storage.create(Issue(id="bbb2", title="Task two"))
        storage.create(Issue(id="ccc3", title="Other"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            app.query_one("#dashboard-search", Input).value = "task"
            await _settle(app, pilot)
            _highlight(app, second.full_id)
            await _settle(app, pilot)
            await app.action_refresh()
            await _settle(app, pilot)
            assert app.query_one("#dashboard-search", Input).value == "task"
            assert app._get_selected_issue_id() == second.full_id  # pyright: ignore[reportPrivateUsage]
            assert _panel(app).issue.full_id == second.full_id

    @pytest.mark.asyncio
    async def test_editor_close_drops_issue_closed_elsewhere(
        self, tmp_path: Path
    ) -> None:
        """Editor close drops issue closed elsewhere."""
        storage = _store(tmp_path)
        storage.create(Issue(id="aaa1", title="First"))
        gone = storage.create(Issue(id="bbb2", title="Closed elsewhere"))

        app = DogcatTUI(storage)
        async with app.run_test(size=NARROW) as pilot:
            await _settle(app, pilot)
            await pilot.press("enter")
            await _settle(app, pilot)
            _other_process(storage).close(gone.full_id)
            await pilot.press("escape")
            await _settle(app, pilot, 10)
            assert gone.full_id not in _list_ids(app)

    @pytest.mark.asyncio
    async def test_delete_keeps_cursor_position(self, tmp_path: Path) -> None:
        """Delete keeps cursor position."""
        storage = _store(tmp_path)
        for n in ("aaa1", "bbb2", "ccc3", "ddd4"):
            storage.create(Issue(id=n, title=n))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, "dc-ccc3")
            await _settle(app, pilot)
            app._do_delete("dc-ccc3")  # pyright: ignore[reportPrivateUsage]
            await _settle(app, pilot, 10)
            assert app._get_selected_issue_id() == "dc-ddd4"  # pyright: ignore[reportPrivateUsage]

    @pytest.mark.asyncio
    async def test_enter_on_vanished_issue_notifies(self, tmp_path: Path) -> None:
        """Enter on vanished issue notifies."""
        storage = _store(tmp_path)
        issue = storage.create(Issue(id="aaa1", title="First"))

        app = DogcatTUI(storage)
        async with app.run_test(size=NARROW) as pilot:
            await _settle(app, pilot)
            storage.delete(issue.full_id)
            await pilot.press("enter")
            await _settle(app, pilot)
            assert not isinstance(app.screen, IssueEditorScreen)
            assert any("no longer exists" in m for m in _messages(app))

    @pytest.mark.asyncio
    async def test_q_on_delete_dialog_cancels(self, tmp_path: Path) -> None:
        """Q on delete dialog cancels."""
        storage = _store(tmp_path)
        issue = storage.create(Issue(id="aaa1", title="First"))

        app = DogcatTUI(storage)
        async with app.run_test(size=NARROW) as pilot:
            await _settle(app, pilot)
            await pilot.press("d")
            await _settle(app, pilot)
            assert isinstance(app.screen, ConfirmDeleteScreen)
            await pilot.press("q")
            await _settle(app, pilot)
            assert app.is_running
            assert not isinstance(app.screen, ConfirmDeleteScreen)
        assert _other_process(storage).get(issue.full_id) is not None


class TestKeysDuringRefresh:
    """A bound refresh does not stall the app's key handling (dogcat-2ag1)."""

    @pytest.mark.asyncio
    async def test_keys_flow_while_reload_waits(self, tmp_path: Path) -> None:
        """Down moves the cursor while the reload is held, and the move survives."""
        storage = _store(tmp_path)
        for n in ("aaa1", "bbb2", "ccc3"):
            storage.create(Issue(id=n, title=n))

        app = DogcatTUI(storage)
        async with app.run_test(size=NARROW) as pilot:
            await _settle(app, pilot)
            option_list = app.query_one("#issue-list", OptionList)
            assert option_list.highlighted == 0
            lock = storage_write_lock(storage)
            lock.acquire()
            try:
                await asyncio.wait_for(pilot.press("r"), timeout=2)
                await asyncio.wait_for(pilot.press("down"), timeout=2)
                assert option_list.highlighted == 1
            finally:
                lock.release()
            await _settle(app, pilot)
            assert "Refreshed" in _messages(app)
            assert app._get_selected_issue_id() == "dc-bbb2"  # pyright: ignore[reportPrivateUsage]


class TestDependencySaves:
    """Dependency edits compare resolved ids and report partial writes."""

    @pytest.mark.asyncio
    async def test_retyping_blocker_by_short_id_keeps_it(self, tmp_path: Path) -> None:
        """Retyping blocker by partial id keeps it."""
        storage = _store(tmp_path)
        issue = storage.create(Issue(id="aaa1", title="Blocked"))
        blocker = storage.create(Issue(id="bbb2", title="Blocker"))
        storage.add_dependency(issue.full_id, blocker.full_id, "blocks")

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, issue.full_id)
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            panel.query_one("#depends-on-input", Input).value = "bbb2"
            panel.query_one("#title-input", Input).value = "Blocked still"
            panel.do_save()
            await _settle(app, pilot, 10)

        deps = _other_process(storage).get_dependencies(issue.full_id)
        assert [d.depends_on_id for d in deps] == [blocker.full_id]

    @pytest.mark.asyncio
    async def test_partial_dependency_write_is_reported(self, tmp_path: Path) -> None:
        """Partial dependency write is reported."""
        storage = _store(tmp_path)
        issue = storage.create(Issue(id="aaa1", title="Blocked"))
        storage.create(Issue(id="bbb2", title="Blocker one"))
        storage.create(Issue(id="ccc3", title="Blocker two"))

        app = DogcatTUI(storage)
        async with app.run_test(size=SPLIT) as pilot:
            await _settle(app, pilot)
            _highlight(app, issue.full_id)
            await _settle(app, pilot)
            panel = _panel(app)
            panel.enter_edit()
            panel.query_one("#title-input", Input).value = "Renamed"
            panel.query_one("#depends-on-input", Input).value = "bbb2, ccc3"

            real_add = storage.add_dependency
            calls = {"n": 0}

            def flaky_add(*args: Any, **kwargs: Any) -> Any:
                calls["n"] += 1
                if calls["n"] == 2:
                    msg = "disk full"
                    raise OSError(msg)
                return real_add(*args, **kwargs)

            with patch.object(storage, "add_dependency", side_effect=flaky_add):
                panel.do_save()
                await _settle(app, pilot, 10)

            messages = _messages(app)
            assert not any(m.startswith("Save failed") for m in messages), messages
            report = next(m for m in messages if "Fields saved" in m)
            assert "+blocked by dc-bbb2" in report
            assert "disk full" in report

        fresh = _other_process(storage)
        reread = fresh.get(issue.full_id)
        assert reread is not None
        assert reread.title == "Renamed"
        assert [d.depends_on_id for d in fresh.get_dependencies(issue.full_id)] == [
            "dc-bbb2"
        ]
