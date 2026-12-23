"""JSONL record (de)serialization and archive classification.

Pure functions that translate domain objects (:class:`~dogcat.models.Dependency`,
:class:`~dogcat.models.Link`) to and from their on-disk JSONL dict form, plus the
archive-membership decision for a single raw JSONL line.

Issue serialization is already in :func:`dogcat.models.issue_to_dict` /
:func:`dogcat.models.dict_to_issue`; this module covers the dependency and link
record shapes (both directions) plus the archive-line classifier.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

import meteorjson as orjson

from dogcat._version import version as _dcat_version
from dogcat.constants import DEFAULT_NAMESPACE
from dogcat.event_log import is_removal_record
from dogcat.models import (
    DEP_TYPE_FIELD,
    Dependency,
    DependencyType,
    Link,
    _safe_enum,
    classify_record,
    enum_wire_value,
)
from dogcat.models_serde import _migrate_namespace

if TYPE_CHECKING:
    from dogcat._compaction import RecordKey

_logger = logging.getLogger(__name__)

# Replay maps are keyed by the record's identity tuple so an ``op: remove``
# record can cancel the matching ``add`` during append-only log replay.
DepMap = dict[tuple[str, str, str], Dependency]
LinkMap = dict[tuple[str, str, str], Link]


def dependency_to_record(dep: Dependency, *, op: str = "add") -> dict[str, Any]:
    """Serialize a dependency to its JSONL dict form."""
    record: dict[str, Any] = {
        "record_type": "dependency",
        "dcat_version": _dcat_version,
        "issue_id": dep.issue_id,
        "depends_on_id": dep.depends_on_id,
        "type": enum_wire_value(dep.dep_type, dep.unknown_values, DEP_TYPE_FIELD),
        "created_at": dep.created_at.isoformat(),
        "created_by": dep.created_by,
    }
    if op != "add":
        record["op"] = op
    return record


def link_to_record(link: Link, *, op: str = "add") -> dict[str, Any]:
    """Serialize a link to its JSONL dict form."""
    record: dict[str, Any] = {
        "record_type": "link",
        "dcat_version": _dcat_version,
        "from_id": link.from_id,
        "to_id": link.to_id,
        "link_type": link.link_type,
        "created_at": link.created_at.isoformat(),
        "created_by": link.created_by,
    }
    if op != "add":
        record["op"] = op
    return record


def record_key(data: dict[str, Any], record_type: str) -> RecordKey | None:
    """Return the identity that a later record of the same key supersedes.

    None for an event or a record type this dcat does not model: compaction keeps
    every one of those. The keys match the maps that ``JSONLStorage._load`` replays
    records into, so ``data`` must be a record that it accepted.

    Args:
        data: The record.
        record_type: What :func:`~dogcat.models.classify_record` returned for it. Passed
            in because that function logs a warning for each unknown record.
    """
    if record_type in ("event", "unknown"):
        return None
    if record_type == "dependency":
        return (record_type, data["issue_id"], data["depends_on_id"], data["type"])
    if record_type == "link":
        link_type = data.get("link_type", "relates_to")
        return (record_type, data["from_id"], data["to_id"], link_type)
    namespace, issue_id = _migrate_namespace(data)
    return ("issue", f"{namespace}-{issue_id}")


def parse_link_record(data: dict[str, Any], link_map: LinkMap) -> None:
    """Apply one link record (``add`` or ``remove`` op) to ``link_map``.

    Mutates the map in place during append-only log replay: ``remove`` cancels
    the matching ``add`` keyed on (from_id, to_id, link_type).
    """
    op = data.get("op", "add")
    key = (data["from_id"], data["to_id"], data.get("link_type", "relates_to"))
    if op == "remove":
        link_map.pop(key, None)
        return
    link_map[key] = Link(
        from_id=data["from_id"],
        to_id=data["to_id"],
        link_type=data.get("link_type", "relates_to"),
        created_at=datetime.fromisoformat(data["created_at"]),
        created_by=data.get("created_by"),
    )


def parse_dependency_record(data: dict[str, Any], dep_map: DepMap) -> None:
    """Apply one dependency record (``add`` or ``remove`` op) to ``dep_map``.

    Mutates the map in place during append-only log replay: ``remove`` cancels
    the matching ``add`` keyed on (issue_id, depends_on_id, type).
    """
    op = data.get("op", "add")
    key = (data["issue_id"], data["depends_on_id"], data["type"])
    if op == "remove":
        dep_map.pop(key, None)
        return
    unknown_values: dict[str, Any] = {}
    dep_map[key] = Dependency(
        issue_id=data["issue_id"],
        depends_on_id=data["depends_on_id"],
        dep_type=_safe_enum(
            DependencyType, data["type"], DEP_TYPE_FIELD, unknown_values
        ),
        created_at=datetime.fromisoformat(data["created_at"]),
        created_by=data.get("created_by"),
        unknown_values=unknown_values,
    )


@dataclass(frozen=True)
class ArchiveClassification:
    """Whether a JSONL line belongs in the archive, and its record type.

    ``record_type`` is the classified record type (``"issue"``, ``"dependency"``,
    ``"link"``, ``"event"``, or ``"unknown"`` for a record type this dcat does not
    model), or ``None`` for a line that couldn't be parsed. Callers use it to
    count archived deps/links.
    """

    archive: bool
    record_type: str | None = None


def classify_archived_line(
    stripped: bytes, archivable_ids: set[str]
) -> ArchiveClassification:
    """Decide whether a raw JSONL line should move to the archive.

    A link/dependency is archived only when *both* endpoints are archived; an
    event or issue is archived when its issue id is in ``archivable_ids``. A removal
    event from an earlier archive of the issue stays, because merges read it.

    A line that is not valid JSON, or a record missing an expected
    key (e.g. a link record without ``from_id``, or an issue without ``id``), is
    kept in the source partition rather than raising — a single malformed line must
    not abort the whole archive under the lock.

    A record whose ``record_type`` this dcat does not model is kept too. It used to fall
    through to the issue branch, so one that happened to have a ``namespace``/``id``
    matching an archived issue was moved into the archive file as if it were that
    issue's record — a record type we cannot interpret is a record type we cannot
    confirm is finished with (dogcat-68ij).
    """
    try:
        data = orjson.loads(stripped)
    except orjson.JSONDecodeError:
        return ArchiveClassification(archive=False)

    try:
        rtype = classify_record(data)
        if rtype == "link":
            archive = (
                data["from_id"] in archivable_ids and data["to_id"] in archivable_ids
            )
        elif rtype == "dependency":
            archive = (
                data["issue_id"] in archivable_ids
                and data["depends_on_id"] in archivable_ids
            )
        elif rtype == "event":
            archive = data.get("issue_id") in archivable_ids and not is_removal_record(
                data
            )
        elif rtype == "unknown":
            archive = False
        else:
            # Issue record — resolve full_id from the raw dict.
            if "namespace" in data:
                full_id = f"{data['namespace']}-{data['id']}"
            elif "-" in str(data.get("id", "")):
                full_id = data["id"]
            else:
                full_id = f"{DEFAULT_NAMESPACE}-{data['id']}"
            archive = full_id in archivable_ids
    except (KeyError, TypeError):
        _logger.warning(
            "Keeping malformed record during archive (missing expected key): %.200s",
            stripped,
        )
        return ArchiveClassification(archive=False)
    else:
        return ArchiveClassification(archive=archive, record_type=rtype)
