"""Read the stores that the web UI shows, without HTML and without writing.

:class:`Stores` has one :class:`Repo` per store: an immutable snapshot, replaced when
the store's file changes. What depends on the clock is computed by
:meth:`Repo.states`, at each call.

Nothing here calls a method that writes, locks or compacts.
"""

from __future__ import annotations

import errno
import getpass
import hashlib
import os
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass, field, replace
from datetime import datetime
from functools import cached_property
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, NamedTuple, cast

import meteorjson as orjson

from dogcat._indexes import IssueIndexes, rebuild_indexes
from dogcat.constants import ISSUES_FILENAME
from dogcat.deps import get_blocked_issues, get_ready_work
from dogcat.event_log import EventLog
from dogcat.git import user_email
from dogcat.models import Comment, Issue, Status
from dogcat.storage import JSONLStorage
from dogcat.web.filters import filter_text
from dogcat.web.metrics import Timeline, read_timelines
from dogcat.web.references import Key

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence
    from pathlib import Path

    from dogcat.event_log import EventRecord
    from dogcat.web.config import Identity

_CONFLICT_MARKERS = (b"<<<<<<<", b"|||||||", b"=======", b">>>>>>>")
# How many times to read the events, at most, when the store changes meanwhile.
_EVENT_READS = 3


class BadLine(NamedTuple):
    """A line of the store that could not be read, and a short reason."""

    number: int
    reason: str


@dataclass(frozen=True)
class Change:
    """One change to an issue: an event of the log, or a comment.

    ``kind`` is the event type (created, updated, closed, reopened, deleted) or
    "commented". ``fields`` has the changed fields as ``{"old": ..., "new": ...}``.
    """

    issue_id: str
    when: datetime
    kind: str
    by: str | None = None
    fields: Mapping[str, Mapping[str, Any]] = field(
        default_factory=dict[str, "Mapping[str, Any]"]
    )
    comment: Comment | None = None


@dataclass(frozen=True)
class ClosedIssue:
    """A closed issue, with what the lists of closed issues sort and filter by.

    ``at`` is when it was closed, or last changed when that is not known.
    """

    key: Key
    issue: Issue
    at: float

    @cached_property
    def text(self) -> str:
        """What the filter field looks in."""
        return filter_text(self.issue, "closed")


@dataclass
class _Past:
    """The changes of a snapshot, filled in when they are first asked for.

    Threads that have the snapshot share this, so ``known`` is set last.
    """

    changes: tuple[Change, ...] = ()
    history: Mapping[str, tuple[Change, ...]] = field(
        default_factory=dict[str, "tuple[Change, ...]"]
    )
    known: bool = True


@dataclass(frozen=True)
class Repo:
    """One store as it was when its file was last read.

    Attributes:
        name: The unique name of the repo.
        path: The .dogcats folder.
        issues: Every issue by full ID, except deleted ones.
        deleted: The deleted issues by full ID.
        open: The issues that are not closed.
        changed: The time of the last change to an issue, None without issues.
        bad_lines: The lines that were skipped because they cannot be read.
        unreadable: Why the whole file cannot be read, "" when it can.
        blockers: Issue ID to the IDs of its open blockers, whatever the status of
            the issue itself.
    """

    name: str
    path: Path
    issues: Mapping[str, Issue] = field(default_factory=dict[str, "Issue"])
    deleted: Mapping[str, Issue] = field(default_factory=dict[str, "Issue"])
    open: tuple[Issue, ...] = ()
    changed: datetime | None = None
    bad_lines: tuple[BadLine, ...] = ()
    unreadable: str = ""
    blockers: Mapping[str, tuple[str, ...]] = field(
        default_factory=dict[str, "tuple[str, ...]"]
    )
    _past: _Past = field(default_factory=_Past, repr=False)
    _indexes: IssueIndexes = field(default_factory=IssueIndexes, repr=False)
    _store: JSONLStorage | None = field(default=None, repr=False)
    _me: Future[frozenset[str]] | None = field(default=None, repr=False)

    @cached_property
    def closed(self) -> tuple[ClosedIssue, ...]:
        """The closed issues, newest first. Built once for each snapshot."""
        found = [
            ClosedIssue(
                Key(self.name, full_id),
                issue,
                (issue.closed_at or issue.updated_at).timestamp(),
            )
            for full_id, issue in self.issues.items()
            if issue.status == Status.CLOSED
        ]
        found.sort(key=lambda x: x.at, reverse=True)
        return tuple(found)

    @cached_property
    def timelines(self) -> tuple[Timeline, ...]:
        """The statuses that each issue has had. Built once for each snapshot.

        Raises:
            RuntimeError: The repo was not asked for with ``history=True``.
        """
        return read_timelines(self.name, self.issues, self.history)

    @property
    def me(self) -> frozenset[str]:
        """The names in ``Change.by`` that are the user, empty when not looked up."""
        return self._me.result() if self._me else frozenset()

    @property
    def changes(self) -> tuple[Change, ...]:
        """Every change to ``issues``, comments included, newest first.

        Raises:
            RuntimeError: The repo was not asked for with ``history=True``.
        """
        return self._known_past().changes

    @property
    def file(self) -> Path:
        """The path of the store's issues.jsonl."""
        return self.path / ISSUES_FILENAME

    @property
    def damaged(self) -> bool:
        """Whether the file, or some of its lines, cannot be read."""
        return bool(self.unreadable or self.bad_lines)

    def states(self) -> dict[str, str]:
        """Return the state each issue is shown with, by full ID, as of now.

        The state is the status, except that an open issue is "blocked", "ready",
        "snoozed" or "parent_deferred", and a deleted issue is "deleted". The
        answer depends on the clock, and each call reads every issue, so call it as few
        times as possible.
        """
        if self._store is None:
            return {}
        # Taken before get_ready_work reads the clock, so a snooze that ends between
        # the two is "ready" and not "parent_deferred".
        now = datetime.now().astimezone()
        ready = {i.full_id for i in get_ready_work(self._store)}

        def state(issue: Issue) -> str:
            if issue.status != Status.OPEN:
                return issue.status.value
            if issue.full_id in self.blockers:
                return "blocked"
            if issue.full_id in ready:
                return "ready"
            if issue.snoozed_until is not None and issue.snoozed_until > now:
                return "snoozed"
            return "parent_deferred"

        return {
            **{full_id: state(issue) for full_id, issue in self.issues.items()},
            **dict.fromkeys(self.deleted, "deleted"),
        }

    def subtasks(self, issue_id: str) -> list[Issue]:
        """Return the subtasks at every level, each one after its parent."""
        children = self._indexes.children_by_parent
        found: list[Issue] = []
        seen = {issue_id}  # two branches can make a cycle of parents
        stack = list(reversed(children.get(issue_id, ())))
        while stack:
            child = stack.pop()
            if child in seen or child not in self.issues:
                continue
            seen.add(child)
            found.append(self.issues[child])
            stack.extend(reversed(children.get(child, ())))
        return found

    def count_open_subtasks(self, issue_id: str) -> int:
        """Return how many subtasks at every level are not closed."""
        return sum(x.status.value != "closed" for x in self.subtasks(issue_id))

    def depends_on(self, issue_id: str) -> list[Issue]:
        """Return the issues that this one depends on, closed ones included."""
        return self._known(
            d.depends_on_id for d in self._indexes.deps_by_issue.get(issue_id, ())
        )

    def needed_by(self, issue_id: str) -> list[Issue]:
        """Return the issues that depend on this one, closed ones included."""
        return self._known(
            d.issue_id for d in self._indexes.deps_by_depends_on.get(issue_id, ())
        )

    def related(self, issue_id: str) -> list[Issue]:
        """Return the issues linked with this one, in either direction."""
        return self._known(
            [
                *(x.to_id for x in self._indexes.links_by_from.get(issue_id, ())),
                *(x.from_id for x in self._indexes.links_by_to.get(issue_id, ())),
            ]
        )

    def duplicates(self, issue_id: str) -> list[Issue]:
        """Return the issues whose ``duplicate_of`` is this one."""
        return [i for i in self.issues.values() if i.duplicate_of == issue_id]

    def history(self, issue_id: str) -> tuple[Change, ...]:
        """Return the events of an issue, also a deleted one, newest first.

        Comments are not included. The last entry is always "created", from the issue
        itself when the log has no such event with a name.

        Raises:
            RuntimeError: The repo was not asked for with ``history=True``.
        """
        return self._known_past().history.get(issue_id, ())

    def _known_past(self) -> _Past:
        if not self._past.known:
            msg = f"The events of {self.name} are not read: ask with history=True"
            raise RuntimeError(msg)
        return self._past

    def _known(self, ids: Iterable[str]) -> list[Issue]:
        """Return the issues for ``ids``, each one once, without deleted ones."""
        return [self.issues[k] for k in dict.fromkeys(ids) if k in self.issues]


class Stores:
    """The stores that the web UI shows. Safe to use from several threads."""

    def __init__(
        self,
        sources: Sequence[tuple[str, Path]],
        *,
        single: bool = False,
        identities: Mapping[str, Identity] | None = None,
    ) -> None:
        """Take the stores to show; each file is read when it is first asked for.

        Args:
            sources: A unique repo name and the path of a .dogcats folder, per store.
            single: Show the pages of a single repo instead of those for several.
            identities: Repo name to where the user's identity in that repo is found.
                Each one is looked up once, in the background, for ``Repo.me``.
        """
        known = identities or {}
        self._folders = {
            name: known[name].folder if name in known else path.parent
            for name, path in sources
        }
        self.single = single
        self.names = tuple(name for name, _ in sources)
        me = _look_up(known)
        self._sources = {
            name: _Source(name, path, me.get(name)) for name, path in sources
        }

    def folder(self, name: str) -> Path:
        """Return the folder of a repo, where ``dcat`` finds its store.

        With a ``.dogcatrc`` this is the folder of that file.
        """
        return self._folders[name]

    def load_in_background(self) -> None:
        """Start reading every store, without waiting for it.

        A request that comes meanwhile waits only for the stores that are not read yet.
        The thread is a daemon, so that it does not delay the end of the process.
        """
        threading.Thread(target=self._load, name="load", daemon=True).start()

    def _load(self) -> None:
        for source in self._sources.values():
            # What a store cannot be read for is in its Repo. After any other error the
            # first request reads the store again and reports it.
            with suppress(Exception):
                source.repo()

    def version(self) -> str:
        """Return a value that changes when the file of any store changes.

        Only calls stat. A page that embeds the version must ask for it before it asks
        for the repos: a change in between then gives one extra refresh, and is not
        missed.
        """
        marks = repr([source.fingerprint() for source in self._sources.values()])
        return hashlib.sha256(marks.encode()).hexdigest()[:16]

    def repos(self, *, history: bool = False) -> list[Repo]:
        """Return every repo in the order of the sources, read again if changed.

        Args:
            history: Also read the events, for ``Repo.changes`` and ``Repo.history``.
        """
        return [source.repo(history=history) for source in self._sources.values()]

    def get(self, name: str, *, history: bool = False) -> Repo | None:
        """Return one repo, read again if changed, or None for an unknown name.

        ``history`` is that of :meth:`repos`.
        """
        source = self._sources.get(name)
        return source.repo(history=history) if source else None


class _Loaded(NamedTuple):
    """A snapshot and the fingerprint its file had just before it was read."""

    fingerprint: tuple[int, ...] | None
    repo: Repo


def _fingerprint(st: os.stat_result) -> tuple[int, ...]:
    return (st.st_ino, st.st_mtime_ns, st.st_size, st.st_mode)


class _Source:
    """One store's file and the last snapshot of it."""

    def __init__(
        self, name: str, path: Path, me: Future[frozenset[str]] | None = None
    ) -> None:
        self.name = name
        self.path = path
        self._me = me
        self._file = path / ISSUES_FILENAME
        self._reload_lock = threading.Lock()
        self._loaded: _Loaded | None = None

    def fingerprint(self) -> tuple[int, ...] | None:
        """Return inode, mtime, size and mode of the file, without reading it.

        The mode is included because chmod can make a file readable and changes none of
        the others. A missing file has the fingerprint of the last snapshot, so that a
        git checkout, which removes the file for a moment, changes nothing.
        """
        try:
            st = self._file.stat()
        except (FileNotFoundError, NotADirectoryError):
            loaded = self._loaded
            return loaded.fingerprint if loaded else None
        except OSError as e:
            return (-(e.errno or errno.EIO),)
        return _fingerprint(st)

    def repo(self, *, history: bool = False) -> Repo:
        """Return the snapshot, after reading the file again if it has changed.

        Args:
            history: Also read the events, unless this snapshot already has them.
        """
        loaded = self._loaded
        if (
            loaded
            and (loaded.repo._past.known or not history)
            and loaded.fingerprint == self.fingerprint()
        ):
            return loaded.repo
        # Other threads wait here instead of using the old snapshot: the page they
        # build is already marked with the new version.
        with self._reload_lock:
            loaded = self._refresh()
            return self._with_history(loaded) if history else loaded.repo

    def _refresh(self) -> _Loaded:
        """Read the issues again if the file has changed. Needs the lock."""
        loaded = self._loaded
        fingerprint = self.fingerprint()
        if loaded and loaded.fingerprint == fingerprint:
            return loaded
        repo = self._read(fingerprint)
        if repo is None:  # removed since the stat
            if loaded:
                return loaded
            fingerprint, repo = None, self._without_file()
        self._loaded = _Loaded(fingerprint, replace(repo, _me=self._me))
        return self._loaded

    def _with_history(self, loaded: _Loaded) -> Repo:
        """Read the events of a snapshot. Needs the lock.

        The events have to be from the same file as the issues. If it has changed since
        the stat before the issues were read, the issues are read again. A file that is
        missing, or that changes every time, gives a snapshot for this request only,
        with the events that could be read.
        """
        events: dict[str, list[Change]] = {}
        for _ in range(_EVENT_READS):
            if loaded.repo._past.known:
                return loaded.repo
            try:
                events = _read_events(self.path)
                st = self._file.stat()
            except OSError:
                events = {}
            else:
                if _fingerprint(st) == loaded.fingerprint:
                    past = _past(loaded.repo, events)
                    shared = loaded.repo._past
                    shared.changes, shared.history = past.changes, past.history
                    shared.known = True
                    return loaded.repo
            loaded = self._refresh()
        if loaded.repo._past.known:
            return loaded.repo
        return replace(loaded.repo, _past=_past(loaded.repo, events))

    def _without_file(self) -> Repo:
        """Return the repo of a store whose file has never been there."""
        reason = "" if self.path.is_dir() else os.strerror(errno.ENOENT).lower()
        return Repo(self.name, self.path, unreadable=reason)

    def _read(self, fingerprint: tuple[int, ...] | None) -> Repo | None:
        """Read the file into a new snapshot, or return None if it is missing."""
        if fingerprint is None:
            return None
        if fingerprint[0] < 0:
            reason = os.strerror(-fingerprint[0]).lower()
            return Repo(self.name, self.path, unreadable=reason)
        try:
            store = JSONLStorage(str(self._file))
            if store._load_stat is None:
                return None
        except ValueError:  # the folder is gone
            return None
        except (RuntimeError, OSError) as e:
            cause = e if isinstance(e, OSError) else e.__cause__
            if isinstance(cause, FileNotFoundError):
                return None
            # strerror is "Permission denied" without the path.
            reason = getattr(cause, "strerror", None)
            return Repo(
                self.name,
                self.path,
                unreadable=reason.lower() if reason else str(e),
            )
        if _has_no_json(store):
            return Repo(
                self.name, self.path, unreadable="the file contains no valid JSON"
            )
        return _snapshot(self.name, self.path, store)


def _look_up(
    identities: Mapping[str, Identity],
) -> dict[str, Future[frozenset[str]]]:
    """Start finding the user's identity in each repo, without waiting for it."""
    if not identities:
        return {}
    pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="identity")
    found = {name: pool.submit(_find_me, who) for name, who in identities.items()}
    pool.shutdown(wait=False)
    return found


def _find_me(who: Identity) -> frozenset[str]:
    """Return the chosen email, or what dcat records for a change in the folder."""
    name = who.email or user_email(cwd=who.folder)
    if name:
        return frozenset({name})
    try:
        return frozenset({getpass.getuser()})
    except (OSError, KeyError, ImportError):  # the user has no name on this machine
        return frozenset()


def _past(repo: Repo, events: Mapping[str, list[Change]]) -> _Past:
    """Return the changes to the issues of a snapshot, from its events."""
    everything = (*repo.issues.values(), *repo.deleted.values())
    history = {
        i.full_id: tuple(_with_created(i, events.get(i.full_id, [])))
        for i in everything
    }
    changes = [x for full_id in repo.issues for x in history[full_id]]
    changes += [
        Change(i.full_id, c.created_at.astimezone(), "commented", c.author, comment=c)
        for i in repo.issues.values()
        for c in i.comments
    ]
    changes.sort(key=lambda x: x.when, reverse=True)
    return _Past(tuple(changes), MappingProxyType(history))


def _snapshot(name: str, path: Path, store: JSONLStorage) -> Repo:
    """Build the snapshot of a store that has been read."""
    everything = store.list()
    issues = {i.full_id: i for i in everything if i.status != Status.TOMBSTONE}
    return Repo(
        name=name,
        path=path,
        issues=MappingProxyType(issues),
        deleted=MappingProxyType(
            {i.full_id: i for i in everything if i.status == Status.TOMBSTONE}
        ),
        open=tuple(i for i in issues.values() if i.status != Status.CLOSED),
        changed=max((i.updated_at.astimezone() for i in issues.values()), default=None),
        bad_lines=_bad_lines(store),
        blockers=MappingProxyType(
            {
                b.issue_id: tuple(dict.fromkeys(b.blocking_ids))
                for b in get_blocked_issues(store)
            }
        ),
        _past=_Past(known=False),
        _indexes=rebuild_indexes(
            ((i.full_id, i.parent) for i in everything),
            store.all_dependencies,
            store.all_links,
        ),
        _store=store,
    )


def _event_change(record: EventRecord) -> Change | None:
    """Return an event as a change, or None if dcat cannot have written it."""
    try:
        when = datetime.fromisoformat(record.timestamp).astimezone()
        raw = cast("dict[str, Any]", record.changes)
        fields = {
            k: cast("dict[str, Any]", v) for k, v in raw.items() if isinstance(v, dict)
        }
    except (ValueError, TypeError, AttributeError):
        return None
    return Change(record.issue_id, when, record.event_type, record.by, fields)


def _read_events(path: Path) -> dict[str, list[Change]]:
    """Return the events of each issue, newest first."""
    events: dict[str, list[Change]] = {}
    for record in EventLog(path).read():
        change = _event_change(record)
        if change:
            events.setdefault(change.issue_id, []).append(change)
    # A merge can write events out of order. The sort keeps the order of equal times.
    for changes in events.values():
        changes.sort(key=lambda x: x.when, reverse=True)
    return events


def _with_created(issue: Issue, events: list[Change]) -> list[Change]:
    """Return ``events`` with a "created" entry; old stores have none, or no name."""
    if any(x.kind == "created" and x.by for x in events):
        return events
    created = Change(
        issue.full_id,
        issue.created_at.astimezone(),
        "created",
        issue.created_by or issue.owner,
    )
    return [*(x for x in events if x.kind != "created"), created]


def _is_json_object(line: bytes) -> bool:
    try:
        return isinstance(orjson.loads(line), dict)
    except ValueError:
        return False


def _has_no_json(store: JSONLStorage) -> bool:
    """Report whether the file has lines, and none of them is a JSON object."""
    bad = store._bad_lines
    return (
        bool(bad)
        and store._loaded_lines == len(bad)
        and not any(_is_json_object(raw.strip()) for _, raw, _ in bad)
    )


def _bad_lines(store: JSONLStorage) -> tuple[BadLine, ...]:
    """Return the lines that the store skipped, with a short reason for each."""
    if not store._bad_lines:
        return ()
    last = _last_line_number(store.path)

    def reason(number: int, raw: bytes) -> str:
        if raw.startswith(_CONFLICT_MARKERS):
            return "merge conflict markers"
        if _is_json_object(raw.strip()):
            return "not a valid record"
        return "cut off" if number == last else "not valid JSON"

    return tuple(BadLine(n, reason(n, raw)) for n, raw, _ in store._bad_lines)


def _last_line_number(path: Path) -> int:
    """Return the number of the last line that is not blank, 0 if there is none."""
    last = 0
    try:
        with path.open("rb") as f:
            for number, line in enumerate(f, 1):
                if line.strip():
                    last = number
    except OSError:
        return 0
    return last
