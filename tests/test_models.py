"""Tests for Dogcat models."""

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any, ClassVar

import pytest

from dogcat.models import (
    Comment,
    Dependency,
    DependencyType,
    Issue,
    IssueType,
    Status,
    classify_record,
    dict_to_issue,
    issue_to_dict,
    sanitize_for_terminal,
    validate_issue,
    validate_issue_type,
    validate_priority,
    validate_status,
)
from dogcat.models_serde import precheck_issue_record


class TestStatusEnum:
    """Test Status enumeration."""

    def test_all_status_values_valid(self) -> None:
        """Test that all Status values are valid strings."""
        expected_values = {
            "draft",
            "open",
            "in_progress",
            "in_review",
            "blocked",
            "deferred",
            "closed",
            "tombstone",
            "unknown",  # forward-compat sentinel
        }
        actual_values = {status.value for status in Status}
        assert actual_values == expected_values

    def test_status_string_enum(self) -> None:
        """Test that Status is a string enum."""
        assert isinstance(Status.OPEN, str)
        assert Status.OPEN == "open"


class TestIssueTypeEnum:
    """Test IssueType enumeration."""

    def test_all_issue_type_values_valid(self) -> None:
        """Test that all IssueType values are valid."""
        expected_values = {
            "task",
            "bug",
            "feature",
            "story",
            "chore",
            "epic",
            "question",
            "unknown",  # forward-compat sentinel
        }
        actual_values = {issue_type.value for issue_type in IssueType}
        assert actual_values == expected_values

    def test_issue_type_string_enum(self) -> None:
        """Test that IssueType is a string enum."""
        assert isinstance(IssueType.TASK, str)
        assert IssueType.TASK == "task"


class TestDependencyTypeEnum:
    """Test DependencyType enumeration."""

    def test_all_dependency_type_values_valid(self) -> None:
        """Test that all DependencyType values are valid."""
        expected_values = {"blocks", "parent-child", "related", "unknown"}
        actual_values = {dep_type.value for dep_type in DependencyType}
        assert actual_values == expected_values


class TestForwardCompatEnumCoercion:
    """A future enum value loads as UNKNOWN with a warning, not a crash."""

    def test_unknown_status_coerces_to_unknown(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Unknown ``status`` becomes Status.UNKNOWN with a warning."""
        import logging

        from dogcat.models import dict_to_issue

        record = {
            "id": "x",
            "title": "X",
            "status": "snoozed",  # hypothetical future value
            "issue_type": "task",
            "created_at": "2026-04-25T12:00:00+00:00",
            "updated_at": "2026-04-25T12:00:00+00:00",
        }
        with caplog.at_level(logging.WARNING, logger="dogcat.models"):
            issue = dict_to_issue(record)
        assert issue.status == Status.UNKNOWN
        assert any("Unknown status" in m for m in caplog.messages)

    def test_unknown_issue_type_coerces_to_unknown(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Unknown ``issue_type`` becomes IssueType.UNKNOWN with a warning."""
        import logging

        from dogcat.models import dict_to_issue

        record = {
            "id": "x",
            "title": "X",
            "status": "open",
            "issue_type": "checkpoint",  # hypothetical future value
            "created_at": "2026-04-25T12:00:00+00:00",
            "updated_at": "2026-04-25T12:00:00+00:00",
        }
        with caplog.at_level(logging.WARNING, logger="dogcat.models"):
            issue = dict_to_issue(record)
        assert issue.issue_type == IssueType.UNKNOWN
        assert any("Unknown issue_type" in m for m in caplog.messages)

    def test_unknown_dependency_type_coerces_to_unknown(
        self, caplog: pytest.LogCaptureFixture, tmp_path: object
    ) -> None:
        """Unknown DependencyType in dependency record loads as UNKNOWN."""
        import logging
        from pathlib import Path

        import orjson

        from dogcat.models import issue_to_dict
        from dogcat.storage import JSONLStorage

        dogcats = Path(str(tmp_path)) / ".dogcats"
        dogcats.mkdir()
        issues_path = dogcats / "issues.jsonl"

        a = orjson.dumps(issue_to_dict(Issue(id="a", title="A"))).decode()
        b = orjson.dumps(issue_to_dict(Issue(id="b", title="B"))).decode()
        dep = orjson.dumps(
            {
                "record_type": "dependency",
                "issue_id": "a",
                "depends_on_id": "b",
                "type": "tracks",  # hypothetical future value
                "created_at": "2026-04-25T12:00:00+00:00",
            }
        ).decode()
        issues_path.write_text(f"{a}\n{b}\n{dep}\n")

        with caplog.at_level(logging.WARNING, logger="dogcat.models"):
            s = JSONLStorage(str(issues_path))
        assert len(s.list()) == 2
        assert any("Unknown dependency.type" in m for m in caplog.messages)
        assert s.all_dependencies[0].dep_type == DependencyType.UNKNOWN

    def test_unknown_proposal_status_coerces_to_unknown(
        self, caplog: pytest.LogCaptureFixture, tmp_path: object
    ) -> None:
        """Unknown ProposalStatus loads as ProposalStatus.UNKNOWN."""
        import logging
        from pathlib import Path

        from dogcat.inbox import InboxStorage
        from dogcat.models import ProposalStatus

        dogcats = Path(str(tmp_path)) / ".dogcats"
        dogcats.mkdir()
        inbox_path = dogcats / "inbox.jsonl"

        good = (
            '{"record_type": "proposal", "id": "aaaa", "namespace": "test", '
            '"title": "ok", "created_at": "2026-04-25T12:00:00+00:00", '
            '"updated_at": "2026-04-25T12:00:00+00:00", "status": "open"}'
        )
        future = (
            '{"record_type": "proposal", "id": "bbbb", "namespace": "test", '
            '"title": "future", "created_at": "2026-04-25T12:00:01+00:00", '
            '"updated_at": "2026-04-25T12:00:01+00:00", "status": "snoozed"}'
        )
        inbox_path.write_text(f"{good}\n{future}\n")

        with caplog.at_level(logging.WARNING, logger="dogcat.models"):
            s = InboxStorage(dogcats_dir=str(dogcats))
        statuses = {p.id: p.status for p in s.list()}
        assert statuses["bbbb"] == ProposalStatus.UNKNOWN
        assert any("Unknown status" in m for m in caplog.messages)

    def test_rest_of_file_loads_after_future_value(self, tmp_path: object) -> None:
        """A record with a future enum value does not block subsequent records."""
        from pathlib import Path

        import orjson

        from dogcat.models import issue_to_dict
        from dogcat.storage import JSONLStorage

        dogcats = Path(str(tmp_path)) / ".dogcats"
        dogcats.mkdir()
        issues_path = dogcats / "issues.jsonl"

        future_record = orjson.dumps(
            {
                "record_type": "issue",
                "id": "future",
                "title": "Future",
                "status": "snoozed",
                "issue_type": "task",
                "created_at": "2026-04-25T12:00:00+00:00",
                "updated_at": "2026-04-25T12:00:00+00:00",
            }
        ).decode()
        normal = orjson.dumps(issue_to_dict(Issue(id="ok", title="OK"))).decode()
        issues_path.write_text(f"{future_record}\n{normal}\n")

        s = JSONLStorage(str(issues_path))
        ids = sorted(i.id for i in s.list())
        assert ids == ["future", "ok"]
        assert s.get("future").status == Status.UNKNOWN  # type: ignore[union-attr]


def _future_issue_record(**overrides: Any) -> dict[str, Any]:
    """Build an issue record with enum values a newer dcat might write."""
    record: dict[str, Any] = {
        "record_type": "issue",
        "namespace": "t",
        "id": "fut",
        "title": "Future",
        "status": "paused",
        "issue_type": "checkpoint",
        "priority": 2,
        "created_at": "2026-04-25T12:00:00+00:00",
        "updated_at": "2026-04-25T12:00:00+00:00",
    }
    record.update(overrides)
    return record


def _last_record(path: Any, record_type: str) -> dict[str, Any]:
    import orjson

    lines = [orjson.loads(line) for line in path.read_bytes().splitlines() if line]
    return [r for r in lines if r.get("record_type") == record_type][-1]


class TestUnknownEnumRoundTrip:
    """An unrecognised enum value is read as UNKNOWN but written back verbatim.

    dogcat-60zr: an older dcat must not replace a newer dcat's value with
    ``"unknown"`` when it rewrites the record.
    """

    def test_dict_round_trip_keeps_raw_values(self) -> None:
        """status, issue_type and original_type all survive dict->Issue->dict."""
        record = _future_issue_record(original_type="checkpoint")
        issue = dict_to_issue(record)
        assert issue.status == Status.UNKNOWN
        assert issue.issue_type == IssueType.UNKNOWN
        assert issue.original_type == IssueType.UNKNOWN
        out = issue_to_dict(issue)
        assert out["status"] == "paused"
        assert out["issue_type"] == "checkpoint"
        assert out["original_type"] == "checkpoint"

    def test_known_values_record_nothing(self) -> None:
        """A record with only known values has no raw values."""
        issue = dict_to_issue(_future_issue_record(status="open", issue_type="bug"))
        assert issue.unknown_values == {}
        assert issue_to_dict(issue)["status"] == "open"

    def test_literal_unknown_is_not_stored(self) -> None:
        """The sentinel's own value round-trips without a raw entry."""
        issue = dict_to_issue(_future_issue_record(status="unknown", issue_type="task"))
        assert issue.unknown_values == {}
        assert issue_to_dict(issue)["status"] == "unknown"

    def test_setting_a_known_value_replaces_the_raw_one(self) -> None:
        """Once a command sets a known status, the raw value is not written."""
        issue = dict_to_issue(_future_issue_record())
        issue.status = Status.OPEN
        assert issue_to_dict(issue)["status"] == "open"
        assert issue_to_dict(issue)["issue_type"] == "checkpoint"

    def test_display_and_filters_still_receive_unknown(self) -> None:
        """Display uses the UNKNOWN symbol and filters receive ``unknown``."""
        from dogcat.models import _UNKNOWN_STATUS_EMOJI

        issue = dict_to_issue(_future_issue_record())
        assert issue.get_status_emoji() == _UNKNOWN_STATUS_EMOJI
        assert issue.status.value == "unknown"
        assert issue.issue_type.value == "unknown"

    def test_update_of_another_field_keeps_raw_status(self, tmp_path: Any) -> None:
        """``storage.update`` of the title writes the raw status back."""
        import orjson

        from dogcat.storage import JSONLStorage

        path = tmp_path / "issues.jsonl"
        path.write_bytes(orjson.dumps(_future_issue_record()) + b"\n")
        s = JSONLStorage(str(path))
        s.update("t-fut", {"title": "Renamed"})

        last = _last_record(path, "issue")
        assert last["title"] == "Renamed"
        assert last["status"] == "paused"
        assert last["issue_type"] == "checkpoint"

        reloaded = JSONLStorage(str(path)).get("t-fut")
        assert reloaded is not None
        assert reloaded.status == Status.UNKNOWN

    def test_compaction_keeps_raw_status(self, tmp_path: Any) -> None:
        """A full rewrite of the store writes the raw status back."""
        import orjson

        from dogcat.storage import JSONLStorage

        path = tmp_path / "issues.jsonl"
        path.write_bytes(orjson.dumps(_future_issue_record()) + b"\n")
        s = JSONLStorage(str(path))
        s._save()  # pyright: ignore[reportPrivateUsage]

        last = _last_record(path, "issue")
        assert last["status"] == "paused"
        assert last["issue_type"] == "checkpoint"

    def test_unknown_dependency_type_survives_rewrite(self, tmp_path: Any) -> None:
        """Compaction writes an unknown dependency type back unchanged."""
        import orjson

        from dogcat.storage import JSONLStorage

        path = tmp_path / "issues.jsonl"
        a = _future_issue_record(id="a", status="open", issue_type="task")
        b = _future_issue_record(id="b", status="open", issue_type="task")
        dep = {
            "record_type": "dependency",
            "issue_id": "t-a",
            "depends_on_id": "t-b",
            "type": "tracks",
            "created_at": "2026-04-25T12:00:00+00:00",
        }
        path.write_bytes(b"\n".join(orjson.dumps(r) for r in (a, b, dep)) + b"\n")
        s = JSONLStorage(str(path))
        assert s.all_dependencies[0].dep_type == DependencyType.UNKNOWN
        assert s.all_dependencies[0].to_export_dict()["type"] == "tracks"
        s._save()  # pyright: ignore[reportPrivateUsage]

        assert _last_record(path, "dependency")["type"] == "tracks"
        reloaded = JSONLStorage(str(path))
        assert len(reloaded.all_dependencies) == 1

    def test_unknown_proposal_status_survives_rewrite(self, tmp_path: Any) -> None:
        """An inbox rewrite writes an unknown proposal status back unchanged."""
        import orjson

        from dogcat.inbox import InboxStorage
        from dogcat.models import ProposalStatus

        dogcats = tmp_path / ".dogcats"
        dogcats.mkdir()
        record = {
            "record_type": "proposal",
            "namespace": "t",
            "id": "pp",
            "title": "Future",
            "status": "snoozed",
            "created_at": "2026-04-25T12:00:00+00:00",
            "updated_at": "2026-04-25T12:00:00+00:00",
        }
        path = dogcats / "inbox.jsonl"
        path.write_bytes(orjson.dumps(record) + b"\n")
        inbox = InboxStorage(dogcats_dir=str(dogcats))
        assert inbox.get("t-inbox-pp").status == ProposalStatus.UNKNOWN  # type: ignore[union-attr]
        inbox._save()  # pyright: ignore[reportPrivateUsage]

        assert _last_record(path, "proposal")["status"] == "snoozed"


class TestIssueMetadata:
    """Test the documented IssueMetadata TypedDict and ``is_manual_issue`` helper."""

    def test_is_manual_issue_true_for_manual_flag(self) -> None:
        """``manual=True`` marks an issue as manual."""
        from dogcat.models import is_manual_issue

        assert is_manual_issue({"manual": True})

    def test_is_manual_issue_true_for_no_agent_flag(self) -> None:
        """The legacy ``no_agent=True`` flag also counts as manual."""
        from dogcat.models import is_manual_issue

        assert is_manual_issue({"no_agent": True})

    def test_is_manual_issue_false_for_empty_or_other_keys(self) -> None:
        """Without manual/no_agent the issue is agent-workable."""
        from dogcat.models import is_manual_issue

        assert not is_manual_issue({})
        assert not is_manual_issue({"manual": False, "other": "x"})
        assert not is_manual_issue({"priority_override": 0})


class TestFilterSpec:
    """Test FilterSpec construction and ``from_dict`` validation."""

    def test_filter_spec_defaults_to_no_filtering(self) -> None:
        """A blank FilterSpec leaves every field None."""
        from dogcat.models import FilterSpec

        spec = FilterSpec()
        assert spec.status is None
        assert spec.priority is None
        assert spec.issue_type is None
        assert spec.label is None
        assert spec.owner is None

    def test_from_dict_translates_legacy_type_alias(self) -> None:
        """``{'type': ...}`` maps to the ``issue_type`` field."""
        from dogcat.models import FilterSpec

        spec = FilterSpec.from_dict({"type": "bug"})
        assert spec.issue_type == "bug"

    def test_from_dict_rejects_unknown_keys(self) -> None:
        """Misspelled or unknown filter keys raise at construction time."""
        from dogcat.models import FilterSpec

        with pytest.raises(ValueError, match="Unknown filter key"):
            FilterSpec.from_dict({"piority": 1})

    def test_storage_list_accepts_filter_spec(self, tmp_path: object) -> None:
        """``JSONLStorage.list(FilterSpec(...))`` filters identically."""
        from pathlib import Path

        from dogcat.models import FilterSpec, Issue, Status
        from dogcat.storage import JSONLStorage

        sp = Path(str(tmp_path)) / ".dogcats" / "issues.jsonl"
        s = JSONLStorage(str(sp), create_dir=True)
        s.create(Issue(id="o", title="open"))
        s.create(Issue(id="c", title="closed", status=Status.CLOSED))
        open_only = s.list(FilterSpec(status="open"))
        assert {i.id for i in open_only} == {"o"}


class TestUpdateRequest:
    """Test UpdateRequest dataclass behavior."""

    def test_unset_fields_excluded_from_to_dict(self) -> None:
        """Fields left unset don't appear in the resulting dict."""
        from dogcat.models import UpdateRequest

        req = UpdateRequest()
        req.title = "Hello"
        assert req.to_dict() == {"title": "Hello"}

    def test_explicit_none_is_kept_for_clearable_fields(self) -> None:
        """Setting parent/snoozed_until to None preserves the clear-intent."""
        from dogcat.models import UpdateRequest

        req = UpdateRequest()
        req.parent = None
        req.snoozed_until = None
        assert req.to_dict() == {"parent": None, "snoozed_until": None}

    def test_is_empty_when_no_fields_set(self) -> None:
        """``is_empty()`` returns True iff no field has been assigned."""
        from dogcat.models import UpdateRequest

        assert UpdateRequest().is_empty()

    def test_is_empty_false_after_assignment(self) -> None:
        """Once any field is assigned, ``is_empty()`` returns False."""
        from dogcat.models import UpdateRequest

        req = UpdateRequest()
        req.notes = "hi"
        assert not req.is_empty()

    def test_from_dict_builds_only_provided_fields(self) -> None:
        """``from_dict`` sets exactly the given keys and leaves the rest UNSET."""
        from dogcat.models import UpdateRequest

        req = UpdateRequest.from_dict({"title": "T", "priority": 1})
        assert req.to_dict() == {"title": "T", "priority": 1}

    def test_from_dict_preserves_explicit_none(self) -> None:
        """A None value survives the round-trip (clear-intent for parent)."""
        from dogcat.models import UpdateRequest

        req = UpdateRequest.from_dict({"parent": None})
        assert req.to_dict() == {"parent": None}

    def test_from_dict_rejects_unknown_field(self) -> None:
        """A typo'd/unknown field name raises ValueError at the boundary."""
        import pytest

        from dogcat.models import UpdateRequest

        with pytest.raises(ValueError, match=r"Unknown update field.*bogus"):
            UpdateRequest.from_dict({"title": "T", "bogus": 1})

    def test_from_dict_empty_is_empty(self) -> None:
        """An empty dict yields an empty request."""
        from dogcat.models import UpdateRequest

        assert UpdateRequest.from_dict({}).is_empty()


class TestLinkTypeEnum:
    """Test LinkType enumeration and ``link_type_value`` helper."""

    def test_known_link_types(self) -> None:
        """Built-in link types cover the documented set."""
        from dogcat.models import LinkType

        expected = {"relates_to", "duplicates", "blocks", "depends_on"}
        assert {lt.value for lt in LinkType} == expected

    def test_link_type_value_from_enum(self) -> None:
        """``link_type_value`` returns the string form of an enum member."""
        from dogcat.models import LinkType, link_type_value

        assert link_type_value(LinkType.RELATES_TO) == "relates_to"

    def test_link_type_value_from_string(self) -> None:
        """``link_type_value`` passes plain strings through (custom types)."""
        from dogcat.models import link_type_value

        assert link_type_value("custom_relation") == "custom_relation"

    def test_link_default_uses_enum(self) -> None:
        """``Link.link_type`` defaults to the ``RELATES_TO`` enum member."""
        from dogcat.models import Link, LinkType

        link = Link(from_id="a", to_id="b")
        assert link.link_type is LinkType.RELATES_TO


class TestCommentModel:
    """Test Comment dataclass."""

    def test_comment_creation(self) -> None:
        """Test creating a comment with required fields."""
        comment = Comment(
            id="comment-1",
            issue_id="issue-1",
            author="user@example.com",
            text="This is a comment",
        )
        assert comment.id == "comment-1"
        assert comment.issue_id == "issue-1"
        assert comment.author == "user@example.com"
        assert comment.text == "This is a comment"

    def test_comment_created_at_default(self) -> None:
        """Test that created_at is auto-set."""
        before = datetime.now(timezone.utc)
        comment = Comment(
            id="comment-1",
            issue_id="issue-1",
            author="user@example.com",
            text="Test",
        )
        after = datetime.now(timezone.utc)
        slack = timedelta(seconds=1)
        assert before - slack <= comment.created_at <= after + slack


class TestDependencyModel:
    """Test Dependency dataclass."""

    def test_dependency_creation(self) -> None:
        """Test creating a dependency."""
        dep = Dependency(
            issue_id="issue-1",
            depends_on_id="issue-2",
            dep_type=DependencyType.BLOCKS,
            created_by="user@example.com",
        )
        assert dep.issue_id == "issue-1"
        assert dep.depends_on_id == "issue-2"
        assert dep.dep_type == DependencyType.BLOCKS
        assert dep.created_by == "user@example.com"

    def test_dependency_created_at_default(self) -> None:
        """Test that created_at is auto-set."""
        before = datetime.now(timezone.utc)
        dep = Dependency(
            issue_id="issue-1",
            depends_on_id="issue-2",
            dep_type=DependencyType.PARENT_CHILD,
        )
        after = datetime.now(timezone.utc)
        slack = timedelta(seconds=1)
        assert before - slack <= dep.created_at <= after + slack


class TestIssueModel:
    """Test Issue dataclass."""

    def test_issue_creation_minimal(self) -> None:
        """Test creating an issue with only required fields."""
        issue = Issue(id="issue-1", title="Test issue")
        assert issue.id == "issue-1"
        assert issue.title == "Test issue"
        assert issue.status == Status.OPEN
        assert issue.priority == 2
        assert issue.issue_type == IssueType.TASK

    def test_issue_creation_full(self) -> None:
        """Test creating an issue with all fields."""
        issue = Issue(
            id="issue-1",
            title="Test issue",
            description="A detailed description",
            status=Status.IN_PROGRESS,
            priority=1,
            issue_type=IssueType.BUG,
            owner="user@example.com",
            parent="issue-0",
            labels=["bug", "urgent"],
            external_ref="https://example.com/project/issues/123",
            design="https://example.com/design",
            acceptance="Should display correctly on mobile",
            notes="Testing in progress",
            created_by="user@example.com",
            updated_by="agent@example.com",
        )
        assert issue.description == "A detailed description"
        assert issue.status == Status.IN_PROGRESS
        assert issue.priority == 1
        assert issue.issue_type == IssueType.BUG
        assert issue.owner == "user@example.com"
        assert issue.labels == ["bug", "urgent"]

    def test_issue_defaults(self) -> None:
        """Test that issue field defaults are correct."""
        issue = Issue(id="issue-1", title="Test")
        assert issue.status == Status.OPEN
        assert issue.priority == 2
        assert issue.issue_type == IssueType.TASK
        assert issue.labels == []
        assert issue.comments == []
        assert issue.owner is None
        assert issue.description is None

    def test_issue_datetime_auto_generated(self) -> None:
        """Test that created_at and updated_at are auto-generated."""
        before = datetime.now(timezone.utc)
        issue = Issue(id="issue-1", title="Test")
        after = datetime.now(timezone.utc)
        slack = timedelta(seconds=1)
        assert before - slack <= issue.created_at <= after + slack
        assert before - slack <= issue.updated_at <= after + slack

    def test_is_closed_method(self) -> None:
        """Test the is_closed() convenience method."""
        open_issue = Issue(id="issue-1", title="Test")
        assert not open_issue.is_closed()

        closed_issue = Issue(id="issue-2", title="Test", status=Status.CLOSED)
        assert closed_issue.is_closed()

    def test_is_tombstone_method(self) -> None:
        """Test the is_tombstone() convenience method."""
        normal_issue = Issue(id="issue-1", title="Test")
        assert not normal_issue.is_tombstone()

        tombstone_issue = Issue(id="issue-2", title="Test", status=Status.TOMBSTONE)
        assert tombstone_issue.is_tombstone()

    def test_is_duplicate_method(self) -> None:
        """Test the is_duplicate() convenience method."""
        original = Issue(id="issue-1", title="Test")
        assert not original.is_duplicate()

        duplicate = Issue(id="issue-2", title="Test", duplicate_of="issue-1")
        assert duplicate.is_duplicate()

    def test_get_status_emoji(self) -> None:
        """Test the get_status_emoji() method."""
        assert Issue(id="1", title="Test", status=Status.OPEN).get_status_emoji() == "●"
        assert (
            Issue(id="1", title="Test", status=Status.IN_PROGRESS).get_status_emoji()
            == "◐"
        )
        assert (
            Issue(id="1", title="Test", status=Status.CLOSED).get_status_emoji() == "✓"
        )


class TestValidation:
    """Test validation functions."""

    @pytest.mark.parametrize("priority", [0, 1, 2, 3, 4])
    def test_validate_priority_valid(self, priority: int) -> None:
        """Test that valid priorities don't raise."""
        validate_priority(priority)  # Should not raise

    @pytest.mark.parametrize("priority", [-1, 5, "high"])
    def test_validate_priority_invalid(self, priority: int) -> None:
        """Test that invalid priorities raise ValueError."""
        with pytest.raises(ValueError, match="Priority must be"):
            validate_priority(priority)  # type: ignore[arg-type]

    @pytest.mark.parametrize("priority", [True, False])
    def test_validate_priority_rejects_bool(self, priority: bool) -> None:
        """Bool is an int subclass — must be rejected explicitly (dogcat-65fm)."""
        with pytest.raises(ValueError, match="Priority must be"):
            validate_priority(priority)  # type: ignore[arg-type]

    @pytest.mark.parametrize("status", list(Status))
    def test_validate_status_valid(self, status: Status) -> None:
        """Test that valid status doesn't raise."""
        validate_status(status)  # Should not raise

    def test_validate_status_invalid(self) -> None:
        """Test that invalid status raises TypeError."""
        with pytest.raises(TypeError, match="Status must be"):
            validate_status("invalid")  # type: ignore[arg-type]

    def test_validate_issue_type_valid(self) -> None:
        """Test that valid issue type doesn't raise."""
        for issue_type in IssueType:
            validate_issue_type(issue_type)  # Should not raise

    def test_validate_issue_type_invalid(self) -> None:
        """Test that invalid issue type raises TypeError."""
        with pytest.raises(TypeError, match="IssueType must be"):
            validate_issue_type("invalid")  # type: ignore

    def test_validate_issue_valid(self) -> None:
        """Test that valid issue doesn't raise."""
        issue = Issue(id="issue-1", title="Valid issue")
        validate_issue(issue)  # Should not raise

    def test_validate_issue_missing_title(self) -> None:
        """Test that issue without title raises."""
        issue = Issue(id="issue-1", title="")
        with pytest.raises(ValueError, match="must have a non-empty title"):
            validate_issue(issue)

    def test_validate_issue_invalid_priority(self) -> None:
        """Test that issue with invalid priority raises."""
        issue = Issue(id="issue-1", title="Test", priority=10)
        with pytest.raises(ValueError, match="Priority must be"):
            validate_issue(issue)


class TestSerialization:
    """Test issue serialization and deserialization."""

    def test_issue_to_dict_minimal(self) -> None:
        """Test converting minimal issue to dict."""
        issue = Issue(id="issue-1", title="Test")
        data = issue_to_dict(issue)

        assert data["id"] == "issue-1"
        assert data["title"] == "Test"
        assert data["status"] == "open"
        assert data["priority"] == 2
        assert data["issue_type"] == "task"

    def test_issue_to_dict_datetime_serialization(self) -> None:
        """Test that datetimes are serialized to ISO format."""
        issue = Issue(id="issue-1", title="Test")
        data = issue_to_dict(issue)

        # Should be ISO format strings
        assert isinstance(data["created_at"], str)
        assert isinstance(data["updated_at"], str)
        assert "T" in data["created_at"]  # ISO format includes T

    def test_issue_to_dict_with_comments(self) -> None:
        """Test serializing issue with comments."""
        comment = Comment(
            id="comment-1",
            issue_id="issue-1",
            author="user@example.com",
            text="A comment",
        )
        issue = Issue(id="issue-1", title="Test", comments=[comment])
        data = issue_to_dict(issue)

        assert len(data["comments"]) == 1
        assert data["comments"][0]["id"] == "comment-1"
        assert data["comments"][0]["text"] == "A comment"

    def test_dict_to_issue_minimal(self) -> None:
        """Test converting minimal dict to issue."""
        # Test new format with separate namespace
        data = {
            "namespace": "test",
            "id": "abc1",
            "title": "Test",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        issue = dict_to_issue(data)

        assert issue.id == "abc1"
        assert issue.namespace == "test"
        assert issue.full_id == "test-abc1"
        assert issue.title == "Test"
        assert issue.status == Status.OPEN

    def test_dict_to_issue_old_format_migration(self) -> None:
        """Test migrating old format (combined id) to new format (namespace + id)."""
        data = {
            "id": "dc-xyz9",  # Old format: namespace-id combined
            "title": "Test",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        issue = dict_to_issue(data)

        # Should split into namespace and id
        assert issue.namespace == "dc"
        assert issue.id == "xyz9"
        assert issue.full_id == "dc-xyz9"
        assert issue.title == "Test"

    def test_dict_to_issue_with_datetimes(self) -> None:
        """Test that ISO datetime strings are deserialized correctly."""
        now = datetime.now(timezone.utc)
        data = {
            "namespace": "issue",
            "id": "1",
            "title": "Test",
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }
        issue = dict_to_issue(data)

        assert isinstance(issue.created_at, datetime)
        assert issue.created_at.isoformat() == now.isoformat()

    def test_dict_to_issue_with_comments(self) -> None:
        """Test deserializing issue with comments."""
        now = datetime.now(timezone.utc)
        data = {
            "id": "issue-1",
            "title": "Test",
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
            "comments": [
                {
                    "id": "comment-1",
                    "issue_id": "issue-1",
                    "author": "user@example.com",
                    "text": "A comment",
                    "created_at": now.isoformat(),
                },
            ],
        }
        issue = dict_to_issue(data)

        assert len(issue.comments) == 1
        assert issue.comments[0].id == "comment-1"
        assert issue.comments[0].text == "A comment"

    def test_roundtrip_serialization(self) -> None:
        """Test that issue survives roundtrip serialization."""
        original = Issue(
            id="issue-1",
            title="Test Issue",
            description="A detailed description",
            status=Status.IN_PROGRESS,
            priority=1,
            issue_type=IssueType.BUG,
            owner="user@example.com",
            labels=["urgent", "bug"],
            acceptance="Should work on mobile",
            updated_by="agent@example.com",
        )

        # Roundtrip
        data = issue_to_dict(original)
        restored = dict_to_issue(data)

        assert restored.id == original.id
        assert restored.title == original.title
        assert restored.description == original.description
        assert restored.status == original.status
        assert restored.priority == original.priority
        assert restored.issue_type == original.issue_type
        assert restored.owner == original.owner
        assert restored.labels == original.labels
        assert restored.acceptance == original.acceptance
        assert restored.updated_by == original.updated_by


class TestMetadata:
    """Test issue metadata field."""

    def test_issue_default_metadata_empty(self) -> None:
        """Test that metadata defaults to empty dict."""
        issue = Issue(id="issue-1", title="Test")
        assert issue.metadata == {}

    def test_issue_with_metadata(self) -> None:
        """Test creating issue with metadata."""
        issue = Issue(
            id="issue-1",
            title="Test",
            metadata={"manual": True, "custom_field": "value"},
        )
        assert issue.metadata["manual"] is True
        assert issue.metadata["custom_field"] == "value"

    def test_issue_to_dict_includes_metadata(self) -> None:
        """Test that metadata is serialized."""
        issue = Issue(
            id="issue-1",
            title="Test",
            metadata={"manual": True},
        )
        data = issue_to_dict(issue)
        assert data["metadata"] == {"manual": True}

    def test_issue_to_dict_empty_metadata(self) -> None:
        """Test that empty metadata is serialized as empty dict."""
        issue = Issue(id="issue-1", title="Test")
        data = issue_to_dict(issue)
        assert data["metadata"] == {}

    def test_dict_to_issue_with_metadata(self) -> None:
        """Test deserializing issue with metadata."""
        data = {
            "id": "issue-1",
            "title": "Test",
            "created_at": "2026-02-03T12:00:00+00:00",
            "updated_at": "2026-02-03T12:00:00+00:00",
            "metadata": {"manual": True, "priority_override": 0},
        }
        issue = dict_to_issue(data)
        assert issue.metadata["manual"] is True
        assert issue.metadata["priority_override"] == 0

    def test_dict_to_issue_missing_metadata(self) -> None:
        """Test deserializing issue without metadata field defaults to empty."""
        data = {
            "id": "issue-1",
            "title": "Test",
            "created_at": "2026-02-03T12:00:00+00:00",
            "updated_at": "2026-02-03T12:00:00+00:00",
        }
        issue = dict_to_issue(data)
        assert issue.metadata == {}

    def test_metadata_roundtrip(self) -> None:
        """Test metadata survives serialization roundtrip."""
        original = Issue(
            id="issue-1",
            title="Test",
            metadata={"manual": True, "tags": ["a", "b"], "count": 42},
        )
        data = issue_to_dict(original)
        restored = dict_to_issue(data)
        assert restored.metadata == original.metadata

    def test_issue_to_dict_includes_dcat_version(self) -> None:
        """Test that dcat_version is included in serialized output."""
        from dogcat._version import version

        issue = Issue(id="issue-1", title="Test")
        data = issue_to_dict(issue)
        assert "dcat_version" in data
        assert data["dcat_version"] == version

    def test_dict_to_issue_ignores_dcat_version(self) -> None:
        """Test that dcat_version in data is gracefully ignored on load."""
        data = {
            "dcat_version": "0.0.1",
            "namespace": "test",
            "id": "abc1",
            "title": "Test",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        issue = dict_to_issue(data)
        assert issue.id == "abc1"
        assert issue.title == "Test"

    def test_dict_to_issue_without_dcat_version(self) -> None:
        """Test that old records without dcat_version still load fine."""
        data = {
            "namespace": "test",
            "id": "abc1",
            "title": "Test",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        issue = dict_to_issue(data)
        assert issue.id == "abc1"


class TestDraftTypeMigration:
    """Test migration of legacy issue_type=draft to status=draft."""

    def test_draft_type_migrated_to_draft_status(self) -> None:
        """Old records with issue_type=draft become status=draft, type=task."""
        data = {
            "namespace": "dc",
            "id": "test1",
            "title": "Draft issue",
            "status": "open",
            "issue_type": "draft",
            "priority": 2,
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
        }
        issue = dict_to_issue(data)
        assert issue.status == Status.DRAFT
        assert issue.issue_type == IssueType.TASK

    def test_closed_draft_preserves_closed_status(self) -> None:
        """Closed draft issues stay closed after migration."""
        data = {
            "namespace": "dc",
            "id": "test2",
            "title": "Closed draft",
            "status": "closed",
            "issue_type": "draft",
            "priority": 2,
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
        }
        issue = dict_to_issue(data)
        assert issue.status == Status.CLOSED
        assert issue.issue_type == IssueType.TASK

    def test_tombstone_draft_preserves_tombstone_status(self) -> None:
        """Tombstone draft issues stay tombstone after migration."""
        data = {
            "namespace": "dc",
            "id": "test3",
            "title": "Deleted draft",
            "status": "tombstone",
            "issue_type": "draft",
            "priority": 2,
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
        }
        issue = dict_to_issue(data)
        assert issue.status == Status.TOMBSTONE
        assert issue.issue_type == IssueType.TASK

    def test_draft_original_type_migrated(self) -> None:
        """Tombstones with original_type=draft get migrated to task."""
        data = {
            "namespace": "dc",
            "id": "test4",
            "title": "Deleted draft",
            "status": "tombstone",
            "issue_type": "task",
            "original_type": "draft",
            "priority": 2,
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
        }
        issue = dict_to_issue(data)
        assert issue.original_type == IssueType.TASK

    def test_draft_status_emoji(self) -> None:
        """Draft status has symbol ✎."""
        issue = Issue(id="test", title="Test", status=Status.DRAFT)
        assert issue.get_status_emoji() == "\u270e"


class TestSubtaskTypeMigration:
    """Test migration of legacy issue_type=subtask to issue_type=task."""

    def test_subtask_type_migrated_to_task(self) -> None:
        """Old records with issue_type=subtask become type=task."""
        data = {
            "namespace": "dc",
            "id": "test1",
            "title": "Subtask issue",
            "status": "open",
            "issue_type": "subtask",
            "priority": 2,
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
        }
        issue = dict_to_issue(data)
        assert issue.issue_type == IssueType.TASK
        assert issue.status == Status.OPEN

    def test_closed_subtask_preserves_closed_status(self) -> None:
        """Closed subtask issues stay closed after migration."""
        data = {
            "namespace": "dc",
            "id": "test2",
            "title": "Closed subtask",
            "status": "closed",
            "issue_type": "subtask",
            "priority": 2,
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
        }
        issue = dict_to_issue(data)
        assert issue.status == Status.CLOSED
        assert issue.issue_type == IssueType.TASK

    def test_tombstone_subtask_preserves_tombstone_status(self) -> None:
        """Tombstone subtask issues stay tombstone after migration."""
        data = {
            "namespace": "dc",
            "id": "test3",
            "title": "Deleted subtask",
            "status": "tombstone",
            "issue_type": "subtask",
            "priority": 2,
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
        }
        issue = dict_to_issue(data)
        assert issue.status == Status.TOMBSTONE
        assert issue.issue_type == IssueType.TASK

    def test_subtask_original_type_migrated(self) -> None:
        """Tombstones with original_type=subtask get migrated to task."""
        data = {
            "namespace": "dc",
            "id": "test4",
            "title": "Deleted subtask",
            "status": "tombstone",
            "issue_type": "task",
            "original_type": "subtask",
            "priority": 2,
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-01-01T00:00:00+00:00",
        }
        issue = dict_to_issue(data)
        assert issue.original_type == IssueType.TASK


class TestClassifyRecord:
    """Test JSONL record type classification."""

    def test_explicit_issue_record_type(self) -> None:
        """Test classify_record with explicit record_type='issue'."""
        data = {"record_type": "issue", "id": "abc1", "title": "Test"}
        assert classify_record(data) == "issue"

    def test_explicit_dependency_record_type(self) -> None:
        """Test classify_record with explicit record_type='dependency'."""
        data = {"record_type": "dependency", "issue_id": "a", "depends_on_id": "b"}
        assert classify_record(data) == "dependency"

    def test_explicit_link_record_type(self) -> None:
        """Test classify_record with explicit record_type='link'."""
        data = {"record_type": "link", "from_id": "a", "to_id": "b"}
        assert classify_record(data) == "link"

    def test_fallback_issue_without_record_type(self) -> None:
        """Test classify_record falls back to issue for old records."""
        data = {"id": "abc1", "title": "Test"}
        assert classify_record(data) == "issue"

    def test_fallback_dependency_without_record_type(self) -> None:
        """Test classify_record falls back to field-sniffing for dependencies."""
        data = {"issue_id": "a", "depends_on_id": "b", "type": "blocks"}
        assert classify_record(data) == "dependency"

    def test_fallback_link_without_record_type(self) -> None:
        """Test classify_record falls back to field-sniffing for links."""
        data = {"from_id": "a", "to_id": "b", "link_type": "relates_to"}
        assert classify_record(data) == "link"

    def test_explicit_type_overrides_field_sniffing(self) -> None:
        """Test that explicit record_type takes priority over field contents."""
        data = {"record_type": "issue", "from_id": "a", "to_id": "b"}
        assert classify_record(data) == "issue"

    def test_unknown_record_type_returns_unknown(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Unknown record_type values return 'unknown' and log a warning.

        Field-sniffing is bypassed when ``record_type`` is set explicitly — otherwise a
        future new record type could be merged with the wrong semantics without a
        warning (e.g. 'link' field shape misread as 'issue').
        """
        import logging

        data = {"record_type": "comment_thread", "from_id": "a", "to_id": "b"}
        with caplog.at_level(logging.WARNING, logger="dogcat.models"):
            assert classify_record(data) == "unknown"
        assert any("comment_thread" in r.message for r in caplog.records)

    def test_unknown_record_type_skips_field_sniffing(self) -> None:
        """Explicit unknown record_type does not fall back to field-sniffing."""
        data = {"record_type": "future_type", "issue_id": "a", "depends_on_id": "b"}
        assert classify_record(data) == "unknown"

    def test_issue_to_dict_includes_record_type(self) -> None:
        """Test that issue_to_dict includes record_type='issue'."""
        issue = Issue(id="issue-1", title="Test")
        data = issue_to_dict(issue)
        assert data["record_type"] == "issue"


class TestValidateIssueRecordConsistency:
    """precheck_issue_record must fail exactly when dict_to_issue fails.

    The lazy issue map (dogcat-4g8d) relies on this: records that pass validation at
    load time must materialize without raising later, and records that would crash
    materialization must be rejected at load time (so they are recorded in
    ``_bad_lines``). Any drift between the two functions breaks one of those guarantees.
    """

    _EXCEPTIONS = (KeyError, ValueError, TypeError, AttributeError)

    @staticmethod
    def _base_record() -> dict[str, Any]:
        issue = Issue(
            id="x1",
            namespace="t",
            title="Consistency",
            notes="some notes",
            comments=[
                Comment(
                    id="c1",
                    issue_id="t-x1",
                    author="a@example.com",
                    text="hello",
                    created_at=datetime(2024, 1, 2, tzinfo=timezone.utc),
                ),
            ],
            snoozed_until=datetime(2024, 6, 1, tzinfo=timezone.utc),
        )
        return issue_to_dict(issue)

    _CORRUPTIONS: ClassVar[list[tuple[str, Callable[[dict[str, Any]], object]]]] = [
        ("missing id", lambda d: d.pop("id")),
        ("missing title", lambda d: d.pop("title")),
        ("missing created_at", lambda d: d.pop("created_at")),
        ("missing updated_at", lambda d: d.pop("updated_at")),
        ("garbage created_at", lambda d: d.update(created_at="not-a-date")),
        ("non-str created_at", lambda d: d.update(created_at=42)),
        ("garbage snoozed_until", lambda d: d.update(snoozed_until="nope")),
        ("non-str notes", lambda d: d.update(notes=42)),
        ("non-int priority", lambda d: d.update(priority="high")),
        ("null priority", lambda d: d.update(priority=None)),
        ("bool priority", lambda d: d.update(priority=True)),
        ("non-str title", lambda d: d.update(title=42)),
        ("non-str id", lambda d: d.update(id=7)),
        ("non-str namespace", lambda d: d.update(namespace=["t"])),
        ("labels not a list", lambda d: d.update(labels="a,b")),
        ("non-str label", lambda d: d.update(labels=["ok", 3])),
        ("non-str owner", lambda d: d.update(owner={"name": "x"})),
        ("non-str parent", lambda d: d.update(parent=12)),
        ("metadata not an object", lambda d: d.update(metadata=[1])),
        ("comment not an object", lambda d: d.update(comments=["nope"])),
        ("non-str comment text", lambda d: d["comments"][0].update(text=5)),
        ("comments not a list", lambda d: d.update(comments="nope")),
        ("comments is None", lambda d: d.update(comments=None)),
        ("comment missing text", lambda d: d["comments"][0].pop("text")),
        (
            "comment garbage created_at",
            lambda d: d["comments"][0].update(created_at="nope"),
        ),
    ]

    @pytest.mark.parametrize(("label", "corrupt"), _CORRUPTIONS)
    def test_corrupt_records_fail_in_both(
        self, label: str, corrupt: Callable[[dict[str, Any]], object]
    ) -> None:
        """Each corruption raises from both functions (or neither)."""
        record = self._base_record()
        corrupt(record)

        validate_raised = False
        try:
            precheck_issue_record(record)
        except self._EXCEPTIONS:
            validate_raised = True

        materialize_raised = False
        try:
            dict_to_issue(record)
        except self._EXCEPTIONS:
            materialize_raised = True

        assert validate_raised, f"{label}: precheck_issue_record did not reject"
        assert materialize_raised == validate_raised, (
            f"{label}: precheck_issue_record and dict_to_issue disagree"
        )

    def test_bad_field_type_is_recorded_in_bad_lines(self, tmp_path: Any) -> None:
        """A wrong-typed field rejects the record at load, not at first use."""
        import orjson

        from dogcat.storage import JSONLStorage

        good = self._base_record()
        bad = self._base_record()
        bad.update(id="x2", priority="high")
        path = tmp_path / "issues.jsonl"
        path.write_bytes(orjson.dumps(good) + b"\n" + orjson.dumps(bad) + b"\n")

        s = JSONLStorage(str(path))
        assert [i.full_id for i in s.list()] == ["t-x1"]
        bad_lines = s._bad_lines  # pyright: ignore[reportPrivateUsage]
        assert len(bad_lines) == 1
        assert "priority must be an integer" in bad_lines[0][2]

    def test_valid_record_passes_and_full_ids_match(self) -> None:
        """A well-formed record validates and yields the same full id."""
        record = self._base_record()
        full_id = precheck_issue_record(record)
        assert full_id == dict_to_issue(record).full_id == "t-x1"

    def test_legacy_record_without_namespace_field(self) -> None:
        """Legacy ids (namespace embedded in id) resolve identically."""
        record = self._base_record()
        del record["namespace"]
        record["id"] = "legacy-ns-x1"
        full_id = precheck_issue_record(record)
        assert full_id == dict_to_issue(record).full_id == "legacy-ns-x1"


def _sanitize_reference(text: str | None) -> str:
    r"""Per-character sanitizer the regex fast path in models.py replaced.

    Kept as the oracle for the equivalence test below: it is the definition of
    which code points render as ``\xNN``, independent of the pattern.
    """
    if not text:
        return text or ""
    out: list[str] = []
    for ch in text:
        if ch in {"\t", "\n"}:
            out.append(ch)
            continue
        cp = ord(ch)
        if cp < 0x20 or cp == 0x7F or 0x80 <= cp <= 0x9F:
            out.append(f"\\x{cp:02x}")
        else:
            out.append(ch)
    return "".join(out)


_SANITIZE_CORPUS: list[tuple[str, str | None]] = [
    ("none", None),
    ("empty", ""),
    ("clean ascii", "a plain title"),
    ("clean unicode", "hund og katt æøå \U0001f436 中文"),
    ("tab and newline", "a\tb\nc"),
    ("nul", "a\x00b"),
    ("bel", "\x07ring"),
    ("backspace", "over\x08write"),
    ("vertical tab", "a\x0bb"),
    ("form feed", "a\x0cb"),
    ("carriage return", "line\rover"),
    ("escape alone", "\x1b"),
    ("ansi csi clear", "\x1b[2J\x1b[Hfake prompt"),
    ("ansi sgr color", "\x1b[31mred\x1b[0m"),
    ("ansi osc title", "\x1b]0;pwned\x07rest"),
    ("c1 csi", "\x9bsneaky"),
    ("c1 osc", "\x9dpwned\x9c"),
    ("c1 range edges", "\x80\x8f\x9f"),
    ("del", "a\x7fb"),
    ("boundary keepers", "\x1f\x20\x7e\x7f\xa0"),
    ("mixed clean and dirty", "ok \x1b[31mred\x1b[0m ok\ttail\n"),
    ("dirty then unicode", "\x00å\x9f\U0001f436"),
    ("only clean punctuation", "id: dc-1x2y -- 100% done!"),
    ("long clean", "x" * 4096),
    ("long dirty tail", "x" * 4096 + "\x1b[2J"),
]


class TestSanitizeForTerminal:
    """The regex fast path must agree with the per-character loop everywhere."""

    @pytest.mark.parametrize(
        ("label", "text"),
        _SANITIZE_CORPUS,
        ids=[label for label, _ in _SANITIZE_CORPUS],
    )
    def test_matches_reference_implementation(
        self, label: str, text: str | None
    ) -> None:
        """Fast path and loop produce byte-identical output for every case."""
        assert sanitize_for_terminal(text) == _sanitize_reference(text), label

    def test_every_code_point_below_0x100_agrees(self) -> None:
        """Exhaustive sweep of C0, ASCII, DEL and C1 in a clean context."""
        for cp in range(0x100):
            probe = f"a{chr(cp)}b"
            assert sanitize_for_terminal(probe) == _sanitize_reference(probe), (
                f"disagreement at U+{cp:04X}"
            )

    def test_clean_input_returns_the_same_object(self) -> None:
        """The fast path skips rebuilding a string that has nothing to escape."""
        text = "a plain title å"
        assert sanitize_for_terminal(text) is text

    def test_no_control_byte_survives_a_dirty_render(self) -> None:
        """No corpus case's output contains a raw byte the terminal would interpret."""
        for label, text in _SANITIZE_CORPUS:
            out = sanitize_for_terminal(text)
            leaked = [ch for ch in out if ch not in {"\t", "\n"} and _is_control(ch)]
            assert not leaked, f"{label}: output contains raw {leaked!r}"


def _is_control(ch: str) -> bool:
    """Report whether ``ch`` is a code point that must never render raw."""
    cp = ord(ch)
    return cp < 0x20 or cp == 0x7F or 0x80 <= cp <= 0x9F
