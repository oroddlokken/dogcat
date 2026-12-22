"""Custom git merge driver for JSONL issue files.

Understands JSONL record semantics to auto-resolve merges that git's
default text driver would flag as conflicts. Registered via .gitattributes
and installed with ``dcat git setup``.

Invoked by git via ``dcat git merge-driver %O %A %B``.
The merged result is written to the ours file (%A).

Merge algebra
-------------
The merger is a state-based three-way merge per record type. It is
*effectively* a CRDT — the same set of concurrent edits produces the
same merged state regardless of which side is labeled "ours" — but
the guarantees are informal: formal model-checking is out of scope, so
the invariants below are what callers can rely on, backed by the test
suite (``tests/test_merge.py``, ``tests/test_merge_driver.py``).

**Issues** (higher status rank, then last-writer-wins (LWW) by ``updated_at``)

- Status order: ``draft < open/in_progress/in_review/blocked/deferred <
  closed < tombstone``. The record with the higher status rank is kept whatever its
  ``updated_at``, so a concurrent edit that left the issue active on one branch cannot
  revert a ``closed`` or ``tombstone`` from the other. The five active statuses share
  one rank.
- *Idempotent*: merging a record set with itself returns the same set.
- *Deterministic and order-independent*: within a status rank the record with the later
  ``updated_at`` is kept. On an exact tie the record to keep is decided by a canonical
  serialization of the two records, not by which side was iterated first — so
  ``merge(base, ours, theirs)`` and ``merge(base, theirs, ours)`` agree. The rule used
  to be ``new_ts >= old_ts``, which resolved ties by arrival order and meant two
  collaborators merging the same pair of branches in opposite directions could end up
  with different content (dogcat-1xgi).
- *Monotonic within a rank*: among edits at the same status rank a later
  edit can only ever be replaced by an even later edit; older versions
  never resurrect. Across ranks the record with the higher status rank is always kept,
  regardless of ``updated_at``.

**Proposals** (LWW by status finality, then ``updated_at``)

- Status order: ``open < closed < tombstone``. Once a proposal reaches
  a more final state on either side, it stays there after merge.
  Concurrent edits cannot revert a closure or a tombstone.
- Within the same status rank, falls back to ``updated_at`` (then
  ``created_at`` for legacy records that pre-date ``updated_at``).
- *Monotonic in status finality*: tombstone is absorbing — it cannot
  be undone by a concurrent edit on either branch.

**Dependencies and Links** (proper three-way merge)

The base set is the common ancestor; ours and theirs each have an
effective state computed by replaying ``add``/``remove`` ops in
order. For each key (identity tuple) in the union of base, ours, and theirs:

- Present in **both** sides → keep the record whose canonical
  serialization ranks higher. Both sides agree on identity, so the only
  fields in play are ``created_at``/``created_by``; picking by content
  rather than by side label is what makes the choice survive a merge
  run in the opposite direction (dogcat-4ol3).
- Present in ours, **not** in theirs:
    - If also in base → theirs deleted it; honor the deletion.
    - If not in base → ours added it; keep it.
- Present in theirs, **not** in ours:
    - If also in base → ours deleted it; honor the deletion.
    - If not in base → theirs added it; keep it.
- *A delete on either side is kept when the other side did not change the record*. A
  re-add by the other side is kept over a delete (because the re-add is observed as
  "present in that side, not in base"). This matches a 2P-Set-like semantic but without
  explicit tombstones — the base set is the boundary between "present, then removed" and
  "added by one side".
- *Deterministic and order-independent*: the key union is iterated in
  sorted order and both-sides conflicts resolve on content, so the records
  come out identical — same content, same lines — no matter which side
  was labeled ours or which process ran the merge.

**Events** (union, deduplicated by identity tuple)

- Identity tuple is ``(issue_id, timestamp, event_type, by, changes_signature)``.
  Two events with the same identity from both sides collapse to one.
- *Strictly grow-only*: events are never removed by merge; the
  resulting list is sorted by ``timestamp`` for stable output.

**Unknown record types** (union, deduplicated by exact content)

A record whose ``record_type`` is set to something outside
``_KNOWN_RECORD_TYPES`` — most plausibly a record type written by a newer dcat
— classifies as ``"unknown"``. Such records pass through the merge
verbatim, appended after the events. They are deduplicated by canonical
serialization, since an unknown record type has no identity fields this module
can key on, and sorted by that same serialization so the output does not
depend on argument order.

- *Never deleted by this merger*: ``base`` is not consulted, so
  "present in base, absent from one side" is **not** honored as a
  deletion the way it is for deps and links. An older tool cannot tell
  an edit of a record type it does not understand from a delete of it, and
  keeping a stale copy is recoverable where dropping the only copy is
  not (dogcat-68ij).
- The cost of that choice: if one side edits an unknown record, both the
  pre-edit and post-edit copies survive the merge. The tool that defines the record type
  has to reconcile them.

**Invariants that hold across all record types**

- *No data loss for additive edits*: any ``add``/``create`` present on
  exactly one side and not in base survives the merge.
- *A delete is kept when the other side did not change the record*: a delete (issue
  tombstone, ``op=remove`` for deps/links, status rank increase for proposals) is
  preserved even if the other side has no record of a change.
- *The order of lines matters only within base*: for deps/links, the last record for a
  key is used only among records *both* sides observed; truly concurrent adds and
  deletes resolve via the three-way comparison above, not by timestamp.

**Scope notes**

- Issue/proposal merge is whole-record LWW: concurrent edits to
  *different* fields of one record keep only the newer-``updated_at``
  side and drop the other. Per-field merging is out of scope (it would need per-field
  timestamps or event-log-derived state); ``dcat doctor --post-merge`` reports the
  dropped edit.
- *The three-way merge is only as three-way as its caller.* ``merge_jsonl``
  trusts ``base_records``; it has no way to tell a genuinely empty common
  ancestor from one the caller could not find. ``dcat git merge-driver`` receives a real
  base file from git. ``dcat git rebase`` has to recover one — from a ``|||||||``
  section, which git writes only under ``merge.conflictStyle=diff3``/``zdiff3``, or from
  index stage 1 while the conflicted operation is still in progress. Where it can do
  neither it passes an empty base, every record reads as "added by one side", and a
  dependency or link deleted on one branch comes back. That command reports the case per
  file rather than resolving it without a message (dogcat-5cvm).
- *A merge can create a parent cycle.* The parent link is a field of the
  issue record, and issue records merge one id at a time. Two branches
  that each make a valid change — A under B on one, B under A on the
  other — therefore merge into a store where A and B are each other's
  parent, although ``dcat update`` would have refused either change on
  the other's branch. The merger does not pick a side: both records
  stay as the LWW rules leave them, since dropping one parent change
  would discard an edit nobody asked to lose. Both callers name each cycle the
  merge itself produced — one that was on neither side before it — together
  with the ``dcat update <id> --parent ""`` that breaks it
  (``find_new_parent_cycles``). A cycle that was already on one side is not
  reported at every merge: readers stop on a cycle, and ``dcat doctor``
  reports every one of them (dogcat-3v2f).
- *Octopus merges are not supported.* Git's octopus strategy
  (``git merge a b c``) bypasses per-file merge drivers when any
  branch produces a content conflict and aborts with "Should not be
  doing an octopus." Sequential merges (``git merge a && git merge
  b && git merge c``) work. Exercised by
  ``tests/test_git_workflows.py::test_octopus_merge_aborts_use_sequential``.
- For dep/link records, ``_dep_key`` / ``_link_key`` are the source of
  truth for identity. Collapsing two concurrent ``add`` ops with the
  same identity to one record is the intended behavior, not a defect —
  but which of the two ``created_at``/``created_by`` pairs survives is
  decided by content, not by side, so both collaborators keep the same
  one.
- *This module and the storage layer break an exact tie differently.*
  Here, two records for one id with equal ``updated_at`` resolve on canonical
  serialization; ``JSONLStorage._load`` resolves two lines for one issue id by file
  position, so the last line is kept whatever it contains. With a store that contains
  such a pair, ``dcat show`` and this merger would each keep a different record. Nothing
  observed produces one — ``datetime.now().astimezone()`` is microsecond resolution and
  the paths that share a single ``now`` compact rather than append — so the two rules
  are documented rather than unified (dogcat-4ol3).
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from itertools import chain
from typing import TYPE_CHECKING, Any, cast

import orjson

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from pathlib import Path

from dogcat.constants import DEFAULT_NAMESPACE
from dogcat.issue_queries import find_parent_cycles
from dogcat.models import classify_record

logger = logging.getLogger(__name__)

_CONFLICT_MARKERS = (b"<<<<<<<", b"=======", b">>>>>>>")


def parse_conflicted_jsonl(
    raw: bytes,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract base, ours, and theirs records from a JSONL file with conflict markers.

    Parses the standard git conflict format::

        <<<<<<< ours
        ... ours records ...
        ||||||| base (merge.conflictStyle=diff3)
        ... base records ...
        =======
        ... theirs records ...
        >>>>>>> theirs

    When ``merge.conflictStyle`` is not ``diff3``, there is no base section
    between ``|||||||`` and ``=======``. In that case, both the ours and theirs
    sections still contain valid JSONL records and the base is empty.
    Non-conflicted lines outside markers are treated as shared context and
    included in both ours and theirs.

    Returns:
        (base_records, ours_records, theirs_records).

        ``([], [], [])`` when ``raw`` contains no ``<<<<<<<`` marker at all —
        indistinguishable from a genuinely conflicted but empty file, and ``git_rebase``
        relies on exactly that conflation in its ``if not ours and not theirs:
        continue`` guard. Callers that need to tell the two apart must test for the
        marker themselves before calling.
    """
    # States: "outside", "ours", "base", "theirs"
    state = "outside"
    shared: list[dict[str, Any]] = []
    ours_lines: list[tuple[int, bytes]] = []
    base_lines: list[tuple[int, bytes]] = []
    theirs_lines: list[tuple[int, bytes]] = []
    had_conflicts = False

    for line_num, line in enumerate(raw.splitlines(), 1):
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith(b"<<<<<<<"):
            state = "ours"
            had_conflicts = True
            continue
        if stripped.startswith(b"|||||||"):
            state = "base"
            continue
        if stripped.startswith(b"======="):
            state = "theirs"
            continue
        if stripped.startswith(b">>>>>>>"):
            state = "outside"
            continue

        if state == "outside":
            try:
                shared.append(orjson.loads(stripped))
            except orjson.JSONDecodeError:
                logger.warning(
                    "Skipping malformed JSONL at line %d in shared section",
                    line_num,
                )
        elif state == "ours":
            ours_lines.append((line_num, stripped))
        elif state == "base":
            base_lines.append((line_num, stripped))
        elif state == "theirs":
            theirs_lines.append((line_num, stripped))

    if not had_conflicts:
        return [], [], []

    def _parse_lines(
        lines: list[tuple[int, bytes]], section: str
    ) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for line_num, raw_line in lines:
            try:
                records.append(orjson.loads(raw_line))
            except orjson.JSONDecodeError:  # noqa: PERF203
                logger.warning(
                    "Skipping malformed JSONL at line %d in %s section",
                    line_num,
                    section,
                )
        return records

    base_records = _parse_lines(base_lines, "base")
    ours_records = shared + _parse_lines(ours_lines, "ours")
    theirs_records = shared + _parse_lines(theirs_lines, "theirs")

    return base_records, ours_records, theirs_records


def parse_jsonl_bytes(raw_bytes: bytes, source: str) -> list[dict[str, Any]]:
    """Parse JSONL bytes into a list of dicts, skipping invalid lines.

    Logs warnings for malformed lines and git conflict markers so that a line lost
    during a merge is reported in the ``git merge`` output.

    ``source`` names the origin in those warnings. It is a path for a file
    on disk and a git ref (``:1:.dogcats/issues.jsonl``) for a blob read out
    of the index, which is why this takes bytes rather than a path.
    """
    records: list[dict[str, Any]] = []
    for line_num, raw in enumerate(raw_bytes.splitlines(), 1):
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith(_CONFLICT_MARKERS):
            logger.warning(
                "Git conflict marker at line %d in %s — file has unresolved conflicts",
                line_num,
                source,
            )
            continue
        try:
            records.append(orjson.loads(stripped))
        except orjson.JSONDecodeError:
            logger.warning(
                "Skipping malformed JSONL at line %d in %s",
                line_num,
                source,
            )
            continue
    return records


def _parse_jsonl(path: Path) -> list[dict[str, Any]]:
    """Parse a JSONL file into a list of dicts, skipping invalid lines.

    Returns an empty list for a path that does not exist — the merge driver receives the
    path of a base file that git leaves absent for an add/add conflict.
    """
    if not path.exists():
        return []
    return parse_jsonl_bytes(path.read_bytes(), str(path))


_MIN_AWARE = datetime.min.replace(tzinfo=timezone.utc)


def _parse_iso_ts(value: str) -> datetime:
    """Parse an ISO-8601 timestamp to a tz-aware UTC ``datetime``.

    Plain lexicographic comparison of ISO strings is wrong across mixed
    offsets (``2026-04-25T10:00:00+05:00`` < ``2026-04-25T08:00:00+00:00``
    by string but earlier in absolute time), and ``Z`` vs ``+00:00`` for
    the same instant compare unequal. We parse the ISO string, treat
    naive timestamps as UTC, and normalize to UTC for comparison so the
    LWW rule reflects absolute time.

    Returns ``_MIN_AWARE`` for unparseable / empty strings so older or legacy records
    are never kept in a tie-break against a parseable peer.
    """
    if not value:
        return _MIN_AWARE
    try:
        # Python 3.11 `fromisoformat` accepts trailing 'Z'; we still
        # normalize manually for older streams that mix `Z` and `+00:00`.
        text = value.replace("Z", "+00:00") if value.endswith("Z") else value
        dt = datetime.fromisoformat(text)
    except ValueError:
        return _MIN_AWARE
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _issue_full_id(record: dict[str, Any]) -> str:
    """Extract the full issue ID from an issue record."""
    ns = record.get("namespace", DEFAULT_NAMESPACE)
    hash_id = record.get("id", "")
    return f"{ns}-{hash_id}"


def _proposal_full_id(record: dict[str, Any]) -> str:
    """Extract the full proposal ID from a proposal record."""
    ns = record.get("namespace", DEFAULT_NAMESPACE)
    hash_id = record.get("id", "")
    return f"{ns}-inbox-{hash_id}"


# Proposal statuses ordered by finality (higher = more final).
_PROPOSAL_STATUS_RANK: dict[str, int] = {
    "open": 0,
    "closed": 1,
    "tombstone": 2,
}


# Issue statuses ordered by status rank. tombstone is final because a deletion
# must never be reverted by a concurrent edit on a feature branch. closed is "final-ish"
# — branches can still reopen, but a concurrent edit that left the issue OPEN should not
# overwrite a CLOSED record from the other side.
_ISSUE_STATUS_RANK: dict[str, int] = {
    "draft": 0,
    "open": 1,
    "in_progress": 1,
    "in_review": 1,
    "blocked": 1,
    "deferred": 1,
    "closed": 2,
    "tombstone": 3,
}


def _dep_key(record: dict[str, Any]) -> tuple[str, str, str]:
    """Return unique identity tuple for a dependency record."""
    return (
        record.get("issue_id", ""),
        record.get("depends_on_id", ""),
        record.get("type", ""),
    )


def _link_key(record: dict[str, Any]) -> tuple[str, str, str]:
    """Return unique identity tuple for a link record."""
    return (
        record.get("from_id", ""),
        record.get("to_id", ""),
        record.get("link_type", ""),
    )


def _event_key(record: dict[str, Any]) -> tuple[str, str, str, str, str]:
    """Return unique identity tuple for an event record.

    Includes ``by`` and the sorted set of changed field names so that
    distinct events sharing the same timestamp and type are not collapsed.
    """
    changes = record.get("changes", {})
    field_names = (
        sorted(cast("dict[str, Any]", changes).keys())
        if isinstance(changes, dict)
        else []
    )
    changes_sig = ",".join(sorted(field_names))
    return (
        record.get("issue_id", ""),
        record.get("timestamp", ""),
        record.get("event_type", ""),
        record.get("by", "") or "",
        changes_sig,
    )


_MERGE_KINDS = ("issue", "proposal", "dependency", "link", "event", "unknown")


def _bucket_by_kind(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Split records into one list per :func:`classify_record` record type.

    Each merger below consumes its own bucket, so a record is classified
    once per merge instead of once per merger. Input order is preserved
    within a bucket, which is what keeps issue and proposal LWW resolving
    the same way it did when every merger rescanned the full list.

    A record type outside :data:`_MERGE_KINDS` gets a bucket nothing reads, so a record
    type added to ``_KNOWN_RECORD_TYPES`` without a merger here is dropped from the
    merged output exactly as it was before — a ``KeyError`` would turn that unlogged gap
    into a failed merge.

    ``classify_record`` logs one warning per unrecognised ``record_type``,
    so the warning count for such a record drops from once per merger to
    once per side.
    """
    buckets: dict[str, list[dict[str, Any]]] = {kind: [] for kind in _MERGE_KINDS}
    for record in records:
        buckets.setdefault(classify_record(record), []).append(record)
    return buckets


def _replay_with_ops(
    records: list[dict[str, Any]],
    *,
    key_fn: Callable[[dict[str, Any]], tuple[str, ...]],
) -> dict[tuple[str, ...], dict[str, Any]]:
    """Replay add/remove records of one record type to get effective state.

    ``records`` is one bucket from :func:`_bucket_by_kind`, so every entry
    is already of the caller's record type.
    """
    state: dict[tuple[str, ...], dict[str, Any]] = {}
    for record in records:
        key = key_fn(record)
        if record.get("op", "add") == "remove":
            state.pop(key, None)
        else:
            state[key] = record
    return state


def _tie_break_key(record: dict[str, Any]) -> bytes:
    """Content-derived ordering key for an exact rank+timestamp tie.

    Which record this ranks higher is arbitrary — only that it ranks them
    the same way every time matters, since that is what makes
    ``merge(base, ours, theirs)`` and ``merge(base, theirs, ours)`` agree.
    See the module docstring for the ``new_ts >= old_ts`` bug this replaced
    (dogcat-1xgi). ``full_id`` cannot be the key: on an exact tie it is equal on both
    sides by construction.
    """
    return orjson.dumps(record, option=orjson.OPT_SORT_KEYS)


class _TieBreakCache:
    """Memoize :func:`_tie_break_key` for the span of one merge call.

    Keyed by ``id(record)`` because a record is an unhashable dict. That is sound only
    while every record stays alive for the whole call — the caller's three lists and the
    buckets built from them contain every one, so no id is freed and reused mid-merge.
    Do not keep an instance past the call that made it.
    """

    __slots__ = ("_cache",)

    def __init__(self) -> None:
        self._cache: dict[int, bytes] = {}

    def __call__(self, record: dict[str, Any]) -> bytes:
        cache = self._cache
        ident = id(record)
        cached = cache.get(ident)
        if cached is None:
            cached = cache[ident] = _tie_break_key(record)
        return cached


def _merge_issues_lww(
    records: Iterable[dict[str, Any]],
    tie_break: Callable[[dict[str, Any]], bytes],
) -> dict[str, dict[str, Any]]:
    """Merge issues by status rank, then ``updated_at``.

    Ranks come from :data:`_ISSUE_STATUS_RANK`; the module docstring explains the order.
    ``records`` is the ours bucket followed by the theirs bucket, so the record kept on
    an exact tie is still decided by ``tie_break`` rather than by arrival order.

    ``best_so_far`` contains the rank and the parsed ``updated_at`` of the record
    currently kept for each id, so a contended id parses each timestamp once
    instead of once per challenger.
    """
    issues: dict[str, dict[str, Any]] = {}
    best_so_far: dict[str, tuple[int, datetime]] = {}
    for record in records:
        fid = _issue_full_id(record)
        # The 1 is the rank of "open" here: an unrecognised status — a Status.UNKNOWN
        # sentinel from a newer dcat — merges as active, so it never overrides a close
        # or tombstone and is never replaced by a draft. _merge_proposals uses 0 for the
        # same rule; the literals differ only because that table has no draft tier below
        # open, not because the two record types are treated differently. Keep them
        # tied to their own "open".
        new_rank = _ISSUE_STATUS_RANK.get(record.get("status", "open"), 1)
        existing = issues.get(fid)
        if existing is None:
            issues[fid] = record
            best_so_far[fid] = (new_rank, _parse_iso_ts(record.get("updated_at", "")))
            continue
        old_rank, old_ts = best_so_far[fid]
        if new_rank > old_rank:
            issues[fid] = record
            best_so_far[fid] = (new_rank, _parse_iso_ts(record.get("updated_at", "")))
        elif new_rank == old_rank:
            new_ts = _parse_iso_ts(record.get("updated_at", ""))
            if new_ts > old_ts or (
                new_ts == old_ts and tie_break(record) > tie_break(existing)
            ):
                issues[fid] = record
                best_so_far[fid] = (new_rank, new_ts)
    return issues


def _merge_proposals(
    records: Iterable[dict[str, Any]],
    tie_break: Callable[[dict[str, Any]], bytes],
) -> dict[str, dict[str, Any]]:
    """Merge proposals by status finality, then ``updated_at`` / ``created_at``.

    Ranks come from :data:`_PROPOSAL_STATUS_RANK`; the module docstring has
    the finality argument. The ``created_at`` fallback covers legacy records
    written before proposals had ``updated_at``. ``held`` caches the
    kept record's rank and parsed timestamp, as in :func:`_merge_issues_lww`.
    """

    def _stamp(record: dict[str, Any]) -> datetime:
        return _parse_iso_ts(record.get("updated_at", record.get("created_at", "")))

    proposals: dict[str, dict[str, Any]] = {}
    held: dict[str, tuple[int, datetime]] = {}
    for record in records:
        fid = _proposal_full_id(record)
        # 0 is the rank of "open" in _PROPOSAL_STATUS_RANK — same
        # unknown-merges-as-open rule as _merge_issues_lww, which spells it 1
        # because its table starts at draft. Normalising the two literals to
        # match would change which record is kept.
        new_rank = _PROPOSAL_STATUS_RANK.get(record.get("status", "open"), 0)
        existing = proposals.get(fid)
        if existing is None:
            proposals[fid] = record
            held[fid] = (new_rank, _stamp(record))
            continue
        old_rank, old_ts = held[fid]
        if new_rank > old_rank:
            proposals[fid] = record
            held[fid] = (new_rank, _stamp(record))
        elif new_rank == old_rank:
            new_ts = _stamp(record)
            if new_ts > old_ts or (
                new_ts == old_ts and tie_break(record) > tie_break(existing)
            ):
                proposals[fid] = record
                held[fid] = (new_rank, new_ts)
    return proposals


def _merge_events(
    records: Iterable[dict[str, Any]],
) -> dict[tuple[str, str, str, str, str], dict[str, Any]]:
    """Union events from both sides, deduplicating by identity tuple."""
    events: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
    for record in records:
        events.setdefault(_event_key(record), record)
    return events


def _merge_unknown(
    records: Iterable[dict[str, Any]],
    tie_break: Callable[[dict[str, Any]], bytes],
) -> list[dict[str, Any]]:
    """Union records of unrecognised record types, deduplicated by exact content.

    ``classify_record`` returns ``"unknown"`` only for an explicit
    ``record_type`` outside its known set; a record with no ``record_type``
    at all is field-sniffed into issue/dependency/link and never reaches
    here.

    Identity is the canonical serialization: an unknown record type has no identity
    fields this module can key on, so byte-equal records are one record and everything
    else is two. That over-keeps and never over-deletes, which is the whole point — see
    the module docstring for why ``base_records`` is not a parameter (dogcat-68ij).

    Returns:
        The records sorted by canonical serialization, so the output is
        independent of which side was labeled ours.
    """
    unknown: dict[bytes, dict[str, Any]] = {}
    for record in records:
        unknown.setdefault(tie_break(record), record)
    return [unknown[key] for key in sorted(unknown)]


def _merge_three_way(
    base_records: list[dict[str, Any]],
    ours_records: list[dict[str, Any]],
    theirs_records: list[dict[str, Any]],
    tie_break: Callable[[dict[str, Any]], bytes],
    *,
    key_fn: Callable[[dict[str, Any]], tuple[str, ...]],
) -> dict[tuple[str, ...], dict[str, Any]]:
    """Three-way merge for add/remove records (deps, links).

    Replays each side to its effective state, then for each key in the union:
    a deletion by one side is kept when the other side did not change the
    record; an add not in base is kept; an add by both sides collapses to the
    record that ranks higher under :func:`_tie_break_key`, so the surviving
    audit metadata does not depend on which side was labeled theirs.

    Returns:
        The merged records keyed by identity tuple, iterating in sorted key
        order. Sorting is what makes the output byte-stable: the union of
        three ``set``s of string tuples iterates in an order that Python's
        per-process hash randomization changes from run to run, so two
        collaborators merging the same branches produced the same records
        on different lines (dogcat-4ol3).
    """
    base = _replay_with_ops(base_records, key_fn=key_fn)
    ours = _replay_with_ops(ours_records, key_fn=key_fn)
    theirs = _replay_with_ops(theirs_records, key_fn=key_fn)

    merged: dict[tuple[str, ...], dict[str, Any]] = {}
    for key in sorted(set(base) | set(ours) | set(theirs)):
        in_base = key in base
        in_ours = key in ours
        in_theirs = key in theirs

        if in_ours and in_theirs:
            merged[key] = max(ours[key], theirs[key], key=tie_break)
        elif in_ours and not in_theirs:
            if not in_base:
                merged[key] = ours[key]
        elif in_theirs and not in_ours and not in_base:
            merged[key] = theirs[key]
    return merged


def find_parent_cycles_in_records(records: Iterable[dict[str, Any]]) -> list[list[str]]:
    """Return each parent cycle among the issue records in ``records``.

    Works on a merged result and on one side of a merge alike. A side is an append-only
    log that can contain several records for one id; the last one in the list decides
    its parent, as file position does when the store loads. Nothing here changes a
    record.

    Total on purpose: it runs after a merge that already succeeded, so it
    must not be the thing that fails it. A ``parent`` that is not a string
    is treated as no parent, and a parent missing from ``records`` ends the
    walk. Each cycle is returned once, as full ids in walk order: every id's parent is
    the id after it, and the last one's parent is the first.
    """
    parent_of: dict[str, str | None] = {}
    for record in records:
        # Records that name another record type are skipped before classify_record,
        # which would log its unknown-record-type warning a second time for them.
        if record.get("record_type", "issue") != "issue":
            continue
        if classify_record(record) != "issue":
            continue
        parent = record.get("parent")
        parent_of[_issue_full_id(record)] = parent if isinstance(parent, str) else None
    return find_parent_cycles(parent_of)


def _cycle_links(cycle: list[str]) -> frozenset[tuple[str, str]]:
    """Identify a cycle by its child -> parent links, whatever id it starts at."""
    return frozenset(zip(cycle, [*cycle[1:], cycle[0]], strict=True))


def find_new_parent_cycles(
    merged_records: Iterable[dict[str, Any]],
    ours_records: Iterable[dict[str, Any]],
    theirs_records: Iterable[dict[str, Any]],
) -> list[list[str]]:
    """Return the parent cycles in the merged result that were on neither side.

    ``merge_jsonl`` resolves issues one id at a time, so it can combine two valid parent
    changes into a cycle (see *A merge can create a parent cycle* in the module
    docstring). Those are the cycles the callers warn about. A cycle that was already in
    ours or theirs was not made by this merge, and reporting it at every merge until
    someone breaks it would be wrong and repetitive; ``dcat doctor`` reports those.

    The two sides are only read when the merged result has a cycle, so an ordinary merge
    makes one pass over the merged issues and no more.
    """
    cycles = find_parent_cycles_in_records(merged_records)
    if not cycles:
        return []
    already_there = {
        _cycle_links(cycle)
        for side in (ours_records, theirs_records)
        for cycle in find_parent_cycles_in_records(side)
    }
    return [cycle for cycle in cycles if _cycle_links(cycle) not in already_there]


def describe_parent_cycle(cycle: list[str]) -> str:
    """Render one cycle from :func:`find_new_parent_cycles` with the fix for it.

    Shared by ``dcat git merge-driver`` and ``dcat git rebase`` so the two
    callers say the same thing.
    """
    return (
        f"parent cycle {' -> '.join([*cycle, cycle[0]])}. "
        f"Break it with 'dcat update {cycle[0]} --parent \"\"'."
    )


def merge_jsonl(
    base_records: list[dict[str, Any]],
    ours_records: list[dict[str, Any]],
    theirs_records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Merge three sets of JSONL records using JSONL-aware semantics.

    Index of what each record type does; the module docstring is the merge algebra.

    - Issues: union by full_id; the record with the higher status rank, then the later
    ``updated_at``, is kept.
    - Proposals: union by full_id, the higher status rank, then the latest timestamp.
    - Events: union (deduplicated by identity tuple).
    - Dependencies & Links: proper three-way merge using base records.
      A deletion by either side (present in base, absent from that side)
      is honored unless the other side also re-added it.
    - Unknown record types: union of both sides, deduplicated by exact content
      and never deleted. Base is not consulted for them.

    Returns:
        The merged records, assembled in compaction order: issues,
        proposals, dependencies, links, events sorted by absolute
        timestamp, then records of unrecognised record types sorted by canonical
        serialization. This list *is* the file content — both callers
        (``dcat git merge-driver`` and ``dcat git rebase``) write it over
        the target verbatim.

        A record the five known record types do not cover — most plausibly a
        ``record_type`` written by a newer dcat — survives verbatim
        rather than being dropped. Because the callers overwrite the
        file, dropping it here would erase it from the store rather than
        merely leave it unmerged (dogcat-68ij). Unknown records go last
        so the known record types keep the byte-for-byte layout compaction
        produces.
    """
    base = _bucket_by_kind(base_records)
    ours = _bucket_by_kind(ours_records)
    theirs = _bucket_by_kind(theirs_records)
    tie_break = _TieBreakCache()

    issues = _merge_issues_lww(chain(ours["issue"], theirs["issue"]), tie_break)
    proposals = _merge_proposals(chain(ours["proposal"], theirs["proposal"]), tie_break)
    events = _merge_events(chain(ours["event"], theirs["event"]))
    merged_deps = _merge_three_way(
        base["dependency"],
        ours["dependency"],
        theirs["dependency"],
        tie_break,
        key_fn=_dep_key,
    )
    merged_links = _merge_three_way(
        base["link"],
        ours["link"],
        theirs["link"],
        tie_break,
        key_fn=_link_key,
    )

    # Assemble: issues, proposals, deps, links, events (matches compaction order),
    # then unknown record types. Events are sorted by absolute time so cross-timezone
    # records come out in the right order.
    result: list[dict[str, Any]] = []
    result.extend(issues.values())
    result.extend(proposals.values())
    result.extend(merged_deps.values())
    result.extend(merged_links.values())
    result.extend(
        sorted(events.values(), key=lambda e: _parse_iso_ts(e.get("timestamp", "")))
    )
    result.extend(_merge_unknown(chain(ours["unknown"], theirs["unknown"]), tie_break))
    return result
