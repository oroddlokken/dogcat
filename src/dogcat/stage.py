"""Build an index blob of ``issues.jsonl`` that contains chosen issues only.

``dcat stage`` writes this blob into the git index so ``git commit`` takes
one issue's records and leaves every other issue's uncommitted writes in the
working tree.

The base is the file as it stands in the index, not HEAD, so successive
``dcat stage`` calls accumulate the way ``git add`` does. The blob is the
base's bytes plus appended records, except where base lines move (the first case below)
or a staged removal changes them (after the list):

- When every base line is still in the working file, the store has only
  been appended to, and the appended lines naming a staged id are copied
  across verbatim, in file order. If the base already contains appended lines of its own
  (an earlier ``dcat stage``) and the working file has other issues' writes interleaved
  among them, the base's lines after the longest common prefix are re-emitted together
  with the new lines in working-file order. Those base lines move, so
  the index equals the working file once every interleaved issue is staged instead of
  containing the same records grouped by stage call.
- When a base line is gone, the file was rewritten since (compaction,
  ``rename_namespace``, ``prune``, ...), so line identity no longer says
  what changed. Both sides are replayed to state instead, and each staged
  id gets its current issue record, ``add``/``remove`` records for dependencies and
  links that differ, and the event lines the base lacks.

An issue ID that was archived, pruned or moved to another namespace is not in the
working file, but its removal event is. Staging it first applies the removal to the
base: the lines of an archived or pruned issue are dropped, and a moved issue gets its
new ID everywhere in the base, also where another issue refers to it. The rest then
works as above. The old and the new ID of a moved issue are always staged together,
because the commit would otherwise contain both or neither.

A dependency or link is staged only when both issues are in the base or in this run's
staged set; otherwise the commit would include a dependency on an id it does not
contain, which ``dcat doctor --fix`` then deletes. Those records are reported as not
staged.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import meteorjson as orjson

from dogcat._records import (
    dependency_to_record,
    link_to_record,
    parse_dependency_record,
    parse_link_record,
)
from dogcat.constants import DEFAULT_NAMESPACE
from dogcat.event_log import is_removal_record, new_id_in, removal_reason
from dogcat.models import classify_record, dict_to_issue, issue_to_dict

if TYPE_CHECKING:
    from collections.abc import Iterable

    from dogcat._records import DepMap, LinkMap
    from dogcat.models import Issue


@dataclass(frozen=True)
class UnstagedRecord:
    """A dependency or link that is not staged because an endpoint is not staged."""

    kind: str  # "dependency" or "link"
    from_id: str
    to_id: str
    edge_type: str
    missing_id: str


@dataclass
class StagePlan:
    """The blob to stage and what went into it."""

    blob: bytes
    # Records appended per staged id; a dependency or link counts toward both issues.
    staged: dict[str, int] = field(default_factory=dict[str, int])
    not_staged: list[UnstagedRecord] = field(default_factory=list[UnstagedRecord])
    # Staged id -> its parent, when that parent is in neither the base nor
    # this run. The parent reference is inside the issue record, so it is staged with
    # the issue, while a dependency or link record can be kept as not staged.
    unstaged_parents: dict[str, str] = field(default_factory=dict[str, str])
    # Staged id that is no longer in the store -> the reason in its removal event.
    removed: dict[str, str] = field(default_factory=dict[str, str])
    rewritten: bool = False

    @property
    def changed(self) -> bool:
        """Whether the blob differs from the base."""
        return any(self.staged.values())


@dataclass
class _State:
    issues: dict[str, Issue] = field(default_factory=dict[str, "Issue"])
    deps: DepMap = field(default_factory=dict[Any, Any])
    links: LinkMap = field(default_factory=dict[Any, Any])


def _lines(raw: bytes) -> list[bytes]:
    return [line.strip() for line in raw.splitlines() if line.strip()]


def _load(line: bytes) -> dict[str, Any] | None:
    try:
        data = orjson.loads(line)
    except orjson.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None  # type: ignore[return-value]


def _issue_full_id(data: dict[str, Any]) -> str:
    return f"{data.get('namespace', DEFAULT_NAMESPACE)}-{data.get('id', '')}"


def _replay(lines: Iterable[bytes]) -> _State:
    """Replay JSONL lines to current state, skipping what fails to parse."""
    state = _State()
    for line in lines:
        data = _load(line)
        if data is None:
            continue
        try:
            rtype = classify_record(data)
            if rtype == "issue":
                issue = dict_to_issue(data)
                state.issues[issue.full_id] = issue
            elif rtype == "dependency":
                parse_dependency_record(data, state.deps)
            elif rtype == "link":
                parse_link_record(data, state.links)
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return state


def _removal_reasons(lines: Iterable[bytes]) -> dict[str, str]:
    """Return the reason in the last removal event of each issue ID in ``lines``."""
    reasons: dict[str, str] = {}
    for line in lines:
        data = _load(line)
        if (
            data is None
            or data.get("record_type") != "event"
            or not is_removal_record(data)
        ):
            continue
        reason = removal_reason(data)
        if isinstance(reason, str) and isinstance(data.get("issue_id"), str):
            reasons[data["issue_id"]] = reason
    return reasons


def removed_ids(working: bytes) -> set[str]:
    """Return the issue IDs that the file has a removal event for."""
    return set(_removal_reasons(_lines(working)))


def _with_moves(ids: set[str], reasons: dict[str, str]) -> set[str]:
    """Return ``ids`` with every old and new ID of the same issues."""
    moves = [
        {old, new} for old, reason in reasons.items() if (new := new_id_in(reason))
    ]
    found = set(ids)
    while more := [move for move in moves if found & move and not move <= found]:
        found.update(*more)
    return found


def _final_id(full_id: str, reasons: dict[str, str], live: set[str]) -> str:
    """Follow the moves of a removed ID to the last one."""
    seen: set[str] = set()
    while full_id not in live and full_id not in seen:
        seen.add(full_id)
        new_id = new_id_in(reasons.get(full_id, ""))
        if new_id is None:
            break
        full_id = new_id
    return full_id


_REFERENCE_FIELDS = {
    "issue": ("parent", "duplicate_of"),
    "event": ("issue_id",),
    "dependency": ("issue_id", "depends_on_id"),
    "link": ("from_id", "to_id"),
}


def _apply_removals(
    base: list[bytes], renames: dict[str, str], dropped: set[str], working: _State
) -> list[bytes]:
    """Return the base lines with ``renames`` applied and ``dropped`` issues left out.

    A line that neither concerns is returned as it is. A dependency or link of a dropped
    issue is left out if the working file does not have it either.
    """
    lines: list[bytes] = []
    for line in base:
        data = _load(line)
        rtype = classify_record(data) if data is not None else ""
        if data is None or rtype not in _REFERENCE_FIELDS or is_removal_record(data):
            lines.append(line)
            continue
        renamed = False
        for name in _REFERENCE_FIELDS[rtype]:
            value = data.get(name)
            if isinstance(value, str) and value in renames:
                data[name] = renames[value]
                renamed = True
        if rtype == "issue":
            full_id = _issue_full_id(data)
            new_id = renames.get(full_id, full_id)
            if new_id != full_id:
                # A move changes the namespace only.
                data["namespace"] = new_id.removesuffix(f"-{data['id']}")
                renamed = True
            drop = new_id in dropped
        elif rtype == "event":
            drop = data.get("issue_id") in dropped
        else:
            current = working.deps if rtype == "dependency" else working.links
            try:
                edge = _edge(data, rtype)
                drop = bool(dropped & {edge[0], edge[1]}) and edge not in current
            except (KeyError, TypeError):  # malformed, so not known to be of the issue
                drop = False
        if not drop:
            lines.append(orjson.dumps(data) if renamed else line)
    return lines


def _edge(data: dict[str, Any], rtype: str) -> tuple[str, str, str]:
    if rtype == "dependency":
        return data["issue_id"], data["depends_on_id"], str(data.get("type", ""))
    return data["from_id"], data["to_id"], str(data.get("link_type", "relates_to"))


class _Collector:
    """Accumulate appended lines and per-id counts for one plan."""

    def __init__(self, ids: set[str], known: set[str]) -> None:
        self.ids = ids
        self.known = known | ids
        self.lines: list[bytes] = []
        self.counts: dict[str, int] = dict.fromkeys(ids, 0)
        self.not_staged: dict[tuple[str, str, str, str], UnstagedRecord] = {}

    def add(self, line: bytes, owners: Iterable[str]) -> None:
        self.lines.append(line)
        for owner in owners:
            if owner in self.counts:
                self.counts[owner] += 1

    def add_edge(self, line: bytes, rtype: str, edge: tuple[str, str, str]) -> None:
        """Add a dependency or link naming a staged id, or record it as not staged."""
        src, dst, edge_type = edge
        missing = next((end for end in (src, dst) if end not in self.known), None)
        if missing is None:
            self.add(line, (src, dst))
            return
        key = (rtype, src, dst, edge_type)
        self.not_staged.setdefault(
            key, UnstagedRecord(rtype, src, dst, edge_type, missing_id=missing)
        )


def _collect_appended(
    base_lines: Counter[bytes], working: list[bytes], col: _Collector
) -> None:
    """Copy appended working lines that name a staged id, in file order."""
    remaining = base_lines.copy()
    for line in working:
        if remaining[line] > 0:
            remaining[line] -= 1
            continue
        data = _load(line)
        if data is None:
            continue
        try:
            rtype = classify_record(data)
            if rtype == "issue":
                full_id = _issue_full_id(data)
                if full_id in col.ids:
                    col.add(line, (full_id,))
            elif rtype == "event":
                if data.get("issue_id") in col.ids:
                    col.add(line, (data["issue_id"],))
            elif rtype in ("dependency", "link"):
                edge = _edge(data, rtype)
                if edge[0] in col.ids or edge[1] in col.ids:
                    col.add_edge(line, rtype, edge)
        except (KeyError, TypeError):
            continue


def _collect_from_state(
    base: _State,
    base_lines: Counter[bytes],
    working_state: _State,
    working: list[bytes],
    col: _Collector,
) -> None:
    """Emit records that move each staged id from base state to working state."""
    for full_id in sorted(col.ids):
        issue = working_state.issues.get(full_id)
        if issue is None:
            continue
        record = issue_to_dict(issue)
        old = base.issues.get(full_id)
        if old is None or issue_to_dict(old) != record:
            col.add(orjson.dumps(record), (full_id,))

    def names_staged_id(key: tuple[str, str, str]) -> bool:
        return key[0] in col.ids or key[1] in col.ids

    for key, dep in working_state.deps.items():
        if names_staged_id(key) and key not in base.deps:
            col.add_edge(orjson.dumps(dependency_to_record(dep)), "dependency", key)
    for key, dep in base.deps.items():
        if names_staged_id(key) and key not in working_state.deps:
            col.add(orjson.dumps(dependency_to_record(dep, op="remove")), key[:2])
    for key, link in working_state.links.items():
        if names_staged_id(key) and key not in base.links:
            col.add_edge(orjson.dumps(link_to_record(link)), "link", key)
    for key, link in base.links.items():
        if names_staged_id(key) and key not in working_state.links:
            col.add(orjson.dumps(link_to_record(link, op="remove")), key[:2])

    # Compaction copies event lines verbatim, so a base event is still
    # recognisable by its bytes after a rewrite.
    remaining = base_lines.copy()
    for line in working:
        if remaining[line] > 0:
            remaining[line] -= 1
            continue
        data = _load(line)
        if data is None or data.get("record_type") != "event":
            continue
        if data.get("issue_id") in col.ids:
            col.add(line, (data["issue_id"],))


def _common_prefix_len(base: list[bytes], working: list[bytes]) -> int:
    n = 0
    for b, w in zip(base, working, strict=False):
        if b != w:
            break
        n += 1
    return n


def _in_working_order(
    base: list[bytes], working: list[bytes], prefix: int, new_lines: list[bytes]
) -> bytes:
    """Re-emit the base's tail and the new lines in working-file order.

    Every base line is in the working file (the caller checked), and every new line was
    copied from it, so the lines after ``prefix`` in the working file contain all of
    them; the ones to keep are selected by multiset so a duplicate line is emitted as
    many times as it occurs in the base tail and the new lines.
    """
    want = Counter(base[prefix:]) + Counter(new_lines)
    out = base[:prefix]
    for line in working[prefix:]:
        if want[line] > 0:
            want[line] -= 1
            out.append(line)
    # Nothing should be left; if it is, append rather than drop a record.
    out.extend(want.elements())
    return b"".join(line + b"\n" for line in out)


def plan_stage(base: bytes, working: bytes, ids: Iterable[str]) -> StagePlan:
    """Return the blob that adds ``ids``' uncommitted records to ``base``.

    Args:
        base: The file as it stands in the index (empty when untracked).
        working: The file in the working tree.
        ids: Full issue IDs to stage, already resolved. An ID from
            :func:`removed_ids` stages the removal.
    """
    base_list = _lines(base)
    working_list = _lines(working)
    working_state = _replay(working_list)
    live = set(working_state.issues)

    # Only removals that the base does not have yet; an earlier one is staged already.
    reasons = _removal_reasons((Counter(working_list) - Counter(base_list)).elements())
    id_set = _with_moves(set(ids), reasons)
    removed = {fid: reasons[fid] for fid in sorted(id_set - live) if fid in reasons}
    if removed:
        final = {fid: _final_id(fid, reasons, live) for fid in removed}
        applied = _apply_removals(
            base_list,
            {old: new for old, new in final.items() if old != new},
            {new for new in final.values() if new not in live},
            working_state,
        )
        if applied != base_list:
            base_list = applied
            base = b"".join(line + b"\n" for line in base_list)
    base_counts = Counter(base_list)
    rewritten = bool(base_counts - Counter(working_list))

    base_state = _replay(base_list)
    col = _Collector(id_set, set(base_state.issues))
    if rewritten:
        _collect_from_state(base_state, base_counts, working_state, working_list, col)
    else:
        _collect_appended(base_counts, working_list, col)

    unstaged_parents: dict[str, str] = {}
    for full_id in sorted(id_set):
        issue = working_state.issues.get(full_id)
        if (
            col.counts[full_id]
            and issue is not None
            and issue.parent
            and issue.parent not in col.known
        ):
            unstaged_parents[full_id] = issue.parent

    blob = base
    if col.lines:
        prefix = _common_prefix_len(base_list, working_list)
        if not rewritten and prefix < len(base_list):
            blob = _in_working_order(base_list, working_list, prefix, col.lines)
        else:
            if blob and not blob.endswith(b"\n"):
                blob += b"\n"
            blob += b"".join(line + b"\n" for line in col.lines)
    return StagePlan(
        blob=blob,
        staged=col.counts,
        not_staged=list(col.not_staged.values()),
        unstaged_parents=unstaged_parents,
        removed=removed,
        rewritten=rewritten,
    )
