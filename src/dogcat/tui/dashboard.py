"""Textual TUI dashboard for browsing and managing issues."""

from __future__ import annotations

import asyncio
from contextlib import suppress
from typing import TYPE_CHECKING, Any, ClassVar

from rich.markup import escape
from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.css.query import NoMatches
from textual.message import Message
from textual.reactive import reactive
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, OptionList, Static
from textual.worker import WorkerCancelled, WorkerFailed

from dogcat.constants import SPLIT_PANE_MIN_COLS, SPLIT_PANE_MIN_ROWS
from dogcat.tui.shared import (
    make_issue_label,
    priority_sort_key,
    storage_write_lock,
)

if TYPE_CHECKING:
    from textual.events import Resize

    from dogcat.models import Issue
    from dogcat.storage import JSONLStorage
    from dogcat.tui.detail_panel import IssueDetailPanel


class ConfirmDeleteScreen(Screen[bool]):
    """Confirmation dialog for issue deletion (writes a permanent tombstone)."""

    BINDINGS: ClassVar = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("y", "confirm", "Delete", show=False),
        Binding("n", "cancel", "Cancel", show=False),
        # Without this, q fell through to the app's quit binding and closed
        # the whole TUI from a "Cancel"-focused dialog (dogcat-2ag1).
        Binding("q", "cancel", "Cancel", show=False),
    ]

    CSS = """
    ConfirmDeleteScreen {
        align: center middle;
    }

    #confirm-dialog {
        width: 90%;
        min-width: 36;
        max-width: 80;
        height: auto;
        max-height: 12;
        border: thick $accent;
        padding: 1 2;
    }

    #confirm-hint {
        color: $text-muted;
        margin-top: 1;
    }

    #confirm-buttons {
        margin-top: 1;
        height: auto;
        align: center middle;
    }

    #confirm-buttons Button {
        margin: 0 1;
    }
    """

    def __init__(self, issue_id: str, title: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._issue_id = issue_id
        self._title = title

    def compose(self) -> ComposeResult:
        """Build the confirmation dialog."""
        with Vertical(id="confirm-dialog"):
            yield Static(f"Delete [b]{escape(self._issue_id)}[/b]?")
            yield Static(f"  {self._title}", markup=False)
            yield Static(
                "No command restores a deleted issue.",
                id="confirm-hint",
                markup=False,
            )
            with Horizontal(id="confirm-buttons"):
                yield Button("Cancel", id="confirm-cancel", variant="default")
                yield Button("Delete", id="confirm-delete", variant="error")

    def on_mount(self) -> None:
        """Focus the safe (Cancel) button by default."""
        self.query_one("#confirm-cancel", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button clicks."""
        self.dismiss(event.button.id == "confirm-delete")

    def action_confirm(self) -> None:
        """Confirm deletion (y key)."""
        self.dismiss(True)

    def action_cancel(self) -> None:
        """Cancel deletion."""
        self.dismiss(False)


class DogcatTUI(App[None]):
    """Interactive issue dashboard."""

    TITLE = "dogcat"
    ENABLE_COMMAND_PALETTE = False

    BINDINGS: ClassVar = [
        Binding("q", "quit", "Quit"),
        Binding("escape", "escape", "Quit", show=False),
        Binding("r", "start_refresh", "Refresh"),
        # The search Input inserts a bare r as text. ctrl+r is the refresh
        # key there, and check_action shows whichever of the two works for
        # the focused widget (dogcat-4r6t).
        Binding("ctrl+r", "refresh_from_search", "Refresh", priority=True),
        Binding("n", "new_issue", "New"),
        Binding("e", "edit_issue", "Edit"),
        Binding("d", "delete_issue", "Delete"),
    ]

    CSS = """
    #dashboard-search {
        margin: 1 2 1 2;
    }

    #issue-list {
        margin: 0 2 1 2;
        height: 1fr;
    }

    /* Split-pane layout */
    #left-pane {
        width: 1fr;
    }

    #right-pane {
        display: none;
        width: 1fr;
        border-left: tall $accent;
    }

    .split-active #left-pane {
        width: 40%;
        min-width: 40;
        max-width: 80;
    }

    .split-active #right-pane {
        display: block;
        width: 1fr;
    }

    .split-active #dashboard-search {
        margin: 1 1 1 1;
    }

    .split-active #issue-list {
        margin: 0 1 1 1;
    }
    """

    _split_mode: reactive[bool] = reactive(False)

    class _DeleteComplete(Message, bubble=False):
        """Internal: the delete worker finished."""

        def __init__(self, issue_id: str, error: str | None) -> None:
            super().__init__()
            self.issue_id = issue_id
            self.error = error

    def __init__(self, storage: JSONLStorage, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._storage = storage
        self._issues: list[tuple[Text, str]] = []
        self._blocked_ids: set[str] = set()
        self._last_selected_id: str | None = None
        # One storage worker at a time: delete and reload both rewrite or
        # replace in-memory state that the other reads.
        self._storage_busy = False
        # One detail-panel swap at a time. Swapping means remove-then-mount,
        # and a second swap that starts mid-mount removes widgets whose Mount
        # message is still queued. Textual's Select handles Mount by querying
        # its own children, so it raises NoMatches into the app when that
        # happens (dogcat-xur2).
        self._panel_swap_lock = asyncio.Lock()

    def compose(self) -> ComposeResult:
        """Build the dashboard layout."""
        yield Header()
        with Horizontal(id="main-pane"):
            with Vertical(id="left-pane"):
                yield Input(placeholder="Search issues...", id="dashboard-search")
                yield OptionList(id="issue-list")
            with Vertical(id="right-pane"):
                yield Static("Select an issue to view details", id="detail-placeholder")
        yield Footer()

    async def on_mount(self) -> None:
        """Populate the list on startup."""
        self._load_issues(fallback_index=0)
        option_list = self.query_one("#issue-list", OptionList)
        option_list.focus()
        # Replay split-pane mode against the pane that now exists, in case a
        # resize set it while compose() had not run.
        await self.watch__split_mode(self._split_mode)

    def on_resize(self, event: Resize) -> None:
        """Toggle split-pane mode based on terminal size."""
        if self._is_panel_editing():
            return
        self._split_mode = (
            event.size.width >= SPLIT_PANE_MIN_COLS
            and event.size.height >= SPLIT_PANE_MIN_ROWS
        )

    async def watch__split_mode(self, split_active: bool) -> None:
        """React to split-pane mode changes."""
        try:
            main_pane = self.query_one("#main-pane", Horizontal)
        except NoMatches:
            # on_resize can assign _split_mode before compose() mounts the
            # pane. on_mount replays the current value, so returning defers
            # the work rather than dropping it (dogcat-1mvy).
            return
        if split_active:
            main_pane.add_class("split-active")
            full_id = self._get_selected_issue_id()
            if full_id is not None:
                await self._show_issue_in_panel(full_id)
        else:
            main_pane.remove_class("split-active")
            await self._clear_detail_panel()

    async def _show_issue_in_panel(self, full_id: str) -> None:
        """Load an issue into the right-pane detail panel."""
        async with self._panel_swap_lock:
            await self._show_issue_in_panel_locked(full_id)

    async def _show_issue_in_panel_locked(self, full_id: str) -> None:
        """Body of _show_issue_in_panel; call with _panel_swap_lock held."""
        from dogcat.tui.detail_panel import IssueDetailPanel

        issue = self._storage.get(full_id)
        if issue is None or issue.is_tombstone():
            # The issue was deleted out from under us (e.g. by another
            # process between refresh and panel-mount). Tell the user
            # explicitly and clear the stale panel instead of leaving the
            # previous issue's content visible.
            self.notify(
                f"Issue {full_id} no longer exists",
                severity="warning",
            )
            await self._clear_detail_panel_locked()
            return

        right_pane = self.query_one("#right-pane", Vertical)

        await right_pane.query("#detail-placeholder").remove()

        # Always remove and remount — recompose() is async and must be
        # awaited, so it's simpler to just replace the whole panel.
        await right_pane.query(IssueDetailPanel).remove()
        await right_pane.mount(
            IssueDetailPanel(
                issue,
                self._storage,
                view_mode=True,
                id="detail-panel",
            ),
        )

    async def _clear_detail_panel(self) -> None:
        """Remove the detail panel from the right pane."""
        async with self._panel_swap_lock:
            await self._clear_detail_panel_locked()

    async def _clear_detail_panel_locked(self) -> None:
        """Body of _clear_detail_panel; call with _panel_swap_lock held."""
        from dogcat.tui.detail_panel import IssueDetailPanel

        right_pane = self.query_one("#right-pane", Vertical)
        await right_pane.query(IssueDetailPanel).remove()

        if not right_pane.query("#detail-placeholder"):
            await right_pane.mount(
                Static("Select an issue to view details", id="detail-placeholder"),
            )

    def _load_issues(
        self,
        *,
        keep_id: str | None = None,
        fallback_index: int | None = None,
    ) -> None:
        """Load issues as a tree into the option list.

        The rebuilt list honours the active search, highlights *keep_id* when
        it is still visible and otherwise the row at *fallback_index*
        (clamped). Ignoring the search here left the list showing every
        issue under a box that still showed the query (dogcat-2ag1).
        """
        from dogcat.config import get_namespace_filter
        from dogcat.deps import get_blocked_issues
        from dogcat.issue_queries import default_visible_issues, reparent_orphans

        # Shared with `dcat list`: hide terminal + snoozed, apply namespace
        # filter, then root orphaned children.
        ns_filter = get_namespace_filter(str(self._storage.dogcats_dir))
        issues = default_visible_issues(self._storage, ns_filter=ns_filter)

        blocked = get_blocked_issues(self._storage)
        self._blocked_ids: set[str] = {bi.issue_id for bi in blocked}

        hierarchy = reparent_orphans(issues)
        self._issues = []
        self._build_tree(hierarchy, parent_id=None, depth=0)
        # Dict for O(1) selected-label -> full_id resolution. Keyed by the
        # plain text of the label since rich.text.Text isn't hashable.
        self._full_id_by_label_plain: dict[str, str] = {
            label.plain: full_id for label, full_id in self._issues
        }

        self._populate_list(keep_id=keep_id, fallback_index=fallback_index)

    def _visible_issues(self) -> list[tuple[Text, str]]:
        """Return the ``(label, full_id)`` rows that match the active search."""
        try:
            query = self.query_one("#dashboard-search", Input).value.lower()
        except NoMatches:
            query = ""
        if not query:
            return list(self._issues)
        return [
            (label, fid)
            for label, fid in self._issues
            if query in fid.lower() or query in label.plain.lower()
        ]

    def _populate_list(
        self,
        *,
        keep_id: str | None = None,
        fallback_index: int | None = None,
    ) -> None:
        """Fill the option list from ``self._issues`` under the active search."""
        option_list = self.query_one("#issue-list", OptionList)
        visible = self._visible_issues()
        option_list.clear_options()
        option_list.add_options([label for label, _fid in visible])
        if not visible:
            return
        ids = [fid for _label, fid in visible]
        if keep_id is not None and keep_id in ids:
            option_list.highlighted = ids.index(keep_id)
        elif fallback_index is not None:
            option_list.highlighted = max(0, min(fallback_index, len(ids) - 1))

    def _is_listed(self, full_id: str) -> bool:
        """Whether *full_id* is a row of the list as currently filtered."""
        return any(fid == full_id for _label, fid in self._visible_issues())

    def _build_tree(
        self,
        hierarchy: dict[str | None, list[Issue]],
        parent_id: str | None,
        depth: int,
    ) -> None:
        """Recursively build the flat issue list with tree indentation."""
        children = hierarchy.get(parent_id, [])
        # priority_sort_key: one record with a non-int priority used to raise TypeError
        # here and make startup and refresh fail (dogcat-6912).
        children = sorted(
            children, key=lambda i: (priority_sort_key(i.priority), str(i.id))
        )

        for issue in children:
            label = make_issue_label(issue, self._blocked_ids)
            if depth > 0:
                indent = Text("  " * depth, style="dim")
                label = Text.assemble(indent, label)
            self._issues.append((label, issue.full_id))
            self._build_tree(hierarchy, issue.full_id, depth + 1)

    def _get_selected_issue_id(self) -> str | None:
        """Return the full_id of the currently highlighted issue, or None."""
        option_list = self.query_one("#issue-list", OptionList)
        if option_list.highlighted is None or option_list.option_count == 0:
            return None
        try:
            selected_text = option_list.get_option_at_index(
                option_list.highlighted,
            ).prompt
        except (IndexError, AttributeError):
            return None
        return self._resolve_full_id_from_prompt(selected_text)

    def _resolve_full_id_from_prompt(self, prompt: object) -> str | None:
        """O(1) resolve an OptionList prompt back to its full_id."""
        plain = prompt.plain if isinstance(prompt, Text) else str(prompt)
        return self._full_id_by_label_plain.get(plain)

    def _on_editor_done(self, result: Issue | None) -> None:
        """Restore the dashboard after the editor screen is dismissed.

        The search box keeps its query: clearing it fired an async
        ``Input.Changed`` that rebuilt the list after the highlight below was
        restored, and moved it (dogcat-2ag1). The list is rebuilt from memory now and
        from disk once the reload worker finishes, so an issue closed by another process
        while the editor was open drops out without r.
        """
        self.title = "dogcat"
        keep_id = result.full_id if result is not None else self._last_selected_id
        self._load_issues(keep_id=keep_id, fallback_index=0)
        self.query_one("#issue-list", OptionList).focus()
        self.call_later(self._reload_and_rebuild, keep_id=keep_id, announce=False)

    def _highlight_issue(self, option_list: OptionList, full_id: str | None) -> None:
        """Highlight the option matching *full_id*, if present."""
        if full_id is None or option_list.option_count == 0:
            return
        for idx, (_label, fid) in enumerate(self._visible_issues()):
            if fid == full_id:
                option_list.highlighted = idx
                return

    def on_input_changed(self, event: Input.Changed) -> None:
        """Filter the option list based on search input."""
        if event.input.id != "dashboard-search":
            return
        self._populate_list(keep_id=self._get_selected_issue_id(), fallback_index=0)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Enter in the search box moves focus to the filtered list."""
        if event.input.id != "dashboard-search":
            return
        with suppress(NoMatches):
            self.query_one("#issue-list", OptionList).focus()

    @staticmethod
    def _is_dashboard_list(event: OptionList.OptionMessage) -> bool:
        """Whether an OptionList message came from the dashboard's own list.

        OptionList messages from pushed screens (the parent picker) bubble up
        to the app too. Acting on them swapped the split-pane panel out from under
        an edit, or pushed a second editor for the picked issue (dogcat-6912).
        """
        return event.option_list.id == "issue-list"

    def _editing_panel(self) -> IssueDetailPanel | None:
        """Return the split-pane panel when it has an open edit."""
        from dogcat.tui.detail_panel import IssueDetailPanel

        try:
            panel = self.query_one("#detail-panel", IssueDetailPanel)
        except NoMatches:
            return None
        return None if panel.is_view_mode else panel

    async def on_option_list_option_highlighted(
        self,
        event: OptionList.OptionHighlighted,
    ) -> None:
        """In split-pane mode, show the highlighted issue in the detail panel."""
        if not self._is_dashboard_list(event) or not self._split_mode:
            return
        full_id = self._resolve_full_id_from_prompt(event.option.prompt)
        if full_id is None:
            return
        editing = self._editing_panel()
        if editing is not None:
            # Swapping the panel would drop the unsaved edit. Put the cursor
            # back on the issue being edited instead (dogcat-28kk).
            edited_id = editing.issue.full_id
            if full_id != edited_id:
                self.notify(
                    "Save or cancel the open edit before moving to another issue",
                    severity="warning",
                )
                self._highlight_issue(event.option_list, edited_id)
            return
        await self._show_issue_in_panel(full_id)

    async def on_option_list_option_selected(
        self,
        event: OptionList.OptionSelected,
    ) -> None:
        """Show issue detail when Enter is pressed on an item."""
        if not self._is_dashboard_list(event):
            return
        full_id = self._resolve_full_id_from_prompt(event.option.prompt)
        if full_id is None:
            return
        self._last_selected_id = full_id
        issue = self._storage.get(full_id)
        if issue is None or issue.is_tombstone():
            self.notify(
                f"Issue {full_id} no longer exists; press r to refresh",
                severity="warning",
                markup=False,
            )
            return

        if self._split_mode:
            from dogcat.tui.detail_panel import IssueDetailPanel

            try:
                panel = self.query_one("#detail-panel", IssueDetailPanel)
                panel.focus()
            except NoMatches:
                pass
        else:
            # Single-pane mode: push modal editor
            from dogcat.tui.editor import IssueEditorScreen

            await self.push_screen(
                IssueEditorScreen(issue, self._storage, view_mode=True),
                callback=self._on_editor_done,
            )

    async def on_issue_detail_panel_saved(self, event: Any) -> None:
        """Handle save from the inline detail panel."""
        saved_issue = event.issue
        if getattr(event, "stale", False):
            # The write was committed after the panel had loaded another issue or
            # been removed (dogcat-28kk). Report it and refresh the list, but
            # leave the panel alone: it shows whatever the user moved to, possibly
            # mid-edit.
            self.notify(f"Saved {saved_issue.full_id}", markup=False)
            self._load_issues(
                keep_id=self._get_selected_issue_id(),
                fallback_index=self._highlighted_index(),
            )
            return
        self.title = "dogcat"
        self._load_issues(
            keep_id=saved_issue.full_id, fallback_index=self._highlighted_index()
        )
        await self._show_issue_in_panel(saved_issue.full_id)
        self._reapply_split_mode_to_size()
        # Read writes from other processes that are not yet in the in-memory list.
        self.call_later(
            self._reload_and_rebuild, keep_id=saved_issue.full_id, announce=False
        )

    async def on_issue_detail_panel_cancelled(self, event: Any) -> None:
        """Handle cancel from the inline detail panel."""
        self.title = "dogcat"
        full_id = self._get_selected_issue_id()
        if full_id is None:
            # Nothing highlighted (e.g. the search filtered the row away): remount the
            # panel's own issue so it leaves edit mode instead of keeping the dashboard
            # in "editing" (dogcat-4r6t).
            panel_issue = getattr(event, "issue", None)
            with suppress(NoMatches):
                from dogcat.tui.detail_panel import IssueDetailPanel

                panel_issue = self.query_one("#detail-panel", IssueDetailPanel).issue
            if panel_issue is not None and panel_issue.id:
                full_id = panel_issue.full_id
        if full_id is not None:
            await self._show_issue_in_panel(full_id)
        with suppress(NoMatches):
            self.query_one("#issue-list", OptionList).focus()
        self._reapply_split_mode_to_size()

    def _highlighted_index(self) -> int | None:
        """Return the list's highlighted row index, if any."""
        try:
            return self.query_one("#issue-list", OptionList).highlighted
        except NoMatches:
            return None

    def on_issue_detail_panel_edit_mode_changed(self, event: Any) -> None:
        """Update app title when inline edit mode changes."""
        if event.editing:
            full_id = self._get_selected_issue_id()
            if full_id is not None:
                issue = self._storage.get(full_id)
                if issue is not None:
                    self.title = f"Edit: {issue.full_id} - {issue.title}"
        else:
            self.title = "dogcat"

    def _reapply_split_mode_to_size(self) -> None:
        """Re-evaluate split-pane mode against current terminal size.

        Resize events are suppressed while the panel is editing (so the
        buffer survives a shrink); after exiting edit mode we re-check
        the size so split-pane mode collapses if the terminal is now too small.
        """
        self._split_mode = (
            self.size.width >= SPLIT_PANE_MIN_COLS
            and self.size.height >= SPLIT_PANE_MIN_ROWS
        )

    def _is_panel_editing(self) -> bool:
        """Check whether any detail panel has an open edit.

        Covers the split-pane panel and the single-pane mode editor screen. The app's
        queries only search the default screen, so checking the split-pane panel alone
        let ctrl+q quit over unsaved edits in the full-screen editor (dogcat-28kk).
        """
        from dogcat.tui.editor import IssueEditorScreen

        if self._editing_panel() is not None:
            return True
        for screen in self.screen_stack:
            if isinstance(screen, IssueEditorScreen) and screen.is_editing:
                return True
        return False

    def _search_focused(self) -> bool:
        """Whether the dashboard's search box has focus."""
        focused = self.focused
        return focused is not None and focused.id == "dashboard-search"

    def check_action(  # type: ignore[override]
        self,
        action: str,
        parameters: tuple[object, ...],  # noqa: ARG002
    ) -> bool | None:
        """Enable or disable actions by the pushed screen, open edits and focus."""
        if action in ("new_issue", "edit_issue", "delete_issue"):
            # An open inline edit blocks these too: d deleted the issue
            # being edited, and e re-entered edit mode over the buffer
            # (dogcat-28kk).
            return self.screen is self.screen_stack[0] and not self._is_panel_editing()
        if action == "start_refresh":
            # Hidden while the search box has focus, where r is typed.
            return not self._search_focused() and self._refresh_allowed_here()
        if action == "refresh_from_search":
            return self._search_focused()
        if action in ("quit", "escape"):
            if action == "escape" and self._search_focused():
                return True
            return not self._is_panel_editing()
        return True

    def _refresh_allowed_here(self) -> bool:
        """Refresh runs from the dashboard or a full-screen issue view only."""
        from dogcat.tui.editor import IssueEditorScreen

        screen = self.screen
        return screen is self.screen_stack[0] or isinstance(screen, IssueEditorScreen)

    def action_escape(self) -> None:
        """Leave the search box, or quit from anywhere else.

        Escape in the search box used to quit the whole app (dogcat-4r6t).
        It now clears the query and moves focus back to the list.
        """
        if self._search_focused():
            search = self.query_one("#dashboard-search", Input)
            if search.value:
                search.value = ""
            self.query_one("#issue-list", OptionList).focus()
            return
        self.exit()

    def action_refresh_from_search(self) -> None:
        """Refresh while the search box has focus (ctrl+r)."""
        self.action_start_refresh()

    def action_start_refresh(self) -> None:
        """Run a refresh without blocking the app's message queue (r).

        An action handler runs on the app's message loop, so awaiting the reload inside
        it blocked every key until the read finished, despite the comment claiming
        otherwise (dogcat-2ag1). The refresh runs as an async worker instead and keys
        keep being handled meanwhile.
        """
        self.run_worker(self.action_refresh(), group="dcat-refresh")

    def action_new_issue(self) -> None:
        """Open the editor to create a new issue."""
        from dogcat.cli._helpers import get_default_operator
        from dogcat.config import get_namespace
        from dogcat.models import Issue
        from dogcat.tui.editor import IssueEditorScreen

        namespace = get_namespace(str(self._storage.dogcats_dir))
        owner = get_default_operator()

        blank_issue = Issue(
            id="",
            title="",
            namespace=namespace,
            owner=owner,
        )
        self.push_screen(
            IssueEditorScreen(
                blank_issue,
                self._storage,
                create_mode=True,
                namespace=namespace,
                existing_ids=self._storage.get_issue_ids(),
            ),
            callback=self._on_editor_done,
        )

    def action_edit_issue(self) -> None:
        """Open the editor for the currently selected issue."""
        full_id = self._get_selected_issue_id()
        if full_id is None:
            self.notify("No issue selected", severity="warning")
            return

        issue = self._storage.get(full_id)
        if issue is None:
            self.notify(f"Issue {full_id} not found", severity="error")
            return

        self._last_selected_id = full_id

        if self._split_mode:
            from dogcat.tui.detail_panel import IssueDetailPanel

            try:
                panel = self.query_one("#detail-panel", IssueDetailPanel)
                panel.enter_edit()
                self.title = f"Edit: {issue.full_id} - {issue.title}"
            except NoMatches:
                pass
        else:
            # Single-pane mode: push modal editor
            from dogcat.tui.editor import IssueEditorScreen

            self.push_screen(
                IssueEditorScreen(issue, self._storage),
                callback=self._on_editor_done,
            )

    def action_delete_issue(self) -> None:
        """Delete the selected issue after confirmation."""
        full_id = self._get_selected_issue_id()
        if full_id is None:
            self.notify("No issue selected", severity="warning")
            return

        issue = self._storage.get(full_id)
        if issue is None:
            self.notify(f"Issue {full_id} not found", severity="error")
            return

        self.push_screen(
            ConfirmDeleteScreen(full_id, issue.title),
            callback=lambda confirmed: self._do_delete(full_id) if confirmed else None,
        )

    def _do_delete(self, full_id: str) -> None:
        """Pass the deletion to a worker thread."""
        if self._is_panel_editing():
            self.notify(
                "Save or cancel the open edit before deleting", severity="warning"
            )
            return
        if self._storage_busy:
            self.notify("The store is busy; try again", severity="warning")
            return
        self._storage_busy = True
        self._run_delete(full_id)

    @work(thread=True, group="dcat-storage", exit_on_error=False)
    def _run_delete(self, full_id: str) -> None:
        """Write the tombstone off the event loop."""
        error: str | None = None
        try:
            with storage_write_lock(self._storage):
                self._storage.delete(full_id)
        except (ValueError, RuntimeError, OSError) as e:
            error = f"Delete failed: {e}"
        except Exception as e:
            error = f"Delete failed: {type(e).__name__}: {e}"
        self.post_message(self._DeleteComplete(full_id, error))

    @on(_DeleteComplete)
    def _on_delete_complete(self, event: _DeleteComplete) -> None:
        """Refresh the list once the tombstone is on disk."""
        self._storage_busy = False
        if event.error is not None:
            self.notify(event.error, severity="error")
            return
        self.notify(f"Deleted {event.issue_id}")
        # Rebuilt from the store rather than from the pre-delete list, so a write
        # committed while the worker ran is reflected too. The cursor stays at the
        # deleted row's position instead of jumping to the top (dogcat-2ag1).
        option_list = self.query_one("#issue-list", OptionList)
        self._load_issues(fallback_index=option_list.highlighted or 0)
        option_list.focus()
        if self._split_mode and self._get_selected_issue_id() is None:
            self.call_later(self._clear_detail_panel)

    @work(thread=True, group="dcat-storage", exit_on_error=False)
    def _run_reload(self) -> None:
        """Re-read the store off the event loop."""
        with storage_write_lock(self._storage):
            self._storage.reload()

    async def action_refresh(self) -> None:
        """Reload issues from disk and refresh the list and detail panel."""
        if self._is_panel_editing():
            self.notify(
                "Save or cancel the open edit before refreshing",
                severity="warning",
            )
            return
        if self._storage_busy:
            self.notify("The store is busy; try again", severity="warning")
            return
        if await self._reload_and_rebuild(keep_id=None, announce=True):
            self.notify("Refreshed")

    async def _reload_and_rebuild(
        self,
        *,
        keep_id: str | None,
        announce: bool,
    ) -> bool:
        """Re-read the store, rebuild the list and re-render what is shown.

        *announce* is True for a user refresh: it reports a busy store, a
        failed reload, and an issue that dropped out of the list. The form that sends no
        notification (*announce* is False) runs after saves and editor closes, and falls
        back to the in-memory list when another storage worker is running. Returns
        whether the reload ran.

        A *keep_id* of None means "whatever is highlighted once the read finishes": keys
        are still handled during the reload, so the selection taken before it may be
        stale by then.
        """
        if self._storage_busy:
            return False
        self._storage_busy = True
        try:
            # Awaiting here suspends only this coroutine. Bound keys call it through
            # action_start_refresh, which runs it as a worker, so the app keeps handling
            # keys while the read runs; _storage_busy refuses a second refresh or a
            # delete until it is done.
            await self._run_reload().wait()
        except WorkerFailed as e:
            if announce:
                self.notify(
                    f"Refresh failed: {e.error}", severity="error", markup=False
                )
            return False
        except WorkerCancelled:
            return False
        finally:
            self._storage_busy = False

        if keep_id is None:
            keep_id = self._get_selected_issue_id()
        self._load_issues(keep_id=keep_id, fallback_index=self._highlighted_index())
        if keep_id is not None and not self._is_listed(keep_id):
            self._report_unlisted(keep_id)

        await self._refresh_pushed_editor()

        if self._split_mode and not self._is_panel_editing():
            full_id = self._get_selected_issue_id()
            if full_id is not None:
                await self._show_issue_in_panel(full_id)
            else:
                await self._clear_detail_panel()
        return True

    def _report_unlisted(self, full_id: str) -> None:
        """Tell the user why the issue they were on left the list."""
        issue = self._storage.get(full_id)
        if issue is None or issue.is_tombstone():
            reason = "no longer exists"
        else:
            from dogcat.tui.shared import field_text

            reason = f"is no longer listed (status: {field_text(issue.status)})"
        self.notify(f"Issue {full_id} {reason}", severity="warning", markup=False)

    async def _refresh_pushed_editor(self) -> None:
        """Re-render a full-screen issue view from the reloaded store.

        In single-pane mode the issue opens on a pushed screen, and a refresh used
        to reload only the dashboard hidden beneath it (dogcat-4r6t).
        """
        from dogcat.tui.editor import IssueEditorScreen

        screen = self.screen
        if not isinstance(screen, IssueEditorScreen) or screen.is_editing:
            return
        full_id = screen.issue.full_id
        if not screen.issue.id:
            return
        fresh = self._storage.get(full_id)
        if fresh is None or fresh.is_tombstone():
            self.notify(
                f"Issue {full_id} no longer exists", severity="warning", markup=False
            )
            screen.dismiss(None)
            return
        await screen.show_issue(fresh)
