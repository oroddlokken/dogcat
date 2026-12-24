"""Read-only access to the issues that ``dcat archive`` moved out of the store.

``dcat show --archived``, ``dcat search --archived`` and ``dcat wrapped`` use this
module. Nothing here writes, and :class:`~dogcat.storage.JSONLStorage` never reads the
archive files, so a command that uses only the store does not read them, and a write
command does not find an archived issue.
"""

from __future__ import annotations

import logging
from functools import cached_property
from typing import TYPE_CHECKING, Any, TypeVar, cast

import meteorjson as orjson

from dogcat._id_resolve import resolve_partial_id
from dogcat._lazy_issues import LazyIssueMap
from dogcat._records import DepMap, LinkMap, parse_dependency_record, parse_link_record
from dogcat.event_log import EVENT_LINE_PREFIX, EventLog
from dogcat.models_serde import classify_record, dict_to_issue, precheck_issue_record

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path

    from dogcat.event_log import EventRecord
    from dogcat.models import Dependency, Issue, Link
    from dogcat.storage import JSONLStorage

_logger = logging.getLogger(__name__)

_ARCHIVE_DIR_NAME = "archive"

_Relation = TypeVar("_Relation", "Dependency", "Link")


def archive_files(dogcats_dir: Path) -> list[Path]:
    """Return the archive files of a store, sorted by name. Opens none of them."""
    return sorted((dogcats_dir / _ARCHIVE_DIR_NAME).glob("*.jsonl"))


class IssueArchive:
    """The issues, dependencies and links in the archive files of one store."""

    def __init__(self, dogcats_dir: Path) -> None:
        """Read every archive file of the store in ``dogcats_dir``.

        A malformed line is skipped with a warning, as when the store is loaded.
        """
        self._issues = LazyIssueMap()
        self._source: dict[str, Path] = {}
        self._deps: DepMap = {}
        self._links: LinkMap = {}
        raw_issues: dict[str, dict[str, Any]] = {}
        for path in archive_files(dogcats_dir):
            try:
                found = self._read_file(path)
            except FileNotFoundError:
                # The tempfile of a `dcat archive` run in another process, renamed
                # since the folder was listed.
                continue
            for full_id, data in found.items():
                if full_id in raw_issues and _updated(data) < _updated(
                    raw_issues[full_id]
                ):
                    continue
                raw_issues[full_id] = data
                self._source[full_id] = path
        for full_id, data in raw_issues.items():
            self._issues.set_raw(full_id, data)

    def _read_file(self, path: Path) -> dict[str, dict[str, Any]]:
        """Replay one file; return its issues, the last record of each."""
        issues: dict[str, dict[str, Any]] = {}
        with path.open("rb") as f:
            for number, raw_line in enumerate(f, start=1):
                line = raw_line.strip()
                if not line or (
                    line.startswith(EVENT_LINE_PREFIX) and line.endswith(b"}")
                ):
                    continue
                try:
                    raw = orjson.loads(line)
                    if not isinstance(raw, dict):
                        msg = f"expected JSON object, got {type(raw).__name__}"
                        raise TypeError(msg)
                    data = cast("dict[str, Any]", raw)
                    rtype = classify_record(data)
                    if rtype == "issue":
                        issues[precheck_issue_record(data)] = data
                    elif rtype == "dependency":
                        parse_dependency_record(data, self._deps)
                    elif rtype == "link":
                        parse_link_record(data, self._links)
                except (ValueError, KeyError, AttributeError, TypeError) as e:
                    _logger.warning(
                        "Skipping malformed JSONL line %d in %s: %s", number, path, e
                    )
        return issues

    def ids(self) -> set[str]:
        """Return the full IDs of all archived issues."""
        return set(self._issues)

    def get(self, issue_id: str) -> Issue | None:
        """Return the archived issue with this full or partial ID, if any.

        Raises:
            ValueError: If a partial ID matches more than one archived issue.
        """
        full_id = resolve_partial_id(issue_id, self._issues, kind="archived issues")
        return self._issues[full_id] if full_id else None

    def file_of(self, full_id: str) -> Path:
        """Return the archive file that an archived issue was read from."""
        return self._source[full_id]

    def dependencies(self) -> Iterable[Dependency]:
        """Return the archived dependencies."""
        return self._deps.values()

    def links(self) -> Iterable[Link]:
        """Return the archived links."""
        return self._links.values()

    def events(self, full_id: str) -> list[EventRecord]:
        """Return the history of an archived issue, oldest first."""
        path = self.file_of(full_id)
        log = EventLog(path.parent)
        log.path = path
        return log.read(issue_id=full_id)[::-1]


def _updated(data: dict[str, Any]) -> float:
    return dict_to_issue(data).updated_at.timestamp()


class StoreWithArchive:
    """A store and its archive, read as one.

    An ID that is in both refers to the issue in the store. The methods have the
    names and the meaning of those of :class:`~dogcat.storage.JSONLStorage`.
    """

    def __init__(self, storage: JSONLStorage) -> None:
        """Read the archive of ``storage``, which has to be loaded already.

        In that order, an issue that is archived in between is found twice, not
        missed.
        """
        self._storage = storage
        self._live_ids = storage.get_issue_ids()
        self.archive = IssueArchive(storage.dogcats_dir)
        self._archived_ids = self.archive.ids() - self._live_ids

    def is_archived(self, issue: Issue) -> bool:
        """Return whether the issue is in the archive and not in the store."""
        return issue.full_id in self._archived_ids

    @cached_property
    def archived_issues(self) -> list[Issue]:
        """The archived issues that are not in the store too, sorted by ID."""
        found = (self.archive.get(full_id) for full_id in sorted(self._archived_ids))
        return [issue for issue in found if issue]

    def get(self, issue_id: str) -> Issue | None:
        """Return the issue with this full or partial ID, from the store first."""
        if issue_id in self._archived_ids:
            return self.archive.get(issue_id)
        return self._storage.get(issue_id) or self.archive.get(issue_id)

    def get_dependencies(self, full_id: str) -> list[Dependency]:
        """Return the dependencies of an issue."""
        live = self._storage.get_dependencies(full_id) if self._is_live(full_id) else []
        archived = [d for d in self.archive.dependencies() if d.issue_id == full_id]
        return _merge(live, archived)

    def get_dependents(self, full_id: str) -> list[Dependency]:
        """Return the dependencies on an issue."""
        live = self._storage.get_dependents(full_id) if self._is_live(full_id) else []
        archived = [
            d for d in self.archive.dependencies() if d.depends_on_id == full_id
        ]
        return _merge(live, archived)

    def get_links(self, full_id: str) -> list[Link]:
        """Return the links from an issue."""
        live = self._storage.get_links(full_id) if self._is_live(full_id) else []
        return _merge(live, [x for x in self.archive.links() if x.from_id == full_id])

    def get_incoming_links(self, full_id: str) -> list[Link]:
        """Return the links to an issue."""
        live = (
            self._storage.get_incoming_links(full_id) if self._is_live(full_id) else []
        )
        return _merge(live, [x for x in self.archive.links() if x.to_id == full_id])

    def get_children(self, full_id: str) -> list[Issue]:
        """Return the children of an issue, the archived ones last."""
        live = self._storage.get_children(full_id) if self._is_live(full_id) else []
        return [*live, *(i for i in self.archived_issues if i.parent == full_id)]

    def _is_live(self, full_id: str) -> bool:
        return full_id in self._live_ids


def _merge(live: list[_Relation], archived: list[_Relation]) -> list[_Relation]:
    """Return both lists without the archived records that are in ``live`` too."""
    known = {_identity(x) for x in live}
    return [*live, *(x for x in archived if _identity(x) not in known)]


def _identity(relation: Dependency | Link) -> tuple[str, str, str]:
    from dogcat.models import Link

    if isinstance(relation, Link):
        return relation.from_id, relation.to_id, str(relation.link_type)
    return relation.issue_id, relation.depends_on_id, relation.dep_type.value
