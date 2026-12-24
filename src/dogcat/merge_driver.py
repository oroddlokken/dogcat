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

**Issues** (the only change, then a reopen, then the higher status rank, then
last-writer-wins (LWW) by ``updated_at``)

- Each side counts with the last record it has for an issue, as when the store loads.
  An earlier line, such as a close that was followed by a reopen, is not read. A
  tombstone is used even if another line follows it, because no command undoes a delete.
- *The only change is kept*: if one side still has the record from base, or only added
  or deleted comments (which are merged separately), the record of the other side is
  kept, whatever its status and ``updated_at``. A side with a record
  from before base has not changed anything (``_is_newer_than_base``).
- *A reopen is kept* over the close that it undid. That is known when the
  other side still has the close from base (same ``closed_at``), or when the events of
  the reopening side include that very close and a later change from closed. The second
  test works when base is older than the close, as after a squash merge.
- A merged record that is not the version with the latest ``updated_at`` gets a time one
  microsecond after it, if the events do not show that it is newer. A later merge then
  does not take the result for an old record.
- A tombstone is preferred over the only change and over a reopen. The rules below apply
  to every other pair.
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
  with different content.
- *Monotonic within a rank*: among edits at the same status rank a later
  edit can only ever be replaced by an even later edit; older versions
  never resurrect. Across ranks the record with the higher status rank is always kept,
  regardless of ``updated_at``.

**Removed issues** (three-way, by removal event)

``dcat archive``, ``dcat prune`` and a namespace change take an issue ID out of the
file. They write a removal event for it, which stays in the file. An issue that is
missing on one side is dropped from the merge, along with its other events, only when
all of these are true:

- the side where it is missing has a removal event for it that neither base nor the
  other side has;
- the record on the other side is the version that was removed (same ``updated_at``), or
  it is unchanged since base and the removed version is newer. In both cases it has no
  comment that the removed version lacks.
  Fields that a newer dcat added or renamed when it rewrote the file are not a change;
- the record on the other side has the changes in the events that side has and base
  lacks. If it does not, such an event is the only copy of an edit that lost to a close
  in an earlier merge;
- no issue, dependency or link in the merged result refers to it, other than one that
  the removing side has too. That side removed the issue in spite of the reference. A
  dependency or link between two removed issues does not count if base lacks one of
  them, and is dropped with them.

Otherwise the issue is kept, because without the event a removed issue looks the same as
one that was lost, for example when a conflict was committed with one side only. If the
issue itself was in such a conflict and is archived afterwards, the merge does not
detect an edit that this commit left out. That edit is only in git history. Issues
removed by dcat 0.16 or older have no event, so an old branch restores them.

**Moved issues**

The removal event of a namespace change has the new ID. If one side moved an issue, the
old ID is replaced with the new one in base and on the other side, in every issue,
dependency, link and event, before anything else is merged. An edit on the other side is
then merged with the moved issue instead of leaving a second copy. If both
sides moved it to different namespaces, both copies are kept.

**Dependencies and Links** (proper three-way merge)

The base set is the common ancestor; ours and theirs each have an
effective state computed by replaying ``add``/``remove`` ops in
order. For each key (identity tuple) in the union of base, ours, and theirs:

- Present in **both** sides → keep the record whose canonical
  serialization ranks higher. Both sides agree on identity, so the only
  fields in play are ``created_at``/``created_by``; picking by content
  rather than by side label is what makes the choice survive a merge
  run in the opposite direction.
- Present in ours, **not** in theirs:
    - If also in base → theirs deleted it; honor the deletion, unless ours added it
      again.
    - If not in base → ours added it; keep it.
- Present in theirs, **not** in ours:
    - If also in base → ours deleted it; honor the deletion, unless theirs added it
      again.
    - If not in base → theirs added it; keep it.
- *A delete on either side is kept when the other side did not change the record*. A
  re-add by the other side is kept over a delete: its record has a later ``created_at``
  than the one in base, or base has no record. This matches a 2P-Set-like
  semantic but without explicit tombstones — the base set is the boundary between
  "present, then removed" and "added by one side".
- *Deterministic and order-independent*: the key union is iterated in
  sorted order and both-sides conflicts resolve on content, so the records
  come out identical — same content, same lines — no matter which side
  was labeled ours or which process ran the merge.

**Events** (union, deduplicated by identity tuple)

- Identity tuple is ``(issue_id, timestamp, event_type, by, changes_signature)``.
  Two events with the same identity from both sides collapse to one.
- *Grow-only for every issue that is kept*: the events of a removed issue (see above)
  are dropped with it, and no other event is. The resulting list is sorted by
  ``timestamp`` for stable output.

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
  not.
- The ``proposal`` records of a leftover ``inbox.jsonl`` merge by this rule too:
  releases up to 0.14 wrote them, and git still runs this driver on the file.
  ``classify_record`` logs no warning for them.
- The cost of that choice: if one side edits an unknown record, both the
  pre-edit and post-edit copies survive the merge. The tool that defines the record type
  has to reconcile them.

**Invariants that hold across all record types**

- *No data loss for additive edits*: any ``add``/``create`` present on
  exactly one side and not in base survives the merge, unless the other side has a
  removal event for that version (see *Removed issues*).
- *A delete is kept when the other side did not change the record*: this applies to an
  issue tombstone and to ``op=remove`` for deps/links. A tombstone is kept over a change
  too.
- *The order of lines matters only within one version of the file*: the last record
  for an issue, dependency or link in base, ours or theirs is the one that counts.
  Between the versions the rules above decide. Concurrent adds and deletes of
  deps/links resolve via the three-way comparison, not by timestamp.

**Scope notes**

- Issue merge is whole-record LWW: concurrent edits to
  *different* fields of one record keep only the newer-``updated_at``
  side and drop the other. Comments are the exception: the kept record gets the comments
  of both sides, without those that one side deleted since base (so a comment that was
  deleted after a squash merge comes back, because base never had it), and a comment
  whose id is taken by an older one gets a new number. Per-field merging is out of
  scope (it would need per-field timestamps or event-log-derived state); ``dcat doctor
  --post-merge`` reports the
  dropped edit.
- *The three-way merge is only as three-way as its caller.* ``merge_jsonl``
  trusts ``base_records``; it has no way to tell a genuinely empty common
  ancestor from one the caller could not find. ``dcat git merge-driver`` receives a real
  base file from git. ``dcat git rebase`` has to recover one — from a ``|||||||``
  section, which git writes only under ``merge.conflictStyle=diff3``/``zdiff3``, or from
  index stage 1 while the conflicted operation is still in progress. Where it can do
  neither it passes an empty base, every record reads as "added by one side", and a
  dependency or link deleted on one branch comes back. So can an issue that was changed
  just before it was archived. That command reports the case per file rather than
  resolving it without a message.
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
  reports every one of them.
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
- *An exact tie is decided by content only between the two sides.* Two records for one
  id with equal ``updated_at``, one on each side, resolve on canonical serialization.
  Two such lines in one file resolve by file position, here
  (``_last_issue_records``) as in ``JSONLStorage._load``, except that a
  tombstone is kept over a later line here.
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime, timedelta
from itertools import chain
from typing import TYPE_CHECKING, Any, cast

import meteorjson as orjson

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from pathlib import Path

from dogcat.constants import DEFAULT_NAMESPACE
from dogcat.event_log import is_removal_record, new_id_in, removal_reason
from dogcat.idgen import next_comment_id
from dogcat.issue_queries import find_parent_cycles
from dogcat.models import classify_record, dict_to_issue, issue_to_dict
from dogcat.models_serde import _migrate_namespace

logger = logging.getLogger(__name__)

_CONFLICT_MARKERS = (b"<<<<<<<", b"=======", b">>>>>>>")
# A marker line of any length. Git writes 7 characters, and more for a conflict inside
# the base section, which it makes when the base is itself a merge with conflicts.
_MARKER_LINE_RE = re.compile(rb"(<{7,}|\|{7,}|={7,}|>{7,})(?: |$)")
_SECTION_AFTER_MARKER = {
    b"<<<<<<<": "ours",
    b"|||||||": "base",
    b"=======": "theirs",
    b">>>>>>>": "outside",
}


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
    included in both ours and theirs, and in base when there is a base section. Every
    list is in file order, because the last record for an issue is the one that counts.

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
    base_records: list[dict[str, Any]] = []
    ours_records: list[dict[str, Any]] = []
    theirs_records: list[dict[str, Any]] = []
    targets = {
        "outside": (base_records, ours_records, theirs_records),
        "ours": (ours_records,),
        "base": (base_records,),
        "theirs": (theirs_records,),
    }
    had_conflicts = False
    had_base_lines = False

    for line_num, line in enumerate(raw.splitlines(), 1):
        stripped = line.strip()
        if not stripped:
            continue

        marker = _MARKER_LINE_RE.match(stripped)
        if marker:
            # A longer marker is part of the section it is in (see _MARKER_LINE_RE).
            section = _SECTION_AFTER_MARKER.get(marker.group(1))
            if section is not None:
                state = section
                had_conflicts = had_conflicts or section == "ours"
            continue

        had_base_lines = had_base_lines or state == "base"
        try:
            record = orjson.loads(stripped)
        except orjson.JSONDecodeError:
            logger.warning(
                "Skipping malformed JSONL at line %d in %s section",
                line_num,
                "shared" if state == "outside" else state,
            )
            continue
        for records in targets[state]:
            records.append(record)

    if not had_conflicts:
        return [], [], []
    # Without lines in a base section the shared lines alone are not the base. An empty
    # list makes the caller look for the base elsewhere.
    return (base_records if had_base_lines else []), ours_records, theirs_records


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


_MIN_AWARE = datetime.min.replace(tzinfo=UTC)


def _parse_iso_ts(value: Any) -> datetime:
    """Parse an ISO-8601 timestamp to a tz-aware UTC ``datetime``.

    Plain lexicographic comparison of ISO strings is wrong across mixed
    offsets (``2026-04-25T10:00:00+05:00`` < ``2026-04-25T08:00:00+00:00``
    by string but earlier in absolute time), and ``Z`` vs ``+00:00`` for
    the same instant compare unequal. We parse the ISO string, treat
    naive timestamps as UTC, and normalize to UTC for comparison so the
    LWW rule reflects absolute time.

    Returns ``_MIN_AWARE`` for anything but a parseable string so older or legacy
    records are never kept in a tie-break against a parseable peer.
    """
    if not value or not isinstance(value, str):
        return _MIN_AWARE
    try:
        # Python 3.11 `fromisoformat` accepts trailing 'Z'; we still
        # normalize manually for older streams that mix `Z` and `+00:00`.
        text = value.replace("Z", "+00:00") if value.endswith("Z") else value
        dt = datetime.fromisoformat(text)
    except ValueError:
        return _MIN_AWARE
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _issue_full_id(record: dict[str, Any]) -> str:
    """Return the full ID of an issue record, as the store resolves it.

    A record from an old dcat can have the namespace inside ``id``.
    """
    if "namespace" not in record and isinstance(record.get("id"), str):
        return "-".join(_migrate_namespace(record))
    return f"{record.get('namespace', DEFAULT_NAMESPACE)}-{record.get('id', '')}"


# Issue statuses ordered by status rank. tombstone is final because a deletion
# must never be reverted by a concurrent edit on a feature branch. A concurrent edit
# that left the issue OPEN must not overwrite a CLOSED record from the other side
# either, but a reopen that followed that close does (_pick_issue).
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
_ACTIVE_RANK = _ISSUE_STATUS_RANK["open"]
_TOMBSTONE_RANK = _ISSUE_STATUS_RANK["tombstone"]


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
        _key_text(record.get("issue_id", "")),
        _key_text(record.get("timestamp", "")),
        _key_text(record.get("event_type", "")),
        _key_text(record.get("by", "") or ""),
        changes_sig,
    )


def _key_text(value: Any) -> str:
    """Return a value as a part of a key; a malformed record can have a list there."""
    return value if isinstance(value, str) else orjson.dumps(value).decode()


_MERGE_KINDS = ("issue", "dependency", "link", "event", "unknown")


def _bucket_by_kind(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Split records into one list per :func:`classify_record` record type.

    Each merger below consumes its own bucket, so a record is classified
    once per merge instead of once per merger. Input order is preserved
    within a bucket, because the last record for an issue, dependency or link is the one
    that counts.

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
    See the module docstring for the ``new_ts >= old_ts`` bug this replaced.
    ``full_id`` cannot be the key: on an exact tie it is equal on both sides by
    construction.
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


def _last_issue_records(
    records: Iterable[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Return the record each issue has in one file, keyed by full id.

    The last record for an id is used, as when the store loads: an earlier one is
    history, and a close that was followed by a reopen must not count as a close.
    A tombstone is the exception. No command undoes a delete, so a later line for that
    id can only come from a merge made without this driver.
    """
    issues: dict[str, dict[str, Any]] = {}
    for record in records:
        fid = _issue_full_id(record)
        existing = issues.get(fid)
        if (
            existing is not None
            and existing.get("status") == "tombstone"
            and record.get("status") != "tombstone"
        ):
            continue
        issues[fid] = record
    return issues


def _issue_rank(record: dict[str, Any]) -> int:
    """Return the status rank of an issue record.

    An unrecognised status — a Status.UNKNOWN sentinel from a newer dcat — has the rank
    of an active one: lower than a close or a tombstone, higher than a draft.
    """
    status = record.get("status", "open")
    if not isinstance(status, str):
        return _ACTIVE_RANK
    return _ISSUE_STATUS_RANK.get(status, _ACTIVE_RANK)


class _Side:
    """One version of an issue in a merge: its record, and its events by identity."""

    __slots__ = ("events", "record")

    def __init__(self, record: dict[str, Any], events: list[dict[str, Any]]) -> None:
        self.record = record
        self.events = {_event_key(event): event for event in events}

    @property
    def is_closed(self) -> bool:
        return self.record.get("status") == "closed"

    @property
    def updated_at(self) -> datetime:
        return _parse_iso_ts(self.record.get("updated_at", ""))


def _status_change(event: dict[str, Any]) -> tuple[Any, Any]:
    """Return the ``(old, new)`` status in an event, or ``(None, None)``."""
    changes = event.get("changes")
    status = (
        cast("dict[str, Any]", changes).get("status")
        if isinstance(changes, dict)
        else None
    )
    if not isinstance(status, dict):
        return None, None
    change = cast("dict[str, Any]", status)
    return change.get("old"), change.get("new")


def _is_newer_than_base(side: _Side, base: _Side) -> bool:
    """Report whether ``side`` was changed after base, rather than being older than it.

    A side can have a record from before base: the other branch's lines were lost when a
    conflict was committed with one side only, or the last line for the issue was
    damaged. Such a side lacks events that base has, or has neither a later
    ``updated_at`` nor an event of its own. An event of its own is enough by itself,
    because the clock of the computer that wrote it may be slow.
    """
    return base.events.keys() <= side.events.keys() and (
        side.updated_at > base.updated_at or len(side.events) > len(base.events)
    )


def _only_commented(side: _Side, base: _Side) -> bool:
    """Report whether ``side`` changed at most comments and namespace since base.

    A namespace change is already in all three versions here (:func:`_follow_moves`).
    Otherwise the events have to be those of base: an issue that was closed and reopened
    can have the same content again.
    """
    fields = ("comments", "updated_at", "updated_by")
    rest = {k: v for k, v in side.record.items() if k not in fields}
    of_base = {k: v for k, v in base.record.items() if k in fields}
    own_events = [e for k, e in side.events.items() if k not in base.events]
    return (
        base.events.keys() <= side.events.keys()
        and all(_is_namespace_change(event) for event in own_events)
        and _same_issue_content({**rest, **of_base}, base.record)
    )


def _is_namespace_change(event: dict[str, Any]) -> bool:
    """Report whether an event changed the namespace and nothing else."""
    changes = event.get("changes")
    return isinstance(changes, dict) and list(cast("dict[str, Any]", changes)) == [
        "namespace"
    ]


def _has_close_of_base(side: _Side, base: _Side) -> bool:
    """Report whether ``side`` is closed by the same close as base."""
    if not (side.is_closed and base.is_closed):
        return False
    ours, theirs = side.record.get("closed_at"), base.record.get("closed_at")
    return ours == theirs or (
        isinstance(ours, str)
        and isinstance(theirs, str)
        and _parse_iso_ts(ours) == _parse_iso_ts(theirs)
    )


def _undid_close(side: _Side, other: _Side) -> bool:
    """Report whether the events show that ``side`` undid the close ``other`` has.

    They do when ``side`` has the event of that close, and an event of its own that
    changed the status from closed. This needs no base with the close in it: after a
    squash merge or a cherry-pick, base is older than the close.
    """
    if not other.is_closed:
        return False
    closes = [k for k, e in other.events.items() if _status_change(e)[1] == "closed"]
    if not closes:
        return False
    # A side can have several closes, its own and merged ones. The event of the close in
    # the record has the same time as closed_at, or differs by less than a millisecond.
    closed_at = other.record.get("closed_at")
    at = _parse_iso_ts(closed_at if isinstance(closed_at, str) else "")
    close = min(
        closes,
        key=lambda k: abs(_parse_iso_ts(other.events[k].get("timestamp", "")) - at),
    )
    return close in side.events and any(
        _status_change(event)[0] == "closed"
        for key, event in side.events.items()
        if key not in other.events
    )


def _pick_issue(
    base: _Side | None,
    ours: _Side,
    theirs: _Side,
    tie_break: Callable[[dict[str, Any]], bytes],
) -> dict[str, Any]:
    """Return the record to keep for an issue that both sides have.

    The module docstring explains the order of the rules. Swapping ``ours`` and
    ``theirs`` does not change the result.
    """
    ours_rank, theirs_rank = _issue_rank(ours.record), _issue_rank(theirs.record)
    if _TOMBSTONE_RANK not in (ours_rank, theirs_rank):
        for side, other in ((ours, theirs), (theirs, ours)):
            if (
                base is not None
                and _is_newer_than_base(side, base)
                and (
                    _same_issue_content(other.record, base.record)
                    or (
                        _only_commented(other, base)
                        and not _only_commented(side, base)
                        and not _same_issue_content(side.record, base.record)
                    )
                    or (not side.is_closed and _has_close_of_base(other, base))
                )
            ):
                return side.record
        ours_undid, theirs_undid = (
            _undid_close(ours, theirs),
            _undid_close(theirs, ours),
        )
        if ours_undid != theirs_undid:
            return ours.record if ours_undid else theirs.record

    if ours_rank != theirs_rank:
        return ours.record if ours_rank > theirs_rank else theirs.record
    if ours.updated_at != theirs.updated_at:
        return ours.record if ours.updated_at > theirs.updated_at else theirs.record
    return max(ours.record, theirs.record, key=tie_break)


def _comments_by_identity(
    record: dict[str, Any] | None,
) -> dict[bytes, dict[str, Any]]:
    """Return the comments of an issue record, keyed by everything but their id.

    Two branches number their new comments independently, so one id can belong to two
    comments, and a merge can have given a comment another id.
    """
    comments = record.get("comments") if record is not None else None
    if not isinstance(comments, list):
        return {}
    by_identity: dict[bytes, dict[str, Any]] = {}
    for item in cast("list[Any]", comments):
        if isinstance(item, dict):
            comment = cast("dict[str, Any]", item)
            identity = {k: v for k, v in comment.items() if k != "id"}
            by_identity[_tie_break_key(identity)] = comment
    return by_identity


def _merge_comments(
    base: _Side | None, ours: _Side, theirs: _Side, picked: dict[str, Any]
) -> dict[str, Any]:
    """Return ``picked`` with the comments of both sides.

    A comment in base that one side lacks was deleted there and stays out, unless the
    record of that side is older than base. If two comments have the same id, the older
    one keeps it and the other gets a new number.
    """
    in_ours = _comments_by_identity(ours.record)
    in_theirs = _comments_by_identity(theirs.record)
    if in_ours.keys() == in_theirs.keys():
        return picked

    deleted: set[bytes] = set()
    if base is not None:
        for side, comments in ((ours, in_ours), (theirs, in_theirs)):
            # A merge can apply a deletion from the other side and keep ``updated_at``.
            same_version = (
                side.updated_at == base.updated_at
                and base.events.keys() <= side.events.keys()
            )
            if same_version or _is_newer_than_base(side, base):
                deleted |= _comments_by_identity(base.record).keys() - comments.keys()

    merged: list[dict[str, Any]] = []
    for key in in_ours.keys() | in_theirs.keys():
        if key not in deleted:
            versions = [side[key] for side in (in_ours, in_theirs) if key in side]
            merged.append(max(versions, key=_tie_break_key))
    merged.sort(
        key=lambda c: (_parse_iso_ts(c.get("created_at", "")), _tie_break_key(c))
    )

    used = {str(comment.get("id", "")) for comment in merged}
    taken: set[str] = set()
    for index, comment in enumerate(merged):
        comment_id = str(comment.get("id", ""))
        if comment_id in taken:
            comment_id = next_comment_id(_issue_full_id(picked), used)
            merged[index] = {**comment, "id": comment_id}
            used.add(comment_id)
        taken.add(comment_id)
    return {**picked, "comments": merged}


# Written with every record, but not part of the issue.
_VERSION_FIELD = "dcat_version"
# Fields that old dcat versions wrote under another name; dict_to_issue reads them.
_RENAMED_FIELDS = frozenset({"close_reason", "delete_reason"})


def _same_issue_content(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """Report whether two records describe the same version of an issue.

    A newer dcat that rewrites the file adds and renames fields of issues that nobody
    changed. Records that differ are therefore compared again as this dcat reads them,
    together with the fields that it does not know.
    """
    if {**a, _VERSION_FIELD: None} == {**b, _VERSION_FIELD: None}:
        return True
    try:
        known = issue_to_dict(dict_to_issue(a))
        if known != issue_to_dict(dict_to_issue(b)):
            return False
    except (KeyError, ValueError, TypeError, AttributeError):
        return False
    read = known.keys() | _RENAMED_FIELDS | {_VERSION_FIELD}
    return {k: v for k, v in a.items() if k not in read} == {
        k: v for k, v in b.items() if k not in read
    }


# The fields of a dependency and of a link that refer to an issue.
_DEP_ENDS = ("issue_id", "depends_on_id")
_LINK_ENDS = ("from_id", "to_id")

_Buckets = dict[str, list[dict[str, Any]]]


def _moves_of(side: _Buckets, base: _Buckets) -> dict[str, str]:
    """Return the IDs that ``side`` moved to another namespace, with the new ID.

    Only moves that base does not have are included. An ID that moved
    several times is followed to the last one, and one that is in use again is left out.
    """
    known = {_event_key(event) for event in base["event"]}
    steps: dict[str, tuple[datetime, str]] = {}
    for event in side["event"]:
        reason = removal_reason(event) if is_removal_record(event) else None
        new_id = new_id_in(reason) if reason else None
        old_id = event.get("issue_id")
        if new_id is None or not isinstance(old_id, str) or _event_key(event) in known:
            continue
        step = (_parse_iso_ts(event.get("timestamp")), new_id)
        steps[old_id] = max(step, steps.get(old_id, step))

    live = {_issue_full_id(record) for record in side["issue"]}
    moves: dict[str, str] = {}
    for old_id in steps.keys() - live:
        new_id, seen = old_id, {old_id}
        while new_id in steps and new_id not in live:
            new_id = steps[new_id][1]
            if new_id in seen:
                break
            seen.add(new_id)
        if new_id != old_id:
            moves[old_id] = new_id
    return moves


# The fields of each record type that contain the full ID of an issue.
_ID_FIELDS = {
    "issue": ("parent", "duplicate_of"),
    "dependency": _DEP_ENDS,
    "link": _LINK_ENDS,
    "event": ("issue_id",),
}


def _rename_ids(side: _Buckets, moves: dict[str, str]) -> _Buckets:
    """Return ``side`` with the IDs in ``moves`` replaced, in copies of the records."""

    def _renamed(kind: str, record: dict[str, Any]) -> dict[str, Any]:
        if kind == "event" and is_removal_record(record):
            return record
        changed: dict[str, Any] = {
            field: moves[record[field]]
            for field in _ID_FIELDS[kind]
            if isinstance(record.get(field), str) and record[field] in moves
        }
        if kind == "issue" and (new_id := moves.get(_issue_full_id(record))):
            _, issue_id = _migrate_namespace(record)
            changed["id"] = issue_id
            changed["namespace"] = new_id.removesuffix(f"-{issue_id}")
        return {**record, **changed} if changed else record

    return {
        kind: [_renamed(kind, r) for r in records] if kind in _ID_FIELDS else records
        for kind, records in side.items()
    }


def _follow_moves(
    base: _Buckets, ours: _Buckets, theirs: _Buckets
) -> tuple[_Buckets, _Buckets, _Buckets]:
    """Give an issue that one side moved to another namespace its new ID everywhere.

    The change that the other side made under the old ID is then merged with the moved
    issue. If both sides moved an issue, each keeps its own new ID.
    """
    our_moves, their_moves = _moves_of(ours, base), _moves_of(theirs, base)
    if not our_moves and not their_moves:
        return base, ours, theirs

    def _new_to(side: _Buckets, moves: dict[str, str]) -> dict[str, str]:
        """Return the ``moves`` that ``side`` does not have a removal event for.

        If it has one and the old ID is in use, the issue was put back there.
        """
        removed = {
            event.get("issue_id")
            for event in side["event"]
            if is_removal_record(event) and isinstance(event.get("issue_id"), str)
        }
        return {old: new for old, new in moves.items() if old not in removed}

    to_theirs, to_ours = _new_to(theirs, our_moves), _new_to(ours, their_moves)
    # A move that both sides have, as after a squash merge, applies to base only.
    in_both = our_moves.keys() & their_moves.keys()
    of_base = {**to_theirs, **to_ours} | {
        old_id: min(our_moves[old_id], their_moves[old_id]) for old_id in in_both
    }
    return (
        _rename_ids(base, of_base),
        _rename_ids(ours, to_ours),
        _rename_ids(theirs, to_theirs),
    )


def _merge_issues(
    base: dict[str, list[dict[str, Any]]],
    ours: dict[str, list[dict[str, Any]]],
    theirs: dict[str, list[dict[str, Any]]],
    tie_break: Callable[[dict[str, Any]], bytes],
) -> dict[str, dict[str, Any]]:
    """Merge the issues of both sides; an issue on one side only is included.

    The arguments are the buckets from :func:`_bucket_by_kind`.
    """
    base_issues = _last_issue_records(base["issue"])
    their_issues = _last_issue_records(theirs["issue"])
    issues = _last_issue_records(ours["issue"])
    contended = {
        fid
        for fid, record in their_issues.items()
        if fid in issues and not _same_issue_content(issues[fid], record)
    }
    base_events, our_events, their_events = (
        _events_by_issue(side["event"], contended) for side in (base, ours, theirs)
    )
    for fid, record in their_issues.items():
        if fid not in issues:
            issues[fid] = record
        elif fid not in contended:
            issues[fid] = max(issues[fid], record, key=tie_break)
        else:
            base_record = base_issues.get(fid)
            base_side = _Side(base_record, base_events[fid]) if base_record else None
            our_side = _Side(issues[fid], our_events[fid])
            their_side = _Side(record, their_events[fid])
            picked = _pick_issue(base_side, our_side, their_side, tie_break)
            if picked.get("status") != "tombstone":
                picked = _merge_comments(base_side, our_side, their_side, picked)
            issues[fid] = _with_newest_time(picked, our_side, their_side)
    return issues


def _with_newest_time(
    picked: dict[str, Any], ours: _Side, theirs: _Side
) -> dict[str, Any]:
    """Return ``picked`` with an ``updated_at`` that is right for its content.

    If the content is not that of the side with the latest ``updated_at``, it is a new
    version, and gets a time just after it. With the time of an older version, a later
    merge would take it for a record from before base and undo the change.

    That is not needed if the older side has events that the newer one lacks: the merged
    events show it (:func:`_is_newer_than_base`). The time is kept in that case:
    a later one would let an old change replace a newer one from a third branch.
    """
    newest = max(ours.updated_at, theirs.updated_at)
    older = [side for side in (ours, theirs) if side.updated_at < newest]
    if newest == _MIN_AWARE or any(
        side.events.keys() - other.events.keys()
        for side in older
        for other in (ours, theirs)
    ):
        return picked
    latest = [side.record for side in (ours, theirs) if side.updated_at == newest]
    for record in latest:
        if _same_issue_content({**picked, "updated_at": record["updated_at"]}, record):
            return record
    text = max(str(record["updated_at"]) for record in latest)
    parsed = datetime.fromisoformat(
        text.replace("Z", "+00:00") if text.endswith("Z") else text
    )
    updated_at = (parsed + timedelta(microseconds=1)).isoformat()
    return {**picked, "updated_at": updated_at}


def _events_by_issue(
    events: Iterable[dict[str, Any]], issue_ids: set[str]
) -> dict[str, list[dict[str, Any]]]:
    """Return the events of each issue in ``issue_ids``, in file order."""
    grouped: dict[str, list[dict[str, Any]]] = {fid: [] for fid in issue_ids}
    for event in events:
        fid = event.get("issue_id")
        if isinstance(fid, str) and fid in grouped and not is_removal_record(event):
            grouped[fid].append(event)
    return grouped


# The ``updated_at`` of a removed version, and when each of its comments was created.
_RemovedVersion = tuple[datetime, frozenset[datetime]]


def _new_removals(
    side: dict[str, list[dict[str, Any]]], known_event_keys: set[tuple[str, ...]]
) -> dict[str, list[_RemovedVersion]]:
    """Return the issues that ``side`` removed, by the removal events only it has.

    The value has each version that was removed. A removal event that base or the other
    side has too is not included: the issue was put back after it.
    """
    removals: dict[str, list[_RemovedVersion]] = {}
    for event in side["event"]:
        if not is_removal_record(event) or _event_key(event) in known_event_keys:
            continue
        version, comments = (
            _old_value(event, field) for field in ("removed", "comments")
        )
        if isinstance(version, str) and isinstance(comments, list):
            times = frozenset(
                _parse_iso_ts(str(at)) for at in cast("list[Any]", comments)
            )
            removals.setdefault(str(event.get("issue_id", "")), []).append(
                (_parse_iso_ts(version), times)
            )
    return removals


def _old_value(event: dict[str, Any], field: str) -> Any:
    """Return the old value of a field in an event, None if there is none."""
    changes = event.get("changes")
    if not isinstance(changes, dict):
        return None
    change = cast("dict[str, Any]", changes).get(field)
    return (
        cast("dict[str, Any]", change).get("old") if isinstance(change, dict) else None
    )


def _is_removed_version(
    record: dict[str, Any],
    base: dict[str, Any] | None,
    versions: Iterable[_RemovedVersion],
) -> bool:
    """Report whether one of the removed ``versions`` was ``record`` or a later one.

    It was not if ``record`` has a comment that the version lacks: the side that removed
    the issue never had that comment, so it is not in the archive either.
    """
    updated_at = _parse_iso_ts(record.get("updated_at", ""))
    if updated_at == _MIN_AWARE:
        return False
    unchanged = base is not None and _same_issue_content(record, base)
    comments = {
        _parse_iso_ts(str(comment.get("created_at", "")))
        for comment in _comments_by_identity(record).values()
    }
    return any(
        comments <= removed_comments
        and (removed_at == updated_at or (unchanged and removed_at > updated_at))
        for removed_at, removed_comments in versions
    )


_Reference = tuple[tuple[str, ...], str, str]


def _issue_references(full_id: str, record: dict[str, Any]) -> set[_Reference]:
    """Return the references of an issue as ``(source, field, referred id)``."""
    return {
        ((full_id,), field, record[field])
        for field in ("parent", "duplicate_of")
        if isinstance(record.get(field), str)
    }


def _relation_references(
    relations: Iterable[dict[str, Any]],
    key_fn: Callable[[dict[str, Any]], tuple[str, ...]],
    fields: tuple[str, str],
) -> set[_Reference]:
    """Return the references of dependencies or links, in the same form."""
    return {
        (key_fn(record), field, record[field])
        for record in relations
        for field in fields
        if isinstance(record.get(field), str)
    }


def _all_references(
    issues: dict[str, dict[str, Any]],
    dependencies: Iterable[dict[str, Any]],
    links: Iterable[dict[str, Any]],
) -> set[_Reference]:
    """Return every reference to an issue."""
    references: set[_Reference] = set()
    return references.union(
        _relation_references(dependencies, _dep_key, _DEP_ENDS),
        _relation_references(links, _link_key, _LINK_ENDS),
        *(_issue_references(fid, record) for fid, record in issues.items()),
    )


def _side_references(side: dict[str, list[dict[str, Any]]]) -> set[_Reference]:
    """Return every reference in the final state of one side."""
    return _all_references(
        _last_issue_records(side["issue"]),
        _replay_with_ops(side["dependency"], key_fn=_dep_key).values(),
        _replay_with_ops(side["link"], key_fn=_link_key).values(),
    )


# Events from old dcat versions and from ``dcat backfill-history`` have the word
# "changed" in place of the text of these fields.
_LONG_FIELDS = frozenset({"description", "notes", "acceptance", "design"})


def _has_changes_of(record: dict[str, Any], events: list[dict[str, Any]]) -> bool:
    """Report whether an issue record has the last value of each field in ``events``."""
    last: dict[str, Any] = {}
    for event in sorted(events, key=lambda e: _parse_iso_ts(e.get("timestamp", ""))):
        changes = event.get("changes")
        if isinstance(changes, dict):
            last.update(cast("dict[str, Any]", changes))
    metadata = record.get("metadata")
    for field, change in last.items():
        value = record.get(field)
        if field.startswith("metadata."):
            key = field.removeprefix("metadata.")
            value = (
                cast("dict[str, Any]", metadata).get(key)
                if isinstance(metadata, dict)
                else None
            )
        if not isinstance(change, dict):
            return False
        new = cast("dict[str, Any]", change).get("new")
        if new == "changed" and field in _LONG_FIELDS:
            continue
        # The event of a new issue leaves out empty fields, so None equals empty.
        if (new or None) != (value or None):
            return False
    return True


def _find_removed_issues(
    base: dict[str, list[dict[str, Any]]],
    ours: dict[str, list[dict[str, Any]]],
    theirs: dict[str, list[dict[str, Any]]],
    merged_issues: dict[str, dict[str, Any]],
    merged_dependencies: Iterable[dict[str, Any]],
    merged_links: Iterable[dict[str, Any]],
) -> set[str]:
    """Return the ids of issues that one side removed and the other did not change.

    See *Removed issues* in the module docstring for the rule. ``base``, ``ours`` and
    ``theirs`` are the buckets from :func:`_bucket_by_kind`.
    """
    our_ids = {_issue_full_id(record) for record in ours["issue"]}
    their_ids = {_issue_full_id(record) for record in theirs["issue"]}
    one_sided = our_ids ^ their_ids
    if not one_sided:
        return set()

    base_issues = _last_issue_records(base["issue"])
    base_event_keys = {_event_key(event) for event in base["event"]}
    our_removals = _new_removals(
        ours, base_event_keys | {_event_key(event) for event in theirs["event"]}
    )
    their_removals = _new_removals(
        theirs, base_event_keys | {_event_key(event) for event in ours["event"]}
    )
    our_new_events, their_new_events = (
        _events_by_issue(
            (e for e in side["event"] if _event_key(e) not in base_event_keys),
            one_sided,
        )
        for side in (ours, theirs)
    )
    removed: set[str] = set()
    for fid in one_sided:
        versions = (their_removals if fid in our_ids else our_removals).get(fid)
        if versions is None:
            continue
        record = merged_issues[fid]
        new_events = our_new_events if fid in our_ids else their_new_events
        if not _has_changes_of(record, new_events[fid]):
            continue
        if _is_removed_version(record, base_issues.get(fid), versions):
            removed.add(fid)

    if not removed:
        return removed

    # Keep an issue that something in the merged result refers to, unless the side that
    # removed it has the same reference: it removed the issue in spite of it. Keeping
    # one can make another referred to, such as the parent of a kept child.
    our_references, their_references = _side_references(ours), _side_references(theirs)
    kept = {fid: rec for fid, rec in merged_issues.items() if fid not in removed}
    pending = _all_references(kept, (), ())
    # A dependency or link between two removed issues does not keep them if base lacks
    # one of them. It looks new then, but was removed with them after a squash merge.
    held: dict[str, set[_Reference]] = {}
    for relation, fields in chain(
        ((dep, _DEP_ENDS) for dep in merged_dependencies),
        ((link, _LINK_ENDS) for link in merged_links),
    ):
        key_fn = _dep_key if fields == _DEP_ENDS else _link_key
        references = _relation_references([relation], key_fn, fields)
        ends = {reference[2] for reference in references}
        if ends <= removed and not ends <= base_issues.keys():
            for fid in ends:
                held.setdefault(fid, set()).update(references)
        else:
            pending |= references
    while pending:
        reference = pending.pop()
        fid = reference[2]
        if fid not in removed:
            continue
        if reference in (their_references if fid in our_ids else our_references):
            continue
        removed.remove(fid)
        pending |= _issue_references(fid, merged_issues[fid]) | held.pop(fid, set())
    return removed


def _merge_events(
    records: Iterable[dict[str, Any]],
    tie_break: Callable[[dict[str, Any]], bytes],
) -> dict[tuple[str, str, str, str, str], dict[str, Any]]:
    """Union events from both sides, deduplicating by identity tuple.

    If two events with one identity have different content, ``tie_break`` decides.
    """
    events: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
    for record in records:
        key = _event_key(record)
        existing = events.get(key)
        if existing is None or (
            existing != record and tie_break(record) > tie_break(existing)
        ):
            events[key] = record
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
    the module docstring for why ``base_records`` is not a parameter.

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
    a deletion by one side is kept unless the other side added the record
    again after base; an add not in base is kept; an add by both sides collapses to the
    record that ranks higher under :func:`_tie_break_key`, so the surviving
    audit metadata does not depend on which side was labeled theirs.

    Returns:
        The merged records keyed by identity tuple, iterating in sorted key
        order. Sorting is what makes the output byte-stable: the union of
        three ``set``s of string tuples iterates in an order that Python's
        per-process hash randomization changes from run to run, so two
        collaborators merging the same branches produced the same records
        on different lines.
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
        elif in_ours or in_theirs:
            record = ours[key] if in_ours else theirs[key]
            if not in_base or _is_added_again(record, base[key]):
                merged[key] = record
    return merged


def _is_added_again(record: dict[str, Any], base: dict[str, Any]) -> bool:
    """Return whether a dependency or link was removed and added since base.

    Only the time tells: a rewrite of the file can change other fields of the record.
    """
    created, before = record.get("created_at"), base.get("created_at")
    return _parse_iso_ts(created) > _parse_iso_ts(before)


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

    - Issues: union by full_id; a tombstone, then the only change since base, then a
      reopen, then the higher status rank, then the later ``updated_at``, is kept. An
      issue that one side has a removal event for is dropped if the other side did not
      change it.
    - Events: union (deduplicated by identity tuple), without those of dropped issues.
    - Dependencies & Links: proper three-way merge using base records.
      A deletion by either side (present in base, absent from that side)
      is honored unless the other side also re-added it.
    - Unknown record types: union of both sides, deduplicated by exact content
      and never deleted. Base is not consulted for them.

    Returns:
        The merged records, assembled in compaction order: issues,
        dependencies, links, events sorted by absolute
        timestamp, then records of unrecognised record types sorted by canonical
        serialization. This list *is* the file content — both callers
        (``dcat git merge-driver`` and ``dcat git rebase``) write it over
        the target verbatim.

        A record the four known record types do not cover — most plausibly a
        ``record_type`` written by a newer dcat — survives verbatim
        rather than being dropped. Because the callers overwrite the
        file, dropping it here would erase it from the store rather than
        merely leave it unmerged. Unknown records go last
        so the known record types keep the byte-for-byte layout compaction
        produces.
    """
    base = _bucket_by_kind(base_records)
    ours = _bucket_by_kind(ours_records)
    theirs = _bucket_by_kind(theirs_records)
    base, ours, theirs = _follow_moves(base, ours, theirs)
    tie_break = _TieBreakCache()

    issues = _merge_issues(base, ours, theirs, tie_break)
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

    removed = _find_removed_issues(
        base,
        ours,
        theirs,
        issues,
        merged_deps.values(),
        merged_links.values(),
    )
    for fid in removed:
        del issues[fid]
    merged_deps, merged_links = (
        {
            key: record
            for key, record in relations.items()
            if not all(_key_text(record.get(end)) in removed for end in ends)
        }
        for relations, ends in ((merged_deps, _DEP_ENDS), (merged_links, _LINK_ENDS))
    )
    events = _merge_events(
        (
            event
            for event in chain(ours["event"], theirs["event"])
            if is_removal_record(event)
            or _key_text(event.get("issue_id", "")) not in removed
        ),
        tie_break,
    )

    # Assemble: issues, deps, links, events (matches compaction order),
    # then unknown record types. Events are sorted by absolute time so cross-timezone
    # records come out in the right order.
    result: list[dict[str, Any]] = []
    result.extend(issues.values())
    result.extend(merged_deps.values())
    result.extend(merged_links.values())
    result.extend(
        sorted(events.values(), key=lambda e: _parse_iso_ts(e.get("timestamp", "")))
    )
    result.extend(_merge_unknown(chain(ours["unknown"], theirs["unknown"]), tie_break))
    return result
