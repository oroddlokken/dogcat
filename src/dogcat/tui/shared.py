"""Shared design system for dogcat TUI components."""

from __future__ import annotations

import contextlib
import threading
import weakref
from enum import Enum
from typing import TYPE_CHECKING, Any, cast

from rich.text import Text
from textual.css.query import NoMatches
from textual.widgets import Select

from dogcat.constants import PRIORITY_COLORS, STATUS_COLORS, TYPE_COLORS
from dogcat.models import is_manual_issue
from dogcat.status_display import resolve_status_glyph

if TYPE_CHECKING:
    from dogcat.models import Issue

SHARED_CSS = """
#title-bar {
    height: auto;
    max-height: 3;
    padding: 0 2;
    margin: 1 0;
}

#id-display {
    width: auto;
    min-width: 12;
    padding: 0 2;
    content-align: left middle;
    height: 3;
    color: $text-muted;
}

.field-label {
    margin-top: 1;
    color: $text-muted;
}

.field-row {
    height: auto;
    max-height: 5;
    margin-bottom: 1;
}

.field-row > Select {
    width: 1fr;
}

.info-row {
    height: auto;
    max-height: 5;
}

.info-row > Input {
    width: 1fr;
}

.info-row > Select {
    width: 1fr;
}

.deps-row {
    height: auto;
    max-height: 5;
    margin-top: 1;
}

.deps-row > Input {
    width: 1fr;
}

.deps-row > Select {
    width: 1fr;
}

.collapsible-textarea {
    height: auto;
    min-height: 5;
    max-height: 8;
}
"""


def make_issue_label(
    issue: Issue,
    blocked_ids: set[str] | None = None,
) -> Text:
    """Build a Rich Text label for an issue.

    Matches the CLI ``dcat list`` format:
    ``symbol [priority] id: title [type] [labels] [manual]``
    """
    type_text = field_text(issue.issue_type)
    type_color = TYPE_COLORS.get(type_text, "white")
    # The model says int, but a malformed record can contain a value of any type.
    priority = cast("object", issue.priority)
    priority_color = (
        PRIORITY_COLORS.get(priority, "white") if isinstance(priority, int) else "white"
    )

    # Shared symbol rule (blocked override, exempting advanced statuses). A status this
    # reader cannot model must not stop the whole row from rendering.
    try:
        status_emoji, color_key = resolve_status_glyph(issue, blocked_ids)
    except (AttributeError, KeyError, TypeError):
        status_emoji, color_key = "?", field_text(issue.status)
    status_color = STATUS_COLORS.get(color_key, "white")

    label = Text()
    label.append(f"{status_emoji} ", style=f"bold {status_color}")
    label.append(f"[{issue.priority}]", style=f"bold {priority_color}")
    label.append(f" {issue.full_id}: {issue.title}")
    label.append(f" [{type_text}]", style=type_color)
    if issue.labels:
        label.append(f" [{', '.join(issue.labels)}]", style="cyan")
    if is_manual_issue(issue.metadata):
        label.append(" [manual]", style="yellow")
    return label


class MountSafeSelect(Select[Any]):
    """Select that tolerates losing its children while Mount is in flight.

    `Select._on_mount` pushes the constructor's `value` through
    `SelectCurrent.update`, which queries `#label`. Textual guards the
    `SelectCurrent` lookup one level up but not that query or the
    `SelectOverlay` lookup beside it, so a panel swap that removes the
    subtree mid-mount raises NoMatches into the app (dogcat-5obm).
    """

    def _watch_value(self, value: Any) -> None:
        try:
            super()._watch_value(value)
        except NoMatches:
            self._value = value
            if self.is_mounted:
                # The children may be mid-compose rather than gone; retry so a
                # surviving select still shows its label.
                self.call_after_refresh(self._reapply_value, value)

    def _reapply_value(self, value: Any) -> None:
        """Re-run the value watcher once the DOM has settled."""
        with contextlib.suppress(NoMatches):
            super()._watch_value(value)


def field_text(value: object) -> str:
    """Render an enum-or-raw field value as the string a user should see.

    A record written by a newer dcat can have a status or type this reader does not
    model. Depending on the loader that arrives as the ``UNKNOWN`` sentinel or as the
    raw string, and the TUI shows either instead of crashing on ``.value``
    (dogcat-6912).
    """
    if isinstance(value, Enum):
        return str(value.value)
    return str(value)


def priority_sort_key(priority: object) -> tuple[int, int, str]:
    """Sort key that orders int priorities first and never compares types.

    ``sorted`` raises ``TypeError`` comparing an int with a str, so a single
    record with a non-int priority used to crash startup (dogcat-6912).
    """
    if isinstance(priority, int) and not isinstance(priority, bool):
        return (0, priority, "")
    return (1, 0, str(priority))


def select_options_with_current(
    options: list[tuple[str, Any]],
    current: object,
) -> tuple[list[tuple[str, Any]], Any]:
    """Return ``(options, value)`` for a Select that must show *current*.

    ``Select`` raises when its value is not among its options, so an unknown
    status/type or an out-of-range priority crashed the detail panel. The raw value is
    appended as an extra, clearly marked option instead; saving without touching the
    field leaves it untouched because the diff finds no change (dogcat-6912).
    """
    value: Any = current.value if isinstance(current, Enum) else current
    known = [opt_value for _label, opt_value in options]
    try:
        if value in known:
            return list(options), value
    except TypeError:
        pass
    try:
        hash(value)
    except TypeError:
        value = str(value)
    return [*options, (f"{value} (unrecognised)", value)], value


_STORAGE_LOCKS: weakref.WeakKeyDictionary[object, threading.RLock] = (
    weakref.WeakKeyDictionary()
)
_STORAGE_LOCKS_FALLBACK: dict[int, threading.RLock] = {}
_STORAGE_LOCKS_GUARD = threading.Lock()


def storage_write_lock(storage: object) -> threading.RLock:
    """Return the lock that serialises TUI worker writes on *storage*.

    Saves, deletes and reloads run on separate Textual workers. Each one
    mutates or replaces the store's in-memory state, so running two at once
    can interleave a reload with a write. Every TUI storage worker takes
    this lock around its storage calls (dogcat-28kk).
    """
    with _STORAGE_LOCKS_GUARD:
        try:
            lock = _STORAGE_LOCKS.get(storage)
            if lock is None:
                lock = threading.RLock()
                _STORAGE_LOCKS[storage] = lock
        except TypeError:
            lock = _STORAGE_LOCKS_FALLBACK.setdefault(id(storage), threading.RLock())
        return lock
