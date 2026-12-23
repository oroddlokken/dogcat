"""Append-only JSONL compaction policy: when a rewrite is worth its cost.

Policy only — the snapshot writer is :mod:`dogcat._persistence` and the
atomic file primitives are :mod:`dogcat._jsonl_io`.
"""

from __future__ import annotations

# Compact when superseded bytes exceed this fraction of the compacted size, so a
# file grows to at most ~1.5x its compacted size on a default branch. A lower ratio
# rewrites the whole file more often, and each rewrite is a whole-file git diff; a
# higher ratio leaves a larger file and slower loads. The compacted size includes
# events: replaying the lines of dcat's own store gave 2 rewrites this way, and 5
# rewrites and a larger file when events were left out (dogcat-49nq).
COMPACTION_RATIO = 0.5
# Superseded bytes below which a file is never compacted. Without it, a store with
# a few issues would be rewritten after almost every update.
COMPACTION_MIN_SUPERSEDED_BYTES = 16 * 1024

# Identity of a record that a later record can supersede. See
# :func:`dogcat._records.record_key`.
RecordKey = tuple[str, ...]


def should_compact(total_bytes: int, superseded_bytes: int) -> bool:
    """Return True if a JSONL file should be auto-compacted now.

    ``superseded_bytes`` is the part of ``total_bytes`` that a compaction removes.
    It must exceed both ``COMPACTION_MIN_SUPERSEDED_BYTES`` and
    ``COMPACTION_RATIO`` of the bytes that would remain.
    """
    compacted_bytes = total_bytes - superseded_bytes
    return (
        superseded_bytes > COMPACTION_MIN_SUPERSEDED_BYTES
        and superseded_bytes > compacted_bytes * COMPACTION_RATIO
    )


class RecordSizes:
    """Count the bytes of a JSONL file, and how many of them are superseded.

    The counts come from the records themselves, so a new process that loads the file
    gets the same answer as the process that appended them. Counting only one's own
    appends meant that CLI commands, one process each, never compacted (dogcat-49nq).
    """

    __slots__ = ("_current", "superseded", "total")

    def __init__(self) -> None:
        self.total = 0
        self.superseded = 0
        self._current: dict[RecordKey, int] = {}

    def add(self, key: RecordKey | None, size: int, *, removes: bool = False) -> None:
        """Count one record of ``size`` bytes, newline included.

        Args:
            key: The record's identity; it supersedes the previous record with the same
                key. None for a record that compaction always keeps, such as an event.
            size: Length of the line in bytes.
            removes: True for an ``op: remove`` record. Compaction drops it together
                with the record it cancels.
        """
        self.total += size
        if key is None:
            return
        self.superseded += self._current.pop(key, 0)
        if removes:
            self.superseded += size
        else:
            self._current[key] = size
