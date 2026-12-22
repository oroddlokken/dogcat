"""Tests for the custom JSONL merge driver.

Unit tests for the merge logic and integration tests verifying that
previously-conflicting git merge scenarios now resolve cleanly when
the merge driver is installed.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from typing import TYPE_CHECKING, Any

import orjson

from dogcat.constants import MERGE_DRIVER_CMD
from dogcat.merge_driver import (
    _parse_jsonl,
    _tie_break_key,
    _TieBreakCache,
    describe_parent_cycle,
    find_new_parent_cycles,
    find_parent_cycles_in_records,
    merge_jsonl,
)
from dogcat.models import DependencyType, Issue
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from pathlib import Path

    import pytest
    from conftest import GitRepo


def _issue_record(**kwargs: Any) -> dict[str, Any]:
    """Build a minimal issue record dict."""
    defaults: dict[str, Any] = {
        "record_type": "issue",
        "namespace": "test",
        "id": "x",
        "title": "Test",
        "status": "open",
        "priority": 2,
        "issue_type": "task",
        "updated_at": "2026-01-01T00:00:00+00:00",
    }
    defaults.update(kwargs)
    return defaults


def _event_record(**kwargs: Any) -> dict[str, Any]:
    """Build a minimal event record dict."""
    defaults: dict[str, Any] = {
        "record_type": "event",
        "event_type": "created",
        "issue_id": "test-x",
        "timestamp": "2026-01-01T00:00:00+00:00",
    }
    defaults.update(kwargs)
    return defaults


def _proposal_record(**kwargs: Any) -> dict[str, Any]:
    """Build a minimal proposal record dict."""
    defaults: dict[str, Any] = {
        "record_type": "proposal",
        "namespace": "test",
        "id": "p1",
        "title": "Proposal",
        "status": "open",
        "created_at": "2026-01-01T00:00:00+00:00",
    }
    defaults.update(kwargs)
    return defaults


def _unknown_record(**kwargs: Any) -> dict[str, Any]:
    """Build a record whose type this dcat does not recognize.

    Models what a newer dcat writes into issues.jsonl: an explicit
    ``record_type`` outside ``_KNOWN_RECORD_TYPES``, which is the only input
    ``classify_record`` reports as ``"unknown"``.
    """
    defaults: dict[str, Any] = {
        "record_type": "attachment",
        "id": "u1",
        "issue_id": "test-x",
        "payload": "from the future",
    }
    defaults.update(kwargs)
    return defaults


def _dep_record(**kwargs: Any) -> dict[str, Any]:
    """Build a minimal dependency record dict."""
    defaults: dict[str, Any] = {
        "record_type": "dependency",
        "issue_id": "test-a",
        "depends_on_id": "test-b",
        "type": "blocks",
    }
    defaults.update(kwargs)
    return defaults


class TestMergeJSONL:
    """Unit tests for the JSONL merge logic."""

    def test_non_overlapping_issues(self) -> None:
        """Different issues from each side are both kept."""
        base: list[dict[str, Any]] = []
        ours = [_issue_record(id="a1", title="Issue A")]
        theirs = [_issue_record(id="b1", title="Issue B")]

        result = merge_jsonl(base, ours, theirs)
        issue_ids = {
            f"{r['namespace']}-{r['id']}"
            for r in result
            if r.get("record_type") == "issue"
        }
        assert issue_ids == {"test-a1", "test-b1"}

    def test_same_issue_latest_wins(self) -> None:
        """Same issue edited on both sides: the later updated_at is kept."""
        base = [_issue_record(id="s1", title="Original")]
        ours = [
            _issue_record(
                id="s1",
                title="Title from ours",
                updated_at="2026-01-02T00:00:00+00:00",
            ),
        ]
        theirs = [
            _issue_record(
                id="s1",
                title="Title from theirs",
                updated_at="2026-01-03T00:00:00+00:00",
            ),
        ]

        result = merge_jsonl(base, ours, theirs)
        issues = [r for r in result if r.get("record_type") == "issue"]
        assert len(issues) == 1
        assert issues[0]["title"] == "Title from theirs"

    def test_unknown_enum_values_survive_merge(self) -> None:
        """Enum values this dcat does not recognize are merged as raw strings.

        dogcat-60zr: the driver works on dicts, so a status, issue type,
        dependency type or proposal status written by a newer dcat must come
        out of the merge unchanged rather than as ``"unknown"``.
        """
        base = [_issue_record(id="u1", title="Original")]
        ours = [
            _issue_record(
                id="u1",
                status="paused",
                issue_type="checkpoint",
                updated_at="2026-01-03T00:00:00+00:00",
            ),
            _dep_record(type="tracks"),
            _proposal_record(status="snoozed"),
        ]
        theirs = [
            _issue_record(
                id="u1",
                title="Title from theirs",
                updated_at="2026-01-02T00:00:00+00:00",
            ),
        ]

        result = merge_jsonl(base, ours, theirs)
        issues = [r for r in result if r.get("record_type") == "issue"]
        assert [(i["status"], i["issue_type"]) for i in issues] == [
            ("paused", "checkpoint")
        ]
        deps = [r for r in result if r.get("record_type") == "dependency"]
        assert [d["type"] for d in deps] == ["tracks"]
        proposals = [r for r in result if r.get("record_type") == "proposal"]
        assert [p["status"] for p in proposals] == ["snoozed"]

    def test_events_deduplicated(self) -> None:
        """Same event from both sides is kept only once."""
        event = _event_record(issue_id="test-x", timestamp="2026-01-01T00:00:00+00:00")
        base: list[dict[str, Any]] = []
        ours = [event.copy()]
        theirs = [event.copy()]

        result = merge_jsonl(base, ours, theirs)
        events = [r for r in result if r.get("record_type") == "event"]
        assert len(events) == 1

    def test_events_union(self) -> None:
        """Different events from each side are both kept."""
        base: list[dict[str, Any]] = []
        ours = [_event_record(issue_id="test-a", timestamp="2026-01-01T00:00:00+00:00")]
        theirs = [
            _event_record(issue_id="test-b", timestamp="2026-01-02T00:00:00+00:00"),
        ]

        result = merge_jsonl(base, ours, theirs)
        events = [r for r in result if r.get("record_type") == "event"]
        assert len(events) == 2

    def test_deps_union(self) -> None:
        """Different dependencies from each side are both kept."""
        base: list[dict[str, Any]] = []
        ours = [_dep_record(issue_id="test-a", depends_on_id="test-b")]
        theirs = [_dep_record(issue_id="test-c", depends_on_id="test-d")]

        result = merge_jsonl(base, ours, theirs)
        deps = [r for r in result if r.get("record_type") == "dependency"]
        assert len(deps) == 2

    def test_deps_deduplicated(self) -> None:
        """Same dependency from both sides is kept only once."""
        dep = _dep_record()
        base: list[dict[str, Any]] = []
        ours = [dep.copy()]
        theirs = [dep.copy()]

        result = merge_jsonl(base, ours, theirs)
        deps = [r for r in result if r.get("record_type") == "dependency"]
        assert len(deps) == 1

    def test_mixed_records(self) -> None:
        """Issues, events, deps, and links all merge correctly."""
        base: list[dict[str, Any]] = []
        ours = [
            _issue_record(id="a1", title="Issue A"),
            _event_record(issue_id="test-a1", timestamp="2026-01-01T00:00:00+00:00"),
            _dep_record(issue_id="test-a1", depends_on_id="test-a2"),
        ]
        theirs = [
            _issue_record(id="b1", title="Issue B"),
            _event_record(issue_id="test-b1", timestamp="2026-01-02T00:00:00+00:00"),
        ]

        result = merge_jsonl(base, ours, theirs)
        issues = [r for r in result if r.get("record_type") == "issue"]
        events = [r for r in result if r.get("record_type") == "event"]
        deps = [r for r in result if r.get("record_type") == "dependency"]
        assert len(issues) == 2
        assert len(events) == 2
        assert len(deps) == 1

    def test_empty_inputs(self) -> None:
        """All empty inputs produce empty output."""
        result = merge_jsonl([], [], [])
        assert result == []

    def test_non_overlapping_proposals(self) -> None:
        """Different proposals from each side are both kept."""
        base: list[dict[str, Any]] = []
        ours = [_proposal_record(id="p1", title="Proposal A")]
        theirs = [_proposal_record(id="p2", title="Proposal B")]

        result = merge_jsonl(base, ours, theirs)
        proposals = [r for r in result if r.get("record_type") == "proposal"]
        assert len(proposals) == 2

    def test_same_proposal_more_final_status_wins(self) -> None:
        """Same proposal: closed is kept over open."""
        base: list[dict[str, Any]] = []
        ours = [_proposal_record(id="p1", status="open")]
        theirs = [
            _proposal_record(
                id="p1",
                status="closed",
                closed_at="2026-01-02T00:00:00+00:00",
            ),
        ]

        result = merge_jsonl(base, ours, theirs)
        proposals = [r for r in result if r.get("record_type") == "proposal"]
        assert len(proposals) == 1
        assert proposals[0]["status"] == "closed"

    def test_same_proposal_tombstone_wins_over_closed(self) -> None:
        """Same proposal: tombstone is kept over closed."""
        base: list[dict[str, Any]] = []
        ours = [_proposal_record(id="p1", status="closed")]
        theirs = [_proposal_record(id="p1", status="tombstone")]

        result = merge_jsonl(base, ours, theirs)
        proposals = [r for r in result if r.get("record_type") == "proposal"]
        assert len(proposals) == 1
        assert proposals[0]["status"] == "tombstone"

    def test_issue_tombstone_is_kept_over_later_open_edit(self) -> None:
        """Tombstone is not overwritten by a later open-status edit.

        Regression for dogcat-mro6: branch A deletes the issue, branch B
        edits it (later updated_at) without having merged the delete; the
        merge used to keep the open record and drop the tombstone without a
        warning.
        """
        base = [
            _issue_record(
                id="x",
                title="Original",
                status="open",
                updated_at="2026-04-25T10:00:00+00:00",
            )
        ]
        ours = [
            _issue_record(
                id="x",
                title="Deleted",
                status="tombstone",
                updated_at="2026-04-25T10:00:00+00:00",
            )
        ]
        # Concurrent agent on a feature branch updates with notes,
        # leaving the issue OPEN with a *later* updated_at.
        theirs = [
            _issue_record(
                id="x",
                title="Original",
                status="open",
                notes="more details",
                updated_at="2026-04-25T10:01:00+00:00",
            )
        ]

        result = merge_jsonl(base, ours, theirs)
        issues = [r for r in result if r.get("record_type") == "issue"]
        assert len(issues) == 1
        assert issues[0]["status"] == "tombstone", (
            "Tombstone must not be reverted by a later open-status edit"
        )

    def test_issue_closed_is_kept_over_later_open_edit(self) -> None:
        """Issue: closed on one branch is kept over a later open edit on the other."""
        base: list[dict[str, Any]] = []
        ours = [
            _issue_record(
                id="x",
                title="t",
                status="closed",
                updated_at="2026-04-25T10:00:00+00:00",
            )
        ]
        theirs = [
            _issue_record(
                id="x",
                title="t",
                status="open",
                updated_at="2026-04-25T10:01:00+00:00",
            )
        ]

        result = merge_jsonl(base, ours, theirs)
        issues = [r for r in result if r.get("record_type") == "issue"]
        assert len(issues) == 1
        assert issues[0]["status"] == "closed"

    def test_equal_timestamps_converge_across_argument_order(self) -> None:
        """Same rank + same updated_at resolves the same way in both orders.

        The tie-break was `new_ts >= old_ts`, which resolves by arrival
        order: merging ours-then-theirs kept theirs, theirs-then-ours kept
        ours. Two collaborators merging the same pair of branches in
        opposite directions ended up with different content, which is
        exactly what the "convergent across argument order" claim denies.
        (dogcat-1xgi)
        """
        ts = "2026-01-02T00:00:00+00:00"
        base = [_issue_record(id="tie", title="Original")]
        ours = [_issue_record(id="tie", title="From ours", updated_at=ts)]
        theirs = [_issue_record(id="tie", title="From theirs", updated_at=ts)]

        forward = [
            r for r in merge_jsonl(base, ours, theirs) if r["record_type"] == "issue"
        ]
        backward = [
            r for r in merge_jsonl(base, theirs, ours) if r["record_type"] == "issue"
        ]

        assert len(forward) == 1
        assert forward == backward, (
            "merge is not convergent: argument order changed which record was kept"
        )
        # Stable across repeat calls too, not just symmetric.
        assert forward == [
            r for r in merge_jsonl(base, ours, theirs) if r["record_type"] == "issue"
        ]

    def test_equal_timestamp_proposals_converge_across_argument_order(self) -> None:
        """Proposals had the identical positional tie-break. (dogcat-1xgi)."""
        ts = "2026-03-01T00:00:00+00:00"
        base = [_proposal_record(id="p1", title="Original")]
        ours = [_proposal_record(id="p1", title="From ours", updated_at=ts)]
        theirs = [_proposal_record(id="p1", title="From theirs", updated_at=ts)]

        forward = [
            r for r in merge_jsonl(base, ours, theirs) if r["record_type"] == "proposal"
        ]
        backward = [
            r for r in merge_jsonl(base, theirs, ours) if r["record_type"] == "proposal"
        ]
        assert len(forward) == 1
        assert forward == backward

    def test_draft_is_replaced_by_every_active_status(self) -> None:
        """`draft` ranks below the five active statuses, even when newer.

        _ISSUE_STATUS_RANK (merge_driver.py) puts draft at 0 and the active
        statuses at 1, but `draft` appeared in no merge test.
        The draft record has the later timestamp, so only the rank can decide it.
        (dogcat-1xgi)
        """
        for active in ("open", "in_progress", "in_review", "blocked", "deferred"):
            base = [_issue_record(id="d1", status="draft")]
            ours = [
                _issue_record(
                    id="d1",
                    status="draft",
                    title="Still a draft",
                    updated_at="2026-06-01T00:00:00+00:00",
                )
            ]
            theirs = [
                _issue_record(
                    id="d1",
                    status=active,
                    title="Promoted",
                    updated_at="2026-01-01T00:00:00+00:00",
                )
            ]

            for a, b in ((ours, theirs), (theirs, ours)):
                issues = [
                    r for r in merge_jsonl(base, a, b) if r["record_type"] == "issue"
                ]
                assert len(issues) == 1
                assert issues[0]["status"] == active, (
                    f"draft was kept over {active} despite ranking below it"
                )

    def test_active_statuses_share_a_rank_and_fall_through_to_timestamp(self) -> None:
        """Any two of the five active statuses tie on rank, so time decides.

        `test_issue_same_status_falls_back_to_updated_at` uses the *same*
        status on both sides, so equivalence across the five was never
        checked — a rank typo promoting one of them would not have failed
        a test. (dogcat-1xgi)
        """
        from itertools import permutations

        active = ("open", "in_progress", "in_review", "blocked", "deferred")
        for earlier, later in permutations(active, 2):
            base = [_issue_record(id="a1")]
            ours = [
                _issue_record(
                    id="a1", status=earlier, updated_at="2026-01-01T00:00:00+00:00"
                )
            ]
            theirs = [
                _issue_record(
                    id="a1", status=later, updated_at="2026-02-01T00:00:00+00:00"
                )
            ]

            issues = [
                r
                for r in merge_jsonl(base, ours, theirs)
                if r["record_type"] == "issue"
            ]
            assert issues[0]["status"] == later, (
                f"{earlier} vs {later}: later timestamp was not kept, "
                f"so the two do not share a rank"
            )

    def test_issue_same_status_falls_back_to_updated_at(self) -> None:
        """Same status: the record with the later updated_at is still kept."""
        base: list[dict[str, Any]] = []
        ours = [
            _issue_record(
                id="x",
                title="Earlier",
                status="open",
                updated_at="2026-04-25T10:00:00+00:00",
            )
        ]
        theirs = [
            _issue_record(
                id="x",
                title="Later",
                status="open",
                updated_at="2026-04-25T10:01:00+00:00",
            )
        ]
        result = merge_jsonl(base, ours, theirs)
        issues = [r for r in result if r.get("record_type") == "issue"]
        assert len(issues) == 1
        assert issues[0]["title"] == "Later"

    def test_issue_cross_timezone_picks_absolute_later(self) -> None:
        """Updated_at is compared as absolute time, not lexicographically.

        Regression for dogcat-623e: '+05:00' compares lex-greater than
        '+00:00' even though the +05:00 record may be earlier in absolute
        time. Verify we pick the record that's truly later.
        """
        base: list[dict[str, Any]] = []
        # Tokyo wallclock (+09): 19:00 -> UTC 10:00
        # UTC: 11:00 (one hour LATER in absolute time)
        # Lexicographically '2026-04-25T19:00:00+09:00' > '2026-04-25T11:00:00+00:00'
        ours = [
            _issue_record(
                id="x",
                title="Tokyo",
                status="open",
                updated_at="2026-04-25T19:00:00+09:00",
            )
        ]
        theirs = [
            _issue_record(
                id="x",
                title="UTC-later",
                status="open",
                updated_at="2026-04-25T11:00:00+00:00",
            )
        ]
        result = merge_jsonl(base, ours, theirs)
        issues = [r for r in result if r.get("record_type") == "issue"]
        assert len(issues) == 1
        # The UTC record is one hour later in absolute time, so it is kept.
        assert issues[0]["title"] == "UTC-later"

    def test_issue_z_vs_offset_zero_treated_equal(self) -> None:
        """``2026-...Z`` and ``2026-...+00:00`` denote the same instant."""
        base: list[dict[str, Any]] = []
        ours = [
            _issue_record(
                id="x",
                title="Z form",
                status="open",
                updated_at="2026-04-25T10:00:00Z",
            )
        ]
        # Same instant, different formatting.
        theirs = [
            _issue_record(
                id="x",
                title="Offset form",
                status="open",
                updated_at="2026-04-25T10:00:00+00:00",
            )
        ]
        issues = [
            r for r in merge_jsonl(base, ours, theirs) if r["record_type"] == "issue"
        ]
        assert len(issues) == 1
        # The point of the test is that neither format reads as *later* than
        # the other, so this is a tie. The tie-break decides which side is kept, and
        # that must not depend on argument order (dogcat-1xgi) — so assert the two
        # orders agree rather than naming the side that is kept.
        swapped = [
            r for r in merge_jsonl(base, theirs, ours) if r["record_type"] == "issue"
        ]
        assert issues == swapped

    def test_issue_pdt_vs_utc_picks_absolute_later(self) -> None:
        """PDT (-07) vs UTC: pick the absolute-later record."""
        base: list[dict[str, Any]] = []
        # PDT 03:00 = UTC 10:00; UTC 09:00 = absolute-earlier
        ours = [
            _issue_record(
                id="x",
                title="PDT-later",
                status="open",
                updated_at="2026-04-25T03:00:00-07:00",
            )
        ]
        theirs = [
            _issue_record(
                id="x",
                title="UTC-earlier",
                status="open",
                updated_at="2026-04-25T09:00:00+00:00",
            )
        ]
        result = merge_jsonl(base, ours, theirs)
        issues = [r for r in result if r.get("record_type") == "issue"]
        assert len(issues) == 1
        assert issues[0]["title"] == "PDT-later"

    def test_same_proposal_same_status_later_created_at_wins(self) -> None:
        """Same proposal, same status: later created_at is kept."""
        base: list[dict[str, Any]] = []
        ours = [
            _proposal_record(
                id="p1",
                title="Earlier",
                created_at="2026-01-01T00:00:00+00:00",
            ),
        ]
        theirs = [
            _proposal_record(
                id="p1",
                title="Later",
                created_at="2026-01-02T00:00:00+00:00",
            ),
        ]

        result = merge_jsonl(base, ours, theirs)
        proposals = [r for r in result if r.get("record_type") == "proposal"]
        assert len(proposals) == 1
        assert proposals[0]["title"] == "Later"

    def test_proposals_not_dropped_during_merge(self) -> None:
        """Proposals are preserved through merge (none is dropped)."""
        base: list[dict[str, Any]] = []
        ours = [
            _issue_record(id="i1", title="Issue"),
            _proposal_record(id="p1", title="Proposal"),
        ]
        theirs: list[dict[str, Any]] = []

        result = merge_jsonl(base, ours, theirs)
        proposals = [r for r in result if r.get("record_type") == "proposal"]
        issues = [r for r in result if r.get("record_type") == "issue"]
        assert len(proposals) == 1
        assert len(issues) == 1

    def test_dep_deleted_by_theirs_stays_deleted(self) -> None:
        """Dep in base and ours but removed by theirs stays deleted."""
        dep = _dep_record(issue_id="test-a", depends_on_id="test-b")
        base = [dep]
        ours = [dep.copy()]
        theirs: list[dict[str, Any]] = []  # theirs removed it (compacted away)

        result = merge_jsonl(base, ours, theirs)
        deps = [r for r in result if r.get("record_type") == "dependency"]
        assert len(deps) == 0, "Dep deleted by theirs should not be restored"

    def test_dep_deleted_by_ours_stays_deleted(self) -> None:
        """Dep in base and theirs but removed by ours stays deleted."""
        dep = _dep_record(issue_id="test-a", depends_on_id="test-b")
        base = [dep]
        ours: list[dict[str, Any]] = []  # ours removed it
        theirs = [dep.copy()]

        result = merge_jsonl(base, ours, theirs)
        deps = [r for r in result if r.get("record_type") == "dependency"]
        assert len(deps) == 0, "Dep deleted by ours should not be restored"

    def test_dep_deleted_by_both_stays_deleted(self) -> None:
        """Dep removed by both sides stays deleted."""
        dep = _dep_record(issue_id="test-a", depends_on_id="test-b")
        base = [dep]
        ours: list[dict[str, Any]] = []
        theirs: list[dict[str, Any]] = []

        result = merge_jsonl(base, ours, theirs)
        deps = [r for r in result if r.get("record_type") == "dependency"]
        assert len(deps) == 0

    def test_dep_added_by_ours_not_in_base_kept(self) -> None:
        """New dep added by ours (not in base or theirs) is kept."""
        dep = _dep_record(issue_id="test-a", depends_on_id="test-b")
        base: list[dict[str, Any]] = []
        ours = [dep]
        theirs: list[dict[str, Any]] = []

        result = merge_jsonl(base, ours, theirs)
        deps = [r for r in result if r.get("record_type") == "dependency"]
        assert len(deps) == 1

    def test_dep_with_remove_record_in_theirs(self) -> None:
        """Dep removed via explicit remove record in theirs is honored."""
        dep = _dep_record(issue_id="test-a", depends_on_id="test-b")
        remove = _dep_record(issue_id="test-a", depends_on_id="test-b", op="remove")
        base = [dep]
        ours = [dep.copy()]
        theirs = [dep.copy(), remove]  # add then remove

        result = merge_jsonl(base, ours, theirs)
        deps = [r for r in result if r.get("record_type") == "dependency"]
        assert len(deps) == 0, "Explicit remove in theirs should be honored"

    def test_link_deleted_by_theirs_stays_deleted(self) -> None:
        """Link in base and ours but removed by theirs stays deleted."""
        link = {
            "record_type": "link",
            "from_id": "test-a",
            "to_id": "test-b",
            "link_type": "relates_to",
        }
        base = [link]
        ours = [link.copy()]
        theirs: list[dict[str, Any]] = []

        result = merge_jsonl(base, ours, theirs)
        links = [r for r in result if r.get("record_type") == "link"]
        assert len(links) == 0, "Link deleted by theirs should not be restored"

    def test_link_added_by_theirs_not_in_base_kept(self) -> None:
        """New link added by theirs (not in base or ours) is kept."""
        link = {
            "record_type": "link",
            "from_id": "test-c",
            "to_id": "test-d",
            "link_type": "relates_to",
        }
        base: list[dict[str, Any]] = []
        ours: list[dict[str, Any]] = []
        theirs = [link]

        result = merge_jsonl(base, ours, theirs)
        links = [r for r in result if r.get("record_type") == "link"]
        assert len(links) == 1


class TestParseJSONLLogging:
    """Verify _parse_jsonl logs warnings for malformed lines and conflict markers."""

    def test_malformed_line_logs_warning(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Malformed JSONL lines produce a warning log."""
        f = tmp_path / "test.jsonl"
        f.write_text('{"record_type":"issue","id":"a","title":"A"}\nGARBAGE\n')

        with caplog.at_level(logging.WARNING, logger="dogcat.merge_driver"):
            records = _parse_jsonl(f)

        assert len(records) == 1
        assert any(
            "Skipping malformed JSONL at line 2" in msg for msg in caplog.messages
        )

    def test_conflict_markers_log_warning(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Git conflict markers produce a specific warning."""
        f = tmp_path / "test.jsonl"
        f.write_text(
            '{"record_type":"issue","id":"a","title":"A"}\n'
            "<<<<<<< HEAD\n"
            '{"record_type":"issue","id":"b","title":"B"}\n'
            "=======\n"
            '{"record_type":"issue","id":"c","title":"C"}\n'
            ">>>>>>> branch\n"
        )

        with caplog.at_level(logging.WARNING, logger="dogcat.merge_driver"):
            records = _parse_jsonl(f)

        # Only the 3 valid JSON records are parsed
        assert len(records) == 3
        # Conflict markers produced warnings
        conflict_warnings = [msg for msg in caplog.messages if "conflict marker" in msg]
        assert len(conflict_warnings) == 3

    def test_valid_file_no_warnings(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A fully valid JSONL file produces no warnings."""
        f = tmp_path / "test.jsonl"
        f.write_text('{"record_type":"issue","id":"a","title":"A"}\n')

        with caplog.at_level(logging.WARNING, logger="dogcat.merge_driver"):
            records = _parse_jsonl(f)

        assert len(records) == 1
        assert len(caplog.messages) == 0

    def test_nonexistent_file_returns_empty(self, tmp_path: Path) -> None:
        """Parsing a nonexistent file returns an empty list."""
        f = tmp_path / "nonexistent.jsonl"
        assert _parse_jsonl(f) == []


class TestMergeDriverCLI:
    """Verify git_merge_driver CLI has proper error handling."""

    def test_merge_driver_success(self, tmp_path: Path) -> None:
        """Merge driver exits 0 and writes merged result on success."""
        from typer.testing import CliRunner

        from dogcat.cli import app

        base = tmp_path / "base.jsonl"
        ours = tmp_path / "ours.jsonl"
        theirs = tmp_path / "theirs.jsonl"

        base.write_text("")
        ours.write_text(
            '{"record_type":"issue","namespace":"t","id":"a","title":"A","status":"open","priority":2,"issue_type":"task","updated_at":"2026-01-01T00:00:00+00:00"}\n'
        )
        theirs.write_text(
            '{"record_type":"issue","namespace":"t","id":"b","title":"B","status":"open","priority":2,"issue_type":"task","updated_at":"2026-01-01T00:00:00+00:00"}\n'
        )

        runner = CliRunner()
        result = runner.invoke(
            app, ["git", "merge-driver", str(base), str(ours), str(theirs)]
        )
        assert result.exit_code == 0

        # Ours file should contain both issues
        merged_records = [
            orjson.loads(ln) for ln in ours.read_text().splitlines() if ln.strip()
        ]
        ids = {r["id"] for r in merged_records}
        assert ids == {"a", "b"}

    def test_merge_driver_failure_exits_nonzero(self, tmp_path: Path) -> None:
        """When merge logic fails, exits 1 so git marks the path conflicted.

        Non-zero is not a request for git's default merge — git runs no
        fallback and leaves the ours file untouched.
        """
        from unittest.mock import patch

        from typer.testing import CliRunner

        from dogcat.cli import app

        base = tmp_path / "base.jsonl"
        ours = tmp_path / "ours.jsonl"
        theirs = tmp_path / "theirs.jsonl"

        base.write_text("")
        ours.write_text('{"record_type":"issue","id":"a","title":"A"}\n')
        theirs.write_text('{"record_type":"issue","id":"b","title":"B"}\n')

        runner = CliRunner()
        with patch(
            "dogcat.merge_driver.merge_jsonl",
            side_effect=RuntimeError("Boom"),
        ):
            result = runner.invoke(
                app, ["git", "merge-driver", str(base), str(ours), str(theirs)]
            )
        assert result.exit_code == 1

    def test_merge_driver_atomic_write(self, tmp_path: Path) -> None:
        """Merge driver uses atomic write (temp file + rename)."""
        from typer.testing import CliRunner

        from dogcat.cli import app

        base = tmp_path / "base.jsonl"
        ours = tmp_path / "ours.jsonl"
        theirs = tmp_path / "theirs.jsonl"

        base.write_text("")
        ours.write_text(
            '{"record_type":"issue","namespace":"t","id":"a","title":"A","status":"open","priority":2,"issue_type":"task","updated_at":"2026-01-01T00:00:00+00:00"}\n'
        )
        theirs.write_text("")

        ours.read_text()
        runner = CliRunner()
        result = runner.invoke(
            app, ["git", "merge-driver", str(base), str(ours), str(theirs)]
        )
        assert result.exit_code == 0

        # Verify the ours file is valid JSONL after merge
        for ln in ours.read_text().splitlines():
            if ln.strip():
                orjson.loads(ln)

    def test_merge_driver_preserves_file_mode(self, tmp_path: Path) -> None:
        """A 0644-shared store keeps mode 0644 after the driver rewrites it.

        The driver replaces the ours file via a tempfile rename, and a tempfile is
        created 0600 — so unless the original mode is copied to it, a merge leaves the
        store readable only by whoever merged. (dogcat-64nd)
        """
        from typer.testing import CliRunner

        from dogcat.cli import app

        base = tmp_path / "base.jsonl"
        ours = tmp_path / "ours.jsonl"
        theirs = tmp_path / "theirs.jsonl"

        base.write_text("")
        ours.write_text(
            '{"record_type":"issue","namespace":"t","id":"a","title":"A","status":"open","priority":2,"issue_type":"task","updated_at":"2026-01-01T00:00:00+00:00"}\n'
        )
        theirs.write_text(
            '{"record_type":"issue","namespace":"t","id":"b","title":"B","status":"open","priority":2,"issue_type":"task","updated_at":"2026-01-01T00:00:00+00:00"}\n'
        )
        ours.chmod(0o644)

        runner = CliRunner()
        result = runner.invoke(
            app, ["git", "merge-driver", str(base), str(ours), str(theirs)]
        )
        assert result.exit_code == 0
        assert ours.stat().st_mode & 0o777 == 0o644


# Integration tests: merge driver with real git repos


def _install_merge_driver(repo: GitRepo) -> None:
    """Configure the dcat-jsonl merge driver in a git repo.

    The narrow pre-widening pattern here is deliberate, and the same choice
    is made by the `_install_merge_driver` twins in the other git test
    modules. Everything they merge is in `.dogcats/issues.jsonl`, which that pattern
    already covers, so keeping them on it also tests the configuration that every user
    upgraded from an older dcat still has until they re-run `dcat git setup`. Do not
    "fix" them to GITATTRIBUTES_ENTRY — the widened pattern is exercised where it
    matters, by tests/test_git_commands.py::TestArchiveFileMerging, which is the only
    place a file below `.dogcats/` is in play. (dogcat-5tc1)
    """
    repo.git("config", "merge.dcat-jsonl.driver", MERGE_DRIVER_CMD)
    attrs = repo.path / ".gitattributes"
    attrs.write_text(".dogcats/*.jsonl merge=dcat-jsonl\n")
    repo.commit_all("Add merge driver config")


def _all_valid_json(repo: GitRepo) -> bool:
    """Return True if every non-empty line in issues.jsonl is valid JSON."""
    lines = repo.read_jsonl_lines()
    try:
        for line in lines:
            orjson.loads(line)
    except orjson.JSONDecodeError:
        return False
    return True


class TestMergeDriverIntegration:
    """Integration tests verifying the merge driver resolves conflicts."""

    def test_non_overlapping_adds_resolve(self, git_repo: GitRepo) -> None:
        """With merge driver, non-overlapping adds merge cleanly."""
        repo = git_repo
        _install_merge_driver(repo)

        # Branch A
        repo.create_branch("branch-a")
        s = repo.storage()
        s.create(Issue(id="a1", namespace="test", title="Issue A1"))
        s.create(Issue(id="a2", namespace="test", title="Issue A2"))
        repo.commit_all("Add issues on branch-a")

        # Branch B
        repo.switch_branch("main")
        repo.create_branch("branch-b")
        s = repo.storage()
        s.create(Issue(id="b1", namespace="test", title="Issue B1"))
        s.create(Issue(id="b2", namespace="test", title="Issue B2"))
        repo.commit_all("Add issues on branch-b")

        # Merge
        repo.switch_branch("main")
        result_a = repo.merge("branch-a")
        assert result_a.returncode == 0

        result_b = repo.merge("branch-b")
        assert result_b.returncode == 0, f"Merge failed: {result_b.stdout}"

        assert _all_valid_json(repo)
        storage = JSONLStorage(str(repo.storage_path))
        assert len(storage.list()) == 4

    def test_same_issue_edits_resolve(self, git_repo: GitRepo) -> None:
        """With merge driver, same-issue edits resolve via latest timestamp."""
        repo = git_repo
        _install_merge_driver(repo)

        # Seed
        s = repo.storage()
        s.create(Issue(id="shared1", namespace="test", title="Original"))
        repo.commit_all("Seed shared issue")

        # Branch A: update title
        repo.create_branch("branch-a")
        s = repo.storage()
        s.update("test-shared1", {"title": "Title from A"})
        repo.commit_all("Update on branch-a")

        # Branch B: update title
        repo.switch_branch("main")
        repo.create_branch("branch-b")
        s = repo.storage()
        s.update("test-shared1", {"title": "Title from B"})
        repo.commit_all("Update on branch-b")

        # Merge
        repo.switch_branch("main")
        repo.merge("branch-a")
        result_b = repo.merge("branch-b")
        assert result_b.returncode == 0, f"Merge failed: {result_b.stdout}"

        assert _all_valid_json(repo)
        storage = JSONLStorage(str(repo.storage_path))
        issue = storage.get("test-shared1")
        assert issue is not None
        # The one with the later updated_at is kept (branch-b was created after A)
        assert issue.title == "Title from B"

    def test_concurrent_creates_resolve(self, git_repo: GitRepo) -> None:
        """With merge driver, concurrent creates merge cleanly."""
        repo = git_repo
        _install_merge_driver(repo)

        repo.create_branch("branch-a")
        s = repo.storage()
        for i in range(3):
            s.create(Issue(id=f"ca{i}", namespace="test", title=f"A issue {i}"))
        repo.commit_all("Creates on branch-a")

        repo.switch_branch("main")
        repo.create_branch("branch-b")
        s = repo.storage()
        for i in range(3):
            s.create(Issue(id=f"cb{i}", namespace="test", title=f"B issue {i}"))
        repo.commit_all("Creates on branch-b")

        repo.switch_branch("main")
        repo.merge("branch-a")
        result_b = repo.merge("branch-b")
        assert result_b.returncode == 0, f"Merge failed: {result_b.stdout}"

        assert _all_valid_json(repo)
        storage = JSONLStorage(str(repo.storage_path))
        assert len(storage.list()) == 6

    def test_mixed_record_types_resolve(self, git_repo: GitRepo) -> None:
        """With merge driver, deps and links on separate branches merge cleanly."""
        repo = git_repo
        _install_merge_driver(repo)

        s = repo.storage()
        s.create(Issue(id="d1", namespace="test", title="Issue D1"))
        s.create(Issue(id="d2", namespace="test", title="Issue D2"))
        repo.commit_all("Seed issues")

        # Branch A: add dependency
        repo.create_branch("branch-a")
        s = repo.storage()
        s.add_dependency("test-d1", "test-d2", DependencyType.BLOCKS)
        repo.commit_all("Add dep on branch-a")

        # Branch B: add link
        repo.switch_branch("main")
        repo.create_branch("branch-b")
        s = repo.storage()
        s.add_link("test-d1", "test-d2", "relates_to")
        repo.commit_all("Add link on branch-b")

        repo.switch_branch("main")
        repo.merge("branch-a")
        result_b = repo.merge("branch-b")
        assert result_b.returncode == 0, f"Merge failed: {result_b.stdout}"

        assert _all_valid_json(repo)
        storage = JSONLStorage(str(repo.storage_path))
        assert len(storage.all_dependencies) >= 1
        assert len(storage.all_links) >= 1


# E2E test: full git merge workflow using dcat CLI


def _cli_invoke(dogcats_dir: Path, args: list[str]) -> str:
    """Invoke dcat CLI and return stdout, asserting exit code 0."""
    from typer.testing import CliRunner

    from dogcat.cli import app

    runner = CliRunner()
    result = runner.invoke(app, [*args, "--dogcats-dir", str(dogcats_dir)])
    assert result.exit_code == 0, f"CLI failed: {result.stdout}\n{result.output}"
    return result.stdout


def _cli_extract_id(create_output: str) -> str:
    """Extract issue ID from create command output."""
    return create_output.split(": ", maxsplit=1)[0].rsplit(maxsplit=1)[-1]


class TestGitMergeWorkflowE2E:
    """E2E: full git merge workflow with CLI operations on both branches."""

    def test_cli_operations_on_both_branches_merge_cleanly(
        self, git_repo: GitRepo
    ) -> None:
        """Create and edit issues via CLI on two branches, then merge."""
        repo = git_repo
        _install_merge_driver(repo)

        # Create a seed issue on main via CLI
        out = _cli_invoke(repo.dogcats_dir, ["create", "Seed issue", "--type", "task"])
        seed_id = _cli_extract_id(out)
        repo.commit_all("Seed issue on main")

        # Branch A: create an issue and update the seed
        repo.create_branch("branch-a")
        out_a = _cli_invoke(
            repo.dogcats_dir,
            ["create", "Branch A issue", "--type", "bug", "--priority", "0"],
        )
        branch_a_id = _cli_extract_id(out_a)
        _cli_invoke(repo.dogcats_dir, ["update", seed_id, "--status", "in_progress"])
        repo.commit_all("CLI operations on branch-a")

        # Branch B: create a different issue and update the seed differently
        repo.switch_branch("main")
        repo.create_branch("branch-b")
        out_b = _cli_invoke(
            repo.dogcats_dir,
            ["create", "Branch B issue", "--type", "feature", "--priority", "1"],
        )
        branch_b_id = _cli_extract_id(out_b)
        _cli_invoke(
            repo.dogcats_dir,
            ["update", seed_id, "--title", "Seed issue (modified on B)"],
        )
        repo.commit_all("CLI operations on branch-b")

        # Merge A into main
        repo.switch_branch("main")
        result_a = repo.merge("branch-a")
        assert result_a.returncode == 0, f"Merge A failed: {result_a.stdout}"

        # Merge B into main (merge driver resolves conflicts)
        result_b = repo.merge("branch-b")
        assert result_b.returncode == 0, f"Merge B failed: {result_b.stdout}"

        # Verify all issues present and file integrity
        assert _all_valid_json(repo)
        storage = JSONLStorage(str(repo.storage_path))
        all_ids = {i.full_id for i in storage.list()}
        assert seed_id in all_ids
        assert branch_a_id in all_ids
        assert branch_b_id in all_ids

        # Seed issue should have branch-b's title (last-writer-wins)
        seed = storage.get(seed_id)
        assert seed is not None
        assert seed.title == "Seed issue (modified on B)"

    def test_cli_close_on_one_branch_update_on_other(self, git_repo: GitRepo) -> None:
        """Close on one branch, update on another; merge driver resolves."""
        repo = git_repo
        _install_merge_driver(repo)

        out = _cli_invoke(
            repo.dogcats_dir, ["create", "Shared issue", "--type", "task"]
        )
        shared_id = _cli_extract_id(out)
        repo.commit_all("Seed shared issue")

        # Branch A: close the issue
        repo.create_branch("branch-a")
        _cli_invoke(repo.dogcats_dir, ["close", shared_id, "--reason", "Done"])
        repo.commit_all("Close on branch-a")

        # Branch B: update the issue
        repo.switch_branch("main")
        repo.create_branch("branch-b")
        _cli_invoke(
            repo.dogcats_dir,
            ["update", shared_id, "--priority", "0"],
        )
        repo.commit_all("Update on branch-b")

        # Merge both
        repo.switch_branch("main")
        repo.merge("branch-a")
        result_b = repo.merge("branch-b")
        assert result_b.returncode == 0, f"Merge failed: {result_b.stdout}"

        assert _all_valid_json(repo)
        storage = JSONLStorage(str(repo.storage_path))
        issue = storage.get(shared_id)
        assert issue is not None

    def test_doctor_post_merge_detects_concurrent_edits(
        self, git_repo: GitRepo
    ) -> None:
        """Dcat doctor --post-merge detects concurrent edits after merge."""
        repo = git_repo
        _install_merge_driver(repo)

        out = _cli_invoke(
            repo.dogcats_dir, ["create", "Contested issue", "--type", "task"]
        )
        contested_id = _cli_extract_id(out)
        repo.commit_all("Seed contested issue")

        # Branch A: change title
        repo.create_branch("branch-a")
        _cli_invoke(
            repo.dogcats_dir,
            ["update", contested_id, "--title", "Title from A"],
        )
        repo.commit_all("Edit on branch-a")

        # Branch B: change title to something different
        repo.switch_branch("main")
        repo.create_branch("branch-b")
        _cli_invoke(
            repo.dogcats_dir,
            ["update", contested_id, "--title", "Title from B"],
        )
        repo.commit_all("Edit on branch-b")

        # Merge
        repo.switch_branch("main")
        repo.merge("branch-a")
        result_b = repo.merge("branch-b")
        assert result_b.returncode == 0

        # Use the programmatic API (detect_concurrent_edits) which accepts cwd
        from dogcat.cli._validate import detect_concurrent_edits

        warnings = detect_concurrent_edits(
            storage_rel=".dogcats/issues.jsonl",
            cwd=repo.path,
        )
        # Should detect concurrent edits on the contested issue
        concurrent_ids = {w["issue_id"] for w in warnings}
        assert contested_id in concurrent_ids


class TestEventDedupKey:
    """Verify that the event dedup key distinguishes distinct events."""

    def test_same_timestamp_different_changes_kept(self) -> None:
        """Two events with same timestamp but different changes are both kept."""
        ts = "2026-01-01T00:00:00+00:00"
        event_a = _event_record(
            issue_id="test-x",
            timestamp=ts,
            event_type="updated",
        )
        event_a["changes"] = {"title": {"old": "A", "new": "B"}}
        event_a["by"] = "alice"

        event_b = _event_record(
            issue_id="test-x",
            timestamp=ts,
            event_type="updated",
        )
        event_b["changes"] = {"status": {"old": "open", "new": "closed"}}
        event_b["by"] = "bob"

        base: list[dict[str, Any]] = []
        ours = [event_a]
        theirs = [event_b]

        result = merge_jsonl(base, ours, theirs)
        events = [r for r in result if r.get("record_type") == "event"]
        assert len(events) == 2, (
            "Distinct events with same timestamp should both be kept"
        )

    def test_identical_events_still_deduped(self) -> None:
        """Truly identical events are still deduplicated."""
        event = _event_record(
            issue_id="test-x",
            timestamp="2026-01-01T00:00:00+00:00",
            event_type="created",
        )
        base: list[dict[str, Any]] = []
        ours = [event.copy()]
        theirs = [event.copy()]

        result = merge_jsonl(base, ours, theirs)
        events = [r for r in result if r.get("record_type") == "event"]
        assert len(events) == 1


def _unknowns(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the records of unrecognised record types, in output order."""
    known = {"issue", "proposal", "dependency", "link", "event"}
    return [r for r in records if r.get("record_type") not in known]


class TestUnknownRecordKinds:
    """Records whose type this dcat does not recognize are kept by the merge.

    The merger used to assemble its result from the five known record types only,
    and both callers overwrite the target file with that result — so a
    record written by a newer dcat was erased, not merely unmerged
    (dogcat-68ij).
    """

    def test_unknown_record_from_theirs_survives(self) -> None:
        """A record of an unknown record type that is only in theirs is still merged."""
        base: list[dict[str, Any]] = []
        ours = [_issue_record(id="a1")]
        theirs = [_issue_record(id="a1"), _unknown_record()]

        result = merge_jsonl(base, ours, theirs)
        assert _unknowns(result) == [_unknown_record()]

    def test_unknown_record_from_ours_survives(self) -> None:
        """Side symmetry: an unknown record type that is only in ours is also kept."""
        base: list[dict[str, Any]] = []
        ours = [_unknown_record()]
        theirs = [_issue_record(id="a1")]

        assert _unknowns(merge_jsonl(base, ours, theirs)) == [_unknown_record()]

    def test_unknown_record_on_both_sides_appears_once(self) -> None:
        """The same unknown record on both sides is written as one record."""
        base: list[dict[str, Any]] = []
        ours = [_unknown_record()]
        theirs = [_unknown_record()]

        assert len(_unknowns(merge_jsonl(base, ours, theirs))) == 1

    def test_unknown_record_idempotent(self) -> None:
        """Merging a set containing an unknown record with itself is a no-op."""
        records = [_issue_record(id="a1"), _unknown_record()]

        once = merge_jsonl(records, records, records)
        twice = merge_jsonl(once, once, once)

        assert _unknowns(once) == [_unknown_record()]
        assert twice == once

    def test_unknown_records_converge_across_argument_order(self) -> None:
        """merge(base, ours, theirs) == merge(base, theirs, ours) for unknowns."""
        base = [_unknown_record(id="shared")]
        ours = [_unknown_record(id="shared"), _unknown_record(id="ours-only")]
        theirs = [_unknown_record(id="shared"), _unknown_record(id="theirs-only")]

        forward = _unknowns(merge_jsonl(base, ours, theirs))
        backward = _unknowns(merge_jsonl(base, theirs, ours))

        assert forward == backward
        assert {r["id"] for r in forward} == {"shared", "ours-only", "theirs-only"}

    def test_unknown_record_absent_from_one_side_is_not_deleted(self) -> None:
        """Base is deliberately not consulted for unknown record types.

        Deps and links treat "in base, absent from this side" as a deletion.
        Unknown record types do not: a tool that cannot parse the record type cannot
        tell an edit from a delete, and keeping a stale copy is recoverable where
        dropping the only copy is not.
        """
        base = [_unknown_record()]
        ours: list[dict[str, Any]] = []
        theirs = [_unknown_record()]

        assert _unknowns(merge_jsonl(base, ours, theirs)) == [_unknown_record()]

    def test_unknown_records_sort_last_after_events(self) -> None:
        """Unknown records are placed after the events, keeping compaction order."""
        base: list[dict[str, Any]] = []
        ours = [_unknown_record(), _issue_record(id="a1")]
        theirs = [_event_record(), _dep_record()]

        result = merge_jsonl(base, ours, theirs)
        kinds = [r.get("record_type") for r in result]
        assert kinds == ["issue", "dependency", "event", "attachment"]

    def test_unknown_records_do_not_perturb_known_kinds(self) -> None:
        """An unknown record changes nothing about the five known record types."""
        base = [_issue_record(id="s1", title="Original")]
        ours = [_issue_record(id="s1", updated_at="2026-01-02T00:00:00+00:00")]
        theirs = [_issue_record(id="s1", updated_at="2026-01-03T00:00:00+00:00")]

        without = merge_jsonl(base, ours, theirs)
        with_unknown = merge_jsonl(base, [*ours, _unknown_record()], theirs)

        assert [r for r in with_unknown if r.get("record_type") == "issue"] == [
            r for r in without if r.get("record_type") == "issue"
        ]

    def test_unknown_record_survives_the_merge_driver_command(
        self, tmp_path: Path
    ) -> None:
        """End-to-end: the driver writes the unknown record back to the ours file.

        The unit tests above prove the record is in the returned list; only
        this one proves it is still in the file the caller overwrote.
        """
        from typer.testing import CliRunner

        from dogcat.cli import app

        base = tmp_path / "base.jsonl"
        ours = tmp_path / "ours.jsonl"
        theirs = tmp_path / "theirs.jsonl"

        base.write_text("")
        ours.write_text(
            '{"record_type":"issue","namespace":"t","id":"a","title":"A",'
            '"status":"open","priority":2,"issue_type":"task",'
            '"updated_at":"2026-01-01T00:00:00+00:00"}\n'
        )
        theirs.write_text(
            '{"record_type":"issue","namespace":"t","id":"b","title":"B",'
            '"status":"open","priority":2,"issue_type":"task",'
            '"updated_at":"2026-01-01T00:00:00+00:00"}\n'
            '{"record_type":"attachment","id":"u1","payload":"from the future"}\n'
        )

        runner = CliRunner()
        result = runner.invoke(
            app, ["git", "merge-driver", str(base), str(ours), str(theirs)]
        )
        assert result.exit_code == 0

        merged = [
            orjson.loads(ln) for ln in ours.read_text().splitlines() if ln.strip()
        ]
        assert {r["id"] for r in merged} == {"a", "b", "u1"}
        assert _unknowns(merged) == [
            {"record_type": "attachment", "id": "u1", "payload": "from the future"}
        ]

    def test_unknown_record_survives_a_real_git_merge(self, git_repo: GitRepo) -> None:
        """Through git: an unknown record is still in the file after a driver-run merge.

        The record is appended to the JSONL directly because no dcat command writes a
        record type dcat does not recognize — that is the scenario. This is a temp-store
        fixture, not the repo's own .dogcats/.
        """
        repo = git_repo
        _install_merge_driver(repo)

        s = repo.storage()
        s.create(Issue(id="seed", namespace="test", title="Seed"))
        repo.commit_all("Seed issue")

        # Branch A: a newer dcat appends a record type this dcat cannot parse.
        repo.create_branch("branch-a")
        with repo.storage_path.open("a") as fh:
            fh.write('{"record_type":"attachment","id":"u1","payload":"future"}\n')
        repo.commit_all("Record from a newer dcat on branch-a")

        # Branch B: ordinary work on the same file.
        repo.switch_branch("main")
        repo.create_branch("branch-b")
        s = repo.storage()
        s.create(Issue(id="b1", namespace="test", title="Issue B1"))
        repo.commit_all("Add issue on branch-b")

        repo.switch_branch("main")
        assert repo.merge("branch-a").returncode == 0
        result_b = repo.merge("branch-b")
        assert result_b.returncode == 0, f"Merge failed: {result_b.stdout}"

        assert _all_valid_json(repo)
        merged = [orjson.loads(ln) for ln in repo.read_jsonl_lines()]
        assert _unknowns(merged) == [
            {"record_type": "attachment", "id": "u1", "payload": "future"}
        ]
        # The known record types still load out of the same file.
        storage = JSONLStorage(str(repo.storage_path))
        assert {i.full_id for i in storage.list()} == {"test-seed", "test-b1"}

    def test_unknown_record_survives_merge_then_local_write(
        self, git_repo: GitRepo
    ) -> None:
        """The whole scenario: merge a newer branch, then keep working.

        Surviving the merge is not enough. The next local write used to
        delete the record — the load routed it to the issue parser, flagged
        the store for compaction, and ``_append`` opened with a full rewrite
        that emitted only the record types this dcat models (dogcat-68ij).
        """
        repo = git_repo
        _install_merge_driver(repo)

        s = repo.storage()
        s.create(Issue(id="seed", namespace="test", title="Seed"))
        repo.commit_all("Seed issue")

        repo.create_branch("branch-a")
        with repo.storage_path.open("a") as fh:
            fh.write('{"record_type":"attachment","id":"u1","payload":"future"}\n')
        repo.commit_all("Record from a newer dcat on branch-a")

        repo.switch_branch("main")
        repo.create_branch("branch-b")
        s = repo.storage()
        s.create(Issue(id="b1", namespace="test", title="Issue B1"))
        repo.commit_all("Add issue on branch-b")

        repo.switch_branch("main")
        assert repo.merge("branch-a").returncode == 0
        assert repo.merge("branch-b").returncode == 0

        # Ordinary work after the merge: create, update, close.
        s = repo.storage()
        s.create(Issue(id="c1", namespace="test", title="Issue C1"))
        s.update("test-c1", {"title": "Issue C1 renamed"})
        s.close("test-seed")
        # And a full compaction rewrite on top.
        s._save()

        merged = [orjson.loads(ln) for ln in repo.read_jsonl_lines()]
        assert _unknowns(merged) == [
            {"record_type": "attachment", "id": "u1", "payload": "future"}
        ]
        storage = JSONLStorage(str(repo.storage_path))
        assert storage.get("test-c1") is not None
        assert storage._bad_lines == []


def _link_record(**kwargs: Any) -> dict[str, Any]:
    """Build a minimal link record dict."""
    defaults: dict[str, Any] = {
        "record_type": "link",
        "from_id": "test-a",
        "to_id": "test-b",
        "link_type": "relates_to",
    }
    defaults.update(kwargs)
    return defaults


def _kind(records: list[dict[str, Any]], record_type: str) -> list[dict[str, Any]]:
    """Filter merged output down to one record type, preserving order."""
    return [r for r in records if r.get("record_type") == record_type]


# Runs in a fresh interpreter so PYTHONHASHSEED actually takes effect: string
# hashing is randomized per process, so an in-process loop would reuse one seed
# and see a stable order even from the unsorted key union (dogcat-4ol3).
_ORDER_PROBE = """
import orjson, sys
from dogcat.merge_driver import merge_jsonl

def dep(issue_id, depends_on_id):
    return {
        "record_type": "dependency",
        "issue_id": issue_id,
        "depends_on_id": depends_on_id,
        "type": "blocks",
    }

keys = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel"]
base = [dep(f"test-{k}", "test-target") for k in keys[:4]]
ours = [dep(f"test-{k}", "test-target") for k in keys[:6]]
theirs = [dep(f"test-{k}", "test-target") for k in keys[2:]]
merged = merge_jsonl(base, ours, theirs)
sys.stdout.buffer.write(orjson.dumps(merged))
"""


class TestDependencyLinkConvergence:
    """Deps and links merge to the same bytes regardless of side or process.

    Both halves were false until dogcat-4ol3: the key union was an unsorted
    ``set`` union, and a key present on both sides resolved to ``theirs``.
    """

    def test_dep_output_order_is_stable_across_processes(self) -> None:
        """Byte-identical output under three different hash seeds."""
        outputs: list[bytes] = []
        for seed in ("1", "2", "3"):
            proc = subprocess.run(
                [sys.executable, "-c", _ORDER_PROBE],
                capture_output=True,
                check=True,
                env={**os.environ, "PYTHONHASHSEED": seed},
            )
            outputs.append(proc.stdout)

        assert len(outputs[0]) > 0
        assert outputs[0] == outputs[1] == outputs[2]

    def test_dep_output_order_matches_sorted_identity_tuples(self) -> None:
        """The stable order is the sorted key order, not an arbitrary one."""
        names = ["golf", "alpha", "echo", "bravo", "delta"]
        ours = [_dep_record(issue_id=f"test-{n}") for n in names]

        deps = _kind(merge_jsonl([], ours, []), "dependency")

        assert [d["issue_id"] for d in deps] == sorted(f"test-{n}" for n in names)

    def test_deps_converge_across_argument_order(self) -> None:
        """merge(base, ours, theirs) == merge(base, theirs, ours) for deps."""
        base = [_dep_record(issue_id="test-shared")]
        ours = [
            _dep_record(issue_id="test-shared"),
            _dep_record(issue_id="test-ours-only"),
        ]
        theirs = [
            _dep_record(issue_id="test-shared"),
            _dep_record(issue_id="test-theirs-only"),
        ]

        forward = _kind(merge_jsonl(base, ours, theirs), "dependency")
        backward = _kind(merge_jsonl(base, theirs, ours), "dependency")

        assert forward == backward
        assert {d["issue_id"] for d in forward} == {
            "test-shared",
            "test-ours-only",
            "test-theirs-only",
        }

    def test_links_converge_across_argument_order(self) -> None:
        """merge(base, ours, theirs) == merge(base, theirs, ours) for links."""
        base = [_link_record(from_id="test-shared")]
        ours = [_link_record(from_id="test-shared"), _link_record(from_id="test-ours")]
        theirs = [
            _link_record(from_id="test-shared"),
            _link_record(from_id="test-theirs"),
        ]

        forward = _kind(merge_jsonl(base, ours, theirs), "link")
        backward = _kind(merge_jsonl(base, theirs, ours), "link")

        assert forward == backward
        assert {ln["from_id"] for ln in forward} == {
            "test-shared",
            "test-ours",
            "test-theirs",
        }

    def test_dep_added_on_both_sides_keeps_the_same_record_either_way(self) -> None:
        """Two branches running the same ``dcat dep add`` keep one set of events.

        The records differ only in ``created_at``/``created_by``, which is what
        made resolving to ``theirs`` invisible in the graph and still divergent
        on disk.
        """
        alice = _dep_record(created_by="alice@example.com", created_at="2026-01-01")
        bob = _dep_record(created_by="bob@example.com", created_at="2026-01-02")

        forward = _kind(merge_jsonl([], [alice], [bob]), "dependency")
        backward = _kind(merge_jsonl([], [bob], [alice]), "dependency")

        assert len(forward) == 1
        assert forward == backward

    def test_link_added_on_both_sides_keeps_the_same_record_either_way(self) -> None:
        """Same content tie-break for links."""
        alice = _link_record(created_by="alice@example.com", created_at="2026-01-01")
        bob = _link_record(created_by="bob@example.com", created_at="2026-01-02")

        forward = _kind(merge_jsonl([], [alice], [bob]), "link")
        backward = _kind(merge_jsonl([], [bob], [alice]), "link")

        assert len(forward) == 1
        assert forward == backward

    def test_deletion_is_kept_over_no_change_both_directions(self) -> None:
        """Sorting and the tie-break leave the three-way deletion rule alone."""
        kept = _dep_record(issue_id="test-kept")
        dropped = _dep_record(issue_id="test-dropped")
        base = [kept, dropped]
        ours = [kept]
        theirs = [kept, dropped]

        forward = _kind(merge_jsonl(base, ours, theirs), "dependency")
        backward = _kind(merge_jsonl(base, theirs, ours), "dependency")

        assert [d["issue_id"] for d in forward] == ["test-kept"]
        assert forward == backward

    def test_unknown_records_still_survive_a_dep_merge(self) -> None:
        """The dogcat-68ij guarantee is untouched by the dep/link changes."""
        base = [_dep_record()]
        ours = [_dep_record(), _unknown_record(id="u1")]
        theirs = [_dep_record(), _unknown_record(id="u2")]

        merged = merge_jsonl(base, ours, theirs)

        assert {r["id"] for r in _unknowns(merged)} == {"u1", "u2"}


class TestTieBreakMemo:
    """The per-call tie-break cache is keyed by ``id(record)``.

    ``merge_jsonl`` is called both ways: ``dcat git merge-driver`` parses three files
    into three sets of distinct dicts, while ``git_rebase`` and the storage tests pass
    the same list object as more than one argument, so one dict can be in ours *and*
    theirs. An identity-keyed cache is only correct if those two shapes resolve the same
    way (dogcat-1sbd).
    """

    def test_aliased_records_merge_like_equal_copies(self) -> None:
        """One shared dict on both sides gives the same output as two copies."""
        shared_issue = _issue_record(id="a1")
        shared_dep = _dep_record()
        shared_unknown = _unknown_record(id="u1")
        aliased = merge_jsonl(
            [shared_dep],
            [shared_issue, shared_dep, shared_unknown],
            [shared_issue, shared_dep, shared_unknown],
        )
        copied = merge_jsonl(
            [_dep_record()],
            [_issue_record(id="a1"), _dep_record(), _unknown_record(id="u1")],
            [_issue_record(id="a1"), _dep_record(), _unknown_record(id="u1")],
        )

        assert aliased == copied

    def test_cached_key_matches_the_uncached_one(self) -> None:
        """The cache returns exactly what ``_tie_break_key`` would compute."""
        cache = _TieBreakCache()
        first = _issue_record(id="a1", title="Same")
        second = _issue_record(id="a1", title="Same")

        assert cache(first) == _tie_break_key(first)
        assert cache(first) == cache(second)
        assert cache(second) == _tie_break_key(second)


def _two_branches_into_a_cycle() -> tuple[
    list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]
]:
    """Build base, ours and theirs where each side makes one valid parent change.

    Ours moves A under B, theirs moves B under A. Neither branch contains a cycle on its
    own, and ``dcat update`` accepts both.
    """
    early = "2026-01-01T00:00:00+00:00"
    base = [
        _issue_record(id="a", title="A", updated_at=early),
        _issue_record(id="b", title="B", updated_at=early),
    ]
    ours = [
        _issue_record(
            id="a", title="A", parent="test-b", updated_at="2026-01-02T00:00:00+00:00"
        ),
        base[1],
    ]
    theirs = [
        base[0],
        _issue_record(
            id="b", title="B", parent="test-a", updated_at="2026-01-03T00:00:00+00:00"
        ),
    ]
    return base, ours, theirs


def _cycle_already_in_ours() -> tuple[
    list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]
]:
    """Build a merge where the cycle was already in ours, and theirs adds an issue."""
    _, ours, theirs = _two_branches_into_a_cycle()
    looped = [ours[0], theirs[1]]
    newcomer = _issue_record(id="c", title="C")
    return looped, looped, [*looped, newcomer]


class TestParentCycleFromMerge:
    """Two valid parent changes merge into a cycle, and the callers report it.

    The merger keeps both changes; picking one would drop an edit nobody
    asked to lose. (dogcat-3v2f)
    """

    def test_two_valid_branches_merge_into_a_cycle(self) -> None:
        """Neither side contains a cycle, the merged result does, both edits kept."""
        base, ours, theirs = _two_branches_into_a_cycle()

        merged = merge_jsonl(base, ours, theirs)

        assert find_parent_cycles_in_records(ours) == []
        assert find_parent_cycles_in_records(theirs) == []
        (loop,) = find_new_parent_cycles(merged, ours, theirs)
        assert sorted(loop) == ["test-a", "test-b"]
        parents = {r["id"]: r.get("parent") for r in merged}
        assert parents == {"a": "test-b", "b": "test-a"}

    def test_cycle_one_side_already_had_is_not_new(self) -> None:
        """A cycle that was already in ours is in the result, but is not new."""
        base, ours, theirs = _cycle_already_in_ours()

        merged = merge_jsonl(base, ours, theirs)

        assert len(find_parent_cycles_in_records(merged)) == 1
        assert find_new_parent_cycles(merged, ours, theirs) == []
        assert find_new_parent_cycles(merged, theirs, ours) == []

    def test_last_record_for_an_id_decides_a_sides_parent(self) -> None:
        """A side is a log: a later record that clears the parent ends the cycle."""
        _, ours, theirs = _two_branches_into_a_cycle()
        looped = [ours[0], theirs[1]]
        cleared = _issue_record(id="a", title="A", parent=None)

        assert len(find_parent_cycles_in_records(looped)) == 1
        assert find_parent_cycles_in_records([*looped, cleared]) == []

    def test_same_issues_in_a_reversed_cycle_is_new(self) -> None:
        """A cycle is its links, not its members: reversed, it is another cycle."""

        def side(*links: tuple[str, str]) -> list[dict[str, Any]]:
            return [_issue_record(id=c, parent=f"test-{par}") for c, par in links]

        ours = side(("a", "b"), ("b", "c"), ("c", "a"))
        merged = side(("a", "c"), ("c", "b"), ("b", "a"))

        assert len(find_new_parent_cycles(merged, ours, [])) == 1
        assert find_new_parent_cycles(ours, ours, []) == []

    def test_no_cycle_in_an_ordinary_merge(self) -> None:
        """A parent chain and a parent outside the records are not cycles."""
        records = [
            _issue_record(id="top"),
            _issue_record(id="mid", parent="test-top"),
            _issue_record(id="orphan", parent="test-gone"),
        ]

        assert find_parent_cycles_in_records(records) == []

    def test_only_issue_records_are_read(self) -> None:
        """Other record types are skipped, and a non-string parent is no parent."""
        records: list[dict[str, Any]] = [
            _issue_record(id="a", parent=["test-a"]),
            {"record_type": "event", "issue_id": "test-a", "parent": "test-a"},
            {"record_type": "from_a_newer_dcat", "id": "a", "parent": "test-a"},
        ]

        assert find_parent_cycles_in_records(records) == []

    def test_unknown_kind_is_not_warned_about_twice(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The cycle check adds no second unknown-record-type warning to a merge."""
        records = [{"record_type": "from_a_newer_dcat", "id": "a"}]

        with caplog.at_level(logging.WARNING):
            find_parent_cycles_in_records(records)

        assert caplog.messages == []

    def test_description_names_the_cycle_and_the_fix(self) -> None:
        """The rendered line closes the cycle and gives a runnable command."""
        text = describe_parent_cycle(["test-a", "test-b"])

        assert "test-a -> test-b -> test-a" in text
        assert 'dcat update test-a --parent ""' in text

    def _write_sides(self, tmp_path: Path, *, loop: str) -> tuple[Path, Path, Path]:
        base_records, ours_records, theirs_records = _two_branches_into_a_cycle()
        if loop == "none":
            theirs_records = base_records
        elif loop == "already on ours":
            base_records, ours_records, theirs_records = _cycle_already_in_ours()
        paths = (
            tmp_path / "base.jsonl",
            tmp_path / "ours.jsonl",
            tmp_path / "theirs.jsonl",
        )
        for path, records in zip(
            paths, (base_records, ours_records, theirs_records), strict=True
        ):
            path.write_bytes(b"".join(orjson.dumps(r) + b"\n" for r in records))
        return paths

    def test_merge_driver_warns_and_still_exits_zero(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The driver writes the merge as it resolved and names the cycle."""
        from typer.testing import CliRunner

        from dogcat.cli import app

        base, ours, theirs = self._write_sides(tmp_path, loop="new")

        with caplog.at_level(logging.WARNING, logger="dogcat.merge_driver"):
            result = CliRunner().invoke(
                app, ["git", "merge-driver", str(base), str(ours), str(theirs)]
            )

        assert result.exit_code == 0
        written = [orjson.loads(ln) for ln in ours.read_bytes().splitlines() if ln]
        assert {r["id"]: r.get("parent") for r in written} == {
            "a": "test-b",
            "b": "test-a",
        }
        (warning,) = [m for m in caplog.messages if "parent cycle" in m]
        assert "test-a" in warning
        assert "test-b" in warning
        assert "--parent" in warning

    def test_merge_driver_logs_no_warning_without_a_cycle(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """An ordinary parent change merges with no warning."""
        from typer.testing import CliRunner

        from dogcat.cli import app

        base, ours, theirs = self._write_sides(tmp_path, loop="none")

        with caplog.at_level(logging.WARNING, logger="dogcat.merge_driver"):
            result = CliRunner().invoke(
                app, ["git", "merge-driver", str(base), str(ours), str(theirs)]
            )

        assert result.exit_code == 0
        assert caplog.messages == []

    def test_merge_driver_logs_no_warning_about_a_cycle_it_did_not_make(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A cycle that was already in ours is merged without a warning."""
        from typer.testing import CliRunner

        from dogcat.cli import app

        base, ours, theirs = self._write_sides(tmp_path, loop="already on ours")

        with caplog.at_level(logging.WARNING, logger="dogcat.merge_driver"):
            result = CliRunner().invoke(
                app, ["git", "merge-driver", str(base), str(ours), str(theirs)]
            )

        assert result.exit_code == 0
        written = [orjson.loads(ln) for ln in ours.read_bytes().splitlines() if ln]
        assert len(find_parent_cycles_in_records(written)) == 1
        assert caplog.messages == []
