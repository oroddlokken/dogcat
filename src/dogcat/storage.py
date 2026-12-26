"""JSONL-based storage for issues with atomic writes."""

from __future__ import annotations

import contextlib
import dataclasses
import functools
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import IO, TYPE_CHECKING, Any, TypeVar, cast

import meteorjson as orjson

from dogcat._archive import ArchivePartition, partition_archivable
from dogcat._compaction import RecordSizes, should_compact
from dogcat._diff import field_value, tracked_changes
from dogcat._events import EventEmitterMixin
from dogcat._id_resolve import resolve_partial_id
from dogcat._indexes import rebuild_indexes
from dogcat._jsonl_io import (
    append_jsonl_payload,
    atomic_rewrite_jsonl,
    split_and_rewrite_jsonl,
)
from dogcat._lazy_issues import LazyIssueMap
from dogcat._persistence import compact_snapshot
from dogcat._queries import children_of, dangling_dependencies, filter_issues
from dogcat._records import (
    classify_archived_line,
    dependency_to_record,
    link_to_record,
    parse_dependency_record,
    parse_link_record,
    record_key,
)
from dogcat._schema import warn_if_records_from_newer_version
from dogcat.constants import (
    DOGCATS_DIR_NAME,
    ISSUES_FILENAME,
    LOCK_FILENAME,
    TRACKED_FIELDS,
)
from dogcat.event_log import (
    EVENT_LINE_PREFIX,
    build_removal_record,
    is_removal_record,
    moved_to,
)
from dogcat.locking import advisory_file_lock
from dogcat.models import (
    DEP_TYPE_FIELD,
    Dependency,
    DependencyType,
    FilterSpec,
    Issue,
    IssueType,
    Link,
    LinkType,
    Status,
    UpdateRequest,
    classify_record,
    enum_wire_value,
    issue_to_dict,
    link_type_value,
    validate_priority,
)
from dogcat.models_serde import precheck_issue_record
from dogcat.write_hook import WriteHookRejectedError, run_pre_write_hook

if TYPE_CHECKING:
    # JSONLStorage.list hides the builtin in the annotations of its methods.
    import builtins
    from collections.abc import Callable, Generator, Sequence
    from contextlib import AbstractContextManager
    from typing import Concatenate, ParamSpec


@dataclasses.dataclass(frozen=True)
class ArchiveStats:
    """Counts returned by :meth:`JSONLStorage.archive`."""

    issues: int
    dependencies: int
    links: int
    archive_path: Path


# Per-field coercion table for JSONLStorage.update()
def _coerce_priority(key: str, value: Any) -> Any:
    # bool is an int subclass — exclude it so True/False don't slip through.
    if isinstance(value, bool) or not isinstance(value, int):
        msg = (
            f"{key} must be an int between 0 and 4, "
            f"got {type(value).__name__}: {value!r}"
        )
        raise TypeError(msg)
    validate_priority(value)
    return value


def _coerce_status(key: str, value: Any) -> Any:
    if isinstance(value, str):
        return Status(value)
    if isinstance(value, Status):
        return value
    msg = f"{key} must be a Status enum or string, got {type(value).__name__}"
    raise TypeError(msg)


def _coerce_issue_type(key: str, value: Any) -> Any:
    if isinstance(value, str):
        return IssueType(value)
    if isinstance(value, IssueType):
        return value
    msg = f"{key} must be an IssueType enum or string, got {type(value).__name__}"
    raise TypeError(msg)


def _coerce_original_type(key: str, value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        return IssueType(value)
    if isinstance(value, IssueType):
        return value
    msg = f"{key} must be an IssueType, str, or None, got {type(value).__name__}"
    raise TypeError(msg)


def _coerce_labels(key: str, value: Any) -> Any:
    if not isinstance(value, list):
        msg = f"{key} must be a list of strings, got {type(value).__name__}"
        raise TypeError(msg)
    items = cast("list[Any]", value)
    if not all(isinstance(item, str) for item in items):
        msg = f"{key} must be a list of strings, got non-string items"
        raise TypeError(msg)
    return cast("list[str]", value)


def _coerce_metadata(key: str, value: Any) -> Any:
    if not isinstance(value, dict):
        msg = f"{key} must be a dict, got {type(value).__name__}"
        raise TypeError(msg)
    return cast("dict[str, Any]", value)


def _coerce_list(key: str, value: Any) -> Any:
    if not isinstance(value, list):
        msg = f"{key} must be a list, got {type(value).__name__}"
        raise TypeError(msg)
    return cast("list[Any]", value)


_UPDATE_COERCERS: dict[str, Callable[[str, Any], Any]] = {
    "priority": _coerce_priority,
    "status": _coerce_status,
    "issue_type": _coerce_issue_type,
    "original_type": _coerce_original_type,
    "labels": _coerce_labels,
    "metadata": _coerce_metadata,
    "comments": _coerce_list,
}

# Fields that must be a plain string or None.
_STRING_OR_NONE_UPDATE_FIELDS: frozenset[str] = frozenset(
    {
        "title",
        "description",
        "owner",
        "parent",
        "notes",
        "closed_reason",
        "deleted_reason",
        "design",
        "acceptance",
        "external_ref",
        "updated_by",
        "closed_by",
        "deleted_by",
    },
)


_R = TypeVar("_R")

# Bytes of headroom below the compaction threshold at which a mutation warms
# the default-branch memo before taking the lock. Covers an ordinary update; one that
# supersedes more runs the git check under the lock, once per instance, rather than
# skip compaction.
_BRANCH_CHECK_MARGIN_BYTES = 16 * 1024
if TYPE_CHECKING:
    _P = ParamSpec("_P")


def _mutating(
    method: Callable[Concatenate[JSONLStorage, _P], _R],
) -> Callable[Concatenate[JSONLStorage, _P], _R]:
    """Run a storage method as one :meth:`JSONLStorage._mutation`.

    The method's reads (resolve, existence and tombstone checks, dependency-cycle and
    parent-cycle walks) and its append then all happen under the lock against current
    file state.
    """

    @functools.wraps(method)
    def wrapper(self: JSONLStorage, *args: _P.args, **kwargs: _P.kwargs) -> _R:
        with self._mutation():  # pyright: ignore[reportPrivateUsage]
            return method(self, *args, **kwargs)

    return wrapper


def _fingerprint(st: os.stat_result) -> tuple[int, int, int]:
    """Return ``(st_ino, st_mtime_ns, st_size)``, which changes when the file does.

    The inode is included because a whole-file rewrite (another process compacting,
    ``git checkout``) replaces the file by rename.
    """
    return (st.st_ino, st.st_mtime_ns, st.st_size)


def _removed_version(issue: Issue) -> tuple[datetime, list[datetime]]:
    """Return what a removal event records about the version that is removed."""
    return issue.updated_at, [comment.created_at for comment in issue.comments]


def _is_id_collision(data: dict[str, Any], created_at_by_id: dict[str, str]) -> bool:
    """Report whether ``data`` shares a full_id but not a ``created_at``.

    Replay, which keeps the last record for an id, collapses such a pair into one entry,
    hiding a hash collision (or a hand-edit / merge that duplicated an id). The id is
    composed from the raw ``namespace``/``id`` fields rather than from
    :func:`precheck_issue_record`, because the verdict must not depend on the
    record being well-formed enough to materialize. Runs before the precheck
    so a record that fails it still counts toward the verdict.
    """
    issue_id = data.get("id", "")
    if not issue_id:
        return False
    namespace = data.get("namespace", "")
    full_id = f"{namespace}-{issue_id}" if namespace else issue_id
    created_at = data.get("created_at", "")
    prior = created_at_by_id.get(full_id)
    if prior is None:
        created_at_by_id[full_id] = created_at
        return False
    return prior != created_at


class JSONLStorage(EventEmitterMixin):
    """Manages atomic JSONL storage for issues."""

    def __init__(
        self,
        path: str = f"{DOGCATS_DIR_NAME}/{ISSUES_FILENAME}",
        create_dir: bool = False,
    ) -> None:
        """Initialize storage.

        Args:
            path: Path to the JSONL storage file (default: .dogcats/issues.jsonl)
            create_dir: If True, create the directory if it doesn't exist.
                       If False (default), raise an error if directory doesn't exist.
        """
        self.path = Path(path)
        self.dogcats_dir = self.path.parent
        # Lazy map: raw record dicts materialize to Issue on first access, so
        # ID-targeted commands don't construct the whole store. Records are
        # validated at load by precheck_issue_record in _load.
        self._issues: LazyIssueMap = LazyIssueMap()
        self._dependencies: list[Dependency] = []
        self._links: list[Link] = []
        # Records whose record_type is set to something this dcat does not
        # model — a record type written by a newer release. Kept as raw dicts and
        # re-emitted by every whole-file rewrite; nothing else reads them. They are NOT
        # _bad_lines: those are malformed lines, and being recorded there is what used
        # to delete these on the next write.
        self._preserved: list[dict[str, Any]] = []
        # Indexes for O(1) dependency/link lookups
        self._deps_by_issue: dict[str, list[Dependency]] = {}
        self._deps_by_depends_on: dict[str, list[Dependency]] = {}
        self._links_by_from: dict[str, list[Link]] = {}
        self._links_by_to: dict[str, list[Link]] = {}
        self._children_by_parent: dict[str, list[str]] = {}
        # Bytes in the file and how many are superseded, for compaction decisions
        self._sizes = RecordSizes()
        # Non-blank lines, malformed ones included, at the last load or rewrite
        self._loaded_lines: int = 0
        # When set, _append() buffers records here instead of writing to disk;
        # the batch() context manager flushes everything in one locked write.
        self._batch_records: list[dict[str, Any]] | None = None
        # Memoized result of _is_default_branch(); cached per-instance because
        # CLI commands construct a fresh JSONLStorage per invocation and the
        # branch can't legitimately change mid-command.
        self._default_branch_cache: bool | None = None

        if create_dir:
            self.dogcats_dir.mkdir(parents=True, exist_ok=True)
        elif not self.dogcats_dir.exists():
            msg = (
                f"Directory '{self.dogcats_dir}' does not exist. "
                f"Run 'dcat init' first to create the store."
            )
            raise ValueError(
                msg,
            )

        self._lock_path = self.dogcats_dir / LOCK_FILENAME
        self._needs_compaction = False  # Set when malformed last line is skipped
        # Malformed lines skipped during _load() — preserved (with line number and
        # reason) so doctor can report a count and ``dcat repair-jsonl`` can copy them
        # to a sidecar file before compaction drops them.
        self._bad_lines: list[tuple[int, bytes, str]] = []
        # Set by _load when two issue records share a full_id but disagree on
        # created_at — the hash-collision shape check_id_uniqueness reports.
        # Derived during the load pass so doctor doesn't re-parse the file.
        self._id_collision = False
        # Fingerprint (see _current_stat) of the file as this instance last read it: set
        # by _load, and moved forward after each of our own writes made from up-to-date
        # memory. A mismatch means another process wrote since, so _mutation reloads
        # before computing a write, and check_id_uniqueness re-reads before answering.
        self._load_stat: tuple[int, int, int] | None = None
        # Depth of _locked() nesting: the advisory lock is not re-entrant
        # (each acquire opens a fresh fd), so only the outermost level takes it.
        self._lock_depth = 0
        # True while the lock is held and memory has been brought up to date
        # with the file under it — the condition every write must meet.
        self._fresh_under_lock = False
        # issue_ids seen on event records, collected only when _load is called
        # with collect_event_issue_ids=True (prune_tombstones). None means the
        # last load did not collect them.
        self._event_issue_ids: set[str] | None = None

        from dogcat.event_log import EventLog

        self._event_log = EventLog(self.dogcats_dir)

        if self.path.exists():
            self._load()

    def _load(self, *, collect_event_issue_ids: bool = False) -> None:
        """Load issues from JSONL file into memory.

        Replays the append-only log: later issue records override earlier ones
        (the last record for an ID is kept).  Dependency and link records may have an
        ``"op"`` field (``"add"`` or ``"remove"``); the default is ``"add"``
        for backwards compatibility with files written before append-only mode.

        Malformed lines (any position) are logged as warnings and skipped so
        the CLI keeps working after a crash, disk-full, or partial write.
        Skipped lines are recorded on ``self._bad_lines`` so doctor can report the count
        and ``dcat repair-jsonl`` can preserve them in a ``.bad`` sidecar before
        compaction drops them.

        A record with a ``record_type`` this dcat does not model goes to
        ``self._preserved`` instead — it is well-formed JSON we simply cannot interpret,
        so it is neither parsed nor treated as damage.

        Args:
            collect_event_issue_ids: Gather the ``issue_id`` of every event
                record into ``self._event_issue_ids``. Off by default because
                it costs the event-line fast path below — only
                ``prune_tombstones`` needs it, and collecting it here saves it
                a second full parse of the file.
        """
        # Every piece of state is built in locals and swapped in at the end, so a read
        # that fails (file briefly gone during a git checkout) or a reader on another
        # thread never reads an emptied or half-built store.
        issues = LazyIssueMap()
        preserved: list[dict[str, Any]] = []
        bad_lines: list[tuple[int, bytes, str]] = []
        needs_compaction = False
        event_issue_ids: set[str] | None = set() if collect_event_issue_ids else None
        # created_at per full_id, kept only for the duration of this pass:
        # check_id_uniqueness needs the verdict, not the map.
        created_at_by_id: dict[str, str] = {}
        id_collision = False

        # Use sets keyed by identity tuple for efficient add/remove replay
        dep_map: dict[tuple[str, str, str], Dependency] = {}
        link_map: dict[tuple[str, str, str], Link] = {}
        line_count = 0
        sizes = RecordSizes()
        # Collect successfully-parsed records so the shared schema helper can
        # warn (once) if any was written by a newer tool.
        parsed_records: list[dict[str, Any]] = []

        try:
            with self.path.open("rb") as f:
                # Before the read, and of the open file: a write or a rename that
                # comes later gives another fingerprint, so the next mutation reloads.
                load_stat = _fingerprint(os.fstat(f.fileno()))
                lines = f.readlines()
        except OSError as e:
            msg = f"Failed to read store file: {e}"
            raise RuntimeError(msg) from e

        # Strip trailing empty lines so we can identify the true last line
        while lines and not lines[-1].strip():
            lines.pop()

        for line_idx, raw_line in enumerate(lines):
            line = raw_line.strip()
            if not line:
                continue

            line_count += 1

            # Fast path: event records are read lazily by EventLog and only skipped
            # here, yet they make up half or more of a mature store's lines — do not
            # parse them with orjson. The endswith guard keeps a truncated event line
            # (crash mid-append) on the slow path so it is still recorded in _bad_lines
            # and sets _needs_compaction. Trade-offs: event lines written with a
            # different key order fall through to the (correct) slow path, and skipped
            # events are excluded from the newer-version check below — acceptable, since
            # every dcat mutation except an archive that writes an event also writes an
            # issue/dependency/link record with the same dcat_version.
            if (
                not collect_event_issue_ids
                and line.startswith(EVENT_LINE_PREFIX)
                and line.endswith(b"}")
            ):
                sizes.add(None, len(raw_line))
                continue

            try:
                raw_data = orjson.loads(line)
                if not isinstance(raw_data, dict):
                    msg = f"expected JSON object, got {type(raw_data).__name__}"
                    raise TypeError(msg)
                data = cast("dict[str, Any]", raw_data)
                parsed_records.append(data)
                rtype = classify_record(data)
                # ``event`` records are loaded lazily by EventLog.read and
                # skipped during issue replay.
                if rtype == "event":
                    if event_issue_ids is not None:
                        event_issue_id = data.get("issue_id", "")
                        if event_issue_id and not is_removal_record(data):
                            event_issue_ids.add(event_issue_id)
                    sizes.add(None, len(raw_line))
                    continue
                if rtype == "link":
                    parse_link_record(data, link_map)
                elif rtype == "dependency":
                    parse_dependency_record(data, dep_map)
                elif rtype == "unknown":
                    # An explicit record_type outside the known set: a record type a
                    # newer dcat writes. Kept verbatim and re-emitted by every rewrite.
                    # Parsing it as an issue is what used to erase it — it fails on the
                    # missing title, is recorded in _bad_lines, and the next _append
                    # compacts it away. A record with NO record_type is
                    # field-sniffed into issue/dependency/link and never reaches this
                    # branch.
                    preserved.append(data)
                else:
                    # Runs before precheck_issue_record so a record that fails
                    # the precheck still counts toward the collision verdict,
                    # matching the raw scan check_id_uniqueness used to do.
                    if rtype == "issue" and _is_id_collision(data, created_at_by_id):
                        id_collision = True
                    # Default: treat as an issue record (the last record for an id
                    # is kept).
                    issues.set_raw(precheck_issue_record(data), data)
                # Last, so that a record the parsers reject is not counted.
                sizes.add(
                    record_key(data, rtype),
                    len(raw_line),
                    removes=data.get("op") == "remove",
                )
            except (
                orjson.JSONDecodeError,
                ValueError,
                KeyError,
                AttributeError,
                TypeError,
            ) as e:
                logging.getLogger(__name__).warning(
                    "Skipping malformed JSONL line %d in %s: %s",
                    line_idx + 1,
                    self.path,
                    e,
                )
                bad_lines.append((line_idx + 1, raw_line, str(e)))
                needs_compaction = True

        self._issues = issues
        self._dependencies = list(dep_map.values())
        self._links = list(link_map.values())
        self._preserved = preserved
        self._bad_lines = bad_lines
        self._needs_compaction = needs_compaction
        self._id_collision = id_collision
        self._event_issue_ids = event_issue_ids
        self._loaded_lines = line_count
        self._sizes = sizes
        self._load_stat = load_stat
        self._rebuild_indexes()

        # Warn (once per load) if any record was written by a newer tool than
        # the one currently running — readers ignore unknown fields but new
        # semantics may not be honored. See dogcat._schema.
        warn_if_records_from_newer_version(parsed_records, source=str(self.path))

    def _current_stat(self) -> tuple[int, int, int] | None:
        """Return the :func:`_fingerprint` of the store, None if absent."""
        try:
            return _fingerprint(self.path.stat())
        except OSError:
            return None

    def _rebuild_indexes(self) -> None:
        """Rebuild dependency, link, and parent indexes from the source lists.

        The actual computation is in :func:`dogcat._indexes.rebuild_indexes`; this
        method is just a thin adapter that copies the resulting maps onto ``self`` so
        existing attribute-style access keeps working.
        """
        indexes = rebuild_indexes(
            self._issues.iter_id_parent(), self._dependencies, self._links
        )
        self._deps_by_issue = indexes.deps_by_issue
        self._deps_by_depends_on = indexes.deps_by_depends_on
        self._links_by_from = indexes.links_by_from
        self._links_by_to = indexes.links_by_to
        self._children_by_parent = indexes.children_by_parent

    def _file_lock(self) -> AbstractContextManager[None]:
        """Acquire an advisory lock for exclusive writes."""
        return advisory_file_lock(self._lock_path)

    @contextlib.contextmanager
    def _locked(self) -> Generator[None]:
        """Hold the advisory lock; a nested call reuses the outer acquisition."""
        if self._lock_depth:
            self._lock_depth += 1
            try:
                yield
            finally:
                self._lock_depth -= 1
            return
        with self._file_lock():
            self._lock_depth = 1
            try:
                yield
            finally:
                self._lock_depth = 0
                self._fresh_under_lock = False

    def _warm_branch_memo(self) -> None:
        """Settle the default-branch memo before the lock is taken.

        The check forks ``git``, and no subprocess may run while the lock is
        held: every waiter polls at 50ms and aborts at 30s. A
        changed file may mean a ``git checkout`` moved this long-lived process
        to another branch, so the memo is dropped then. It is
        warmed only when the store is within ``_BRANCH_CHECK_MARGIN_BYTES`` of
        compacting, which keeps ordinary writes free of the fork.
        """
        if self._current_stat() != self._load_stat:
            self._default_branch_cache = None
        if should_compact(
            self._sizes.total + _BRANCH_CHECK_MARGIN_BYTES,
            self._sizes.superseded + _BRANCH_CHECK_MARGIN_BYTES,
        ):
            self._is_default_branch()

    @contextlib.contextmanager
    def _mutation(self) -> Generator[None]:
        """Hold the lock with memory brought up to date, for one mutation.

        A long-lived process (the TUI) keeps the state it loaded at start or
        last refresh. Computing a write from that state and appending it would
        put back every field another process changed since: an external close
        reverted, a tombstone revived, a comment dropped. So the outermost
        mutation reloads under the lock when the file's fingerprint has moved, and every
        check and record that follows uses current data.

        If the mutation raises, memory may contain a half-applied change that was never
        written to disk, so it is reloaded rather than left to appear in reads and the
        next write.
        """
        if self._lock_depth == 0:
            self._warm_branch_memo()
        with self._locked():
            outermost = not self._fresh_under_lock
            if outermost:
                if self.path.exists() and self._current_stat() != self._load_stat:
                    self._load()
                self._fresh_under_lock = True
            try:
                yield
            except BaseException:
                if outermost and self.path.exists():
                    self._load()
                raise

    def _save(
        self,
        *,
        _reload: bool = True,
        _prune_event_ids: set[str] | None = None,
        _rename_event_ids: dict[str, str] | None = None,
    ) -> None:
        """Compact: rewrite the entire file with only current state.

        Eliminates superseded issue records and removed dependencies/links.

        Args:
            _reload: If True (default), reload from disk under the lock
                before writing so that records appended by other processes
                since our last ``_load()`` are not discarded.  Pass False
                when the caller has already modified in-memory state (e.g.
                removing dependencies) and that modification is the
                authoritative source of truth.
            _prune_event_ids: If set, drop event records whose ``issue_id``
                is in this set (used by ``prune_tombstones``).
            _rename_event_ids: If set, rewrite ``issue_id`` in event records
                according to this old→new mapping (used by ``change_namespace``).
        """
        with self._locked():
            self._save_locked(
                _reload=_reload,
                _prune_event_ids=_prune_event_ids,
                _rename_event_ids=_rename_event_ids,
            )

    def _save_locked(
        self,
        *,
        _reload: bool = True,
        _prune_event_ids: set[str] | None = None,
        _rename_event_ids: dict[str, str] | None = None,
        _extra_records: builtins.list[dict[str, Any]] | None = None,
    ) -> None:
        """Body of :meth:`_save` that assumes the advisory lock is already held.

        Use this from inside an existing ``self._locked()`` context to
        avoid re-entering the advisory lock (which would deadlock since
        ``advisory_file_lock`` opens a fresh fd each time).
        """
        if _reload and self.path.exists():
            self._load()

        sizes = RecordSizes()

        def _write(tmp_file: IO[bytes]) -> int:
            count = compact_snapshot(
                tmp_file,
                issues=self._issues.values(),
                dependencies=self._dependencies,
                links=self._links,
                source=self.path,
                preserved=self._preserved,
                prune_event_ids=_prune_event_ids,
                rename_event_ids=_rename_event_ids,
                sizes=sizes,
            )
            for record in _extra_records or []:
                line = orjson.dumps(record) + b"\n"
                tmp_file.write(line)
                sizes.add(record_key(record, classify_record(record)), len(line))
                count += 1
            return count

        line_count = atomic_rewrite_jsonl(self.path, self.dogcats_dir, _write)
        self._loaded_lines = line_count
        self._sizes = sizes
        # The file now contains exactly what is in memory: malformed lines are gone and
        # nothing external is pending.
        self._needs_compaction = False
        self._load_stat = self._current_stat()

    def _run_pre_write_hook(self, payload: bytes) -> None:
        """Run the user's ``pre_write_hook`` before ``payload`` is appended.

        Runs ahead of the compaction that drops a malformed last line in
        :meth:`_append`, which would otherwise write the rejected records to
        disk from memory. On rejection the in-memory state is reloaded from
        disk: the mutation has already been applied there, and a long-lived
        process (the TUI) would otherwise show the rejected change and flush
        it with its next write.
        """
        try:
            run_pre_write_hook(payload, self.path)
        except WriteHookRejectedError:
            if self.path.exists():
                self.reload()
            else:
                self._issues.clear()
                self._dependencies.clear()
                self._links.clear()
                self._rebuild_indexes()
            raise

    def _append(self, records: builtins.list[dict[str, Any]]) -> None:
        """Append records to the JSONL file without rewriting it.

        Builds the payload in memory first and writes it in a single call
        so that a partial write (e.g. disk full) never leaves a truncated
        JSON line in the file.  If the file doesn't end with a newline
        (e.g. from a prior truncated write), a newline is prepended to
        avoid concatenating with the malformed last line.

        When :meth:`batch` is active the records are buffered and written when the batch
        context exits, so a multi-id ``dcat close`` only needs one lock + one fsync +
        one compaction check.

        Args:
            records: List of dicts to serialize and append as JSONL lines.
        """
        if self._batch_records is not None:
            self._batch_records.extend(records)
            return

        # Pre-serialize so the hook receives exactly the bytes that get written, and the
        # file write is a single operation.
        lines = [orjson.dumps(r) + b"\n" for r in records]
        payload = b"".join(lines)
        self._run_pre_write_hook(payload)

        # Inside a mutation the lock is already held and _mutation did this on the
        # way in.
        if self._lock_depth == 0:
            self._warm_branch_memo()

        with self._locked():
            # A caller outside _mutation computed these records from memory
            # that may be stale; it still appends, but must not move the
            # fingerprint forward, or the next mutation would skip the reload.
            fresh = self._fresh_under_lock and self._current_stat() == self._load_stat
            append_jsonl_payload(self.path, payload)
            for record, line in zip(records, lines, strict=True):
                self._sizes.add(
                    record_key(record, classify_record(record)),
                    len(line),
                    removes=record.get("op") == "remove",
                )
            if fresh:
                self._load_stat = self._current_stat()
            # A load that skipped a malformed line set _needs_compaction; the rewrite
            # drops that line so it is not left between valid records. Both rewrites
            # reload from disk under this lock first, so they write the file's state
            # (our append included), never this process's memory.
            # Eligibility check + compaction must run under the same lock the append
            # used. Otherwise two processes can both read counts that look
            # stale-and-eligible and rewrite the file twice.
            if self._needs_compaction or (
                should_compact(self._sizes.total, self._sizes.superseded)
                and self._is_default_branch()
            ):
                self._save_locked()

    @contextlib.contextmanager
    def batch(self) -> Generator[None]:
        """Defer file writes until the context exits.

        Inside the block every mutation that goes through :meth:`_append` (or
        :meth:`_append_with_event`) records its serialized payload in memory
        instead of acquiring the advisory lock and writing to disk. On exit the
        full buffer is appended in one locked write and the compaction check
        runs once. Re-entering an active batch is a no-op.

        Exception semantics: when the ``with`` block raises, the buffered
        records are still flushed in ``finally``. This is a best-effort
        save — the in-memory state already reflects the mutations, and
        flushing keeps disk consistent with memory rather than dropping
        completed writes that happened before the exception. Callers that need
        all-or-nothing semantics must roll back the in-memory state themselves before
        re-raising.
        """
        if self._batch_records is not None:
            yield
            return
        # The whole batch runs as one mutation: the lock is held from the first read to
        # the flush, so every buffered record is computed from current state and nothing
        # is written in between.
        with self._mutation():
            self._batch_records = []
            try:
                yield
            finally:
                pending = self._batch_records
                self._batch_records = None
                if pending:
                    self._append(pending)

    def _is_default_branch(self) -> bool:
        """Return whether the working tree is on a default branch (memoized).

        Each ``dcat`` invocation forks ``git symbolic-ref`` per compaction check,
        so a 26-id ``dcat close`` ran 26 forks. The result can't change
        mid-command (we're not switching branches under our own feet), so we
        memoize it on the instance — fresh storage per CLI invocation. The detection
        itself is in :mod:`dogcat._branch`.
        """
        if self._default_branch_cache is None:
            from dogcat._branch import is_default_branch

            self._default_branch_cache = is_default_branch(self.dogcats_dir)
        return self._default_branch_cache

    # _build_event_record / _append_with_event are defined in EventEmitterMixin
    # (dogcat._events).

    def _tracked_changes(
        self,
        old_values: dict[str, Any],
        new_values: dict[str, Any],
    ) -> dict[str, dict[str, Any]]:
        """Compute tracked field changes between old and new values."""
        # Restrict to fields present in old_values to preserve historical
        # behavior (only diff what the caller knew to compare).
        return tracked_changes(
            old_values, new_values, TRACKED_FIELDS & frozenset(old_values)
        )

    @_mutating
    def create(self, issue: Issue) -> Issue:
        """Create a new issue.

        Args:
            issue: The issue to create

        Returns:
            The created issue

        Raises:
            ValueError: If ID already exists or issue is invalid
        """
        from dogcat.models import validate_issue

        if issue.full_id in self._issues:
            msg = f"Issue with ID {issue.full_id} already exists"
            raise ValueError(msg)

        validate_issue(issue)

        self._issues[issue.full_id] = issue
        if issue.parent:
            self._children_by_parent.setdefault(issue.parent, []).append(issue.full_id)

        # Build creation event alongside the issue record so this takes one
        # lock + one fsync instead of two.
        changes: dict[str, dict[str, Any]] = {}
        for field_name in TRACKED_FIELDS:
            value = getattr(issue, field_name, None)
            if value is not None and value not in ([], ""):
                changes[field_name] = {
                    "old": None,
                    "new": field_value(value),
                }
        event_record = self._build_event_record(
            "created", issue, changes, by=issue.created_by
        )
        self._append_with_event([issue_to_dict(issue)], event_record)

        return issue

    @_mutating
    def create_issue(
        self,
        *,
        title: str,
        namespace: str,
        description: str | None = None,
        status: Status = Status.OPEN,
        priority: int = 2,
        issue_type: IssueType = IssueType.TASK,
        owner: str | None = None,
        parent: str | None = None,
        labels: builtins.list[str] | None = None,
        external_ref: str | None = None,
        design: str | None = None,
        acceptance: str | None = None,
        notes: str | None = None,
        duplicate_of: str | None = None,
        created_by: str | None = None,
        metadata: dict[str, Any] | None = None,
        timestamp: datetime | None = None,
        depends_on: Sequence[str] = (),
        blocks: Sequence[str] = (),
    ) -> Issue:
        """Generate an ID, build an :class:`Issue`, and persist it.

        Does the whole construction step — namespace lookup, IDGenerator,
        ``generate_issue_id``, building the Issue, ``create`` — so a caller never
        generates an id itself. Validating ``parent`` and ``duplicate_of`` stays with
        the caller.

        ``depends_on`` and ``blocks`` are ids, partial or full, of the issues to add
        dependencies on and from. They are checked before anything is written, and the
        issue and its dependencies are saved in one write, so a refused dependency
        leaves the store unchanged.

        Every other parameter maps onto the :class:`~dogcat.models.Issue` field of
        the same name; see that class for field semantics and defaults
        (``status`` defaults to ``OPEN``, ``priority`` to 2 / Medium). Four
        parameters do more than a plain assignment: ``timestamp`` seeds both
        the ID generator and the issue's own timestamps, defaulting to now in
        the local timezone — pass it explicitly for deterministic IDs in
        tests and imports; ``duplicate_of`` is stored verbatim and is *not*
        validated to exist here; ``labels`` and ``metadata`` are copied into
        fresh containers so the caller's list/dict is never aliased onto the
        persisted issue.

        Returns:
            The created and persisted issue.

        Raises:
            ValueError: If an issue in ``depends_on`` or ``blocks`` does not exist or
                the two would create a dependency cycle. Also propagated from
                :meth:`create` when the generated ID already exists or the built issue
                fails validation.
        """
        from dogcat.deps import would_create_cycle
        from dogcat.idgen import IDGenerator

        dependency_ids = [self._resolve_or_raise(i) for i in depends_on]
        blocked_ids = [self._resolve_or_raise(i) for i in blocks]
        for blocked_id in blocked_ids:
            for dependency_id in dependency_ids:
                # The new issue connects the two, so there is a cycle if the one it
                # depends on already depends on the one it blocks.
                if would_create_cycle(self, blocked_id, dependency_id):
                    msg = (
                        f"Cannot create an issue that depends on {dependency_id} and "
                        f"blocks {blocked_id}: it would create a dependency cycle"
                    )
                    raise ValueError(msg)

        ts = timestamp or datetime.now().astimezone()
        idgen = IDGenerator(existing_ids=self.get_issue_ids(), namespace=namespace)
        issue_id = idgen.generate_issue_id(
            title,
            timestamp=ts,
            namespace=namespace,
        )
        issue = Issue(
            id=issue_id,
            title=title,
            namespace=namespace,
            description=description,
            status=status,
            priority=priority,
            issue_type=issue_type,
            owner=owner,
            parent=parent,
            labels=list(labels) if labels else [],
            external_ref=external_ref,
            design=design,
            acceptance=acceptance,
            notes=notes,
            duplicate_of=duplicate_of,
            created_by=created_by,
            metadata=dict(metadata) if metadata else {},
            created_at=ts,
            updated_at=ts,
        )
        with self.batch():
            created = self.create(issue)
            for dependency_id in dependency_ids:
                self.add_dependency(
                    created.full_id, dependency_id, "blocks", created_by=created_by
                )
            for blocked_id in blocked_ids:
                self.add_dependency(
                    blocked_id, created.full_id, "blocks", created_by=created_by
                )
        return created

    def _refuse_parent_cycle(self, issue_id: str, parent_id: str) -> None:
        """Raise if making ``parent_id`` the parent of ``issue_id`` creates a cycle.

        The new parent may not be the issue itself or any of its descendants,
        so the walk goes up from ``parent_id`` and fails if it reaches
        ``issue_id``. A cycle already further up the chain (from a merge or a hand edit)
        ends the walk rather than hanging it; ``dcat doctor`` reports that one.

        Raises:
            ValueError: If the new parent link would create a parent cycle.
        """
        if parent_id == issue_id:
            msg = f"Cannot set parent of {issue_id} to itself"
            raise ValueError(msg)
        seen: set[str] = set()
        node: str | None = parent_id
        while node and node not in seen:
            if node == issue_id:
                msg = (
                    f"Cannot set parent of {issue_id} to {parent_id}: "
                    f"{parent_id} is a descendant of {issue_id}, so this "
                    "would create a parent cycle"
                )
                raise ValueError(msg)
            seen.add(node)
            ancestor = self._issues.get(node)
            node = ancestor.parent if ancestor else None

    def _cascade_id_rename(
        self, old_full_id: str, new_full_id: str
    ) -> builtins.list[dict[str, Any]]:
        """Rewrite every reference to ``old_full_id`` as ``new_full_id``.

        Walks the three reference collections (issues for parent /
        duplicate_of, dependency endpoints, link endpoints) and mutates
        each touched record in place. Returns the list of JSONL records
        the caller should append to persist the cascade. The caller must re-key the
        issue map and rebuild the indexes.
        """
        records: list[dict[str, Any]] = []
        now = datetime.now().astimezone()

        for other in self._issues.values():
            changed = False
            if other.parent == old_full_id:
                other.parent = new_full_id
                changed = True
            if other.duplicate_of == old_full_id:
                other.duplicate_of = new_full_id
                changed = True
            if changed:
                other.updated_at = now
                records.append(issue_to_dict(other))

        for dep in self._dependencies:
            changed = False
            if dep.issue_id == old_full_id:
                dep.issue_id = new_full_id
                changed = True
            if dep.depends_on_id == old_full_id:
                dep.depends_on_id = new_full_id
                changed = True
            if changed:
                records.append(dependency_to_record(dep))

        for link in self._links:
            changed = False
            if link.from_id == old_full_id:
                link.from_id = new_full_id
                changed = True
            if link.to_id == old_full_id:
                link.to_id = new_full_id
                changed = True
            if changed:
                records.append(link_to_record(link))

        return records

    def _resolve_or_raise(self, issue_id: str, *, label: str = "Issue") -> str:
        """Resolve ``issue_id`` to a full id or raise ``ValueError``.

        Every mutation method (update / close / reopen / delete / dependency
        / link / comment) enters through here, so the not-found message has
        one wording. ``label`` swaps in a more specific noun
        (``"Parent issue"``, ``"Comment"``).
        """
        resolved = self.resolve_id(issue_id)
        if resolved is None:
            msg = f"{label} {issue_id} not found"
            raise ValueError(msg)
        return resolved

    def resolve_id(self, partial_id: str) -> str | None:
        """Resolve a partial ID to a full issue ID.

        Supports multiple formats:
        - Full ID: "dc-3hup" -> "dc-3hup"
        - Hash only: "3hup" -> "dc-3hup"
        - End of the hash: "hup" -> matches if unique

        Args:
            partial_id: Full or partial issue ID

        Returns:
            The full issue ID, or None if not found

        Raises:
            ValueError: If partial ID matches multiple issues (ambiguous)
        """
        return resolve_partial_id(partial_id, self._issues, kind="issues")

    def get(self, issue_id: str) -> Issue | None:
        """Get an issue by ID.

        Args:
            issue_id: The ID of the issue to retrieve (supports partial IDs)

        Returns:
            The issue, or None if not found. This is the *live* object stored in
            ``LazyIssueMap``, not a copy — mutating a field on it changes in-memory
            store state with nothing written to disk, so the next read in this process
            returns the edit and a fresh process does not. Go through
            :meth:`update` to persist, or ``copy.deepcopy`` to experiment.
        """
        resolved_id = self.resolve_id(issue_id)
        if resolved_id:
            return self._issues.get(resolved_id)
        return None

    def is_empty(self) -> bool:
        """Report whether the store contains no issue records.

        Counts tombstoned and closed records, matching ``list()`` with no
        filters, so ``is_empty()`` is false exactly when ``list()`` is
        truthy. Unlike ``list()`` it materializes nothing, which is the
        point: callers ask this only to tell an empty store from a
        filtered-to-empty view.
        """
        return len(self._issues) == 0

    def list(
        self,
        filters: FilterSpec | dict[str, Any] | None = None,
    ) -> builtins.list[Issue]:
        """List all issues, optionally filtered.

        Args:
            filters: Either a :class:`FilterSpec` (typed, preferred) or a
                legacy dict with ``status``/``priority``/``type``/``label``/
                ``owner`` keys. ``None`` returns all issues.

        Returns:
            Matching issues. The list is fresh but the ``Issue`` objects in
            it are live store state, with the same mutation caveat as
            :meth:`get`. Note also that ``filters=None`` means *all* issues,
            tombstoned and closed included — nothing here applies the
            default visibility the CLI list commands add on top.
        """
        issues = list(self._issues.values())

        if filters is None:
            return issues

        spec = (
            filters
            if isinstance(filters, FilterSpec)
            else FilterSpec.from_dict(filters)
        )
        return filter_issues(issues, spec)

    # Fields that callers are allowed to modify via update().
    # Internal/identity fields (id, namespace, full_id, created_at, etc.) are excluded.
    UPDATABLE_FIELDS: frozenset[str] = frozenset(
        {
            "title",
            "description",
            "status",
            "priority",
            "issue_type",
            "owner",
            "parent",
            "labels",
            "external_ref",
            "design",
            "acceptance",
            "notes",
            "closed_reason",
            "updated_by",
            "closed_at",
            "closed_by",
            "deleted_at",
            "deleted_by",
            "deleted_reason",
            "original_type",
            "duplicate_of",
            "snoozed_until",
            "metadata",
            "comments",
        },
    )

    @staticmethod
    def _coerce_update_value(key: str, value: Any) -> Any:
        """Type-check + coerce a single ``update()`` field, raising on mismatch.

        Defense against silent corruption from setattr-with-anything:
        ``priority=True`` would pass ``isinstance(int)`` (bool is int);
        ``labels='bug'`` would iterate as ``{'b','u','g'}`` and break
        every label filter; ``status=42`` would store an int.

        Table-driven: each key with a special coercer looks up
        ``_UPDATE_COERCERS``; the remaining string-or-none fields share one
        rule; anything else (datetime fields) passes through for the
        dataclass to validate.
        """
        coercer = _UPDATE_COERCERS.get(key)
        if coercer is not None:
            return coercer(key, value)
        if key in _STRING_OR_NONE_UPDATE_FIELDS:
            if value is not None and not isinstance(value, str):
                msg = f"{key} must be a str or None, got {type(value).__name__}"
                raise TypeError(msg)
            return value
        # Datetime fields are allowed-through; the dataclass validates.
        return value

    @_mutating
    def update(self, issue_id: str, updates: UpdateRequest | dict[str, Any]) -> Issue:
        """Update an issue.

        Args:
            issue_id: The ID of the issue to update (supports partial IDs)
            updates: Either an :class:`~dogcat.models.UpdateRequest` (typed,
                preferred — unknown field names are rejected at construction)
                or a legacy dict of fields to update.

        Returns:
            The updated issue

        Raises:
            ValueError: If the issue doesn't exist, if it is tombstoned
                and ``updates`` would change its status to anything other
                than tombstone (tombstones are immutable), or if a new
                ``parent`` is the issue itself or one of its descendants.

        Note:
            A plain-dict ``updates`` is not validated for field names here: keys outside
            ``UPDATABLE_FIELDS`` are skipped without an error, so a mistyped field name
            is dropped rather than raising. Pass an
            :class:`~dogcat.models.UpdateRequest` to have unknown field
            names rejected — that check runs at its construction, before
            this call.
        """
        updates = updates.to_dict() if isinstance(updates, UpdateRequest) else updates

        resolved_id = self._resolve_or_raise(issue_id)

        issue = self._issues[resolved_id]

        # Refuse to resurrect a tombstoned issue via update(). Without this
        # guard, ``dcat update <id> --status open`` after ``dcat delete``
        # flips a tombstone back to OPEN with deleted_* still populated.
        # ``dcat reopen`` only handles CLOSED→OPEN, not TOMBSTONE→*. The
        # right path for resurrecting a tombstone is a future explicit
        # "undelete" command.
        if issue.status == Status.TOMBSTONE and "status" in updates:
            new_status = updates["status"]
            if isinstance(new_status, str):
                new_status_value = new_status
            else:
                new_status_value = getattr(new_status, "value", new_status)
            if new_status_value != Status.TOMBSTONE.value:
                msg = (
                    f"Issue {issue.full_id} is deleted; "
                    f"refusing to update status to {new_status_value!r}. "
                    f"The status of a deleted issue cannot be changed."
                )
                raise ValueError(msg)

        if "parent" in updates:
            new_parent = self._coerce_update_value("parent", updates["parent"])
            if new_parent:
                self._refuse_parent_cycle(resolved_id, new_parent)

        # Track old parent for index maintenance
        old_parent = issue.parent

        # Capture old values for event emission
        old_values: dict[str, Any] = {
            k: getattr(issue, k, None) for k in updates if k in TRACKED_FIELDS
        }
        old_metadata: dict[str, Any] | None = (
            dict(issue.metadata) if "metadata" in updates else None
        )

        # Update fields — only UPDATABLE_FIELDS are allowed.
        # Each field is type-checked before setattr so update() cannot
        # store a wrong-typed value and corrupt downstream code (e.g. a
        # string ``labels`` would iterate as characters in filters; a
        # bool ``priority`` would pass validate_priority because bool is
        # an int subclass).
        for key, raw_value in updates.items():
            if key not in self.UPDATABLE_FIELDS:
                continue
            setattr(issue, key, self._coerce_update_value(key, raw_value))

        # Handle status transition side effects
        if "status" in updates:
            if issue.status == Status.CLOSED and issue.closed_at is None:
                # Transitioning to closed via update — set closed_at
                issue.closed_at = datetime.now().astimezone()
            elif issue.status != Status.CLOSED and issue.closed_at is not None:
                # Transitioning away from closed — clear closed fields
                issue.closed_at = None
                issue.closed_reason = None
                issue.closed_by = None

        # Maintain parent-child index if parent changed
        if issue.parent != old_parent:
            if old_parent and old_parent in self._children_by_parent:
                children = self._children_by_parent[old_parent]
                if resolved_id in children:
                    children.remove(resolved_id)
                if not children:
                    del self._children_by_parent[old_parent]
            if issue.parent:
                self._children_by_parent.setdefault(issue.parent, []).append(
                    resolved_id,
                )

        issue.updated_at = datetime.now().astimezone()

        # Re-validate after applying updates so length / namespace / control-char
        # rules are enforced symmetrically with create().
        from dogcat.models import validate_issue

        validate_issue(issue)

        new_values = {k: getattr(issue, k, None) for k in old_values}
        changes = self._tracked_changes(old_values, new_values)
        if old_metadata is not None:
            from dogcat.event_log import diff_metadata

            changes.update(diff_metadata(old_metadata, issue.metadata))
        by = updates.get("updated_by") or issue.updated_by
        event_type = "updated"
        if "status" in changes and changes["status"]["new"] == "closed":
            event_type = "closed"
        event_record = self._build_event_record(event_type, issue, changes, by=by)
        self._append_with_event([issue_to_dict(issue)], event_record)

        return issue

    @_mutating
    def update_with(
        self,
        issue_id: str,
        compute: Callable[[Issue], UpdateRequest | dict[str, Any] | None],
    ) -> Issue:
        """Update an issue with values computed from its current state.

        :meth:`update` replaces a whole field. For a list or dict field, a value
        computed before the call can therefore remove what another process added
        in the meantime. Here ``compute`` runs under the lock, after
        the reload, so its result includes every earlier write.

        Args:
            issue_id: The ID of the issue to update (supports partial IDs).
            compute: Receives the current issue and returns the updates, or None
                to write nothing. It must build new lists and dicts: changing the
                issue in place leaves the change out of the event log.

        Returns:
            The updated issue, or the current one if nothing was written.

        Raises:
            ValueError: As for :meth:`update`.
        """
        resolved_id = self._resolve_or_raise(issue_id)
        issue = self._issues[resolved_id]
        updates = compute(issue)
        if updates is None:
            return issue
        return self.update(resolved_id, updates)

    def _reload_before_new_ids(self) -> None:
        """Reload under the lock before issue IDs are changed in memory.

        The reload includes what other processes appended. It also replaces the issue
        objects, so a rejected change does not alter one that the caller has. Inside
        :meth:`batch` it is skipped: the batch reloaded when it began, and its
        changes are not in the file yet, so a reload would lose them.
        """
        if self._batch_records is None and self.path.exists():
            self._load()

    def _rewrite_with_new_ids(
        self,
        records: builtins.list[dict[str, Any]],
        events: builtins.list[dict[str, Any]],
        id_map: dict[str, str],
        removed_versions: dict[str, tuple[datetime, builtins.list[datetime]]],
    ) -> None:
        """Rewrite the store after issue IDs were changed in memory.

        Inside :meth:`batch`, earlier changes are in memory but not in the file, and
        their buffered records still have the old IDs. This rewrite includes those
        changes, and the buffer is emptied, because appending it later would restore
        the issue under its old ID. The hook gets the buffered records
        too, and a rejection discards them along with the new IDs.

        Args:
            records: The changed issue, dependency and link records, for the hook.
            events: The event records of the ID change.
            id_map: Old full ID to new full ID.
            removed_versions: Old full ID to the :func:`_removed_version` from before
                the change.
        """
        pending_records: list[dict[str, Any]] = []
        pending_events: list[dict[str, Any]] = []
        for record in self._batch_records or []:
            if classify_record(record) == "event" and not is_removal_record(record):
                old_id = record["issue_id"]
                pending_events.append(
                    {**record, "issue_id": id_map.get(old_id, old_id)}
                )
            else:
                pending_records.append(record)
        if self._batch_records is not None:
            self._batch_records = []

        removals = [
            build_removal_record(old_id, *removed_versions[old_id], moved_to(new_id))
            for old_id, new_id in id_map.items()
        ]
        all_events = [*pending_events, *events, *removals]
        payload = [*pending_records, *records, *all_events]
        self._run_pre_write_hook(b"".join(orjson.dumps(r) + b"\n" for r in payload))
        self._save_locked(
            _reload=False,
            _rename_event_ids=id_map,
            _extra_records=all_events,
        )

    def change_namespace(
        self,
        issue_id: str,
        new_namespace: str,
        updated_by: str | None = None,
    ) -> Issue:
        """Change an issue's namespace, cascading to all references.

        Updates the namespace field and re-keys the issue.  All other
        issues that reference the old full_id (parent, duplicate_of) are
        patched, as are dependency and link records.

        Args:
            issue_id: The ID of the issue to update (supports partial IDs).
            new_namespace: The new namespace string.
            updated_by: Who is making the change.

        Returns:
            The updated issue with new namespace.

        Raises:
            ValueError: If issue doesn't exist or new ID already taken.
        """
        from dogcat.constants import (
            MAX_NAMESPACE_LEN,
            is_valid_namespace,
        )

        if not is_valid_namespace(new_namespace):
            msg = (
                f"Namespace {new_namespace!r} is invalid "
                f"(must match [A-Za-z0-9_-]+, 1-{MAX_NAMESPACE_LEN} chars)"
            )
            raise ValueError(msg)

        with self._locked():
            self._reload_before_new_ids()

            resolved_id = self._resolve_or_raise(issue_id)

            issue = self._issues[resolved_id]
            old_full_id = issue.full_id
            old_namespace = issue.namespace
            new_full_id = f"{new_namespace}-{issue.id}"

            if old_full_id == new_full_id:
                return issue  # no-op

            if new_full_id in self._issues:
                msg = f"Issue with ID {new_full_id} already exists"
                raise ValueError(msg)

            old_version = _removed_version(issue)
            issue.namespace = new_namespace
            issue.updated_at = datetime.now().astimezone()
            if updated_by:
                issue.updated_by = updated_by

            del self._issues[old_full_id]
            self._issues[new_full_id] = issue

            # Cascade the rename through everything referencing old_full_id.
            changed = self._cascade_id_rename(old_full_id, new_full_id)

            # Rebuild indexes since IDs changed
            self._rebuild_indexes()

            event = self._build_event_record(
                "updated",
                issue,
                {"namespace": {"old": old_namespace, "new": new_namespace}},
                by=updated_by,
            )
            self._rewrite_with_new_ids(
                [issue_to_dict(issue), *changed],
                [event] if event is not None else [],
                {old_full_id: new_full_id},
                {old_full_id: old_version},
            )

        return issue

    def rename_namespace(
        self,
        old_namespace: str,
        new_namespace: str,
        updated_by: str | None = None,
    ) -> builtins.list[Issue]:
        """Rename all issues in a namespace, cascading all references.

        Performs a single file rewrite for the entire batch, unlike calling
        ``change_namespace`` per issue (which rewrites per call).

        Args:
            old_namespace: The namespace to rename from.
            new_namespace: The namespace to rename to.
            updated_by: Who is making the change.

        Returns:
            List of updated issues.

        Raises:
            ValueError: If old namespace has no issues, or any new ID
                would collide with an existing issue.
        """
        with self._locked():
            self._reload_before_new_ids()

            targets = [i for i in self._issues.values() if i.namespace == old_namespace]
            if not targets:
                msg = f"No issues found in namespace '{old_namespace}'"
                raise ValueError(msg)

            # Collision pre-check must complete before the first mutation
            # below: this method rewrites ids in place across issues, deps
            # and links, so raising partway through leaves a half-renamed
            # store in memory with no rollback.
            for issue in targets:
                new_full_id = f"{new_namespace}-{issue.id}"
                if (
                    new_full_id in self._issues
                    and self._issues[new_full_id] is not issue
                ):
                    msg = f"Issue with ID {new_full_id} already exists"
                    raise ValueError(msg)

            id_map: dict[str, str] = {}
            for issue in targets:
                id_map[issue.full_id] = f"{new_namespace}-{issue.id}"

            now = datetime.now().astimezone()
            old_versions = {i.full_id: _removed_version(i) for i in targets}

            for issue in targets:
                old_fid = issue.full_id
                issue.namespace = new_namespace
                issue.updated_at = now
                if updated_by:
                    issue.updated_by = updated_by
                del self._issues[old_fid]
                self._issues[issue.full_id] = issue

            changed_issues: list[Issue] = []
            changed_deps: list[Dependency] = []
            changed_links: list[Link] = []
            for other in self._issues.values():
                changed = False
                if other.parent and other.parent in id_map:
                    other.parent = id_map[other.parent]
                    changed = True
                    other.updated_at = now
                if other.duplicate_of and other.duplicate_of in id_map:
                    other.duplicate_of = id_map[other.duplicate_of]
                    changed = True
                    other.updated_at = now

                if changed:
                    changed_issues.append(other)

            for dep in self._dependencies:
                changed = False
                if dep.issue_id in id_map:
                    dep.issue_id = id_map[dep.issue_id]
                    changed = True
                if dep.depends_on_id in id_map:
                    dep.depends_on_id = id_map[dep.depends_on_id]
                    changed = True

                if changed:
                    changed_deps.append(dep)

            for link in self._links:
                changed = False
                if link.from_id in id_map:
                    link.from_id = id_map[link.from_id]
                    changed = True
                if link.to_id in id_map:
                    link.to_id = id_map[link.to_id]
                    changed = True

                if changed:
                    changed_links.append(link)

            self._rebuild_indexes()
            events = [
                self._build_event_record(
                    "updated",
                    issue,
                    {"namespace": {"old": old_namespace, "new": new_namespace}},
                    by=updated_by,
                )
                for issue in targets
            ]
            # Scan changed records only, not unrelated historical snapshot data.
            records = [issue_to_dict(i) for i in targets]
            target_ids = set(id_map.values())
            records += [
                issue_to_dict(i) for i in changed_issues if i.full_id not in target_ids
            ]
            records += [dependency_to_record(d) for d in changed_deps]
            records += [link_to_record(link) for link in changed_links]
            self._rewrite_with_new_ids(
                records,
                [event for event in events if event is not None],
                id_map,
                old_versions,
            )

        return targets

    @_mutating
    def close(
        self,
        issue_id: str,
        reason: str | None = None,
        closed_by: str | None = None,
    ) -> Issue:
        """Close an issue.

        Args:
            issue_id: The ID of the issue to close (supports partial IDs)
            reason: Optional reason for closing
            closed_by: Optional user who closed the issue

        Returns:
            The closed issue

        Raises:
            ValueError: If the issue doesn't exist, or if it is tombstoned.
                A tombstone is terminal — :meth:`reopen` accepts only ``Status.CLOSED``,
                so there is no route back from it. Closing an already-closed issue is
                idempotent and does not raise.
        """
        resolved_id = self._resolve_or_raise(issue_id)

        issue = self._issues[resolved_id]
        # Refuse to resurrect a tombstoned issue. Without this guard, a ``dcat delete``
        # followed by ``dcat close`` flips status back to CLOSED but leaves
        # ``deleted_at`` set — see reopen(), which has always accepted only
        # Status.CLOSED.
        if issue.status == Status.TOMBSTONE:
            msg = (
                f"Issue {issue.full_id} is deleted and cannot be "
                f"closed. No command restores a deleted issue."
            )
            raise ValueError(msg)
        if issue.status == Status.CLOSED:
            return issue  # idempotent close

        # The raw string for a status this dcat does not recognize.
        old_status = enum_wire_value(issue.status, issue.unknown_values, "status")

        now = datetime.now().astimezone()
        issue.status = Status.CLOSED
        issue.closed_at = now
        issue.updated_at = now
        if reason:
            issue.closed_reason = reason
        if closed_by:
            issue.closed_by = closed_by
            # A close moves updated_at, so updated_by moves with it, as in
            # reopen(). `dcat diff` rebuilds its events from the record and
            # reads updated_by; left alone, it names whoever edited the
            # issue before the close.
            issue.updated_by = closed_by

        event_record = self._build_event_record(
            "closed",
            issue,
            {"status": {"old": old_status, "new": "closed"}},
            by=closed_by,
        )
        self._append_with_event([issue_to_dict(issue)], event_record)

        return issue

    @_mutating
    def reopen(
        self,
        issue_id: str,
        reason: str | None = None,
        reopened_by: str | None = None,
    ) -> Issue:
        """Reopen a closed issue.

        Args:
            issue_id: The ID of the issue to reopen (supports partial IDs)
            reason: Optional reason for reopening
            reopened_by: Optional user who reopened the issue

        Returns:
            The reopened issue

        Raises:
            ValueError: If issue doesn't exist or is not closed
        """
        resolved_id = self._resolve_or_raise(issue_id)

        issue = self._issues[resolved_id]
        if issue.status != Status.CLOSED:
            msg = f"Issue {issue.full_id} is not closed (status: {issue.status.value})"
            raise ValueError(msg)

        # The raw string for a status this dcat does not recognize.
        old_status = enum_wire_value(issue.status, issue.unknown_values, "status")

        now = datetime.now().astimezone()
        issue.status = Status.OPEN
        issue.updated_at = now
        issue.closed_at = None
        issue.closed_reason = None
        issue.closed_by = None
        if reopened_by:
            issue.updated_by = reopened_by

        changes: dict[str, dict[str, Any]] = {
            "status": {"old": old_status, "new": "open"},
        }
        if reason:
            changes["reopen_reason"] = {"old": None, "new": reason}
        event_record = self._build_event_record(
            "reopened", issue, changes, by=reopened_by
        )
        self._append_with_event([issue_to_dict(issue)], event_record)

        return issue

    @_mutating
    def delete(
        self,
        issue_id: str,
        reason: str | None = None,
        deleted_by: str | None = None,
    ) -> Issue:
        """Delete an issue: set its status to ``tombstone``.

        Args:
            issue_id: The ID of the issue to delete (supports partial IDs)
            reason: Optional reason for deletion
            deleted_by: Optional user who deleted the issue

        Returns:
            The tombstoned issue

        Raises:
            ValueError: If issue doesn't exist
        """
        resolved_id = self._resolve_or_raise(issue_id)

        issue = self._issues[resolved_id]
        # Idempotent delete: a second delete on a tombstone is a no-op so the original
        # deleted_at / deleted_reason / deleted_by are not overwritten without an error
        # (forensic record loss).
        if issue.status == Status.TOMBSTONE:
            return issue

        # The raw string for a status this dcat does not recognize.
        old_status = enum_wire_value(issue.status, issue.unknown_values, "status")

        now = datetime.now().astimezone()
        issue.status = Status.TOMBSTONE
        issue.deleted_at = now
        issue.updated_at = now
        issue.deleted_reason = reason
        issue.original_type = issue.issue_type
        if deleted_by:
            issue.deleted_by = deleted_by
            # As in close(): updated_by follows updated_at, so `dcat diff`
            # names the deleter rather than the previous editor.
            issue.updated_by = deleted_by

        # Collect deps/links to remove (for append-only removal records)
        removed_deps = [
            d
            for d in self._dependencies
            if resolved_id in (d.issue_id, d.depends_on_id)
        ]
        removed_links = [
            link for link in self._links if resolved_id in (link.from_id, link.to_id)
        ]

        # Clean up in-memory state
        self._dependencies = [
            d
            for d in self._dependencies
            if resolved_id not in (d.issue_id, d.depends_on_id)
        ]
        self._links = [
            link
            for link in self._links
            if resolved_id not in (link.from_id, link.to_id)
        ]
        self._rebuild_indexes()

        # Append tombstone + removal records (instead of rewriting the file).
        # The delete event is written in the same locked append to halve the write
        # amplification (was issue+deps+links append, then a separate event append).
        records: list[dict[str, Any]] = [issue_to_dict(issue)]
        records.extend(dependency_to_record(d, op="remove") for d in removed_deps)
        records.extend(link_to_record(lnk, op="remove") for lnk in removed_links)
        event_record = self._build_event_record(
            "deleted",
            issue,
            {"status": {"old": old_status, "new": "tombstone"}},
            by=deleted_by,
        )
        self._append_with_event(records, event_record)

        return issue

    @_mutating
    def add_dependency(
        self,
        issue_id: str,
        depends_on_id: str,
        dep_type: str,
        created_by: str | None = None,
    ) -> Dependency:
        """Add a dependency between issues.

        Args:
            issue_id: The issue with the dependency (supports partial IDs)
            depends_on_id: What it depends on (supports partial IDs)
            dep_type: Type of dependency; only ``blocks`` is accepted for a new one
            created_by: Who created this dependency

        Returns:
            The created dependency

        Raises:
            ValueError: If the type is not accepted, if either issue doesn't exist
                or if adding the dependency would create a dependency cycle
        """
        # Validate dependency type first
        try:
            validated_dep_type = DependencyType(dep_type)
        except ValueError:
            valid_types = [DependencyType.BLOCKS.value]
            msg = f"Invalid dependency type '{dep_type}'. Valid types: {valid_types}"
            raise ValueError(msg) from None

        replacement = {
            DependencyType.RELATED: (
                "To link the issues without blocking, run: "
                f"dcat link {issue_id} add --related {depends_on_id}"
            ),
            DependencyType.PARENT_CHILD: (
                "To set the parent, run: "
                f"dcat update {issue_id} --parent {depends_on_id}"
            ),
        }.get(validated_dep_type)
        if replacement is not None:
            msg = (
                f"Dependency type '{validated_dep_type.value}' is not accepted for "
                f"new dependencies. {replacement}"
            )
            raise ValueError(msg)

        resolved_issue_id = self._resolve_or_raise(issue_id)
        resolved_depends_on_id = self._resolve_or_raise(depends_on_id)

        # Check if dependency already exists (O(1) index lookup)
        for dep in self._deps_by_issue.get(resolved_issue_id, []):
            if (
                dep.depends_on_id == resolved_depends_on_id
                and dep.dep_type.value == dep_type
            ):
                return dep

        # Check for dependency cycle
        from dogcat.deps import would_create_cycle

        if would_create_cycle(self, resolved_issue_id, resolved_depends_on_id):
            msg = (
                f"Cannot add dependency: {resolved_issue_id} -> "
                f"{resolved_depends_on_id} would create a dependency cycle"
            )
            raise ValueError(msg)

        dependency = Dependency(
            issue_id=resolved_issue_id,
            depends_on_id=resolved_depends_on_id,
            dep_type=validated_dep_type,
            created_by=created_by,
        )
        self._dependencies.append(dependency)
        self._deps_by_issue.setdefault(resolved_issue_id, []).append(dependency)
        self._deps_by_depends_on.setdefault(resolved_depends_on_id, []).append(
            dependency,
        )
        self._append([dependency_to_record(dependency)])
        return dependency

    @_mutating
    def remove_dependency(self, issue_id: str, depends_on_id: str) -> None:
        """Remove a dependency.

        Args:
            issue_id: The issue with the dependency (supports partial IDs)
            depends_on_id: What it was depending on (supports partial IDs)

        Raises:
            ValueError: If either issue doesn't exist
        """
        resolved_issue_id = self._resolve_or_raise(issue_id)
        resolved_depends_on_id = self._resolve_or_raise(depends_on_id)

        # Collect removed deps for append-only removal records
        removed = [
            d
            for d in self._dependencies
            if d.issue_id == resolved_issue_id
            and d.depends_on_id == resolved_depends_on_id
        ]
        self._dependencies = [
            d
            for d in self._dependencies
            if not (
                d.issue_id == resolved_issue_id
                and d.depends_on_id == resolved_depends_on_id
            )
        ]
        self._rebuild_indexes()
        if removed:
            self._append([dependency_to_record(d, op="remove") for d in removed])

    def get_dependencies(self, issue_id: str) -> builtins.list[Dependency]:
        """Get all dependencies of an issue.

        Args:
            issue_id: The issue to query (supports partial IDs)

        Returns:
            List of dependencies

        Raises:
            ValueError: If issue doesn't exist
        """
        resolved_id = self._resolve_or_raise(issue_id)
        return list(self._deps_by_issue.get(resolved_id, []))

    def get_dependents(self, issue_id: str) -> builtins.list[Dependency]:
        """Get all issues that depend on this one.

        Args:
            issue_id: The issue to query (supports partial IDs)

        Returns:
            List of dependencies pointing to this issue

        Raises:
            ValueError: If issue doesn't exist
        """
        resolved_id = self._resolve_or_raise(issue_id)
        return list(self._deps_by_depends_on.get(resolved_id, []))

    @_mutating
    def add_link(
        self,
        from_id: str,
        to_id: str,
        link_type: LinkType | str = LinkType.RELATES_TO,
        created_by: str | None = None,
    ) -> Link:
        """Add a link between issues.

        Args:
            from_id: The source issue (supports partial IDs)
            to_id: The target issue (supports partial IDs)
            link_type: Type of link (default: relates_to). Any string except
                ``blocks`` and ``depends_on``.
            created_by: Who created this link

        Returns:
            The created link

        Raises:
            ValueError: If the type is not accepted or either issue doesn't exist
        """
        link_type_str = link_type_value(link_type)
        blocked_and_blocker = {
            LinkType.BLOCKS.value: (to_id, from_id),
            LinkType.DEPENDS_ON.value: (from_id, to_id),
        }.get(link_type_str)
        if blocked_and_blocker is not None:
            blocked, blocker = blocked_and_blocker
            msg = (
                f"Link type '{link_type_str}' is not accepted for new links, because "
                "a link does not block. To add a dependency, run: "
                f"dcat update {blocked} --depends-on {blocker}"
            )
            raise ValueError(msg)

        resolved_from_id = self.resolve_id(from_id)
        if resolved_from_id is None:
            msg = f"Issue {from_id} not found"
            raise ValueError(msg)

        resolved_to_id = self.resolve_id(to_id)
        if resolved_to_id is None:
            msg = f"Issue {to_id} not found"
            raise ValueError(msg)

        # Check if link already exists (O(1) index lookup)
        for link in self._links_by_from.get(resolved_from_id, []):
            if (
                link.to_id == resolved_to_id
                and link_type_value(link.link_type) == link_type_str
            ):
                return link

        link = Link(
            from_id=resolved_from_id,
            to_id=resolved_to_id,
            link_type=link_type,
            created_by=created_by,
        )
        self._links.append(link)
        self._links_by_from.setdefault(resolved_from_id, []).append(link)
        self._links_by_to.setdefault(resolved_to_id, []).append(link)
        self._append([link_to_record(link)])
        return link

    @_mutating
    def remove_link(self, from_id: str, to_id: str) -> None:
        """Remove a link between issues.

        Args:
            from_id: The source issue (supports partial IDs)
            to_id: The target issue (supports partial IDs)

        Raises:
            ValueError: If either issue doesn't exist
        """
        resolved_from_id = self.resolve_id(from_id)
        if resolved_from_id is None:
            msg = f"Issue {from_id} not found"
            raise ValueError(msg)

        resolved_to_id = self.resolve_id(to_id)
        if resolved_to_id is None:
            msg = f"Issue {to_id} not found"
            raise ValueError(msg)

        # Collect removed links for append-only removal records
        removed = [
            link
            for link in self._links
            if link.from_id == resolved_from_id and link.to_id == resolved_to_id
        ]
        self._links = [
            link
            for link in self._links
            if not (link.from_id == resolved_from_id and link.to_id == resolved_to_id)
        ]
        self._rebuild_indexes()
        if removed:
            self._append([link_to_record(lnk, op="remove") for lnk in removed])

    def get_links(self, issue_id: str) -> builtins.list[Link]:
        """Get all links from an issue.

        Args:
            issue_id: The issue to query (supports partial IDs)

        Returns:
            List of links originating from this issue

        Raises:
            ValueError: If issue doesn't exist
        """
        resolved_id = self._resolve_or_raise(issue_id)
        return list(self._links_by_from.get(resolved_id, []))

    def get_incoming_links(self, issue_id: str) -> builtins.list[Link]:
        """Get all links pointing to an issue.

        Args:
            issue_id: The issue to query (supports partial IDs)

        Returns:
            List of links pointing to this issue

        Raises:
            ValueError: If issue doesn't exist
        """
        resolved_id = self._resolve_or_raise(issue_id)
        return list(self._links_by_to.get(resolved_id, []))

    def get_children(self, issue_id: str) -> builtins.list[Issue]:
        """Get all child issues of an issue.

        Args:
            issue_id: The parent issue to query (supports partial IDs)

        Returns:
            List of issues that have this issue as their parent

        Raises:
            ValueError: If issue doesn't exist
        """
        resolved_id = self._resolve_or_raise(issue_id)
        return children_of(self._children_by_parent, self._issues, resolved_id)

    def get_issue_ids(self) -> set[str]:
        """Get all issue IDs in storage.

        Returns:
            Set of all issue IDs
        """
        return set(self._issues.keys())

    def reload(self) -> None:
        """Reload storage from disk.

        This re-reads the JSONL file and updates the in-memory state. The
        default-branch memo is dropped too: a long-lived process (the TUI)
        calls this after the user may have run ``git checkout``.
        A missing file reads as an empty store, the state a fresh instance
        would have; a read that fails leaves the previous state in place.
        """
        self._default_branch_cache = None
        if self.path.exists():
            self._load()
            return
        self._issues = LazyIssueMap()
        self._dependencies = []
        self._links = []
        self._preserved = []
        self._bad_lines = []
        self._needs_compaction = False
        self._id_collision = False
        self._loaded_lines = 0
        self._sizes = RecordSizes()
        self._load_stat = None
        self._rebuild_indexes()

    def archivable_partition(
        self, candidates: builtins.list[Issue]
    ) -> ArchivePartition:
        """Split ``candidates`` into archivable issues and skipped-with-reason.

        The decision logic is in :func:`dogcat._archive.partition_archivable`; this
        store satisfies its :class:`~dogcat._archive.ArchiveQueries` graph protocol, so
        it just forwards ``self``.
        """
        return partition_archivable(candidates, self)

    def archive(self, archivable_ids: set[str], archive_path: Path) -> ArchiveStats:
        """Move records for ``archivable_ids`` from storage to ``archive_path``.

        Holds the advisory lock across the entire read+partition+rewrite so
        a concurrent ``dcat new`` cannot append between the read and the atomic
        replace (which would overwrite the new record without an error). Updates
        the in-memory state via :meth:`remove_archived` after the rewrite is written.
        A removal event for each issue is written to the store, for merges with branches
        that still have it.

        Args:
            archivable_ids: Issue IDs to move. Ids that are not in the store
                are not an error; they simply match no line.
            archive_path: Destination JSONL. Its parent directory is created
                as a side effect of this call.

        Returns:
            :class:`ArchiveStats`, whose three counts are not alike.
            ``dependencies`` and ``links`` are counted from the lines that
            actually moved, but ``issues`` is ``len(archivable_ids)`` — the
            number *requested*. It stays non-zero on a run that archived
            nothing at all, so do not read it as a success signal; check
            whether the archive file grew instead.
        """
        dep_count = 0
        link_count = 0

        def classify(stripped: bytes) -> bool:
            nonlocal dep_count, link_count
            decision = classify_archived_line(stripped, archivable_ids)
            if decision.archive:
                if decision.record_type == "link":
                    link_count += 1
                elif decision.record_type == "dependency":
                    dep_count += 1
            return decision.archive

        with self._locked():
            removals = [
                orjson.dumps(
                    build_removal_record(
                        full_id, *_removed_version(self._issues[full_id]), "archived"
                    )
                )
                + b"\n"
                for full_id in sorted(archivable_ids)
                if full_id in self._issues
            ]
            archive_path.parent.mkdir(parents=True, exist_ok=True)
            archived_count, remaining_lines = split_and_rewrite_jsonl(
                self.path,
                self.dogcats_dir,
                archive_path,
                archive_path.parent,
                classify,
                new_source_lines=removals,
            )

        if archived_count > 0:
            self.remove_archived(archivable_ids, remaining_lines)

        return ArchiveStats(
            issues=len(archivable_ids),
            dependencies=dep_count,
            links=link_count,
            archive_path=archive_path,
        )

    def remove_archived(self, archived_ids: set[str], remaining_lines: int) -> None:
        """Remove archived issues, dependencies, and links from in-memory state.

        Called after the archive command has already rewritten the JSONL files.
        Updates indexes and bookkeeping to reflect the new file contents.

        Args:
            archived_ids: Set of issue IDs that were archived.
            remaining_lines: Number of lines in the rewritten storage file.
        """
        for issue_id in archived_ids:
            self._issues.pop(issue_id, None)

        # `or` is deliberate, not an `and` typo. classify_archived_line moves
        # a dependency or link to the archive only when BOTH endpoints are
        # archived, so a record with one archived endpoint is still in
        # issues.jsonl and must stay in memory too; De Morgan turns that
        # both-endpoints rule into this `or`. With `and`, every record that
        # kept a live endpoint is dropped here and memory no longer matches the
        # file the archive just rewrote.
        self._dependencies = [
            dep
            for dep in self._dependencies
            if dep.issue_id not in archived_ids or dep.depends_on_id not in archived_ids
        ]

        # Same both-endpoints rule as the dependency filter above: `or` keeps
        # links that retain one live endpoint, matching what the rewrite left
        # on disk. `and` would drop them and desync memory from the file.
        self._links = [
            link
            for link in self._links
            if link.from_id not in archived_ids or link.to_id not in archived_ids
        ]

        self._rebuild_indexes()
        self._loaded_lines = remaining_lines
        # Empty, not recounted: the archive replaced the file, so the next mutation
        # reloads it and counts the records then.
        self._sizes = RecordSizes()

    @property
    def all_dependencies(self) -> builtins.list[Dependency]:
        """Return all dependency records as a new list.

        The list is a copy, so appending to it does not add a dependency;
        the ``Dependency`` objects in it are the live ones.
        """
        return list(self._dependencies)

    @property
    def all_links(self) -> builtins.list[Link]:
        """Return all link records as a new list.

        Copy semantics as in :attr:`all_dependencies`.
        """
        return list(self._links)

    def check_id_uniqueness(self) -> bool:
        """Check the JSONL log for hash-colliding issue records.

        Two distinct issues with the same ``full_id`` would collapse into
        a single in-memory entry when replay keeps the last record for an id, hiding the
        collision. We detect it by walking the raw log and verifying that
        every issue record sharing a ``full_id`` also shares a single
        ``created_at`` value.

        The verdict comes from the ``_load`` pass, which does the same
        bookkeeping while it replays the log — walking the file a second time
        here parsed every line twice per ``dcat doctor``. When
        the file's (mtime, size) no longer matches what that pass read, it is
        reloaded first, so the answer always describes the file on disk.

        Returns:
            True when no collisions are found (or the file does not yet
            exist). False when at least one collision is detected, or the
            file cannot be read.
        """
        if not self.path.exists():
            return True
        if self._load_stat != self._current_stat():
            try:
                self._load()
            except RuntimeError:
                return False
        return not self._id_collision

    def find_dangling_dependencies(self) -> builtins.list[Dependency]:
        """Find dependencies that reference non-existent issues.

        Returns:
            List of dependencies where either issue_id or depends_on_id
            is not in storage.
        """
        return dangling_dependencies(self._dependencies, self._issues)

    def remove_dependencies(self, deps_to_remove: builtins.list[Dependency]) -> None:
        """Remove specific dependency records and rewrite storage.

        Args:
            deps_to_remove: Dependencies to remove.
        """

        # Key on the wire type, so two dependencies of different unknown types between
        # one pair stay distinct instead of both reading as UNKNOWN.
        def key(d: Dependency) -> tuple[str, str, Any]:
            return (
                d.issue_id,
                d.depends_on_id,
                enum_wire_value(d.dep_type, d.unknown_values, DEP_TYPE_FIELD),
            )

        remove_set = {key(d) for d in deps_to_remove}
        with self._locked():
            if self.path.exists():
                self._load()
            self._dependencies = [
                d for d in self._dependencies if key(d) not in remove_set
            ]
            self._rebuild_indexes()
            self._save_locked(_reload=False)

    def prune_tombstones(self) -> builtins.list[str]:
        """Permanently remove tombstoned issues and orphaned events from storage.

        The reload asks for event issue_ids so the orphan scan below reads
        them off that pass instead of parsing the whole file again. Unmodelled
        records are kept unchanged: ``_load`` put them on ``_preserved`` and
        ``_save_locked`` re-emits them.

        Returns:
            List of pruned issue IDs
        """
        with self._locked():
            if self.path.exists():
                self._load(collect_event_issue_ids=True)

            tombstone_ids = [
                issue_id
                for issue_id, issue in self._issues.items()
                if issue.status == Status.TOMBSTONE
            ]

            removals = [
                build_removal_record(
                    issue_id, *_removed_version(self._issues[issue_id]), "pruned"
                )
                for issue_id in tombstone_ids
            ]
            for issue_id in tombstone_ids:
                del self._issues[issue_id]

            # Collect IDs to prune: tombstones + any orphaned event references
            prune_ids = set(tombstone_ids)
            for eid in self._event_issue_ids or ():
                if eid not in self._issues:
                    prune_ids.add(eid)

            if prune_ids:
                self._save_locked(
                    _reload=False, _prune_event_ids=prune_ids, _extra_records=removals
                )

        return tombstone_ids


def get_namespaces(
    storage: JSONLStorage,
    *,
    dogcats_dir: str | Path | None = None,
) -> dict[str, int]:
    """Get the number of issues in each namespace, without deleted issues.

    Namespaces listed in the ``pinned_namespaces`` config key are always
    included, even when they contain no issues.

    Args:
        storage: Issue storage instance.
        dogcats_dir: Path to .dogcats directory, for the config.
                     Defaults to storage.dogcats_dir.

    Returns:
        Dictionary mapping namespace names to counts.
    """
    ns_counts: dict[str, int] = {}
    # Namespace counts need two fields per record, so they read the raw dicts rather
    # than running dict_to_issue on the whole store — this runs per Tab press on the
    # namespace completer.
    for fields in storage._issues.iter_completion_fields():
        if fields.status == Status.TOMBSTONE.value:
            continue
        ns_counts[fields.namespace] = ns_counts.get(fields.namespace, 0) + 1

    # Include pinned namespaces from config (always present even if empty)
    try:
        from dogcat.config import load_config

        resolved_dir = str(dogcats_dir) if dogcats_dir else str(storage.dogcats_dir)
        config = load_config(resolved_dir)
        pinned: list[str] = config.pinned_namespaces or []
        for ns in pinned:
            ns_counts.setdefault(ns, 0)
    except (OSError, ValueError):
        # A corrupt config.toml must not drop pinned namespaces from the counts without
        # a message — log a warning.
        logging.getLogger(__name__).warning(
            "Failed to load config for pinned namespaces in namespace counts",
            exc_info=True,
        )

    return ns_counts
