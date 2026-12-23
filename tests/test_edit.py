"""Tests for the Textual-based issue editor."""

from __future__ import annotations

from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from rich.text import Text
from textual.widgets import (
    Button,
    Collapsible,
    Input,
    OptionList,
    Select,
    Static,
    TextArea,
)
from tui_test_helpers import wait_for_workers

from dogcat.models import Issue, Status
from dogcat.tui.confirm import ConfirmDiscardScreen
from dogcat.tui.detail_panel import IssueDetailPanel
from dogcat.tui.editor import IssueEditorApp
from dogcat.tui.picker import IssuePickerApp
from dogcat.tui.shared import make_issue_label


def _make_issue(**kwargs: object) -> Issue:
    """Create a test issue with sensible defaults."""
    defaults: dict[str, Any] = {
        "id": "test",
        "title": "Test issue",
        "namespace": "dc",
    }
    defaults.update(kwargs)
    return Issue(**defaults)  # type: ignore[arg-type]


def _make_storage() -> MagicMock:
    """Create a mock storage backend.

    Bound to the real :class:`JSONLStorage` interface via
    ``spec=JSONLStorage`` so MagicMock raises ``AttributeError`` if a
    test references a method that the real class does not have. Without
    the spec, a refactor that renames or removes a method would let the
    editor tests continue to pass against the now-fictional API.
    (dogcat-wgjf)

    ``create_issue`` mirrors the real factory shape: it builds an Issue
    from the keyword arguments (with a synthetic id) and records the
    constructed issue on ``create.call_args`` so existing test assertions
    keep working after the TUI moved to ``storage.create_issue``.
    """
    from dogcat.storage import JSONLStorage

    storage = MagicMock(spec=JSONLStorage)
    storage.get.return_value = None
    storage.get_issue_ids.return_value = set()

    def _create_issue(**kwargs: Any) -> Issue:
        issue = Issue(id="abcd", **kwargs)
        storage.create(issue)
        return issue

    storage.create_issue.side_effect = _create_issue
    return storage


class TestCollapsibleFields:
    """Test collapsible notes, acceptance, and design fields."""

    @pytest.mark.asyncio
    async def test_collapsible_sections_exist(self) -> None:
        """All three collapsible sections are rendered."""
        issue = _make_issue()
        app = IssueEditorApp(issue, _make_storage())

        async with app.run_test() as _pilot:
            collapsibles = app.query(Collapsible)
            titles = [c.title for c in collapsibles]
            assert "Notes" in titles
            assert "Acceptance Criteria" in titles
            assert "Design" in titles

    @pytest.mark.asyncio
    async def test_empty_fields_collapsed(self) -> None:
        """Collapsible sections are collapsed when the field is empty."""
        issue = _make_issue(notes=None, acceptance=None, design=None)
        app = IssueEditorApp(issue, _make_storage())

        async with app.run_test() as _pilot:
            for collapsible in app.query(Collapsible):
                assert collapsible.collapsed is True

    @pytest.mark.asyncio
    async def test_populated_fields_expanded(self) -> None:
        """Collapsible sections are expanded when the field has content."""
        issue = _make_issue(
            notes="some notes",
            acceptance="some criteria",
            design="some design",
        )
        app = IssueEditorApp(issue, _make_storage())

        async with app.run_test() as _pilot:
            for collapsible in app.query(Collapsible):
                assert collapsible.collapsed is False

    @pytest.mark.asyncio
    async def test_textareas_contain_field_values(self) -> None:
        """TextAreas within collapsibles contain the issue field values."""
        issue = _make_issue(
            notes="my notes",
            acceptance="my criteria",
            design="my design",
        )
        app = IssueEditorApp(issue, _make_storage())

        async with app.run_test() as _pilot:
            assert app.query_one("#notes-input", TextArea).text == "my notes"
            assert app.query_one("#acceptance-input", TextArea).text == "my criteria"
            assert app.query_one("#design-input", TextArea).text == "my design"

    @pytest.mark.asyncio
    async def test_save_includes_new_fields(self) -> None:
        """Saving captures changes to notes, acceptance, and design."""
        issue = _make_issue(notes=None, acceptance=None, design=None)
        storage = _make_storage()
        updated_issue = _make_issue(
            notes="new notes",
            acceptance="new criteria",
            design="new design",
        )
        storage.update.return_value = updated_issue
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            # Set values in the collapsible textareas
            notes_ta = app.query_one("#notes-input", TextArea)
            notes_ta.load_text("new notes")

            acceptance_ta = app.query_one("#acceptance-input", TextArea)
            acceptance_ta.load_text("new criteria")

            design_ta = app.query_one("#design-input", TextArea)
            design_ta.load_text("new design")

            # Trigger save
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_called_once()
        updates = storage.update.call_args[0][1].to_dict()
        assert updates["notes"] == "new notes"
        assert updates["acceptance"] == "new criteria"
        assert updates["design"] == "new design"

    @pytest.mark.asyncio
    async def test_save_skips_unchanged_fields(self) -> None:
        """Unchanged collapsible fields are not included in updates."""
        issue = _make_issue(notes="existing", acceptance=None, design=None)
        storage = _make_storage()
        storage.update.return_value = _make_issue(title="Changed title")
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            # Only change the title
            from textual.widgets import Input

            title_input = app.query_one("#title-input", Input)
            title_input.value = "Changed title"

            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_called_once()
        updates = storage.update.call_args[0][1].to_dict()
        assert "notes" not in updates
        assert "acceptance" not in updates
        assert "design" not in updates

    @pytest.mark.asyncio
    async def test_mixed_collapsed_state(self) -> None:
        """Only sections with content are expanded."""
        issue = _make_issue(notes="has notes", acceptance=None, design="has design")
        app = IssueEditorApp(issue, _make_storage())

        async with app.run_test() as _pilot:
            collapsibles = {c.title: c for c in app.query(Collapsible)}
            assert collapsibles["Notes"].collapsed is False
            assert collapsibles["Acceptance Criteria"].collapsed is True
            assert collapsibles["Design"].collapsed is False


class TestExternalRefField:
    """Test external reference field in the edit form."""

    @pytest.mark.asyncio
    async def test_external_ref_field_exists(self) -> None:
        """External ref input is rendered in the info row."""
        issue = _make_issue()
        app = IssueEditorApp(issue, _make_storage())

        async with app.run_test() as _pilot:
            ref_input = app.query_one("#external-ref-input", Input)
            assert ref_input.value == ""

    @pytest.mark.asyncio
    async def test_external_ref_displays_value(self) -> None:
        """External ref input shows existing value."""
        issue = _make_issue(external_ref="JIRA-123")
        app = IssueEditorApp(issue, _make_storage())

        async with app.run_test() as _pilot:
            ref_input = app.query_one("#external-ref-input", Input)
            assert ref_input.value == "JIRA-123"

    @pytest.mark.asyncio
    async def test_save_includes_external_ref(self) -> None:
        """Saving captures changes to external_ref."""
        issue = _make_issue(external_ref=None)
        storage = _make_storage()
        storage.update.return_value = _make_issue(external_ref="https://example.com")
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            ref_input = app.query_one("#external-ref-input", Input)
            ref_input.value = "https://example.com"
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_called_once()
        updates = storage.update.call_args[0][1].to_dict()
        assert updates["external_ref"] == "https://example.com"

    @pytest.mark.asyncio
    async def test_save_skips_unchanged_external_ref(self) -> None:
        """Unchanged external_ref is not included in updates."""
        issue = _make_issue(external_ref="JIRA-123")
        storage = _make_storage()
        storage.update.return_value = _make_issue(title="New title")
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            title_input = app.query_one("#title-input", Input)
            title_input.value = "New title"
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_called_once()
        updates = storage.update.call_args[0][1].to_dict()
        assert "external_ref" not in updates


class TestCreateMode:
    """Test IssueEditorApp in create mode."""

    @pytest.mark.asyncio
    async def test_shows_new_issue_label(self) -> None:
        """Create mode shows 'New Issue' instead of issue ID."""
        issue = _make_issue(id="", title="")
        app = IssueEditorApp(issue, _make_storage(), create_mode=True, namespace="dc")

        async with app.run_test() as _pilot:
            id_display = app.query_one("#id-display", Static)
            assert str(id_display.render()) == "New Issue"

    @pytest.mark.asyncio
    async def test_create_mode_calls_storage_create(self) -> None:
        """Save in create mode calls storage.create() instead of update()."""
        issue = _make_issue(id="", title="")
        storage = _make_storage()
        storage.get_issue_ids.return_value = set()
        app = IssueEditorApp(issue, storage, create_mode=True, namespace="dc")

        async with app.run_test() as pilot:
            app.query_one("#title-input", Input).value = "My new issue"
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.create.assert_called_once()
        created = storage.create.call_args[0][0]
        assert created.title == "My new issue"
        assert created.id != ""

    @pytest.mark.asyncio
    async def test_create_mode_requires_title(self) -> None:
        """Create mode rejects empty title."""
        issue = _make_issue(id="", title="")
        storage = _make_storage()
        app = IssueEditorApp(issue, storage, create_mode=True, namespace="dc")

        async with app.run_test() as pilot:
            # Leave title empty, try to save
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.create.assert_not_called()

    @pytest.mark.asyncio
    async def test_cancel_returns_none(self) -> None:
        """Cancelling in create mode does not create an issue."""
        issue = _make_issue(id="", title="")
        storage = _make_storage()
        app = IssueEditorApp(issue, storage, create_mode=True, namespace="dc")

        async with app.run_test() as pilot:
            await pilot.press("escape")

        storage.create.assert_not_called()
        assert app.saved is False

    @pytest.mark.asyncio
    async def test_create_captures_all_fields(self) -> None:
        """All form fields are included when creating an issue."""
        issue = _make_issue(id="", title="")
        storage = _make_storage()
        storage.get_issue_ids.return_value = set()
        app = IssueEditorApp(issue, storage, create_mode=True, namespace="dc")

        async with app.run_test() as pilot:
            app.query_one("#title-input", Input).value = "Full issue"
            app.query_one("#owner-input", Input).value = "alice@example.com"
            app.query_one("#external-ref-input", Input).value = "JIRA-999"
            app.query_one("#description-input", TextArea).load_text("A description")
            app.query_one("#notes-input", TextArea).load_text("Some notes")
            app.query_one("#acceptance-input", TextArea).load_text("Criteria here")
            app.query_one("#design-input", TextArea).load_text("Design doc")
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        created = storage.create.call_args[0][0]
        assert created.title == "Full issue"
        assert created.owner == "alice@example.com"
        assert created.external_ref == "JIRA-999"
        assert created.description == "A description"
        assert created.notes == "Some notes"
        assert created.acceptance == "Criteria here"
        assert created.design == "Design doc"

    @pytest.mark.asyncio
    async def test_create_uses_correct_defaults(self) -> None:
        """New issue gets correct default status, priority, and type."""
        issue = _make_issue(id="", title="")
        storage = _make_storage()
        storage.get_issue_ids.return_value = set()
        app = IssueEditorApp(issue, storage, create_mode=True, namespace="dc")

        async with app.run_test() as pilot:
            app.query_one("#title-input", Input).value = "Default test"
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        created = storage.create.call_args[0][0]
        assert created.status.value == "open"
        assert created.priority == 2
        assert created.issue_type.value == "task"

    @pytest.mark.asyncio
    async def test_create_uses_namespace(self) -> None:
        """Created issue uses the provided namespace."""
        issue = _make_issue(id="", title="", namespace="myns")
        storage = _make_storage()
        storage.get_issue_ids.return_value = set()
        app = IssueEditorApp(issue, storage, create_mode=True, namespace="myns")

        async with app.run_test() as pilot:
            app.query_one("#title-input", Input).value = "Namespace test"
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        created = storage.create.call_args[0][0]
        assert created.namespace == "myns"

    @pytest.mark.asyncio
    async def test_create_does_not_call_update(self) -> None:
        """Create mode never calls storage.update()."""
        issue = _make_issue(id="", title="")
        storage = _make_storage()
        storage.get_issue_ids.return_value = set()
        app = IssueEditorApp(issue, storage, create_mode=True, namespace="dc")

        async with app.run_test() as pilot:
            app.query_one("#title-input", Input).value = "No update"
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_not_called()
        storage.create.assert_called_once()


class TestCreateModeShorthands:
    """Test IssueEditorApp in create mode with pre-filled shorthands."""

    @pytest.mark.asyncio
    async def test_prefilled_title(self) -> None:
        """Pre-filled title appears in the title input."""
        issue = _make_issue(id="", title="My bug report")
        app = IssueEditorApp(issue, _make_storage(), create_mode=True, namespace="dc")

        async with app.run_test() as _pilot:
            title_input = app.query_one("#title-input", Input)
            assert title_input.value == "My bug report"

    @pytest.mark.asyncio
    async def test_prefilled_priority(self) -> None:
        """Pre-filled priority is selected in the dropdown."""
        issue = _make_issue(id="", title="", priority=0)
        app = IssueEditorApp(issue, _make_storage(), create_mode=True, namespace="dc")

        async with app.run_test() as _pilot:
            priority_select = cast(
                "Select[int]",
                app.query_one("#priority-input", Select),
            )
            assert priority_select.value == 0

    @pytest.mark.asyncio
    async def test_prefilled_type(self) -> None:
        """Pre-filled issue type is selected in the dropdown."""
        from dogcat.models import IssueType

        issue = _make_issue(id="", title="", issue_type=IssueType.BUG)
        app = IssueEditorApp(issue, _make_storage(), create_mode=True, namespace="dc")

        async with app.run_test() as _pilot:
            type_select = cast("Select[str]", app.query_one("#type-input", Select))
            assert type_select.value == "bug"

    @pytest.mark.asyncio
    async def test_prefilled_all_shorthands_saved(self) -> None:
        """Pre-filled title, priority, and type are persisted on save."""
        from dogcat.models import IssueType

        issue = _make_issue(
            id="",
            title="Critical crash",
            priority=1,
            issue_type=IssueType.BUG,
        )
        storage = _make_storage()
        storage.get_issue_ids.return_value = set()
        app = IssueEditorApp(issue, storage, create_mode=True, namespace="dc")

        async with app.run_test() as pilot:
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.create.assert_called_once()
        created = storage.create.call_args[0][0]
        assert created.title == "Critical crash"
        assert created.priority == 1
        assert created.issue_type == IssueType.BUG


class TestParentPicker:
    """Test interactive parent issue picker."""

    def _make_storage_with_issues(self) -> MagicMock:
        """Create mock storage with a set of issues for parent selection."""
        storage = _make_storage()
        parent_issue = _make_issue(id="par1", title="Parent issue")
        other_issue = _make_issue(id="oth1", title="Other issue")
        child_issue = _make_issue(id="ch1", title="Child issue", parent="dc-test")
        storage.list.return_value = [
            _make_issue(id="test", title="Current issue"),
            parent_issue,
            other_issue,
            child_issue,
        ]
        storage.get_children.return_value = [child_issue]
        return storage

    @pytest.mark.asyncio
    async def test_parent_field_renders(self) -> None:
        """Parent button is rendered in the form."""
        issue = _make_issue()
        storage = _make_storage()
        storage.list.return_value = []
        storage.get_children.return_value = []
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as _pilot:
            parent_btn = app.query_one("#parent-input", Button)
            assert parent_btn is not None

    @pytest.mark.asyncio
    async def test_parent_shows_current_value(self) -> None:
        """Parent button shows the current parent issue."""
        issue = _make_issue(parent="dc-par1")
        storage = _make_storage()
        parent_issue = _make_issue(id="par1", title="Parent issue")
        storage.list.return_value = [parent_issue]
        # The detail panel calls storage.get(parent) on mount to detect a
        # tombstoned/missing parent (dogcat-4g9i). Make it find the parent.
        storage.get.return_value = parent_issue
        storage.get_children.return_value = []
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as _pilot:
            parent_btn = app.query_one("#parent-input", Button)
            assert str(parent_btn.label) == "dc-par1"

    @pytest.mark.asyncio
    async def test_parent_placeholder_when_no_parent(self) -> None:
        """Parent button shows placeholder when issue has no parent."""
        issue = _make_issue(parent=None)
        storage = _make_storage()
        storage.list.return_value = []
        storage.get_children.return_value = []
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as _pilot:
            parent_btn = app.query_one("#parent-input", Button)
            assert str(parent_btn.label) == "No parent"

    @pytest.mark.asyncio
    async def test_excludes_self_from_options(self) -> None:
        """Current issue is excluded from parent options."""
        issue = _make_issue(id="test", title="Current")
        storage = self._make_storage_with_issues()
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as _pilot:
            panel = app.query_one("#editor-panel", IssueDetailPanel)
            options = panel._get_parent_options()
            option_ids = [opt[1] for opt in options]
            assert "dc-test" not in option_ids
            assert "dc-par1" in option_ids
            assert "dc-oth1" in option_ids

    @pytest.mark.asyncio
    async def test_excludes_descendants_from_options(self) -> None:
        """Descendants of current issue are excluded from parent options."""
        issue = _make_issue(id="test", title="Current")
        storage = self._make_storage_with_issues()
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as _pilot:
            panel = app.query_one("#editor-panel", IssueDetailPanel)
            options = panel._get_parent_options()
            option_ids = [opt[1] for opt in options]
            assert "dc-ch1" not in option_ids

    @pytest.mark.asyncio
    async def test_save_captures_parent_change(self) -> None:
        """Changing the parent is captured on save."""
        issue = _make_issue(parent=None)
        storage = _make_storage()
        storage.list.return_value = [_make_issue(id="par1", title="New parent")]
        storage.get_children.return_value = []
        storage.update.return_value = _make_issue(parent="dc-par1")
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            # Simulate picker result by calling the callback directly
            panel = app.query_one("#editor-panel", IssueDetailPanel)
            panel._on_parent_picked("dc-par1")
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_called_once()
        updates = storage.update.call_args[0][1].to_dict()
        assert updates["parent"] == "dc-par1"

    @pytest.mark.asyncio
    async def test_save_clears_parent(self) -> None:
        """Clearing the parent sets it to None on save."""
        issue = _make_issue(parent="dc-par1")
        storage = _make_storage()
        storage.list.return_value = [_make_issue(id="par1", title="Parent")]
        storage.get_children.return_value = []
        storage.update.return_value = _make_issue(parent=None)
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            # Simulate picker clearing parent (empty string)
            panel = app.query_one("#editor-panel", IssueDetailPanel)
            panel._on_parent_picked("")
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_called_once()
        updates = storage.update.call_args[0][1].to_dict()
        assert updates["parent"] is None

    @pytest.mark.asyncio
    async def test_excludes_closed_issues_from_options(self) -> None:
        """Closed issues are excluded from parent options."""
        issue = _make_issue(id="test", title="Current")
        storage = _make_storage()
        open_issue = _make_issue(id="open1", title="Open issue")
        closed_issue = _make_issue(
            id="closed1", title="Closed issue", status=Status.CLOSED
        )
        storage.list.return_value = [issue, open_issue, closed_issue]
        storage.get_children.side_effect = lambda _id: []  # type: ignore[misc]
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as _pilot:
            panel = app.query_one("#editor-panel", IssueDetailPanel)
            options = panel._get_parent_options()
            option_ids = [opt[1] for opt in options]
            assert "dc-open1" in option_ids
            assert "dc-closed1" not in option_ids

    @pytest.mark.asyncio
    async def test_keeps_closed_with_open_children(self) -> None:
        """Closed issues with open children are kept in parent options."""
        issue = _make_issue(id="test", title="Current")
        storage = _make_storage()
        closed_parent = _make_issue(
            id="closed1", title="Closed parent", status=Status.CLOSED
        )
        open_child = _make_issue(id="child1", title="Open child", parent="dc-closed1")
        storage.list.return_value = [issue, closed_parent, open_child]

        def _get_children(_id: str) -> list[Issue]:
            return [open_child] if _id == "dc-closed1" else []

        storage.get_children.side_effect = _get_children
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as _pilot:
            panel = app.query_one("#editor-panel", IssueDetailPanel)
            options = panel._get_parent_options()
            option_ids = [opt[1] for opt in options]
            assert "dc-closed1" in option_ids

    @pytest.mark.asyncio
    async def test_unchanged_parent_not_in_updates(self) -> None:
        """Unchanged parent is not included in updates."""
        issue = _make_issue(parent="dc-par1")
        storage = _make_storage()
        storage.list.return_value = [_make_issue(id="par1", title="Parent")]
        storage.get_children.return_value = []
        storage.update.return_value = _make_issue(title="New title")
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            app.query_one("#title-input", Input).value = "New title"
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_called_once()
        updates = storage.update.call_args[0][1].to_dict()
        assert "parent" not in updates


class TestMakeIssueLabel:
    """Test make_issue_label includes labels and manual flag."""

    def test_labels_shown(self) -> None:
        """Labels appear in the picker label text."""
        issue = _make_issue(labels=["ui", "ux"])
        text = make_issue_label(issue)
        assert "[ui, ux]" in text.plain

    def test_no_labels_when_empty(self) -> None:
        """No label bracket when issue has no labels."""
        issue = _make_issue(labels=[])
        text = make_issue_label(issue)
        assert "[ui" not in text.plain

    def test_manual_flag_shown(self) -> None:
        """Manual flag appears when metadata.manual is set."""
        issue = _make_issue(metadata={"manual": True})
        text = make_issue_label(issue)
        assert "[manual]" in text.plain

    def test_no_manual_flag_by_default(self) -> None:
        """No manual flag when metadata has no manual key."""
        issue = _make_issue()
        text = make_issue_label(issue)
        assert "[manual]" not in text.plain


def _make_picker_issues() -> list[tuple[Text, str]]:
    """Create test issue labels for the picker."""
    issues: list[tuple[Text, str]] = []
    for id_, type_, title in [
        ("dc-abc1", "bug", "Fix login crash"),
        ("dc-def2", "feature", "Add dark mode"),
        ("dc-ghi3", "task", "Update docs"),
    ]:
        label = Text()
        label.append(f"[{type_}] ", style="white")
        label.append(f"{id_} {title}")
        issues.append((label, id_))
    return issues


class TestIssuePicker:
    """Test the Textual issue picker."""

    @pytest.mark.asyncio
    async def test_picker_renders_issues(self) -> None:
        """Picker shows all issues in the option list."""
        issues = _make_picker_issues()
        app = IssuePickerApp(issues)

        async with app.run_test() as _pilot:
            option_list = app.query_one("#picker-list", OptionList)
            assert option_list.option_count == 3

    @pytest.mark.asyncio
    async def test_picker_cancel_returns_none(self) -> None:
        """Pressing escape returns None."""
        issues = _make_picker_issues()
        app = IssuePickerApp(issues)

        async with app.run_test() as pilot:
            await pilot.press("escape")

        assert app.selected_id is None

    @pytest.mark.asyncio
    async def test_picker_filter_narrows_options(self) -> None:
        """Typing in the search input filters the option list."""
        issues = _make_picker_issues()
        app = IssuePickerApp(issues)

        async with app.run_test() as pilot:
            search = app.query_one("#picker-search", Input)
            search.value = "login"
            await pilot.pause()

            option_list = app.query_one("#picker-list", OptionList)
            assert option_list.option_count == 1

    @pytest.mark.asyncio
    async def test_picker_filter_by_id(self) -> None:
        """Filtering by issue ID works."""
        issues = _make_picker_issues()
        app = IssuePickerApp(issues)

        async with app.run_test() as pilot:
            search = app.query_one("#picker-search", Input)
            search.value = "def2"
            await pilot.pause()

            option_list = app.query_one("#picker-list", OptionList)
            assert option_list.option_count == 1

    @pytest.mark.asyncio
    async def test_picker_empty_filter_shows_all(self) -> None:
        """Clearing the filter shows all issues again."""
        issues = _make_picker_issues()
        app = IssuePickerApp(issues)

        async with app.run_test() as pilot:
            search = app.query_one("#picker-search", Input)
            search.value = "login"
            await pilot.pause()
            search.value = ""
            await pilot.pause()

            option_list = app.query_one("#picker-list", OptionList)
            assert option_list.option_count == 3


class TestButtonHandlers:
    """Test button press handlers."""

    @pytest.mark.asyncio
    async def test_cancel_button_exits(self) -> None:
        """Clicking cancel button exits without saving."""
        issue = _make_issue()
        storage = _make_storage()
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            await pilot.click("#cancel-btn")

        assert app.saved is False
        storage.update.assert_not_called()

    @pytest.mark.asyncio
    async def test_save_button_saves(self) -> None:
        """Clicking save button triggers save."""
        issue = _make_issue()
        storage = _make_storage()
        storage.update.return_value = _make_issue(title="Changed")
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            app.query_one("#title-input", Input).value = "Changed"
            await pilot.click("#save-btn")

        storage.update.assert_called_once()


class TestManualCheckboxToggle:
    """Test manual checkbox behavior in edit form."""

    @pytest.mark.asyncio
    async def test_manual_toggle_on(self) -> None:
        """Toggling manual checkbox on includes metadata update."""
        issue = _make_issue(metadata={})
        storage = _make_storage()
        storage.update_with.return_value = _make_issue(metadata={"manual": True})
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            from textual.widgets import Checkbox

            checkbox = app.query_one("#manual-input", Checkbox)
            checkbox.value = True
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update_with.assert_called_once()
        updates = storage.update_with.call_args[0][1](issue).to_dict()
        assert "metadata" in updates
        assert updates["metadata"]["manual"] is True

    @pytest.mark.asyncio
    async def test_manual_toggle_off(self) -> None:
        """Toggling manual checkbox off removes manual from metadata."""
        issue = _make_issue(metadata={"manual": True})
        storage = _make_storage()
        storage.update_with.return_value = _make_issue(metadata={})
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            from textual.widgets import Checkbox

            checkbox = app.query_one("#manual-input", Checkbox)
            checkbox.value = False
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update_with.assert_called_once()
        updates = storage.update_with.call_args[0][1](issue).to_dict()
        assert "metadata" in updates
        assert "manual" not in updates["metadata"]


class TestNoChangesToSave:
    """Test saving when no changes were made."""

    @pytest.mark.asyncio
    async def test_no_changes_exits_without_update(self) -> None:
        """Saving with no changes exits without calling update."""
        issue = _make_issue()
        storage = _make_storage()
        storage.list.return_value = []
        storage.get_children.return_value = []
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            # Don't change anything, just save
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_not_called()
        assert app.saved is False


class TestCreateModeStorageException:
    """Test that create mode handles storage exceptions."""

    @pytest.mark.asyncio
    async def test_create_exception_shows_notification(self) -> None:
        """Storage.create exception is handled gracefully."""
        issue = _make_issue(id="", title="")
        storage = _make_storage()
        storage.get_issue_ids.return_value = set()
        storage.create.side_effect = RuntimeError("DB error")
        app = IssueEditorApp(issue, storage, create_mode=True, namespace="dc")

        async with app.run_test() as pilot:
            app.query_one("#title-input", Input).value = "Will fail"
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        # create was called but raised
        storage.create.assert_called_once()
        # Should not mark as saved
        assert app.saved is False


class TestUpdateModeStorageException:
    """Test that update mode handles storage exceptions."""

    @pytest.mark.asyncio
    async def test_update_exception_shows_notification(self) -> None:
        """Storage.update exception is handled gracefully."""
        issue = _make_issue()
        storage = _make_storage()
        storage.list.return_value = []
        storage.get_children.return_value = []
        storage.update.side_effect = RuntimeError("DB error")
        app = IssueEditorApp(issue, storage)

        async with app.run_test() as pilot:
            app.query_one("#title-input", Input).value = "Changed title"
            await pilot.press("ctrl+s")
            # The save runs on a worker thread (dogcat-46i8).
            await wait_for_workers(app)

        storage.update.assert_called_once()
        assert app.saved is False


class TestQuitDuringEdit:
    """``dcat edit`` and ``dcat new`` ask before they discard an edit (dogcat-ob2m)."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("create_mode", [False, True])
    @pytest.mark.parametrize("key", ["q", "escape", "ctrl+q"])
    @pytest.mark.parametrize("answer", ["y", "n"])
    async def test_quit_asks_first(
        self, create_mode: bool, key: str, answer: str
    ) -> None:
        """Answering y quits without saving, and n returns to the edit."""
        storage = _make_storage()
        app = IssueEditorApp(_make_issue(), storage, create_mode=create_mode)

        async with app.run_test() as pilot:
            await pilot.pause()
            title = app.query_one("#title-input", Input)
            title.value = "UNSAVED"
            if key == "q":
                # A focused text field inserts q, so press it from a button.
                app.query_one("#cancel-btn", Button).focus()
            else:
                title.focus()
            await pilot.pause()

            await pilot.press(key)
            await pilot.pause()
            assert isinstance(app.screen, ConfirmDiscardScreen)

            await pilot.press(answer)
            await pilot.pause()
            assert app._exit is (answer == "y")  # pyright: ignore[reportPrivateUsage]
            if answer == "n":
                assert app.query_one("#title-input", Input) is title
                assert title.value == "UNSAVED"

        assert app.result_issue is None
        storage.update.assert_not_called()
        storage.create.assert_not_called()

    @pytest.mark.asyncio
    async def test_q_in_a_text_field_is_typed(self) -> None:
        """A focused text field inserts q, and no dialog opens."""
        app = IssueEditorApp(_make_issue(title=""), _make_storage(), create_mode=True)

        async with app.run_test() as pilot:
            title = app.query_one("#title-input", Input)
            title.focus()
            await pilot.press("q")
            await pilot.pause()
            assert title.value == "q"
            assert not isinstance(app.screen, ConfirmDiscardScreen)

    @pytest.mark.asyncio
    async def test_second_ctrl_q_does_not_open_a_second_dialog(self) -> None:
        """Pressing ctrl+q with the dialog open leaves one dialog."""
        app = IssueEditorApp(_make_issue(), _make_storage())

        async with app.run_test() as pilot:
            await pilot.pause()
            await pilot.press("ctrl+q", "ctrl+q")
            await pilot.pause()
            dialogs = [
                s for s in app.screen_stack if isinstance(s, ConfirmDiscardScreen)
            ]
            assert len(dialogs) == 1
            assert not app._exit  # pyright: ignore[reportPrivateUsage]
