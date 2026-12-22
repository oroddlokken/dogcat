"""Event streaming with change detection."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import orjson
from watchdog.events import (
    DirModifiedEvent,
    DirMovedEvent,
    FileModifiedEvent,
    FileMovedEvent,
    FileSystemEventHandler,
)
from watchdog.observers import Observer

from dogcat.models import (
    classify_record,
    dict_to_issue,
    dict_to_proposal,
    issue_to_dict,
    proposal_to_dict,
)
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from collections.abc import Callable

# Retry configuration for handling race conditions during file writes.
# Three attempts with a 50ms gap (~100ms worst-case added latency across the
# two inter-attempt sleeps): transient contention from another process mid
# write/rename almost always clears within a retry or two, and 50ms is long
# enough for a competing write to finish yet short enough to stay
# imperceptible.
_RETRY_ATTEMPTS = 3
_RETRY_DELAY_MS = 50  # milliseconds between retries

# Recent-event window kept by StreamWatcher. `dcat stream` runs for days in an
# agent-heavy setup and every event contains a full per-field changes dict, so an
# unbounded list retains the whole session's payloads for a reader that does not exist —
# the streaming path prints each event as it arrives (dogcat-44ry).
_RECENT_EVENTS_MAXLEN = 100


# FieldChange is the canonical dataclass for per-field change records.
# Defined in event_log.py so non-streaming callers (storage, inbox) can use it without
# importing watchdog. Re-exported here to keep existing imports (`from dogcat.stream
# import FieldChange`) working.
from dogcat.event_log import FieldChange  # noqa: E402


def _order_changed(
    changed_records: dict[str, Any],
    state: dict[str, Any],
    rank: dict[str, int],
) -> dict[str, Any]:
    """Re-key `changed_records` into the order a whole-state diff would emit.

    Before dogcat-3h90 the diff ran over `dict(current_state)` merged with
    the appended records, so events came out in the state's first-insertion
    order, with records new in this batch last. Consumers read `dcat stream` as a feed,
    so that order is part of the output contract even though the payloads contain the
    same fields either way.

    `rank` contains each known id's position in that first-insertion order, which keeps
    this O(changed log changed) — reading the order back off `state` would make every
    filesystem event cost work proportional to the store.

    Args:
        changed_records: Records the appended bytes rewrote, in file order
        state: Current state, keyed by full id
        rank: First-insertion position of every id in `state`

    Returns:
        The same mapping, re-keyed into emission order
    """
    known = [record_id for record_id in changed_records if record_id in state]
    fresh = [record_id for record_id in changed_records if record_id not in state]
    known.sort(key=rank.__getitem__)
    return {record_id: changed_records[record_id] for record_id in (*known, *fresh)}


@dataclass
class StreamEvent:
    """A change to an issue."""

    # Issue events use bare names: "created", "updated", "closed", "deleted",
    # "reopened". Proposal events use "proposal_" prefix: "proposal_created",
    # "proposal_updated", "proposal_closed", "proposal_deleted".
    event_type: str
    issue_id: str
    timestamp: datetime
    by: str | None = None
    changes: dict[str, FieldChange] = field(
        default_factory=dict[str, FieldChange],
    )

    def to_dict(self) -> dict[str, Any]:
        """Convert event to dictionary for JSON serialization."""
        return {
            "event_type": self.event_type,
            "issue_id": self.issue_id,
            "timestamp": self.timestamp.isoformat(),
            "by": self.by,
            "changes": {f: c.to_dict() for f, c in self.changes.items()},
        }


class StreamEmitter(FileSystemEventHandler):
    """Watches for changes to the JSONL file and emits events."""

    def __init__(
        self,
        storage_path: str,
        by: str | None = None,
        on_event: Callable[[StreamEvent], None] | None = None,
    ) -> None:
        """Initialize the stream emitter.

        Args:
            storage_path: Path to the .dogcats/issues.jsonl file
            by: Optional attribution name for events
            on_event: Optional callback for each event
        """
        super().__init__()
        self.storage_path = Path(storage_path)
        self.by = by
        self.on_event = on_event
        self.current_state: dict[str, Any] = {}
        self._rank: dict[str, int] = {}
        self._file_position: int = 0
        self._load_current_state()

    def _load_current_state(self) -> None:
        """Load the current state from the JSONL file."""
        self.current_state = {}
        if self.storage_path.exists():
            try:
                storage = JSONLStorage(str(self.storage_path))
                for issue in storage.list():
                    self.current_state[issue.full_id] = issue_to_dict(issue)
                # Record file position so subsequent changes only parse new lines
                self._file_position = self.storage_path.stat().st_size
            except (ValueError, RuntimeError, OSError):
                # If we can't load (corrupted file, permission issues, etc.),
                # start fresh
                self._file_position = 0
        self._reindex()

    def _reindex(self) -> None:
        """Re-record the first-insertion order of `current_state`.

        Runs wherever `current_state` is replaced wholesale rather than
        updated in place; `_order_changed` reads the result.
        """
        self._rank = {
            record_id: position for position, record_id in enumerate(self.current_state)
        }

    def _compute_diff(
        self,
        old_state: dict[str, Any],
        new_state: dict[str, Any],
    ) -> list[StreamEvent]:
        """Compute the difference between two states.

        Args:
            old_state: Previous state (issue_id -> issue_dict)
            new_state: Current state (issue_id -> issue_dict)

        Returns:
            List of events, one per change
        """
        events: list[StreamEvent] = []
        now = datetime.now().astimezone()

        # Check for creates and updates
        for issue_id, new_issue in new_state.items():
            if issue_id not in old_state:
                # New issue created
                changes: dict[str, FieldChange] = {
                    field: FieldChange(old=None, new=value)
                    for field, value in new_issue.items()
                    if value is not None
                }
                event = StreamEvent(
                    event_type="created",
                    issue_id=issue_id,
                    timestamp=now,
                    by=self.by,
                    changes=changes,
                )
                events.append(event)
            else:
                # Check for updates
                old_issue = old_state[issue_id]
                changes = {}

                for field, new_value in new_issue.items():
                    old_value = old_issue.get(field)
                    if old_value != new_value:
                        changes[field] = FieldChange(old=old_value, new=new_value)

                if changes:
                    # Determine event type
                    if "status" in changes and changes["status"].new == "closed":
                        event_type = "closed"
                    else:
                        event_type = "updated"

                    event = StreamEvent(
                        event_type=event_type,
                        issue_id=issue_id,
                        timestamp=now,
                        by=self.by,
                        changes=changes,
                    )
                    events.append(event)

        # Check for deletes (issues in old but not new)
        for issue_id, old_issue in old_state.items():
            if issue_id not in new_state:
                delete_changes: dict[str, FieldChange] = {
                    "status": FieldChange(
                        old=old_issue.get("status"),
                        new="deleted",
                    ),
                }
                event = StreamEvent(
                    event_type="deleted",
                    issue_id=issue_id,
                    timestamp=now,
                    by=self.by,
                    changes=delete_changes,
                )
                events.append(event)

        return events

    def on_modified(self, event: DirModifiedEvent | FileModifiedEvent) -> None:
        """Handle file modification events.

        Args:
            event: The file event
        """
        if str(event.src_path).endswith("issues.jsonl"):
            self._handle_file_change()

    def on_moved(self, event: DirMovedEvent | FileMovedEvent) -> None:
        """Handle file move/rename events (for atomic writes).

        Args:
            event: The file event
        """
        if str(event.dest_path).endswith("issues.jsonl"):
            self._handle_file_change()

    def _handle_file_change(self) -> None:
        """Load new state and emit events for any changes.

        Uses incremental parsing when possible: only reads bytes appended since
        the last known file position.  Falls back to a full reload when the file
        has been replaced (e.g. after compaction) or when incremental parsing
        fails.  Retries with small delays handle race conditions during atomic
        writes.
        """
        last_error: Exception | None = None

        for attempt in range(_RETRY_ATTEMPTS):
            try:
                current_size = self.storage_path.stat().st_size
                break
            except OSError as e:
                last_error = e
                if attempt < _RETRY_ATTEMPTS - 1:
                    time.sleep(_RETRY_DELAY_MS / 1000)
        else:
            return  # file disappeared or unreadable

        # If the file shrank, it was compacted/replaced — full reload needed
        if current_size < self._file_position:
            self._full_reload()
            return

        # If the file hasn't changed, nothing to do
        if current_size == self._file_position:
            return

        # Try incremental parse of only the new bytes. `changed_records` contains just
        # the issues the appended lines rewrote, so the diff below costs one
        # comparison per changed record instead of one per record in the store
        # (dogcat-3h90).
        changed_records: dict[str, Any] = {}
        last_error = None

        for attempt in range(_RETRY_ATTEMPTS):
            try:
                with self.storage_path.open("rb") as f:
                    f.seek(self._file_position)
                    new_bytes = f.read()

                changed_records = {}
                for raw_line in new_bytes.splitlines():
                    line = raw_line.strip()
                    if not line:
                        continue
                    data = orjson.loads(line)

                    rtype = classify_record(data)
                    if rtype == "issue":
                        issue = dict_to_issue(data)
                        changed_records[issue.full_id] = issue_to_dict(issue)

                self._file_position = current_size
                last_error = None
                break
            except (orjson.JSONDecodeError, ValueError, RuntimeError, OSError) as e:
                last_error = e
                if attempt < _RETRY_ATTEMPTS - 1:
                    time.sleep(_RETRY_DELAY_MS / 1000)

        if last_error is not None:
            # Incremental parse failed — fall back to full reload
            self._full_reload()
            return

        # Appended lines only add or rewrite records, so no issue can vanish on
        # this path: the old side is the touched IDs already known, and the
        # delete branch of _compute_diff never fires. Removals arrive as a
        # shrunken file and go through _full_reload.
        ordered = _order_changed(changed_records, self.current_state, self._rank)
        old_subset = {
            issue_id: self.current_state[issue_id]
            for issue_id in ordered
            if issue_id in self.current_state
        }
        events = self._compute_diff(old_subset, ordered)

        for issue_id in ordered:
            if issue_id not in self._rank:
                self._rank[issue_id] = len(self._rank)
        self.current_state.update(ordered)

        for event_obj in events:
            if self.on_event:
                self.on_event(event_obj)

    def _full_reload(self) -> None:
        """Full reload: re-parse the entire file and emit events."""
        new_state: dict[str, Any] = {}
        last_error: Exception | None = None

        for attempt in range(_RETRY_ATTEMPTS):
            try:
                storage = JSONLStorage(str(self.storage_path))
                for issue in storage.list():
                    new_state[issue.full_id] = issue_to_dict(issue)
                self._file_position = self.storage_path.stat().st_size
                last_error = None
                break
            except (ValueError, RuntimeError, OSError) as e:
                last_error = e
                if attempt < _RETRY_ATTEMPTS - 1:
                    time.sleep(_RETRY_DELAY_MS / 1000)

        if last_error is not None:
            return

        events = self._compute_diff(self.current_state, new_state)
        self.current_state = new_state
        self._reindex()

        for event_obj in events:
            if self.on_event:
                self.on_event(event_obj)


class InboxStreamEmitter(FileSystemEventHandler):
    """Watches for changes to inbox.jsonl and emits proposal events."""

    def __init__(
        self,
        inbox_path: str,
        by: str | None = None,
        on_event: Callable[[StreamEvent], None] | None = None,
    ) -> None:
        """Initialize the inbox stream emitter.

        Args:
            inbox_path: Path to the .dogcats/inbox.jsonl file
            by: Optional attribution name for events
            on_event: Optional callback for each event
        """
        super().__init__()
        self.inbox_path = Path(inbox_path)
        self.by = by
        self.on_event = on_event
        self.current_state: dict[str, Any] = {}
        self._rank: dict[str, int] = {}
        self._file_position: int = 0
        self._load_current_state()

    def _load_current_state(self) -> None:
        """Load the current state from the inbox JSONL file."""
        self.current_state = {}
        if self.inbox_path.exists():
            try:
                from dogcat.inbox import InboxStorage

                inbox = InboxStorage(
                    dogcats_dir=str(self.inbox_path.parent),
                )
                for proposal in inbox.list(include_tombstones=True):
                    self.current_state[proposal.full_id] = proposal_to_dict(
                        proposal,
                    )
                self._file_position = self.inbox_path.stat().st_size
            except (ValueError, RuntimeError, OSError):
                self._file_position = 0
        self._reindex()

    def _reindex(self) -> None:
        """Re-record the first-insertion order of `current_state`."""
        self._rank = {
            record_id: position for position, record_id in enumerate(self.current_state)
        }

    def _compute_diff(
        self,
        old_state: dict[str, Any],
        new_state: dict[str, Any],
    ) -> list[StreamEvent]:
        """Compute the difference between two proposal states."""
        events: list[StreamEvent] = []
        now = datetime.now().astimezone()

        for prop_id, new_prop in new_state.items():
            if prop_id not in old_state:
                changes: dict[str, FieldChange] = {
                    f: FieldChange(old=None, new=v)
                    for f, v in new_prop.items()
                    if v is not None
                }
                events.append(
                    StreamEvent(
                        event_type="proposal_created",
                        issue_id=prop_id,
                        timestamp=now,
                        by=self.by,
                        changes=changes,
                    ),
                )
            else:
                old_prop = old_state[prop_id]
                changes = {}
                for f, new_v in new_prop.items():
                    old_v = old_prop.get(f)
                    if old_v != new_v:
                        changes[f] = FieldChange(old=old_v, new=new_v)

                if changes:
                    if "status" in changes and changes["status"].new == "closed":
                        event_type = "proposal_closed"
                    elif "status" in changes and changes["status"].new == "tombstone":
                        event_type = "proposal_deleted"
                    else:
                        event_type = "proposal_updated"

                    events.append(
                        StreamEvent(
                            event_type=event_type,
                            issue_id=prop_id,
                            timestamp=now,
                            by=self.by,
                            changes=changes,
                        ),
                    )

        return events

    def on_modified(self, event: DirModifiedEvent | FileModifiedEvent) -> None:
        """Handle file modification events."""
        if str(event.src_path).endswith("inbox.jsonl"):
            self._handle_file_change()

    def on_moved(self, event: DirMovedEvent | FileMovedEvent) -> None:
        """Handle file move/rename events (for atomic writes)."""
        if str(event.dest_path).endswith("inbox.jsonl"):
            self._handle_file_change()

    def _handle_file_change(self) -> None:
        """Load new state and emit events for any changes."""
        last_error: Exception | None = None

        for attempt in range(_RETRY_ATTEMPTS):
            try:
                current_size = self.inbox_path.stat().st_size
                break
            except OSError as e:
                last_error = e
                if attempt < _RETRY_ATTEMPTS - 1:
                    time.sleep(_RETRY_DELAY_MS / 1000)
        else:
            return

        if current_size < self._file_position:
            self._full_reload()
            return

        if current_size == self._file_position:
            return

        # Try incremental parse, narrowed to the proposals the new bytes
        # rewrote (dogcat-3h90).
        touched: dict[str, Any] = {}
        last_error = None

        for attempt in range(_RETRY_ATTEMPTS):
            try:
                with self.inbox_path.open("rb") as f:
                    f.seek(self._file_position)
                    new_bytes = f.read()

                touched = {}
                for raw_line in new_bytes.splitlines():
                    line = raw_line.strip()
                    if not line:
                        continue
                    data = orjson.loads(line)

                    rtype = classify_record(data)
                    if rtype == "proposal":
                        proposal = dict_to_proposal(data)
                        touched[proposal.full_id] = proposal_to_dict(
                            proposal,
                        )

                self._file_position = current_size
                last_error = None
                break
            except (
                orjson.JSONDecodeError,
                ValueError,
                RuntimeError,
                OSError,
            ) as e:
                last_error = e
                if attempt < _RETRY_ATTEMPTS - 1:
                    time.sleep(_RETRY_DELAY_MS / 1000)

        if last_error is not None:
            self._full_reload()
            return

        ordered = _order_changed(touched, self.current_state, self._rank)
        old_subset = {
            prop_id: self.current_state[prop_id]
            for prop_id in ordered
            if prop_id in self.current_state
        }
        events = self._compute_diff(old_subset, ordered)

        for prop_id in ordered:
            if prop_id not in self._rank:
                self._rank[prop_id] = len(self._rank)
        self.current_state.update(ordered)

        for event_obj in events:
            if self.on_event:
                self.on_event(event_obj)

    def _full_reload(self) -> None:
        """Full reload: re-parse the entire inbox file and emit events."""
        new_state: dict[str, Any] = {}
        last_error: Exception | None = None

        for attempt in range(_RETRY_ATTEMPTS):
            try:
                from dogcat.inbox import InboxStorage

                inbox = InboxStorage(
                    dogcats_dir=str(self.inbox_path.parent),
                )
                for proposal in inbox.list(include_tombstones=True):
                    new_state[proposal.full_id] = proposal_to_dict(proposal)
                self._file_position = self.inbox_path.stat().st_size
                last_error = None
                break
            except (ValueError, RuntimeError, OSError) as e:
                last_error = e
                if attempt < _RETRY_ATTEMPTS - 1:
                    time.sleep(_RETRY_DELAY_MS / 1000)

        if last_error is not None:
            return

        events = self._compute_diff(self.current_state, new_state)
        self.current_state = new_state
        self._reindex()

        for event_obj in events:
            if self.on_event:
                self.on_event(event_obj)


class StreamWatcher:
    """Watches the storage file and streams events."""

    def __init__(
        self,
        storage_path: str = ".dogcats/issues.jsonl",
        by: str | None = None,
    ) -> None:
        """Initialize the watcher.

        Args:
            storage_path: Path to the .dogcats/issues.jsonl file
            by: Optional attribution name for events
        """
        self.storage_path = Path(storage_path)
        self.dogcats_dir = self.storage_path.parent
        self.by = by
        self.observer = Observer()
        self.events: deque[StreamEvent] = deque(maxlen=_RECENT_EVENTS_MAXLEN)

    def start(self) -> None:
        """Start watching for changes."""
        emitter = StreamEmitter(
            str(self.storage_path),
            by=self.by,
            on_event=self._handle_event,
        )
        self.observer.schedule(emitter, str(self.dogcats_dir), recursive=False)

        # Also watch inbox.jsonl for proposal events
        inbox_path = self.dogcats_dir / "inbox.jsonl"
        inbox_emitter = InboxStreamEmitter(
            str(inbox_path),
            by=self.by,
            on_event=self._handle_event,
        )
        self.observer.schedule(
            inbox_emitter,
            str(self.dogcats_dir),
            recursive=False,
        )

        self.observer.start()

    def stop(self) -> None:
        """Stop watching for changes."""
        self.observer.stop()
        self.observer.join()

    def _handle_event(self, event: StreamEvent) -> None:
        """Handle an event.

        Args:
            event: The event to handle
        """
        self.events.append(event)
        # Emit to stdout as JSONL
        line = orjson.dumps(event.to_dict()).decode()
        print(line, flush=True)

    def stream(self) -> None:
        """Stream events until interrupted.

        This method blocks and emits events as they occur.
        """
        self.start()
        try:
            # Keep the observer running
            while True:
                self.observer.join(timeout=1)
        except KeyboardInterrupt:
            self.stop()
