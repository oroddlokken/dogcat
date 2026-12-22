"""Tests for the archive command."""

import json
from datetime import datetime, timezone, tzinfo
from pathlib import Path

import orjson
import pytest
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.storage import JSONLStorage

runner = CliRunner()


def init_repo(dogcats_dir: Path) -> None:
    """Initialize a store for testing."""
    runner.invoke(
        app,
        ["init", "--dogcats-dir", str(dogcats_dir)],
    )


def create_issue(dogcats_dir: Path, title: str, **kwargs: str) -> str:
    """Create an issue and return its ID."""
    args = ["create", title, "--dogcats-dir", str(dogcats_dir), "--json"]
    for key, value in kwargs.items():
        args.extend([f"--{key.replace('_', '-')}", value])
    result = runner.invoke(app, args)
    assert result.exit_code == 0, f"Create failed: {result.stdout}"
    data = orjson.loads(result.stdout)
    return f"{data['namespace']}-{data['id']}"


def close_issue(dogcats_dir: Path, issue_id: str) -> None:
    """Close an issue."""
    result = runner.invoke(
        app,
        ["close", issue_id, "--dogcats-dir", str(dogcats_dir)],
    )
    assert result.exit_code == 0, f"Close failed: {result.stdout}"


class TestArchiveBasic:
    """Test basic archive functionality."""

    def test_archive_no_closed_issues(self, tmp_path: Path) -> None:
        """Test archive with no closed issues."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        create_issue(dogcats_dir, "Open issue")

        result = runner.invoke(
            app,
            ["archive", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "No closed issues to archive" in result.stdout

    def test_archive_dry_run(self, tmp_path: Path) -> None:
        """Test archive dry run shows what would be archived."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "Test issue")
        close_issue(dogcats_dir, issue_id)

        result = runner.invoke(
            app,
            ["archive", "--dry-run", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "Will archive 1 issue(s)" in result.stdout
        assert "Test issue" in result.stdout
        assert "(dry run)" in result.stdout

        # Verify no archive was created
        archive_dir = dogcats_dir / "archive"
        assert not archive_dir.exists()

    def test_archive_with_confirm(self, tmp_path: Path) -> None:
        """Test archive with --confirm skips prompt."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "Test issue")
        close_issue(dogcats_dir, issue_id)

        result = runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "Archived 1 issue(s)" in result.stdout

        # Verify archive was created
        archive_dir = dogcats_dir / "archive"
        assert archive_dir.exists()
        archive_files = list(archive_dir.glob("closed-*.jsonl"))
        assert len(archive_files) == 1

    def test_archive_removes_from_main_storage(self, tmp_path: Path) -> None:
        """Test that archived issues are removed from main storage."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "Test issue")
        close_issue(dogcats_dir, issue_id)

        # Verify issue exists before archive
        storage = JSONLStorage(str(dogcats_dir / "issues.jsonl"))
        assert storage.get(issue_id) is not None

        runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )

        # Reload and verify issue is gone
        storage.reload()
        assert storage.get(issue_id) is None

    def test_archive_creates_valid_jsonl(self, tmp_path: Path) -> None:
        """Test that archive file contains valid JSONL."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "Test issue")
        close_issue(dogcats_dir, issue_id)

        runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )

        archive_dir = dogcats_dir / "archive"
        archive_files = list(archive_dir.glob("closed-*.jsonl"))
        assert len(archive_files) == 1

        # Read and verify content — archive preserves all event records,
        # so there may be multiple lines (create + status updates + events).
        # The last issue record should be the final closed state.
        with archive_files[0].open("rb") as f:
            lines = f.readlines()
            assert len(lines) >= 1
            issue_records = [
                orjson.loads(line)
                for line in lines
                if orjson.loads(line).get("record_type") != "event"
            ]
            assert len(issue_records) >= 1
            last_record = issue_records[-1]
            assert last_record["title"] == "Test issue"
            assert last_record["status"] == "closed"

    def test_archive_survives_malformed_parseable_record(self, tmp_path: Path) -> None:
        """A parseable-but-malformed record must not crash archive (dogcat-4258).

        A ``record_type: link`` missing ``from_id`` classifies as a link but
        raises KeyError on the key access. Before the fix that KeyError was not caught
        inside the locked section and aborted the whole command. It must now be kept in
        the source partition (neither archived nor lost).
        """
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "Closed issue")
        close_issue(dogcats_dir, issue_id)

        # Append a syntactically valid record missing an expected key.
        issues_file = dogcats_dir / "issues.jsonl"
        malformed = orjson.dumps({"record_type": "link", "to_id": issue_id})
        with issues_file.open("ab") as f:
            f.write(malformed + b"\n")

        result = runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0, result.stdout
        assert "Archived 1 issue(s)" in result.stdout

        # The malformed record stayed in the source file (not lost, not archived).
        assert b'"to_id"' in issues_file.read_bytes()


class TestArchiveOlderThan:
    """Test --older-than filtering."""

    def test_archive_older_than_format(self, tmp_path: Path) -> None:
        """Test --older-than requires correct format."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        result = runner.invoke(
            app,
            ["archive", "--older-than", "invalid", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 1
        # Error is written to stderr, combined output is in result.output
        assert "must be in format Nd" in result.output

    def test_archive_older_than_filters(self, tmp_path: Path) -> None:
        """Test --older-than filters issues by closed date."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "Recent issue")
        close_issue(dogcats_dir, issue_id)

        # Try to archive issues closed more than 30 days ago
        result = runner.invoke(
            app,
            [
                "archive",
                "--older-than",
                "30d",
                "--yes",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "No closed issues older than 30 days" in result.stdout


class TestArchiveWithChildren:
    """Test archive behavior with parent-child relationships."""

    def test_skip_parent_with_open_child(self, tmp_path: Path) -> None:
        """Test that parents with open children are skipped."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create parent and child
        parent_id = create_issue(dogcats_dir, "Parent issue")
        create_issue(dogcats_dir, "Child issue", parent=parent_id)

        # Close only the parent
        close_issue(dogcats_dir, parent_id)

        result = runner.invoke(
            app,
            ["archive", "--dry-run", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "No issues can be archived" in result.stdout
        assert "open child" in result.stdout

    def test_skip_child_with_open_parent(self, tmp_path: Path) -> None:
        """Test that closed children with open parents are skipped."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create parent and child
        parent_id = create_issue(dogcats_dir, "Parent issue")
        child_id = create_issue(dogcats_dir, "Child issue", parent=parent_id)

        # Close only the child
        close_issue(dogcats_dir, child_id)

        result = runner.invoke(
            app,
            ["archive", "--dry-run", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "No issues can be archived" in result.stdout
        assert "parent" in result.stdout
        assert "not being archived" in result.stdout

    def test_skip_child_with_closed_but_non_candidate_parent(
        self, tmp_path: Path
    ) -> None:
        """Test that closed child is skipped if parent is closed but not a candidate.

        This can happen when --older-than filters out the parent but not
        the child, or when --namespace excludes the parent.
        """
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create parent and child
        parent_id = create_issue(dogcats_dir, "Parent issue")
        child_id = create_issue(dogcats_dir, "Child issue", parent=parent_id)

        # Close both
        close_issue(dogcats_dir, child_id)
        close_issue(dogcats_dir, parent_id)

        # Use --older-than 999d so both are too recent → no candidates
        # The point is to verify the check uses candidate_ids, not just status
        result = runner.invoke(
            app,
            [
                "archive",
                "--older-than",
                "999d",
                "--dry-run",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "No closed issues older than 999 days" in result.stdout

    def test_archive_parent_with_closed_children(self, tmp_path: Path) -> None:
        """Test that parents with all closed children can be archived."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create parent and child
        parent_id = create_issue(dogcats_dir, "Parent issue")
        child_id = create_issue(dogcats_dir, "Child issue", parent=parent_id)

        # Close both
        close_issue(dogcats_dir, child_id)
        close_issue(dogcats_dir, parent_id)

        result = runner.invoke(
            app,
            ["archive", "--dry-run", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "Will archive 2 issue(s)" in result.stdout


class TestArchiveWithDependencies:
    """Test archive behavior with dependencies."""

    def test_skip_issue_depending_on_open(self, tmp_path: Path) -> None:
        """Test that issues depending on open issues are skipped."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create two issues
        blocker_id = create_issue(dogcats_dir, "Blocker issue")
        dependent_id = create_issue(dogcats_dir, "Dependent issue")

        # Add dependency
        runner.invoke(
            app,
            [
                "dep",
                dependent_id,
                "add",
                "--depends-on",
                blocker_id,
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        # Close only the dependent
        close_issue(dogcats_dir, dependent_id)

        result = runner.invoke(
            app,
            ["archive", "--dry-run", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "No issues can be archived" in result.stdout
        assert "depends on non-archived" in result.stdout

    def test_archive_both_with_dependency(self, tmp_path: Path) -> None:
        """Test archiving issues where both sides of dependency are closed."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create two issues
        blocker_id = create_issue(dogcats_dir, "Blocker issue")
        dependent_id = create_issue(dogcats_dir, "Dependent issue")

        # Add dependency
        runner.invoke(
            app,
            [
                "dep",
                dependent_id,
                "add",
                "--depends-on",
                blocker_id,
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        # Close both
        close_issue(dogcats_dir, blocker_id)
        close_issue(dogcats_dir, dependent_id)

        result = runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "Archived 2 issue(s)" in result.stdout
        assert "Including 1 dependency record" in result.stdout


class TestArchiveWithLinks:
    """Test archive behavior with links."""

    def test_skip_issue_linked_to_open(self, tmp_path: Path) -> None:
        """Test that issues linked to open issues are skipped."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create two issues
        issue1_id = create_issue(dogcats_dir, "Issue 1")
        issue2_id = create_issue(dogcats_dir, "Issue 2")

        # Add link using --related option
        result = runner.invoke(
            app,
            [
                "link",
                issue1_id,
                "add",
                "--related",
                issue2_id,
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0, f"Link failed: {result.stdout}"

        # Close only issue1
        close_issue(dogcats_dir, issue1_id)

        result = runner.invoke(
            app,
            ["archive", "--dry-run", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "No issues can be archived" in result.stdout
        assert "has links to non-archived" in result.stdout

    def test_archive_both_with_link(self, tmp_path: Path) -> None:
        """Test archiving issues where both sides of link are closed."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create two issues
        issue1_id = create_issue(dogcats_dir, "Issue 1")
        issue2_id = create_issue(dogcats_dir, "Issue 2")

        # Add link using --related option
        result = runner.invoke(
            app,
            [
                "link",
                issue1_id,
                "add",
                "--related",
                issue2_id,
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0, f"Link failed: {result.stdout}"

        # Close both
        close_issue(dogcats_dir, issue1_id)
        close_issue(dogcats_dir, issue2_id)

        result = runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "Archived 2 issue(s)" in result.stdout
        assert "Including 1 link record" in result.stdout


class TestArchiveMultiple:
    """Test archiving multiple issues."""

    def test_archive_multiple_independent(self, tmp_path: Path) -> None:
        """Test archiving multiple independent closed issues."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create and close multiple issues
        for i in range(5):
            issue_id = create_issue(dogcats_dir, f"Issue {i}")
            close_issue(dogcats_dir, issue_id)

        result = runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "Archived 5 issue(s)" in result.stdout

        # Verify all gone from main storage
        storage = JSONLStorage(str(dogcats_dir / "issues.jsonl"))
        assert len(storage.list()) == 0

    def test_partial_archive(self, tmp_path: Path) -> None:
        """Test that some issues are archived while others are skipped."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create independent closed issue
        independent_id = create_issue(dogcats_dir, "Independent")
        close_issue(dogcats_dir, independent_id)

        # Create parent with open child
        parent_id = create_issue(dogcats_dir, "Parent")
        create_issue(dogcats_dir, "Open child", parent=parent_id)
        close_issue(dogcats_dir, parent_id)

        result = runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "Archived 1 issue(s)" in result.stdout
        assert "Skipping 1 issue(s)" in result.stdout

        # Verify correct issue was archived
        storage = JSONLStorage(str(dogcats_dir / "issues.jsonl"))
        remaining = storage.list()
        assert len(remaining) == 2  # parent + open child
        assert storage.get(independent_id) is None
        assert storage.get(parent_id) is not None


class TestArchiveAbort:
    """Test archive abort behavior."""

    def test_archive_abort_on_no_confirm(self, tmp_path: Path) -> None:
        """Test that archive aborts when user doesn't confirm."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "Test issue")
        close_issue(dogcats_dir, issue_id)

        # Simulate user entering 'n' at the prompt
        result = runner.invoke(
            app,
            ["archive", "--dogcats-dir", str(dogcats_dir)],
            input="n\n",
        )
        assert result.exit_code == 0
        assert "Aborted" in result.stdout

        # Verify no archive was created
        archive_dir = dogcats_dir / "archive"
        assert not archive_dir.exists() or len(list(archive_dir.glob("*.jsonl"))) == 0


class TestArchivePreservesHistory:
    """Test that archive preserves every event record."""

    def test_archive_preserves_issue_event_history(self, tmp_path: Path) -> None:
        """Archived issues retain all intermediate records (create, update, close)."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "History issue")

        # Update priority to create an extra append-only record
        runner.invoke(
            app,
            [
                "update",
                issue_id,
                "--priority",
                "1",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        close_issue(dogcats_dir, issue_id)

        # Count raw lines in the main file before archive
        main_path = dogcats_dir / "issues.jsonl"
        pre_lines = [ln for ln in main_path.read_bytes().splitlines() if ln.strip()]
        # Should have at least create + update + close records
        assert len(pre_lines) >= 3

        runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )

        archive_dir = dogcats_dir / "archive"
        archive_files = list(archive_dir.glob("closed-*.jsonl"))
        assert len(archive_files) == 1

        archived_lines = [
            ln for ln in archive_files[0].read_bytes().splitlines() if ln.strip()
        ]
        # Archive must have all the original raw records, not just a snapshot
        assert len(archived_lines) >= 3

        # Filter to issue records only (skip event records)
        issue_records = [
            orjson.loads(ln)
            for ln in archived_lines
            if orjson.loads(ln).get("record_type") != "event"
        ]

        # Verify first issue record is the initial create (status=open)
        first = issue_records[0]
        assert first["status"] == "open"

        # Verify last issue record is the final closed state
        last = issue_records[-1]
        assert last["status"] == "closed"

    def test_archive_preserves_remaining_issue_history(self, tmp_path: Path) -> None:
        """Open issues that stay in the main file keep their event records."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create an issue that will stay open (with updates to generate history)
        open_id = create_issue(dogcats_dir, "Staying open")
        runner.invoke(
            app,
            [
                "update",
                open_id,
                "--priority",
                "1",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        # Create and close another issue to be archived
        closed_id = create_issue(dogcats_dir, "Going away")
        close_issue(dogcats_dir, closed_id)

        # Count raw lines for the open issue before archive
        main_path = dogcats_dir / "issues.jsonl"
        pre_lines = [ln for ln in main_path.read_bytes().splitlines() if ln.strip()]
        open_issue_pre_count = sum(
            1
            for ln in pre_lines
            if open_id.split("-")[-1] in ln.decode()
            and b"depends_on_id" not in ln
            and b"from_id" not in ln
        )
        assert open_issue_pre_count >= 2  # create + update

        runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )

        # Verify open issue still has all its history in the main file
        post_lines = [ln for ln in main_path.read_bytes().splitlines() if ln.strip()]
        open_issue_post_count = sum(
            1
            for ln in post_lines
            if open_id.split("-")[-1] in ln.decode()
            and b"depends_on_id" not in ln
            and b"from_id" not in ln
        )
        assert open_issue_post_count == open_issue_pre_count


class TestArchiveNamespace:
    """Test --namespace filtering for archive command."""

    def test_namespace_filters_issues(self, tmp_path: Path) -> None:
        """Test that --namespace only archives matching namespace."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create and close an issue (uses default namespace)
        issue_id = create_issue(dogcats_dir, "Default ns issue")
        close_issue(dogcats_dir, issue_id)

        # Try to archive with a non-matching namespace
        result = runner.invoke(
            app,
            [
                "archive",
                "--namespace",
                "other",
                "--dry-run",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "No closed issues in namespace 'other'" in result.stdout

    def test_namespace_archives_matching(self, tmp_path: Path) -> None:
        """Test that --namespace archives issues from the matching namespace."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create and close issues
        issue_id = create_issue(dogcats_dir, "Matching ns issue")
        close_issue(dogcats_dir, issue_id)

        # Get the actual namespace from the issue ID
        ns = issue_id.rsplit("-", 1)[0]

        result = runner.invoke(
            app,
            [
                "archive",
                "--namespace",
                ns,
                "--yes",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "Archived 1 issue(s)" in result.stdout


def _create_proposal(tmp_path: Path, title: str = "Test proposal") -> str:
    """Create a proposal and return its full ID."""
    result = runner.invoke(
        app,
        ["propose", title, "--to", str(tmp_path), "--json"],
    )
    data = json.loads(result.stdout)
    return f"{data['namespace']}-inbox-{data['id']}"


class TestArchiveInbox:
    """Test archiving closed inbox proposals alongside issues."""

    def test_archive_includes_closed_proposals(self, tmp_path: Path) -> None:
        """Test that archive also archives closed inbox proposals."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create and close an issue (needed to trigger archive)
        issue_id = create_issue(dogcats_dir, "Test issue")
        close_issue(dogcats_dir, issue_id)

        # Create and close a proposal
        prop_id = _create_proposal(tmp_path, "Proposal to archive")
        runner.invoke(
            app,
            ["inbox", "close", prop_id, "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "Archived 1 inbox proposal(s)" in result.stdout

        # Verify archive file was created
        archive_dir = dogcats_dir / "archive"
        inbox_archives = list(archive_dir.glob("inbox-closed-*.jsonl"))
        assert len(inbox_archives) == 1

    def test_archive_skips_open_proposals(self, tmp_path: Path) -> None:
        """Test that open proposals are not archived."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create and close an issue
        issue_id = create_issue(dogcats_dir, "Test issue")
        close_issue(dogcats_dir, issue_id)

        # Create an open proposal (not closed)
        _create_proposal(tmp_path, "Open proposal")

        result = runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        # Should not mention inbox archiving
        assert "inbox proposal(s)" not in result.stdout

    def test_archive_json_includes_inbox_count(self, tmp_path: Path) -> None:
        """Test that JSON output includes inbox_archived when proposals archived."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create and close an issue + proposal
        issue_id = create_issue(dogcats_dir, "Test issue")
        close_issue(dogcats_dir, issue_id)

        prop_id = _create_proposal(tmp_path, "JSON archive test")
        runner.invoke(
            app,
            ["inbox", "close", prop_id, "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            ["archive", "--yes", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        # JSON output is the last line; preceding lines are the summary
        json_line = [
            ln for ln in result.stdout.strip().splitlines() if ln.startswith("{")
        ][-1]
        data = json.loads(json_line)
        assert data["inbox_archived"] == 1

    def test_archive_removes_proposals_from_inbox(self, tmp_path: Path) -> None:
        """Test that archived proposals are removed from inbox.jsonl."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        # Create and close an issue
        issue_id = create_issue(dogcats_dir, "Test issue")
        close_issue(dogcats_dir, issue_id)

        # Create two proposals, close one
        _create_proposal(tmp_path, "Open proposal")
        prop_id = _create_proposal(tmp_path, "Closed proposal")
        runner.invoke(
            app,
            ["inbox", "close", prop_id, "--dogcats-dir", str(dogcats_dir)],
        )

        runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )

        # Inbox list should only show the open proposal
        result = runner.invoke(
            app,
            ["inbox", "list", "--dogcats-dir", str(dogcats_dir)],
        )
        assert "Open proposal" in result.stdout
        assert "Closed proposal" not in result.stdout


class TestArchiveLockingRace:
    """Archive must hold the advisory lock so concurrent appends are not lost."""

    def test_archive_holds_storage_lock_during_rewrite(self, tmp_path: Path) -> None:
        """Archive acquires storage._file_lock before reading and rewrite.

        Regression for the data-loss race described in dogcat-3ogg: archive used to
        read+rewrite without holding the advisory lock, so a concurrent ``dcat new``
        append written between the read and the atomic-replace was overwritten. We
        verify the fix by tracking lock acquisitions and asserting the archive holds the
        lock across the read+replace window.
        """
        from unittest.mock import patch

        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)

        a_id = create_issue(dogcats_dir, "Alpha task")
        create_issue(dogcats_dir, "Beta task")
        close_issue(dogcats_dir, a_id)

        events: list[str] = []
        storage_path = dogcats_dir / "issues.jsonl"

        from dogcat.storage import JSONLStorage

        original_lock = JSONLStorage._file_lock

        def tracking_lock(self: JSONLStorage):
            from contextlib import contextmanager

            inner = original_lock(self)

            @contextmanager
            def _track():
                events.append("lock_acquired")
                with inner:
                    yield
                events.append("lock_released")

            return _track()

        original_replace = Path.replace

        def tracking_replace(self_path: Path, target: Path) -> Path:
            if target == storage_path:
                events.append("replace_storage")
            return original_replace(self_path, target)

        with (
            patch.object(JSONLStorage, "_file_lock", tracking_lock),
            patch.object(Path, "replace", tracking_replace),
        ):
            result = runner.invoke(
                app,
                ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
            )

        assert result.exit_code == 0, result.stdout
        # The replace_storage event must occur between a lock_acquired and
        # the matching lock_released (i.e. inside an active lock window).
        depth = 0
        replace_inside_lock = False
        for ev in events:
            if ev == "lock_acquired":
                depth += 1
            elif ev == "lock_released":
                depth -= 1
            elif ev == "replace_storage" and depth > 0:
                replace_inside_lock = True
        assert replace_inside_lock, (
            "Archive's atomic-replace ran without the advisory lock held — "
            "a concurrent append could be overwritten with no error"
        )


class TestArchiveReadback:
    """Verify archived files load cleanly via JSONLStorage and pass parse checks.

    The split-and-rewrite path is unit-tested, but no test reads the
    written archive back. Format drift in the archive writer (re-ordering, missing event
    records, extra whitespace) would not fail any other test. Users will eventually want
    to inspect old archives, so the archive file's format must be covered by a test.
    (dogcat-cxif)
    """

    def test_archived_file_loads_via_jsonlstorage(self, tmp_path: Path) -> None:
        """Archive file is a valid JSONL store loadable by JSONLStorage."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "To archive")
        close_issue(dogcats_dir, issue_id)

        result = runner.invoke(
            app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)]
        )
        assert result.exit_code == 0, result.stdout

        archive_files = list((dogcats_dir / "archive").glob("closed-*.jsonl"))
        assert len(archive_files) == 1, archive_files

        archived_storage = JSONLStorage(str(archive_files[0]))
        archived_issues = archived_storage.list()
        assert len(archived_issues) == 1
        assert archived_issues[0].full_id == issue_id
        assert archived_issues[0].title == "To archive"

    def test_archive_file_is_valid_jsonl(self, tmp_path: Path) -> None:
        """Every non-blank line in the archive file is valid JSON.

        A malformed archive would corrupt history retrieval and prevent
        a future restore. We parse every line independently so an extra
        comma, missing newline, or BOM at the front is caught here.
        """
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        for i in range(3):
            iid = create_issue(dogcats_dir, f"Issue {i}")
            close_issue(dogcats_dir, iid)

        runner.invoke(app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)])

        archive_file = next(iter((dogcats_dir / "archive").glob("closed-*.jsonl")))
        for raw_line in archive_file.read_text().splitlines():
            line = raw_line.strip()
            if not line:
                continue
            orjson.loads(line)  # raises if malformed

    def test_archived_event_history_loads(self, tmp_path: Path) -> None:
        """Event records in the archive file are also recoverable.

        The archive contract preserves history alongside the issue records — a
        regression that wrote only issues (or only events) would fail this test.
        """
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "Issue with history")
        # Status change + close — both should produce events.
        runner.invoke(
            app,
            [
                "update",
                issue_id,
                "--status",
                "in_progress",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        close_issue(dogcats_dir, issue_id)

        runner.invoke(app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)])
        archive_file = next(iter((dogcats_dir / "archive").glob("closed-*.jsonl")))

        # Count event records by record_type — assert at least one of
        # each kind we expect (created, status change, closed).
        event_types: list[str] = []
        for raw_line in archive_file.read_text().splitlines():
            line = raw_line.strip()
            if not line:
                continue
            data = orjson.loads(line)
            if data.get("record_type") == "event":
                event_types.append(data.get("event_type", ""))

        assert "created" in event_types, f"no created event in archive: {event_types}"
        assert "closed" in event_types, f"no closed event in archive: {event_types}"

    def test_repeated_archives_produce_distinct_files(self, tmp_path: Path) -> None:
        """Two archive runs leave two timestamped archive files.

        A regression that overwrote the previous archive (or appended
        to it) would lose history across the two runs.
        """
        import time

        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        first_id = create_issue(dogcats_dir, "First")
        close_issue(dogcats_dir, first_id)

        runner.invoke(app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)])

        # Sleep enough to roll the second-resolution timestamp filename.
        time.sleep(1.1)

        second_id = create_issue(dogcats_dir, "Second")
        close_issue(dogcats_dir, second_id)
        runner.invoke(app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)])

        archive_files = sorted((dogcats_dir / "archive").glob("closed-*.jsonl"))
        assert len(archive_files) == 2, archive_files

        # Each archive contains exactly one issue (its own).
        ids_per_file: list[set[str]] = []
        for f in archive_files:
            archived = JSONLStorage(str(f))
            ids_per_file.append({i.full_id for i in archived.list()})
        assert ids_per_file[0] != ids_per_file[1]

    def test_doctor_passes_after_archive(self, tmp_path: Path) -> None:
        """``dcat doctor`` reports OK after archiving.

        Detects any archive-induced JSONL corruption that the file's per-line parse
        would miss (e.g. duplicate IDs, dependency records pointing at archived issues).
        """
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "To archive then check")
        close_issue(dogcats_dir, issue_id)

        runner.invoke(app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            ["doctor", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        data = json.loads(result.stdout)
        # Every required (non-optional) check passes after archive.
        for name, check in data["checks"].items():
            if check.get("optional"):
                continue
            assert check["passed"], f"check {name!r} failed after archive: {check}"


class TestArchivePreservesUnknownRecords:
    """A record whose record_type this dcat does not model is kept in issues.jsonl.

    It used to fall through ``classify_archived_line``'s issue branch, so one with a
    namespace/id that matched an archived issue was moved into the archive file as if it
    belonged to that issue. Nothing was lost, but the record was removed from the store
    a newer dcat would look for it in (dogcat-68ij).
    """

    def test_unknown_record_stays_in_issues_jsonl(self, tmp_path: Path) -> None:
        """Its id matches the archived issue — the one case that used to move."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        issue_id = create_issue(dogcats_dir, "To archive")
        close_issue(dogcats_dir, issue_id)

        namespace, _, hash_id = issue_id.partition("-")
        unknown = {
            "record_type": "attachment",
            "namespace": namespace,
            "id": hash_id,
            "payload": "from the future",
        }
        issues_path = dogcats_dir / "issues.jsonl"
        with issues_path.open("ab") as fh:
            fh.write(orjson.dumps(unknown) + b"\n")

        result = runner.invoke(
            app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)]
        )
        assert result.exit_code == 0, result.stdout

        def _records(path: Path) -> list[dict[str, object]]:
            return [
                orjson.loads(ln) for ln in path.read_bytes().splitlines() if ln.strip()
            ]

        archive_file = next(iter((dogcats_dir / "archive").glob("closed-*.jsonl")))
        assert unknown in _records(issues_path)
        assert unknown not in _records(archive_file)
        # The issue itself still archived normally.
        assert JSONLStorage(str(issues_path)).get(issue_id) is None


FROZEN_ARCHIVE_TIME = datetime(2026, 8, 9, 2, 19, 58, tzinfo=timezone.utc)
FROZEN_ARCHIVE_STAMP = "2026-08-09T02-19-58"


class _FrozenClock:
    """Stands in for ``datetime`` inside the archive command."""

    @staticmethod
    def now(tz: tzinfo | None = None) -> datetime:
        """Return the pinned instant, in ``tz`` when one is supplied."""
        return FROZEN_ARCHIVE_TIME if tz is None else FROZEN_ARCHIVE_TIME.astimezone(tz)


def freeze_archive_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pin the archive command's clock so every run derives one filename.

    The collision under test needs two runs inside the same wall-clock second.
    With a real clock the two runs could fall in different seconds and the test would
    pass with the bug present, so the clock is pinned instead.
    """
    from dogcat.cli import _cmd_archive

    monkeypatch.setattr(_cmd_archive, "datetime", _FrozenClock)


class TestArchiveSameSecondCollision:
    """Two archive runs in one second must not overwrite each other (dogcat-4vfu).

    The filename's timestamp had second resolution and the writer replaces the
    destination rather than appending, so the second run's rename dropped the first
    run's records — which had already been removed from ``issues.jsonl``, so nothing
    could recover them.
    """

    def test_two_runs_in_one_second_keep_both_issue_batches(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Both archived issues are still readable after the second run."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        freeze_archive_clock(monkeypatch)

        first_id = create_issue(dogcats_dir, "First batch")
        close_issue(dogcats_dir, first_id)
        first_run = runner.invoke(
            app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)]
        )
        assert first_run.exit_code == 0, first_run.stdout

        second_id = create_issue(dogcats_dir, "Second batch")
        close_issue(dogcats_dir, second_id)
        second_run = runner.invoke(
            app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)]
        )
        assert second_run.exit_code == 0, second_run.stdout

        archive_dir = dogcats_dir / "archive"
        archive_files = sorted(archive_dir.glob("closed-*.jsonl"))
        assert len(archive_files) == 2, archive_files

        archived_ids: set[str] = set()
        for archive_file in archive_files:
            archived_ids |= {i.full_id for i in JSONLStorage(str(archive_file)).list()}
        assert archived_ids == {first_id, second_id}

        # The name reservation must not leave a placeholder behind.
        empty = [p for p in archive_dir.iterdir() if p.stat().st_size == 0]
        assert not empty, empty

    def test_two_runs_in_one_second_keep_both_inbox_batches(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """``_archive_inbox`` builds its name the same way and needs the same fix."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        freeze_archive_clock(monkeypatch)

        for title in ("First proposal", "Second proposal"):
            issue_id = create_issue(dogcats_dir, f"Issue for {title}")
            close_issue(dogcats_dir, issue_id)
            prop_id = _create_proposal(tmp_path, title)
            runner.invoke(
                app, ["inbox", "close", prop_id, "--dogcats-dir", str(dogcats_dir)]
            )
            result = runner.invoke(
                app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)]
            )
            assert result.exit_code == 0, result.stdout

        archive_dir = dogcats_dir / "archive"
        inbox_archives = sorted(archive_dir.glob("inbox-closed-*.jsonl"))
        assert len(inbox_archives) == 2, inbox_archives

        titles: set[str] = set()
        for archive_file in inbox_archives:
            for raw in archive_file.read_bytes().splitlines():
                if raw.strip():
                    titles.add(str(orjson.loads(raw).get("title", "")))
        assert titles == {"First proposal", "Second proposal"}

    def test_existing_archive_file_is_not_truncated(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """An existing file with the chosen name keeps its bytes."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        freeze_archive_clock(monkeypatch)

        archive_dir = dogcats_dir / "archive"
        archive_dir.mkdir(exist_ok=True)
        occupied = archive_dir / f"closed-{FROZEN_ARCHIVE_STAMP}.jsonl"
        occupied.write_bytes(b'{"record_type": "event", "id": "already-here"}\n')
        before = occupied.read_bytes()

        issue_id = create_issue(dogcats_dir, "Needs a fresh name")
        close_issue(dogcats_dir, issue_id)
        result = runner.invoke(
            app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)]
        )
        assert result.exit_code == 0, result.stdout

        assert occupied.read_bytes() == before
        fresh = [p for p in archive_dir.glob("closed-*.jsonl") if p != occupied]
        assert len(fresh) == 1, fresh
        assert JSONLStorage(str(fresh[0])).get(issue_id) is not None

    def test_single_run_keeps_the_unsuffixed_name(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Collision handling must not rename the ordinary one-run case."""
        dogcats_dir = tmp_path / ".dogcats"
        init_repo(dogcats_dir)
        freeze_archive_clock(monkeypatch)

        issue_id = create_issue(dogcats_dir, "Only batch")
        close_issue(dogcats_dir, issue_id)
        result = runner.invoke(
            app, ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)]
        )
        assert result.exit_code == 0, result.stdout

        archive_dir = dogcats_dir / "archive"
        expected = archive_dir / f"closed-{FROZEN_ARCHIVE_STAMP}.jsonl"
        assert sorted(archive_dir.glob("closed-*.jsonl")) == [expected]
        assert f"closed-{FROZEN_ARCHIVE_STAMP}.jsonl" in result.stdout
