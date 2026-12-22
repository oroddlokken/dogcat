"""Event-emission behavior for the JSONL store.

:class:`~dogcat.storage.JSONLStorage` records change events to an
:class:`~dogcat.event_log.EventLog` and coalesces the data record + event record into a
single locked append. :class:`EventEmitterMixin` implements that; the store defines
``_event_log`` and ``_append`` (its buffered writer), and selects the fields for
tracked-change diffs.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from datetime import datetime

    from dogcat.event_log import EventLog


class EventSubject(Protocol):
    """The attributes an event needs from an issue.

    Declared as read-only properties so a class exposing ``full_id`` as a
    computed ``@property`` (as :class:`~dogcat.models.Issue` does) satisfies the
    protocol — a plain ``full_id: str`` attribute would require a read-write field.
    """

    @property
    def full_id(self) -> str: ...
    @property
    def title(self) -> str: ...
    @property
    def updated_at(self) -> datetime: ...


class EventEmitterMixin:
    """Event emission for ``JSONLStorage``.

    The subclass defines ``_event_log`` and ``_append``; both are declared here
    (type-check only) so the mixin can be type-checked in isolation without defining
    those members at runtime.
    """

    if TYPE_CHECKING:
        _event_log: EventLog

        def _append(self, records: list[dict[str, Any]]) -> None: ...

    def _build_event_record(
        self,
        event_type: str,
        subject: EventSubject,
        changes: dict[str, dict[str, Any]],
        by: str | None = None,
    ) -> dict[str, Any] | None:
        """Build the event JSONL dict for a mutation without writing it.

        Returns ``None`` when there are no changes to record, so callers can
        coalesce the data record + event record into one locked append, halving
        file-lock + fsync churn per mutation.
        """
        return self._event_log.build_record(
            event_type,
            subject.full_id,
            subject.updated_at.isoformat(),
            subject.title,
            changes,
            by=by,
        )

    def _append_with_event(
        self,
        records: list[dict[str, Any]],
        event_record: dict[str, Any] | None,
    ) -> None:
        """Append data records and an optional event record in one locked call.

        Single-lock, single-fsync equivalent of ``_append(records)`` followed by
        emitting the event — eliminates the write amplification a batched multi-id
        mutation (e.g. ``dcat close A B C``) would otherwise cause.
        """
        if event_record is None:
            self._append(records)
            return
        self._append([*records, event_record])
