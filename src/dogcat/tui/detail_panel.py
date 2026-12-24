"""Reusable issue detail/edit panel widget for the TUI."""

from __future__ import annotations

import contextlib
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar, cast

from rich.text import Text
from textual import on, work
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.message import Message
from textual.screen import ModalScreen
from textual.widget import Widget
from textual.widgets import (
    Button,
    Checkbox,
    Collapsible,
    Input,
    Label,
    OptionList,
    Select,
    Static,
    TextArea,
)

from dogcat.constants import (
    DEFAULT_NAMESPACE,
    MAX_DESC_LEN,
    MAX_TITLE_LEN,
    PRIORITY_OPTIONS,
    STATUS_OPTIONS,
    TYPE_OPTIONS,
    parse_labels,
)
from dogcat.models import DependencyType, UpdateRequest, is_manual_issue
from dogcat.tui.shared import (
    SHARED_CSS,
    MountSafeSelect,
    field_text,
    make_issue_label,
    select_options_with_current,
    storage_write_lock,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from textual.app import App, ComposeResult

    from dogcat.models import Issue
    from dogcat.storage import JSONLStorage


_PARENT_PLACEHOLDER = "No parent"


@dataclass
class _DepPlan:
    """A validated set of dependency mutations ready to commit."""

    add_deps: list[str] = field(default_factory=list[str])
    rem_deps: list[str] = field(default_factory=list[str])
    add_blks: list[str] = field(default_factory=list[str])
    rem_blks: list[str] = field(default_factory=list[str])

    def is_empty(self) -> bool:
        return not (self.add_deps or self.rem_deps or self.add_blks or self.rem_blks)


@dataclass
class _SaveResult:
    """Outcome of one storage write, returned from the worker thread.

    ``warning`` is the create-mode half-success: the issue exists but its
    dependencies did not commit, so the caller both reports the failure and
    treats the save as done.
    """

    issue: Issue | None = None
    error: str | None = None
    warning: str | None = None
    token: int = 0


class _PartialDepCommitError(Exception):
    """A dependency commit failed after some of its steps were written."""

    def __init__(self, applied: list[str], failed: str, cause: Exception) -> None:
        super().__init__(f"{failed}: {cause}")
        self.applied = applied
        self.failed = failed
        self.cause = cause

    def describe(self) -> str:
        """Say what was written and what was not, for a notification."""
        written = ", ".join(self.applied) if self.applied else "none"
        return (
            f"dependency change {self.failed} failed: {self.cause}. "
            f"Dependency changes written: {written}"
        )


class ParentPickerScreen(ModalScreen[str | None]):
    """Modal screen for selecting a parent issue with search."""

    BINDINGS: ClassVar = [
        Binding("escape", "dismiss_picker", "Cancel"),
        # The search Input has no down binding, so this only fires there: once the list
        # has focus its own cursor binding is used.
        Binding("down", "focus_list", "List", show=False),
    ]

    DEFAULT_CSS = """
    ParentPickerScreen {
        align: center middle;
    }

    #parent-picker-container {
        width: 90%;
        max-width: 120;
        height: 24;
        max-height: 80%;
        background: $surface;
        border: tall $accent;
        padding: 1 2;
    }

    #parent-picker-search {
        margin-bottom: 1;
    }

    #parent-picker-list {
        height: 1fr;
    }

    #parent-picker-clear {
        margin-top: 1;
        width: auto;
    }
    """

    def __init__(
        self,
        issues: list[tuple[str, str, Text]],
        current_parent: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        # list of (plain_text_for_search, full_id, rich_label)
        self._issues = issues
        self._current_parent = current_parent
        # Visible items in current filter, maps option index to issue index
        self._visible: list[int] = []

    def compose(self) -> ComposeResult:
        """Compose the picker UI with search input and option list."""
        from textual.containers import Vertical

        with Vertical(id="parent-picker-container"):
            yield Input(
                placeholder="Filter by ID or title",
                id="parent-picker-search",
            )
            yield OptionList(id="parent-picker-list")
            yield Button("Clear parent", id="parent-picker-clear", variant="default")

    def on_mount(self) -> None:
        """Focus search input and populate options on mount."""
        self._refresh_options("")
        search = self.query_one("#parent-picker-search", Input)
        search.focus()

    def _refresh_options(self, query: str) -> None:
        """Filter and refresh the option list based on search query."""
        option_list = self.query_one("#parent-picker-list", OptionList)
        option_list.clear_options()
        self._visible = []
        query_lower = query.lower()
        for idx, (plain_label, full_id, rich_label) in enumerate(self._issues):
            if (
                query_lower
                and query_lower not in full_id.lower()
                and query_lower not in plain_label.lower()
            ):
                continue

            display = rich_label.copy()
            if full_id == self._current_parent:
                display.append(" (current)", style="dim")
            option_list.add_option(display)
            self._visible.append(idx)
        if option_list.option_count > 0:
            option_list.highlighted = 0

    # Every handler below stops its event. The picker is pushed on the app,
    # so an unstopped OptionList or Input message bubbles to the dashboard's
    # own handlers, which then swap the split-pane panel or push a second editor
    # for the picked issue.

    def on_input_changed(self, event: Input.Changed) -> None:
        """Filter options as the user types."""
        event.stop()
        self._refresh_options(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Pick the highlighted option when Enter is pressed in the search box."""
        event.stop()
        option_list = self.query_one("#parent-picker-list", OptionList)
        index = option_list.highlighted
        if index is not None:
            self._pick_index(index)

    def on_option_list_option_highlighted(
        self,
        event: OptionList.OptionHighlighted,
    ) -> None:
        """Keep highlight moves inside the picker."""
        event.stop()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        """Handle issue selection from the option list."""
        event.stop()
        self._pick_index(event.option_index)

    def _pick_index(self, option_index: int) -> None:
        """Dismiss with the issue shown at *option_index*."""
        if 0 <= option_index < len(self._visible):
            issue_idx = self._visible[option_index]
            self.dismiss(self._issues[issue_idx][1])

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle clear parent button press."""
        event.stop()
        if event.button.id == "parent-picker-clear":
            self.dismiss("")  # empty string signals "clear parent"

    def action_focus_list(self) -> None:
        """Move focus from the search box to the results (Down key)."""
        option_list = self.query_one("#parent-picker-list", OptionList)
        if option_list.option_count > 0:
            option_list.focus()

    def action_dismiss_picker(self) -> None:
        """Cancel the picker without changing the parent."""
        self.dismiss(None)  # None = cancelled, no change


class IssueDetailPanel(Widget, can_focus=True, can_focus_children=True):
    """Standalone issue detail/edit panel.

    Can be embedded in the dashboard split-pane or wrapped by
    ``IssueEditorScreen`` for modal usage.
    """

    class Saved(Message):
        """Posted when an issue is saved.

        ``stale`` is True when the write was committed after the panel had loaded
        another issue (or was removed): the host should refresh its list and report the
        save, but must not swap the panel back to the old issue.
        """

        def __init__(self, issue: Issue, *, stale: bool = False) -> None:
            super().__init__()
            self.issue = issue
            self.stale = stale

    class Cancelled(Message):
        """Posted when editing is cancelled."""

    class EditModeChanged(Message):
        """Posted when entering or leaving edit mode."""

        def __init__(self, *, editing: bool) -> None:
            super().__init__()
            self.editing = editing

    class _SaveComplete(Message, bubble=False):
        """Internal: a save worker finished. Stays inside the panel."""

        def __init__(self, result: _SaveResult) -> None:
            super().__init__()
            self.result = result

    BINDINGS: ClassVar = [
        Binding("ctrl+s", "save", "Save", priority=True),
        Binding("e", "enter_edit", "Edit"),
        Binding("p", "pick_parent", "Parent"),
    ]

    DEFAULT_CSS = (
        SHARED_CSS
        + """
    IssueDetailPanel {
        height: 1fr;
        width: 1fr;
    }

    IssueDetailPanel #editor-form {
        padding: 1 2;
    }

    IssueDetailPanel #title-input {
        width: 1fr;
    }

    IssueDetailPanel #title-bar Button {
        margin-left: 1;
    }

    IssueDetailPanel #description-input {
        min-height: 8;
        max-height: 20;
    }

    IssueDetailPanel .detail-section-body {
        margin-left: 2;
        margin-bottom: 1;
    }

    IssueDetailPanel .parent-field {
        width: 1fr;
        min-width: 16;
        height: 3;
        text-align: left;
    }

    IssueDetailPanel .parent-placeholder {
        color: $text-muted;
    }

    IssueDetailPanel Button.parent-broken {
        color: $error;
        text-style: bold;
    }
    """
    )

    def __init__(
        self,
        issue: Issue,
        storage: JSONLStorage,
        *,
        create_mode: bool = False,
        view_mode: bool = False,
        namespace: str = DEFAULT_NAMESPACE,
        existing_ids: set[str] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self._issue = issue
        self._storage = storage
        self._create_mode = create_mode
        self._view_mode = view_mode
        self._namespace = namespace
        self._existing_ids = existing_ids or set()
        self._save_in_flight = False
        # The app, captured on the event loop when a save is dispatched. A
        # removed widget cannot resolve ``self.app`` from the worker thread,
        # and that is exactly when the outcome has to be routed to the app.
        self._host_app: App[Any] | None = None
        # Bumped on every dispatch and by load_issue(). A result with a stale token
        # belongs to an issue the panel no longer shows, so applying it would put older
        # state back on screen.
        self._save_token = 0

    @property
    def issue(self) -> Issue:
        """The issue currently loaded in the panel."""
        return self._issue

    @property
    def is_view_mode(self) -> bool:
        """Whether the panel is in read-only view mode."""
        return self._view_mode

    @property
    def is_saving(self) -> bool:
        """Whether a save worker is running."""
        return self._save_in_flight

    def _get_descendants(self, issue_id: str) -> set[str]:
        """Recursively collect all descendant IDs of an issue."""
        descendants: set[str] = set()
        stack = [issue_id]
        while stack:
            current = stack.pop()
            for child in self._storage.get_children(current):
                if child.full_id not in descendants:
                    descendants.add(child.full_id)
                    stack.append(child.full_id)
        return descendants

    def _get_depends_on_ids(self) -> list[str]:
        """Get the IDs this issue currently depends on (blocks type)."""
        if self._create_mode or not self._issue.id:
            return []
        deps = self._storage.get_dependencies(self._issue.full_id)
        return [d.depends_on_id for d in deps if d.dep_type == DependencyType.BLOCKS]

    def _get_blocks_ids(self) -> list[str]:
        """Get the IDs this issue currently blocks."""
        if self._create_mode or not self._issue.id:
            return []
        dependents = self._storage.get_dependents(self._issue.full_id)
        return [d.issue_id for d in dependents if d.dep_type == DependencyType.BLOCKS]

    def _get_parent_options(self) -> list[tuple[str, str, Text]]:
        """Build the list of valid parent options.

        Excludes self, descendants, tombstones, and closed issues
        (unless the closed issue has open children).

        Returns list of (plain_label, full_id, rich_label) tuples where
        labels use the same format as ``dcat list``.
        """
        excluded = {self._issue.full_id}
        if not self._create_mode and self._issue.id:
            excluded |= self._get_descendants(self._issue.full_id)

        # Collect IDs of closed issues that have at least one open child
        closed_with_open_children: set[str] = set()
        for issue in self._storage.list():
            if issue.is_closed() and not issue.is_tombstone():
                children = self._storage.get_children(issue.full_id)
                if any(not c.is_closed() and not c.is_tombstone() for c in children):
                    closed_with_open_children.add(issue.full_id)

        options: list[tuple[str, str, Text]] = []
        for issue in self._storage.list():
            if issue.full_id in excluded or issue.is_tombstone():
                continue
            if issue.is_closed() and issue.full_id not in closed_with_open_children:
                continue
            rich_label = make_issue_label(issue)
            options.append((rich_label.plain, issue.full_id, rich_label))
        return options

    def compose(self) -> ComposeResult:
        """Compose the detail/edit form (no Header/Footer).

        The form is split into row-generators so each region reads on its
        own; compose() just orders them.
        """
        ro = self._view_mode
        yield from self._compose_title_bar(ro=ro)
        with VerticalScroll(id="editor-form"):
            yield from self._compose_meta_row(ro=ro)
            yield from self._compose_owner_row(ro=ro)
            yield from self._compose_deps_row(ro=ro)
            yield from self._compose_body_sections(ro=ro)

    def _compose_title_bar(self, *, ro: bool) -> ComposeResult:
        """Title bar: id display, title input, cancel/save buttons."""
        with Horizontal(id="title-bar"):
            id_text = "New Issue" if self._create_mode else self._issue.full_id
            yield Static(id_text, id="id-display", markup=False)
            yield Input(
                value=self._issue.title,
                placeholder="Title",
                id="title-input",
                disabled=ro,
            )
            yield Button("Cancel", id="cancel-btn", variant="default")
            yield Button("Save", id="save-btn", variant="primary")

    def _compose_meta_row(self, *, ro: bool) -> ComposeResult:
        """Type / status / priority selects plus the manual checkbox."""
        with Horizontal(classes="field-row"):
            # A value this reader does not model (a newer dcat's status, an
            # out-of-range priority) is shown as an extra raw option rather
            # than raising InvalidSelectValueError.
            for select_id, base_options, current in (
                ("type-input", TYPE_OPTIONS, self._issue.issue_type),
                ("status-input", STATUS_OPTIONS, self._issue.status),
                ("priority-input", PRIORITY_OPTIONS, self._issue.priority),
            ):
                options, value = select_options_with_current(
                    list(base_options), current
                )
                yield MountSafeSelect(
                    options=options,
                    value=value,
                    id=select_id,
                    allow_blank=False,
                    disabled=ro,
                )
            yield Checkbox(
                "Manual",
                value=is_manual_issue(self._issue.metadata),
                id="manual-input",
                disabled=ro,
            )

    def _compose_owner_row(self, *, ro: bool) -> ComposeResult:
        """Owner / external-ref / labels inputs."""
        with Horizontal(classes="info-row"):
            yield Input(
                value=self._issue.owner or "",
                placeholder="Owner",
                id="owner-input",
                disabled=ro,
            )
            yield Input(
                value=self._issue.external_ref or "",
                placeholder="External ref",
                id="external-ref-input",
                disabled=ro,
            )
            yield Input(
                value=", ".join(self._issue.labels) if self._issue.labels else "",
                placeholder="Labels (comma or space separated)",
                id="labels-input",
                disabled=ro,
            )

    def _compose_deps_row(self, *, ro: bool) -> ComposeResult:
        """Parent picker plus the blocked-by / blocks fields.

        View mode shows prefixed summaries ("blocked by: a, b"); edit mode shows
        the bare ids ``_parse_dep_ids`` reads back on save, so `dcat edit` — which
        composes straight into edit mode without passing through ``enter_edit`` —
        gets the same widget state as the `e` keypress.
        """
        with Horizontal(classes="deps-row"):
            yield Button(
                # Text, not str: Button parses a str label as markup.
                Text(self._issue.parent or _PARENT_PLACEHOLDER),
                id="parent-input",
                variant="default",
                classes="parent-field"
                + (" parent-placeholder" if not self._issue.parent else ""),
            )
            depends_on_ids = self._get_depends_on_ids()
            yield Input(
                value=self._format_dep_value(depends_on_ids, "blocked by: ", ro=ro),
                # A placeholder only renders when the field is empty, so
                # "(no blockers)" restated the emptiness it was shown for.
                placeholder="Blocked by" if ro else "Blocked by (comma-separated IDs)",
                id="depends-on-input",
                disabled=ro,
            )
            blocks_ids = self._get_blocks_ids()
            yield Input(
                value=self._format_dep_value(blocks_ids, "blocking: ", ro=ro),
                placeholder="Blocks" if ro else "Blocks (comma-separated IDs)",
                id="blocks-input",
                disabled=ro,
            )

    @staticmethod
    def _format_dep_value(ids: list[str], prefix: str, *, ro: bool) -> str:
        """Render dep ids as a view-mode summary or an editable id list."""
        if not ids:
            return ""
        joined = ", ".join(ids)
        return prefix + joined if ro else joined

    def _compose_body_sections(self, *, ro: bool) -> ComposeResult:
        """Yield description plus the collapsible notes/acceptance/design sections."""
        yield Label("Description", classes="field-label")
        yield TextArea(
            self._issue.description or "",
            id="description-input",
            read_only=ro,
        )

        with Collapsible(
            title="Notes",
            collapsed=not self._issue.notes,
        ):
            yield TextArea(
                self._issue.notes or "",
                id="notes-input",
                classes="collapsible-textarea",
                read_only=ro,
            )

        with Collapsible(
            title="Acceptance Criteria",
            collapsed=not self._issue.acceptance,
        ):
            yield TextArea(
                self._issue.acceptance or "",
                id="acceptance-input",
                classes="collapsible-textarea",
                read_only=ro,
            )

        with Collapsible(
            title="Design",
            collapsed=not self._issue.design,
        ):
            yield TextArea(
                self._issue.design or "",
                id="design-input",
                classes="collapsible-textarea",
                read_only=ro,
            )

        if ro:
            yield from self._compose_view_sections()
        elif self._issue.comments:
            yield from self._compose_comments_section()

    def _compose_view_sections(self) -> ComposeResult:
        """Yield read-only dependency/children/comment sections."""
        deps = self._storage.get_dependencies(self._issue.full_id)
        dependents = self._storage.get_dependents(self._issue.full_id)
        if deps or dependents:
            with Collapsible(title="Dependencies", collapsed=False, id="deps-section"):
                for dep in deps:
                    yield Static(
                        f"  blocked by: {dep.depends_on_id}",
                        classes="detail-section-body",
                        markup=False,
                    )
                for dep in dependents:
                    yield Static(
                        f"  blocks: {dep.issue_id}",
                        classes="detail-section-body",
                        markup=False,
                    )

        children = self._storage.get_children(self._issue.full_id)
        if children:
            with Collapsible(title="Children", collapsed=False, id="children-section"):
                for child in children:
                    yield Static(
                        f"  \u21b3 {child.id}: {child.title}",
                        classes="detail-section-body",
                        markup=False,
                    )

        if self._issue.comments:
            yield from self._compose_comments_section()

    def _compose_comments_section(self) -> ComposeResult:
        """Yield read-only comments section."""
        with Collapsible(title="Comments", collapsed=False, id="comments-section"):
            for comment in self._issue.comments:
                ts = comment.created_at.strftime("%Y-%m-%d %H:%M:%S")
                body = f"  [{comment.id}] {comment.author} ({ts})"
                body += f"\n    {comment.text}\n"
                # User text: markup=False so "[/x]" neither crashes the panel
                # nor vanishes as a tag.
                yield Static(body, classes="detail-section-body", markup=False)

    def on_mount(self) -> None:
        """Hide buttons in view mode; focus title for edit/create."""
        if self._view_mode:
            self.query_one("#cancel-btn", Button).display = False
            self.query_one("#save-btn", Button).display = False
        elif self._create_mode:
            self.query_one("#title-input", Input).focus()
        else:
            self.query_one("#title-input", Input).focus()
        self._flag_broken_parent()

    def _flag_broken_parent(self) -> None:
        """Mark the parent button broken if the parent is tombstoned/missing.

        Catches the concurrent-edit case where another process tombstones
        an issue's parent between loads; without this, save would write
        back the stale ID and the user would never see the breakage.
        """
        if not self._issue.parent or self._create_mode:
            return
        parent = self._storage.get(self._issue.parent)
        if parent is not None and not parent.is_tombstone():
            return
        # Visual-only signal: red color + "(deleted)" text suffix. We used to also
        # notify here, but the panel re-mounts on every selection change in split-pane
        # mode, so navigating past a broken-parent child would show N toasts. The visual
        # is sufficient.
        with contextlib.suppress(Exception):
            btn = self.query_one("#parent-input", Button)
            btn.add_class("parent-broken")
            btn.label = Text(f"{self._issue.parent} (deleted)")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "cancel-btn":
            # cancel_edit flips the panel back to view mode before posting.
            # Posting Cancelled alone left _view_mode False whenever the host
            # had nothing to remount, so the dashboard stayed in "editing"
            # and refused r, q and escape.
            self.cancel_edit()
        elif event.button.id == "save-btn":
            self.do_save()
        elif event.button.id == "parent-input":
            self._handle_parent_button(event)

    def _handle_parent_button(self, event: Button.Pressed) -> None:
        """Open parent picker when the parent button is clicked."""
        if event.button.id != "parent-input":
            return
        if self._view_mode:
            self.notify("Press [b]e[/b] to enter edit mode", markup=True)
        else:
            self._open_parent_picker()

    def _get_selected_parent(self) -> str | None:
        """Read the currently selected parent from the field."""
        btn = self.query_one("#parent-input", Button)
        text = str(btn.label)
        if text == _PARENT_PLACEHOLDER:
            return None
        # Strip the "(deleted)" decoration applied by _flag_broken_parent so
        # we save the original id back, not "abc (deleted)".
        return text.removesuffix(" (deleted)")

    def _open_parent_picker(self) -> None:
        """Open the parent picker modal."""
        options = self._get_parent_options()
        current = self._get_selected_parent()
        self.app.push_screen(  # type: ignore[reportUnknownMemberType]
            ParentPickerScreen(options, current_parent=current),
            callback=self._on_parent_picked,
        )

    def _on_parent_picked(self, result: str | None) -> None:
        """Handle parent picker result."""
        if result is None:
            return  # cancelled
        btn = self.query_one("#parent-input", Button)
        btn.remove_class("parent-broken")
        if result:
            btn.label = Text(result)
            btn.remove_class("parent-placeholder")
        else:
            btn.label = Text(_PARENT_PLACEHOLDER)
            btn.add_class("parent-placeholder")

    def check_action(  # type: ignore[override]
        self,
        action: str,
        parameters: tuple[object, ...],  # noqa: ARG002
    ) -> bool | None:
        """Conditionally enable bindings based on the current mode."""
        if action == "enter_edit":
            return self._view_mode
        if action == "save":
            return not self._view_mode
        if action == "pick_parent":
            return not self._view_mode
        return True

    def action_save(self) -> None:
        """Save the issue (Ctrl+S)."""
        self.do_save()

    def action_enter_edit(self) -> None:
        """Switch from view mode to edit mode (e key)."""
        self.enter_edit()

    def action_pick_parent(self) -> None:
        """Open the parent picker (p key)."""
        self._open_parent_picker()

    def enter_edit(self) -> None:
        """Enable editing on all form fields."""
        self._view_mode = False

        # Swap deps inputs from "blocked by: a, b" prefix-style display values
        # to bare comma-separated IDs the user can edit directly. Cancel
        # remounts the panel and restores the prefix display via compose().
        deps_input = self.query_one("#depends-on-input", Input)
        deps_input.value = ", ".join(self._get_depends_on_ids())
        deps_input.placeholder = "Blocked by (comma-separated IDs)"
        blocks_input = self.query_one("#blocks-input", Input)
        blocks_input.value = ", ".join(self._get_blocks_ids())
        blocks_input.placeholder = "Blocks (comma-separated IDs)"

        for inp in self.query(Input):
            inp.disabled = False
        for sel in self.query(Select):  # type: ignore[reportUnknownVariableType]
            sel.disabled = False  # type: ignore[reportUnknownMemberType]
        self.query_one("#manual-input", Checkbox).disabled = False
        for ta in self.query(TextArea):
            ta.read_only = False

        self.query_one("#cancel-btn", Button).display = True
        self.query_one("#save-btn", Button).display = True

        for section_id in ("deps-section", "children-section"):
            with contextlib.suppress(Exception):
                self.query_one(f"#{section_id}").remove()

        self.refresh_bindings()
        self.query_one("#title-input", Input).focus()
        self.post_message(self.EditModeChanged(editing=True))

    def cancel_edit(self) -> None:
        """Revert to view mode by recomposing."""
        if self._busy_saving():
            return
        self._view_mode = True
        self.post_message(self.Cancelled())

    def _busy_saving(self) -> bool:
        """Report whether a save worker is running, notifying if one is.

        A dispatched write cannot be recalled — the worker either holds the advisory
        lock or is queued for it — so save and cancel both wait for the outcome rather
        than starting a second write at the same time.
        """
        if not self._save_in_flight:
            return False
        self.notify("Save in progress", severity="warning")
        return True

    async def load_issue(self, issue: Issue) -> None:
        """Load a new issue into the panel, recomposing the widget."""
        self._save_token += 1
        self._issue = issue
        self._view_mode = True
        self._create_mode = False
        await self.recompose()

    @staticmethod
    def _parse_dep_ids(value: str) -> list[str]:
        """Parse comma/space separated issue IDs from an input value."""
        raw = value.replace(",", " ").split()
        return [v.strip() for v in raw if v.strip()]

    def _read_dep_inputs(self) -> tuple[list[str], list[str]]:
        """Read the two dependency fields as ``(depends_on, blocks)`` id lists.

        Widget reads have to happen on the event loop, so create-mode saves take this
        snapshot before passing the ids to the worker thread.
        """
        return (
            self._parse_dep_ids(self.query_one("#depends-on-input", Input).value),
            self._parse_dep_ids(self.query_one("#blocks-input", Input).value),
        )

    def _compute_dep_plan(
        self,
        issue_id: str,
    ) -> tuple[list[str], _DepPlan]:
        """Read the dep fields and plan the change set against storage."""
        new_depends_on, new_blocks = self._read_dep_inputs()
        return self._plan_deps(issue_id, new_depends_on, new_blocks)

    def _plan_deps(
        self,
        issue_id: str,
        new_depends_on: list[str],
        new_blocks: list[str],
    ) -> tuple[list[str], _DepPlan]:
        """Diff form deps against storage and pre-validate the change set.

        Returns ``(errors, plan)``. If ``errors`` is non-empty, the caller should report
        them and abort the save before touching storage. Otherwise ``plan`` is safe to
        pass to :meth:`_apply_dep_plan`.

        Resolves partial IDs up front so cycle checks and the commit phase
        agree on full IDs. Pre-validating the entire diff here lets the
        caller refuse to half-apply a form (e.g. commit a title change but
        bail on a bad dep id).

        Reads storage only, so it runs either on the event loop (update mode)
        or on the worker thread after the issue exists (create mode).
        """
        from dogcat.deps import would_create_cycle

        old_depends_on = self._get_depends_on_ids()
        old_blocks = self._get_blocks_ids()

        errors: list[str] = []
        # Resolve every typed id before diffing. Comparing the raw input against stored
        # full ids read a retyped partial id ("ab12" for "dc-ab12") as a removal plus an
        # add, and the removal was applied.
        wanted_deps = self._resolve_dep_inputs(new_depends_on, errors)
        wanted_blks = self._resolve_dep_inputs(new_blocks, errors)

        resolved_add_deps: list[str] = []
        for resolved in wanted_deps:
            if resolved in old_depends_on or resolved in resolved_add_deps:
                continue
            if issue_id and would_create_cycle(self._storage, issue_id, resolved):
                errors.append(f"Cycle: {issue_id} -> {resolved}")
                continue
            resolved_add_deps.append(resolved)

        resolved_add_blks: list[str] = []
        for resolved in wanted_blks:
            if resolved in old_blocks or resolved in resolved_add_blks:
                continue
            if issue_id and would_create_cycle(self._storage, resolved, issue_id):
                errors.append(f"Cycle: {resolved} -> {issue_id}")
                continue
            resolved_add_blks.append(resolved)

        plan = _DepPlan(
            add_deps=resolved_add_deps,
            rem_deps=[d for d in old_depends_on if d not in wanted_deps],
            add_blks=resolved_add_blks,
            rem_blks=[d for d in old_blocks if d not in wanted_blks],
        )
        return errors, plan

    def _resolve_dep_inputs(self, raw_ids: list[str], errors: list[str]) -> list[str]:
        """Resolve typed dep ids to full ids, recording unknown ones in *errors*."""
        resolved_ids: list[str] = []
        for dep_id in raw_ids:
            resolved = self._storage.resolve_id(dep_id)
            if resolved is None:
                errors.append(f"Unknown issue: {dep_id}")
                continue
            if resolved not in resolved_ids:
                resolved_ids.append(resolved)
        return resolved_ids

    def _apply_dep_plan(self, issue_id: str, plan: _DepPlan) -> None:
        """Commit a validated dep plan.

        Each step is its own storage write, so a failure part-way leaves the
        earlier steps on disk. Raises :class:`_PartialDepCommitError` naming the steps
        that were written, so the caller can report it instead of "Save failed".
        """
        from dogcat.cli._helpers import get_default_operator

        # (description, add?, issue_id, depends_on_id) per storage write.
        steps: list[tuple[str, bool, str, str]] = [
            *((f"+blocked by {d}", True, issue_id, d) for d in plan.add_deps),
            *((f"-blocked by {d}", False, issue_id, d) for d in plan.rem_deps),
            *((f"+blocks {d}", True, d, issue_id) for d in plan.add_blks),
            *((f"-blocks {d}", False, d, issue_id) for d in plan.rem_blks),
        ]
        applied: list[str] = []
        for desc, add, src, dst in steps:
            try:
                if add:
                    self._storage.add_dependency(
                        src,
                        dst,
                        DependencyType.BLOCKS.value,
                        created_by=get_default_operator(),
                    )
                else:
                    self._storage.remove_dependency(src, dst)
            except (ValueError, RuntimeError, OSError) as e:
                raise _PartialDepCommitError(applied, desc, e) from e
            applied.append(desc)

    def do_save(self) -> None:
        """Validate the form and pass the write to a worker thread."""
        if self._busy_saving():
            return
        title = self.query_one("#title-input", Input).value.strip()
        if not title:
            self.notify("Title cannot be empty", severity="error")
            return
        if len(title) > MAX_TITLE_LEN:
            self.notify(
                f"Title is {len(title)} chars; max is {MAX_TITLE_LEN}",
                severity="error",
            )
            return

        type_val = cast("Select[str]", self.query_one("#type-input", Select)).value
        status_val = cast("Select[str]", self.query_one("#status-input", Select)).value
        priority_val = cast(
            "Select[int]",
            self.query_one("#priority-input", Select),
        ).value
        description = self.query_one("#description-input", TextArea).text.strip()
        if len(description) > MAX_DESC_LEN:
            self.notify(
                f"Description is {len(description)} chars; max is {MAX_DESC_LEN}",
                severity="error",
            )
            return

        if self._create_mode:
            self._do_create(title, type_val, status_val, priority_val, description)
        else:
            # Pre-validate the dep diff so a bad dep id never half-applies a
            # form save (e.g. title commits, then deps fail). For create mode
            # the issue doesn't exist yet, so we validate post-create instead.
            errors, plan = self._compute_dep_plan(self._issue.full_id)
            if errors:
                self.notify(
                    "Dependency error:\n" + "\n".join(errors),
                    severity="error",
                    markup=False,
                )
                return
            self._do_update(
                title, type_val, status_val, priority_val, description, plan
            )

    def _do_create(
        self,
        title: str,
        type_val: Any,
        status_val: Any,
        priority_val: Any,
        description: str,
    ) -> None:
        """Read the create form and dispatch the write to a worker."""
        from dogcat.models import IssueType, Status

        manual_val = self.query_one("#manual-input", Checkbox).value
        metadata: dict[str, Any] = {}
        if manual_val:
            metadata["manual"] = True

        fields: dict[str, Any] = {
            "title": title,
            "namespace": self._namespace,
            "description": description or None,
            "status": (
                Status(status_val) if isinstance(status_val, str) else Status.OPEN
            ),
            "priority": priority_val if isinstance(priority_val, int) else 2,
            "issue_type": (
                IssueType(type_val) if isinstance(type_val, str) else IssueType.TASK
            ),
            "owner": self.query_one("#owner-input", Input).value.strip() or None,
            "parent": self._get_selected_parent(),
            "external_ref": (
                self.query_one("#external-ref-input", Input).value.strip() or None
            ),
            "labels": parse_labels(self.query_one("#labels-input", Input).value),
            "notes": self.query_one("#notes-input", TextArea).text.strip() or None,
            "acceptance": (
                self.query_one("#acceptance-input", TextArea).text.strip() or None
            ),
            "design": self.query_one("#design-input", TextArea).text.strip() or None,
            "metadata": metadata,
        }
        new_depends_on, new_blocks = self._read_dep_inputs()

        self._save_in_flight = True
        self._save_token += 1
        self._host_app = self.app  # pyright: ignore[reportUnknownMemberType]
        self._run_create(fields, new_depends_on, new_blocks, self._save_token)

    def _do_update(
        self,
        title: str,
        type_val: Any,
        status_val: Any,
        priority_val: Any,
        description: str,
        dep_plan: _DepPlan,
    ) -> None:
        """Diff the form against the issue and dispatch the write to a worker."""
        updates = self._collect_updates(
            title, type_val, status_val, priority_val, description
        )

        if not updates and dep_plan.is_empty():
            self.notify("No changes to save")
            self._view_mode = True
            self.post_message(self.Cancelled())
            return

        self._save_in_flight = True
        self._save_token += 1
        self._host_app = self.app  # pyright: ignore[reportUnknownMemberType]
        self._run_update(self._issue.full_id, updates, dep_plan, self._save_token)

    def _collect_updates(
        self,
        title: str,
        type_val: Any,
        status_val: Any,
        priority_val: Any,
        description: str,
    ) -> dict[str, Any]:
        """Return the changed fields. Reads widgets, so it stays on the loop."""
        updates: dict[str, Any] = {}

        # Enum/typed fields keep their isinstance guards (a Select can have a non-str
        # sentinel as its value while the picker is blank).
        if title != self._issue.title:
            updates["title"] = title
        if isinstance(type_val, str) and type_val != field_text(self._issue.issue_type):
            updates["issue_type"] = type_val
        if isinstance(status_val, str) and status_val != field_text(self._issue.status):
            updates["status"] = status_val
        if isinstance(priority_val, int) and priority_val != self._issue.priority:
            updates["priority"] = priority_val

        # Plain "read widget → compare to current → record if changed" fields,
        # table-driven so a new field is one row, not another if-block.
        diffable: list[tuple[str, Any, Any]] = [
            (
                "owner",
                self.query_one("#owner-input", Input).value.strip() or None,
                self._issue.owner,
            ),
            (
                "external_ref",
                self.query_one("#external-ref-input", Input).value.strip() or None,
                self._issue.external_ref,
            ),
            ("parent", self._get_selected_parent(), self._issue.parent),
            (
                "labels",
                parse_labels(self.query_one("#labels-input", Input).value),
                self._issue.labels,
            ),
            ("description", description or None, self._issue.description),
            (
                "notes",
                self.query_one("#notes-input", TextArea).text.strip() or None,
                self._issue.notes,
            ),
            (
                "acceptance",
                self.query_one("#acceptance-input", TextArea).text.strip() or None,
                self._issue.acceptance,
            ),
            (
                "design",
                self.query_one("#design-input", TextArea).text.strip() or None,
                self._issue.design,
            ),
        ]
        updates.update(
            {
                key: new_value
                for key, new_value, current in diffable
                if new_value != current
            },
        )

        manual_val = self.query_one("#manual-input", Checkbox).value
        was_manual = is_manual_issue(self._issue.metadata)
        if manual_val != was_manual:
            from dogcat.models import set_manual_flag

            updates["metadata"] = set_manual_flag(
                self._issue.metadata or {}, manual=manual_val
            )

        return updates

    @work(thread=True, group="dcat-save", exit_on_error=False)
    def _run_create(
        self,
        fields: dict[str, Any],
        new_depends_on: list[str],
        new_blocks: list[str],
        token: int,
    ) -> None:
        """Run a create off the event loop."""
        self._post_outcome(
            token,
            lambda: self._commit_create(fields, new_depends_on, new_blocks),
        )

    @work(thread=True, group="dcat-save", exit_on_error=False)
    def _run_update(
        self,
        issue_id: str,
        updates: dict[str, Any],
        dep_plan: _DepPlan,
        token: int,
    ) -> None:
        """Run an update off the event loop."""
        self._post_outcome(
            token, lambda: self._commit_update(issue_id, updates, dep_plan)
        )

    def _post_outcome(
        self,
        token: int,
        commit: Callable[[], _SaveResult],
    ) -> None:
        """Run *commit* on the worker thread and return its outcome to the panel.

        The blanket except is the backstop for anything the commit helpers do not name:
        without it a bug would leave ``_save_in_flight`` set and prevent the panel from
        saving for the rest of the session.
        """
        try:
            # Serialise with the dashboard's delete and reload workers, which
            # replace or rewrite the same in-memory store.
            with storage_write_lock(self._storage):
                result = commit()
        except Exception as e:
            result = _SaveResult(error=f"Save failed: {type(e).__name__}: {e}")
        result.token = token
        try:
            delivered = self.post_message(self._SaveComplete(result))
        except RuntimeError:
            # NoActiveAppError: detached mid-post, the node cannot find its app.
            delivered = False
        if delivered:
            return
        # The panel was removed while the write ran (a split-pane swap), so
        # its queue is closed. The write is on disk either way: pass the outcome to the
        # app so the list refreshes and the user is notified.
        self._report_outcome_to_app(result)

    def _report_outcome_to_app(self, result: _SaveResult) -> None:
        """Route a save outcome to the app when the panel can no longer receive it."""
        app = self._host_app
        if app is None:
            return
        if result.issue is not None:
            app.post_message(self.Saved(result.issue, stale=True))
        message = result.error or result.warning
        if message:
            app.call_from_thread(app.notify, message, severity="error", markup=False)

    def _commit_create(
        self,
        fields: dict[str, Any],
        new_depends_on: list[str],
        new_blocks: list[str],
    ) -> _SaveResult:
        """Write a new issue and its dependencies. Runs on a worker thread."""
        from dogcat.cli._helpers import get_default_operator

        try:
            issue = self._storage.create_issue(
                **fields, created_by=get_default_operator()
            )
        except (ValueError, RuntimeError, OSError) as e:
            return _SaveResult(error=f"Create failed: {e}")

        # Now that the new issue exists in storage we can validate dep IDs
        # (cycle checks are vacuous — a fresh issue has no graph edges yet).
        errors, plan = self._plan_deps(issue.full_id, new_depends_on, new_blocks)
        if errors:
            return _SaveResult(
                issue=issue,
                warning="Issue created, but dependency error:\n" + "\n".join(errors),
            )
        try:
            self._apply_dep_plan(issue.full_id, plan)
        except _PartialDepCommitError as e:
            return _SaveResult(
                issue=issue, warning=f"Issue created, but {e.describe()}"
            )
        return _SaveResult(issue=issue)

    def _commit_update(
        self,
        issue_id: str,
        updates: dict[str, Any],
        dep_plan: _DepPlan,
    ) -> _SaveResult:
        """Write changed fields and dependencies. Runs on a worker thread.

        The field update is one write and each dependency change another, so
        a failure after the first write is a partial save. That is reported as a warning
        naming what was written, with the saved issue, rather than as "Save failed" over
        changes that are on disk.
        """
        from dogcat.cli._helpers import get_default_operator

        if updates:
            updates = {**updates, "updated_by": get_default_operator()}
        try:
            if "metadata" in updates:
                # The panel's copy of the metadata can be older than the store, so
                # only the manual flag is taken from it.
                from dogcat.models import set_manual_flag

                manual = is_manual_issue(updates["metadata"])
                updated = self._storage.update_with(
                    issue_id,
                    lambda current: UpdateRequest.from_dict(
                        {
                            **updates,
                            "metadata": set_manual_flag(
                                current.metadata or {}, manual=manual
                            ),
                        }
                    ),
                )
            elif updates:
                updated = self._storage.update(
                    issue_id, UpdateRequest.from_dict(updates)
                )
            else:
                updated = self._issue
        except (ValueError, RuntimeError, OSError) as e:
            return _SaveResult(error=f"Save failed: {e}")
        try:
            self._apply_dep_plan(issue_id, dep_plan)
        except _PartialDepCommitError as e:
            saved = "Fields saved" if updates else "Partly saved"
            fresh = self._storage.get(issue_id) or updated
            return _SaveResult(issue=fresh, warning=f"{saved}, but {e.describe()}")
        return _SaveResult(issue=updated)

    @on(_SaveComplete)
    def _on_save_complete(self, event: _SaveComplete) -> None:
        """Apply a worker outcome back on the event loop."""
        result = event.result
        self._save_in_flight = False

        if result.error:
            self.notify(result.error, severity="error", markup=False)
            return
        if result.warning:
            self.notify(result.warning, severity="error", markup=False)
        if result.issue is None:
            return

        if result.token != self._save_token:
            # The panel loaded another issue while the write was running.
            # The write is committed either way: post a stale Saved so the
            # host refreshes its list and reports it, without swapping the
            # newer issue off screen.
            self.post_message(self.Saved(result.issue, stale=True))
            return
        self.post_message(self.Saved(result.issue))
