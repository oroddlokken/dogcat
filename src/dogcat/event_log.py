"""Persistent event log for tracking issue changes."""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import meteorjson as orjson

from dogcat._jsonl_io import append_jsonl_payload
from dogcat._version import version as _dcat_version
from dogcat.constants import ISSUES_FILENAME, LOCK_FILENAME
from dogcat.locking import advisory_file_lock

if TYPE_CHECKING:
    from collections.abc import Iterable
    from contextlib import AbstractContextManager


@dataclass
class FieldChange:
    """An old/new value pair for a single tracked field on an issue.

    Typed display form consumed by :class:`dogcat.stream.StreamEvent`.
    Change records cross the JSONL boundary as the raw
    ``{"old": ..., "new": ...}`` dict — the shape :attr:`EventRecord.changes`
    stores and every on-disk reader parses. :meth:`to_dict` converts a
    FieldChange back to that shape at the serialization edge; the dict is
    canonical at the boundary, this dataclass is the in-memory convenience.
    """

    old: Any
    new: Any

    def to_dict(self) -> dict[str, Any]:
        """Serialize to the on-disk ``{"old": ..., "new": ...}`` shape."""
        return {"old": self.old, "new": self.new}


@dataclass
class EventRecord:
    """A single event recording a change to an issue."""

    event_type: str  # "created", "updated", "closed", "reopened", "deleted", "removed"
    issue_id: str  # full_id, e.g. "dc-4kzj"
    timestamp: str  # ISO-8601
    by: str | None = None
    title: str | None = None
    changes: dict[str, dict[str, Any]] = field(
        default_factory=dict[str, dict[str, Any]],
    )


# First bytes of every event line orjson-serialized from _serialize below.
# JSONLStorage._load uses this to skip event records without JSON-parsing
# them; "record_type" must therefore stay the FIRST key in
# _serialize. A prefix match on the top-level first key cannot be spoofed
# by nested content, unlike a substring check.
EVENT_LINE_PREFIX = b'{"record_type":"event"'

# Fallback for an event line whose keys are not in _serialize's order, so
# EVENT_LINE_PREFIX misses it: the compact form orjson writes and the spaced
# form json.dumps writes. EventLog.read skips a line containing neither without parsing
# it, which is how issue/dependency/link lines — most of a mature issues.jsonl — are not
# parsed by orjson. Arbitrary whitespace around the colon is not covered; nothing that
# writes this file produces it.
_EVENT_RECORD_MARKERS = (b'"record_type":"event"', b'"record_type": "event"')


# Written when an issue ID is taken out of issues.jsonl by an archive, a prune or a
# namespace change. The merge driver needs it: a missing issue alone does not show
# whether it was removed or lost. It is not part of the issue's history,
# so :meth:`EventLog.read` skips it, and no rewrite of the file drops or renames it.
REMOVED_EVENT_TYPE = "removed"
# The bytes of that type as orjson writes them. A nested change value, such as metadata,
# can contain them too, so a line with them is parsed before it is skipped.
_REMOVED_EVENT_MARKER = b'"event_type":"removed"'


# The reason in the removal event of an ID that has another namespace now.
_MOVED_TO = "moved to "


def moved_to(new_id: str) -> str:
    """Return the reason for the removal event of an ID that became ``new_id``."""
    return f"{_MOVED_TO}{new_id}"


def new_id_in(reason: str) -> str | None:
    """Return the ID in a reason from :func:`moved_to`, None for another reason."""
    return reason.removeprefix(_MOVED_TO) if reason.startswith(_MOVED_TO) else None


def removal_reason(data: dict[str, Any]) -> str | None:
    """Return the reason in a removal event, None if there is no readable one."""
    changes = data.get("changes")
    removed = (
        cast("dict[str, Any]", changes).get("removed")
        if isinstance(changes, dict)
        else None
    )
    reason = (
        cast("dict[str, Any]", removed).get("new")
        if isinstance(removed, dict)
        else None
    )
    return reason if isinstance(reason, str) else None


def build_removal_record(
    full_id: str, updated_at: datetime, comment_times: Iterable[datetime], reason: str
) -> dict[str, Any]:
    """Build the event record for an issue ID that is taken out of the store.

    Args:
        full_id: The ID that is removed.
        updated_at: The ``updated_at`` of the version that is removed, by which a merge
            recognises the same version on another branch.
        comment_times: When each comment of that version was created. A merge can add
            a comment to an issue without changing its ``updated_at``.
        reason: Why, in words, such as "archived".
    """
    return _serialize(
        EventRecord(
            event_type=REMOVED_EVENT_TYPE,
            issue_id=full_id,
            timestamp=datetime.now().astimezone().isoformat(),
            changes={
                "removed": {"old": updated_at.isoformat(), "new": reason},
                "comments": {
                    "old": [at.isoformat() for at in comment_times],
                    "new": None,
                },
            },
        )
    )


def is_removal_record(data: dict[str, Any]) -> bool:
    """Report whether an event record is one from :func:`build_removal_record`."""
    return data.get("event_type") == REMOVED_EVENT_TYPE


def _is_removal_line(line: bytes) -> bool:
    try:
        data = orjson.loads(line)
    except ValueError:
        return False  # the caller parses it again and logs the malformed line
    return isinstance(data, dict) and is_removal_record(cast("dict[str, Any]", data))


def _serialize(event: EventRecord) -> dict[str, Any]:
    """Serialize an EventRecord to a dict for JSONL storage.

    ``record_type`` must remain the first key — see EVENT_LINE_PREFIX.
    """
    data: dict[str, Any] = {
        "record_type": "event",
        "dcat_version": _dcat_version,
        "event_type": event.event_type,
        "issue_id": event.issue_id,
        "timestamp": event.timestamp,
        "by": event.by,
        "changes": event.changes,
    }
    if event.title is not None:
        data["title"] = event.title
    return data


def _deserialize(data: dict[str, Any]) -> EventRecord:
    """Deserialize a dict from JSONL into an EventRecord."""
    return EventRecord(
        event_type=data["event_type"],
        issue_id=data["issue_id"],
        timestamp=data["timestamp"],
        by=data.get("by"),
        title=data.get("title"),
        changes=data.get("changes", {}),
    )


def diff_metadata(
    old: dict[str, Any] | None,
    new: dict[str, Any] | None,
) -> dict[str, dict[str, Any]]:
    """Diff two metadata dicts into per-key change entries.

    Keys are emitted as ``metadata.<key>`` so they slot alongside top-level
    field changes in event records and dcat diff output. A missing key is
    treated as ``None`` — e.g. setting ``manual=True`` on an issue without
    prior metadata yields ``{"metadata.manual": {"old": None, "new": True}}``.
    """
    old = old or {}
    new = new or {}
    changes: dict[str, dict[str, Any]] = {}
    for key in set(old) | set(new):
        old_v = old.get(key)
        new_v = new.get(key)
        if old_v != new_v:
            changes[f"metadata.{key}"] = {"old": old_v, "new": new_v}
    return changes


class EventLog:
    """Append-only event log stored alongside issues in ``issues.jsonl``."""

    def __init__(self, dogcats_dir: str | Path) -> None:
        self.dogcats_dir = Path(dogcats_dir)
        self.path = self.dogcats_dir / ISSUES_FILENAME
        self._lock_path = self.dogcats_dir / LOCK_FILENAME

    def append(self, event: EventRecord) -> None:
        """Append a single event record to the underlying JSONL file.

        Routes through :func:`append_jsonl_payload` so the write is
        fsynced and guarded by the trailing-newline check, matching every
        other append to ``issues.jsonl``. Without this an
        event could be lost on power loss even after the issue record was
        fsynced, or concatenate onto a malformed last line as one malformed line.
        """
        payload = orjson.dumps(_serialize(event)) + b"\n"
        with self._file_lock():
            append_jsonl_payload(self.path, payload)

    @staticmethod
    def build_record(
        event_type: str,
        full_id: str,
        timestamp: str,
        title: str | None,
        changes: dict[str, dict[str, Any]],
        by: str | None = None,
    ) -> dict[str, Any] | None:
        """Build the JSONL dict for an event without writing it.

        Used by callers that need to bundle the event record with another record into a
        single locked append, halving lock acquisitions and fsyncs for each mutation.
        Returns ``None`` when there are no changes to record.
        """
        if not changes:
            return None
        return _serialize(
            EventRecord(
                event_type=event_type,
                issue_id=full_id,
                timestamp=timestamp,
                by=by,
                title=title,
                changes=changes,
            )
        )

    def read(
        self,
        *,
        issue_id: str | None = None,
        limit: int | None = None,
    ) -> list[EventRecord]:
        """Read events in reverse chronological order (newest first).

        Removal events (:data:`REMOVED_EVENT_TYPE`) are left out.

        Two passes over the file. The first rejects non-event lines on a
        byte match and keeps only the raw lines a ``limit``-sized window at
        the tail can reach; the second parses those, newest first, and stops
        at ``limit``. So the number of orjson calls and EventRecord objects
        tracks ``limit`` rather than the file's lifetime event count.

        Two consequences of parsing the tail only: a malformed line outside
        the window is no longer logged, and a malformed line inside it
        yields one event fewer rather than reaching further back.

        Args:
            issue_id: Filter to events for this issue ID.
            limit: Maximum number of events to return. Must be >= 0;
                negative values raise ``ValueError``. ``limit=0`` returns
                an empty list.
        """
        if limit is not None and limit < 0:
            msg = f"limit must be >= 0, got {limit}"
            raise ValueError(msg)
        if limit == 0 or not self.path.exists():
            return []

        # Exact needle for the issue_id field as _serialize writes it. Both sides go
        # through orjson, so the escaping matches byte for byte and a canonical line
        # without the needle cannot contain this ID. A hit is not proof — the same bytes
        # can be inside an escaped title or change value — so the parse pass re-checks
        # issue_id.
        needle = None if issue_id is None else b'"issue_id":' + orjson.dumps(issue_id)

        candidates: deque[tuple[int, bytes]] = deque(maxlen=limit)
        with self.path.open("rb") as f:
            for line_idx, raw_line in enumerate(f):
                line = raw_line.strip()
                if not line:
                    continue
                if _REMOVED_EVENT_MARKER in line and _is_removal_line(line):
                    continue
                if line.startswith(EVENT_LINE_PREFIX):
                    # Canonical event line: filter on raw bytes. One missing
                    # its issue_id cannot match a filter either way, so
                    # dropping it here gives the answer the parse would.
                    if needle is not None and needle not in line:
                        continue
                elif not any(m in line for m in _EVENT_RECORD_MARKERS):
                    continue
                candidates.append((line_idx, line))

        events: list[EventRecord] = []
        for line_idx, line in reversed(candidates):
            # Mirror :meth:`JSONLStorage._load`'s tolerance: a single
            # malformed line must not crash ``dcat history`` /
            # ``dcat workflow`` / etc.
            try:
                raw_data = orjson.loads(line)
                if not isinstance(raw_data, dict):
                    continue
                data = cast("dict[str, Any]", raw_data)
                if data.get("record_type") != "event":
                    continue
                record = _deserialize(data)
            except (
                orjson.JSONDecodeError,
                ValueError,
                KeyError,
                AttributeError,
                TypeError,
            ) as e:
                logging.getLogger(__name__).warning(
                    "Skipping malformed line %d in %s: %s",
                    line_idx + 1,
                    self.path,
                    e,
                )
                continue
            if issue_id is not None and record.issue_id != issue_id:
                continue
            events.append(record)
            if limit is not None and len(events) >= limit:
                break

        return events

    def _file_lock(self) -> AbstractContextManager[None]:
        """Create an advisory lock context manager."""
        return advisory_file_lock(self._lock_path)
