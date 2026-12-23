"""Confirmation dialogs, and the check that asks before an edit is discarded."""

from __future__ import annotations

from typing import ClassVar

from textual.app import App, ComposeResult, ReturnType
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, Static


class ConfirmScreen(Screen[bool]):
    """Base of the confirmation dialogs: Cancel has the focus, y confirms."""

    BINDINGS: ClassVar = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("y", "confirm", "Confirm", show=False),
        Binding("n", "cancel", "Cancel", show=False),
        # Without this, q fell through to the app's quit binding and closed
        # the whole TUI from a "Cancel"-focused dialog (dogcat-2ag1).
        Binding("q", "cancel", "Cancel", show=False),
    ]

    CSS = """
    ConfirmScreen {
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

    CONFIRM_LABEL: ClassVar[str] = "Confirm"
    CONFIRM_ID: ClassVar[str] = "confirm-ok"

    def compose_message(self) -> ComposeResult:
        """Yield the widgets above the buttons."""
        raise NotImplementedError

    def compose(self) -> ComposeResult:
        """Build the confirmation dialog."""
        with Vertical(id="confirm-dialog"):
            yield from self.compose_message()
            with Horizontal(id="confirm-buttons"):
                yield Button("Cancel", id="confirm-cancel", variant="default")
                yield Button(self.CONFIRM_LABEL, id=self.CONFIRM_ID, variant="error")

    def on_mount(self) -> None:
        """Focus the safe (Cancel) button by default."""
        self.query_one("#confirm-cancel", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button clicks."""
        self.dismiss(event.button.id == self.CONFIRM_ID)

    def action_confirm(self) -> None:
        """Confirm (y key)."""
        self.dismiss(True)

    def action_cancel(self) -> None:
        """Close the dialog without confirming."""
        self.dismiss(False)


class ConfirmDiscardScreen(ConfirmScreen):
    """Confirmation dialog for quitting during an edit."""

    CONFIRM_LABEL = "Discard and quit"
    CONFIRM_ID = "confirm-discard"

    def compose_message(self) -> ComposeResult:
        """Ask whether to drop the open edit."""
        yield Static("Discard unsaved changes and quit?")


class ConfirmQuitApp(App[ReturnType]):
    """App that asks before it quits during an edit (dogcat-63l8, dogcat-ob2m)."""

    def _is_panel_editing(self) -> bool:
        """Check whether an editor screen has an open edit."""
        from dogcat.tui.editor import IssueEditorScreen

        return any(
            isinstance(screen, IssueEditorScreen) and screen.is_editing
            for screen in self.screen_stack
        )

    def _is_save_running(self) -> bool:
        """Check whether the open edit is being written to the store."""
        from dogcat.tui.detail_panel import IssueDetailPanel

        return any(
            panel.is_saving
            for screen in self.screen_stack
            for panel in screen.query(IssueDetailPanel)
        )

    async def action_quit(self) -> None:
        """Quit, or ask first when an edit is open (q and ctrl+q)."""
        self._quit_or_confirm()

    def _quit_or_confirm(self) -> None:
        """Exit, unless an open edit needs the user's answer first."""
        if any(isinstance(s, ConfirmDiscardScreen) for s in self.screen_stack):
            # ctrl+q is a priority binding, so it also runs while the dialog is open.
            return
        if not self._is_panel_editing():
            self.exit()
            return
        if self._is_save_running():
            # A started write cannot be recalled, so there is nothing to discard.
            self.notify("Save in progress", severity="warning")
            return
        self.push_screen(ConfirmDiscardScreen(), callback=self._on_discard_answered)

    def _on_discard_answered(self, confirmed: bool | None) -> None:
        """Quit when the user chose to discard the edit."""
        if confirmed:
            self.exit()
