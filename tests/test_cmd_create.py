"""Tests for dcat CLI commands."""

import json
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.constants import STATUS_OPTIONS

runner = CliRunner()


class TestCLICreate:
    """Test create command."""

    def test_create_issue(self, tmp_path: Path) -> None:
        """Test creating an issue."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Test issue",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "Created" in result.stdout
        assert "Test issue" in result.stdout
        # Default type is task, default priority is 2
        assert "[task, pri 2]" in result.stdout

    def test_create_with_options(self, tmp_path: Path) -> None:
        """Test creating an issue with all options."""
        from dogcat.models import IssueType
        from dogcat.storage import JSONLStorage

        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Bug fix",
                "--type",
                "bug",
                "--priority",
                "1",
                "--owner",
                "dev@example.com",
                "--labels",
                "urgent,backend",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0

        # The persisted record must contain every flag's value — banner-only assertions
        # would pass even if create() dropped flags without an error. (dogcat-4tud)
        storage = JSONLStorage(str(dogcats_dir / "issues.jsonl"))
        issues = [i for i in storage.list() if i.title == "Bug fix"]
        assert len(issues) == 1
        issue = issues[0]
        assert issue.issue_type == IssueType.BUG
        assert issue.priority == 1
        assert issue.owner == "dev@example.com"
        assert sorted(issue.labels) == ["backend", "urgent"]

    def test_create_with_namespace(self, tmp_path: Path) -> None:
        """Test creating an issue with explicit --namespace."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Namespaced issue",
                "--namespace",
                "myproj",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["title"] == "Namespaced issue"
        assert data["namespace"] == "myproj"

    def test_create_json_output(self, tmp_path: Path) -> None:
        """Test create with JSON output."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Test issue",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["title"] == "Test issue"
        assert "id" in data

    def test_create_with_manual(self, tmp_path: Path) -> None:
        """Test create with --manual sets metadata."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Agent skip test",
                "--manual",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["title"] == "Agent skip test"
        assert data["metadata"]["manual"] is True

    def test_create_without_manual_has_empty_metadata(self, tmp_path: Path) -> None:
        """Test create without --manual has empty metadata."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Normal issue",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["metadata"] == {}

    def test_create_with_notes(self, tmp_path: Path) -> None:
        """Test create with --notes option."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Issue with notes",
                "--notes",
                "Some implementation notes",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["notes"] == "Some implementation notes"

    def test_create_missing_title(self, tmp_path: Path) -> None:
        """Test create without title raises error."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            ["create", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code != 0

    def test_create_with_title_flag(self, tmp_path: Path) -> None:
        """Test creating an issue using --title flag instead of positional arg."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                "--title",
                "Title from flag",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["title"] == "Title from flag"

    def test_create_with_title_flag_and_shorthand_rejected(
        self,
        tmp_path: Path,
    ) -> None:
        """Test that create rejects extra positional args (shorthands)."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        # create only accepts one positional arg, so extra args are rejected
        result = runner.invoke(
            app,
            [
                "create",
                "b",
                "1",
                "--title",
                "Bug from flag",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0

    def test_create_with_title_flag_and_positional_title_errors(
        self,
        tmp_path: Path,
    ) -> None:
        """Test that using both positional title and --title flag errors."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                "Positional title",
                "--title",
                "Flag title",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0
        assert "Cannot use both positional title and --title flag" in result.output

    def test_create_priority_shorthand_rejected(self, tmp_path: Path) -> None:
        """Test that create rejects extra positional args (priority shorthand)."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # create only accepts one positional arg
        result = runner.invoke(
            app,
            [
                "create",
                "High priority issue",
                "1",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0

    def test_create_priority_pint_flag(self, tmp_path: Path) -> None:
        """Test creating an issue with -p p1 (pINT notation)."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # p1 notation
        result = runner.invoke(
            app,
            [
                "create",
                "pINT test",
                "-p",
                "p1",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["priority"] == 1

        # p0 notation
        result = runner.invoke(
            app,
            [
                "create",
                "pINT test p0",
                "-p",
                "p0",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["priority"] == 0

        # Bare int still works
        result = runner.invoke(
            app,
            [
                "create",
                "bare int test",
                "-p",
                "3",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["priority"] == 3

        # Invalid pINT
        result = runner.invoke(
            app,
            [
                "create",
                "invalid pINT",
                "-p",
                "p9",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0

    @pytest.mark.parametrize(
        ("name", "expected"),
        [
            ("critical", 0),
            ("high", 1),
            ("medium", 2),
            ("low", 3),
            ("minimal", 4),
        ],
    )
    def test_create_priority_string_name(
        self, tmp_path: Path, name: str, expected: int
    ) -> None:
        """Test creating an issue with -p critical/high/medium/low/minimal."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                f"{name} priority issue",
                "-p",
                name,
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0, f"Failed for {name}: {result.output}"
        data = json.loads(result.stdout)
        assert data["priority"] == expected

    @pytest.mark.parametrize(
        "name",
        ["Critical", "HIGH", "Medium", "LOW", "MINIMAL"],
    )
    def test_create_priority_string_case_insensitive(
        self, tmp_path: Path, name: str
    ) -> None:
        """Test that priority string names are case-insensitive."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                f"{name} case test",
                "-p",
                name,
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0, f"Failed for {name}: {result.output}"

    def test_create_priority_invalid_string(self, tmp_path: Path) -> None:
        """Test that invalid priority string names fail."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                "bad priority",
                "-p",
                "urgent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0

    def test_create_type_shorthand_rejected(self, tmp_path: Path) -> None:
        """Test that create rejects extra positional args (type shorthands)."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        for shorthand in ("b", "f", "e", "s", "q"):
            result = runner.invoke(
                app,
                [
                    "create",
                    "Some issue",
                    shorthand,
                    "--dogcats-dir",
                    str(dogcats_dir),
                ],
            )
            assert result.exit_code != 0, f"shorthand '{shorthand}' was not rejected"

    def test_create_shorthand_and_explicit_option_errors_for_priority(
        self,
        tmp_path: Path,
    ) -> None:
        """Extra positional arg rejected even with explicit --priority."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # create only accepts one positional arg
        result = runner.invoke(
            app,
            [
                "create",
                "Override test",
                "1",
                "--priority",
                "3",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0

    def test_create_shorthand_and_explicit_option_errors_for_type(
        self,
        tmp_path: Path,
    ) -> None:
        """Extra positional arg rejected even with explicit --type."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # create only accepts one positional arg
        result = runner.invoke(
            app,
            [
                "create",
                "Override test",
                "b",
                "--type",
                "feature",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0

    def test_create_shorthand_before_title_rejected(self, tmp_path: Path) -> None:
        """Test that create rejects extra positional args (shorthand before title)."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # create only accepts one positional arg
        result = runner.invoke(
            app,
            [
                "create",
                "0",
                "Critical issue",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0

        result = runner.invoke(
            app,
            ["create", "b", "Bug report", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code != 0

    def test_create_combined_shorthands_rejected(self, tmp_path: Path) -> None:
        """Test that create rejects extra positional args (combined shorthands)."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # create only accepts one positional arg
        result = runner.invoke(
            app,
            [
                "create",
                "0",
                "b",
                "Critical bug",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0

    def test_create_invalid_shorthand_errors(self, tmp_path: Path) -> None:
        """Test that extra positional args cause an error (including invalid ones)."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # create only accepts one positional arg
        result = runner.invoke(
            app,
            ["create", "Invalid title", "p", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code != 0

    def test_create_ambiguous_triple_shorthand_errors(self, tmp_path: Path) -> None:
        """Test that extra positional args are rejected by create."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # create only accepts one positional arg
        result = runner.invoke(
            app,
            ["create", "b", "0", "b", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code != 0

        result = runner.invoke(
            app,
            ["create", "b", "0", "Fix bug", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code != 0

    def test_create_with_initial_status(self, tmp_path: Path) -> None:
        """Test creating an issue with initial status."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # Create with in_progress status
        result = runner.invoke(
            app,
            [
                "create",
                "In progress task",
                "--status",
                "in_progress",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["status"] == "in_progress"

        # Create with blocked status using short flag
        result = runner.invoke(
            app,
            [
                "create",
                "Blocked task",
                "-s",
                "blocked",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["status"] == "blocked"

    def test_create_with_depends_on(self, tmp_path: Path) -> None:
        """Test creating an issue with --depends-on."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # Create parent issue
        result = runner.invoke(
            app,
            ["create", "Parent", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        parent_data = json.loads(result.stdout)
        parent_full_id = f"{parent_data['namespace']}-{parent_data['id']}"

        # Create child that depends on parent
        result = runner.invoke(
            app,
            [
                "create",
                "Child",
                "--depends-on",
                parent_full_id,
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        child_id = result.stdout.split()[2].rstrip(":")

        # Verify dependency was created
        result = runner.invoke(
            app,
            ["dep", child_id, "list", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        deps = json.loads(result.stdout)
        assert len(deps) == 1
        assert deps[0]["depends_on_id"] == parent_full_id

    def test_create_with_depends_on_nonexistent_fails_atomically(
        self,
        tmp_path: Path,
    ) -> None:
        """Test create with --depends-on nonexistent fails without creating issue."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # Try to create issue with nonexistent dependency
        result = runner.invoke(
            app,
            [
                "create",
                "Test issue",
                "--depends-on",
                "nonexistent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 1
        # Error message goes to stderr, captured in result.output
        assert "matched no issue" in result.output

        # Verify no issue was created
        result = runner.invoke(
            app,
            ["list", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        issues = json.loads(result.stdout)
        assert len(issues) == 0

    def test_create_with_blocks_nonexistent_fails_atomically(
        self,
        tmp_path: Path,
    ) -> None:
        """Test that create with --blocks nonexistent fails without creating issue."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # Try to create issue with nonexistent blocks target
        result = runner.invoke(
            app,
            [
                "create",
                "Test issue",
                "--blocks",
                "nonexistent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 1
        # Error message goes to stderr, captured in result.output
        assert "matched no issue" in result.output

        # Verify no issue was created
        result = runner.invoke(
            app,
            ["list", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        issues = json.loads(result.stdout)
        assert len(issues) == 0

    def test_create_with_blocks(self, tmp_path: Path) -> None:
        """Test creating an issue with --blocks."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # Create issue that will be blocked
        result = runner.invoke(
            app,
            ["create", "Blocked", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        blocked_id = json.loads(result.stdout)["id"]

        # Create blocker issue
        result = runner.invoke(
            app,
            [
                "create",
                "Blocker",
                "--blocks",
                blocked_id,
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0

        # Verify dependency was created on the blocked issue
        result = runner.invoke(
            app,
            ["dep", blocked_id, "list", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        deps = json.loads(result.stdout)
        assert len(deps) == 1

    def test_create_with_parent(self, tmp_path: Path) -> None:
        """Test creating an issue with a parent (child issue)."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # Create parent issue
        result = runner.invoke(
            app,
            [
                "create",
                "Parent issue",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        parent_data = json.loads(result.stdout)
        parent_id = parent_data["id"]
        parent_full_id = f"{parent_data['namespace']}-{parent_id}"

        # Create child issue with parent
        result = runner.invoke(
            app,
            [
                "create",
                "Subtask",
                "--parent",
                parent_id,
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        subtask_data = json.loads(result.stdout)
        # Parent is now stored as full ID
        assert subtask_data["parent"] == parent_full_id

    def test_create_with_partial_parent_id_resolves_to_full(
        self,
        tmp_path: Path,
    ) -> None:
        """Test creating issue with partial parent ID resolves to full ID."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # Create parent issue
        result = runner.invoke(
            app,
            [
                "create",
                "Parent issue",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        parent_data = json.loads(result.stdout)
        parent_hash = parent_data["id"]  # e.g., "abc1"
        parent_namespace = parent_data["namespace"]  # e.g., "dc"
        parent_full_id = f"{parent_namespace}-{parent_hash}"

        # Create child issue with partial (hash-only) parent ID
        result = runner.invoke(
            app,
            [
                "create",
                "Subtask",
                "--parent",
                parent_hash,
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        subtask_data = json.loads(result.stdout)
        # Parent should be stored as full ID, not partial
        assert subtask_data["parent"] == parent_full_id

    def test_create_with_nonexistent_parent_fails(self, tmp_path: Path) -> None:
        """Test creating issue with nonexistent parent ID fails."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Subtask",
                "--parent",
                "nonexistent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 1
        assert "Parent issue 'nonexistent' matched no issue" in result.output

    def test_create_auto_populates_owner_and_created_by(self, tmp_path: Path) -> None:
        """Test that create auto-populates owner and created_by from git config."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Auto owner test",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        # Should be auto-populated with git email or username
        assert data["owner"] is not None
        assert data["owner"] != ""
        assert data["created_by"] is not None
        assert data["created_by"] != ""

    def test_create_explicit_owner_overrides_auto(self, tmp_path: Path) -> None:
        """Test that explicit --owner overrides auto-population."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "Explicit owner test",
                "--owner",
                "explicit@example.com",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["owner"] == "explicit@example.com"
        # created_by should still be auto-populated
        assert data["created_by"] is not None

    def test_c_alias_creates_issue(self, tmp_path: Path) -> None:
        """Test that 'c' command is an alias for 'create'."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            ["c", "Alias test issue", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["title"] == "Alias test issue"
        assert data["priority"] == 2
        assert data["issue_type"] == "task"

    def test_c_alias_with_shorthands(self, tmp_path: Path) -> None:
        """Test that 'c' alias works with priority and type shorthands."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "c",
                "0",
                "b",
                "Critical bug",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["title"] == "Critical bug"
        assert data["priority"] == 0
        assert data["issue_type"] == "bug"

    def test_add_alias_creates_issue(self, tmp_path: Path) -> None:
        """Test that 'add' command is an alias for 'create'."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            ["add", "Add alias test", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["title"] == "Add alias test"
        assert data["priority"] == 2
        assert data["issue_type"] == "task"

    def test_add_alias_with_shorthands_rejected(self, tmp_path: Path) -> None:
        """Test that 'add' alias rejects extra positional args like 'create'."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # add only accepts one positional arg (same as create)
        result = runner.invoke(
            app,
            [
                "add",
                "1",
                "f",
                "New feature",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0

    def test_create_title_starting_with_dashes_using_sentinel(
        self,
        tmp_path: Path,
    ) -> None:
        """Test that titles starting with -- work when using -- sentinel."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "--dogcats-dir",
                str(dogcats_dir),
                "--json",
                "--",
                "--tree and --table comparison",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["title"] == "--tree and --table comparison"

    def test_create_options_before_positional_args(self, tmp_path: Path) -> None:
        """Test that options work when placed before positional args."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        result = runner.invoke(
            app,
            [
                "create",
                "--dogcats-dir",
                str(dogcats_dir),
                "--priority",
                "1",
                "--type",
                "bug",
                "--json",
                "Important bug fix",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["title"] == "Important bug fix"
        assert data["priority"] == 1
        assert data["issue_type"] == "bug"


class TestCreateAlignedOptions:
    """Test --design, --external-ref, --duplicate-of on create command."""

    def test_create_with_design(self, tmp_path: Path) -> None:
        """Test creating an issue with --design."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                "Test issue",
                "--design",
                "Use a factory pattern",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["design"] == "Use a factory pattern"

    def test_create_with_external_ref(self, tmp_path: Path) -> None:
        """Test creating an issue with --external-ref."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                "Test issue",
                "--external-ref",
                "https://example.com/issue/42",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["external_ref"] == "https://example.com/issue/42"

    def test_create_with_duplicate_of(self, tmp_path: Path) -> None:
        """Test creating an issue with --duplicate-of."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        # Create original issue
        orig = runner.invoke(
            app,
            ["create", "Original issue", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        orig_data = json.loads(orig.stdout)
        orig_id = f"{orig_data['namespace']}-{orig_data['id']}"

        # Create duplicate
        result = runner.invoke(
            app,
            [
                "create",
                "Duplicate issue",
                "--duplicate-of",
                orig_id,
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert data["duplicate_of"] == orig_id

    def test_create_duplicate_of_nonexistent_fails(self, tmp_path: Path) -> None:
        """Test that --duplicate-of with a nonexistent ID fails."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                "Dup issue",
                "--duplicate-of",
                "nonexistent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 1


class TestEditAlias:
    """Test 'e' alias for edit command."""

    def test_e_alias_routes_to_edit(self, tmp_path: Path) -> None:
        """Test that 'e' command is an alias for 'edit'."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        # Create an issue to edit
        result = runner.invoke(
            app,
            ["create", "Test issue", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        issue_id = json.loads(result.stdout)["id"]

        mock_issue = MagicMock()
        mock_issue.full_id = issue_id
        mock_issue.title = "Edited title"

        with patch(
            "dogcat.tui.editor.edit_issue",
            return_value=mock_issue,
        ) as mock_edit:
            result = runner.invoke(
                app,
                ["e", issue_id, "--dogcats-dir", str(dogcats_dir)],
            )
            assert result.exit_code == 0
            # Pin both args: the issue id we passed AND the storage
            # instance type. The previous assertion compared the second
            # arg against ``mock_edit.call_args[0][1]`` (itself) — a
            # tautology that would pass even if the wrong storage type
            # was forwarded. (dogcat-3ibu)
            from dogcat.storage import JSONLStorage

            mock_edit.assert_called_once()
            call_args = mock_edit.call_args
            assert call_args.args[0] == issue_id
            assert isinstance(call_args.args[1], JSONLStorage)
            assert "Updated" in result.stdout

    def test_e_alias_nonexistent_issue(self, tmp_path: Path) -> None:
        """Test that 'e' alias shows error for nonexistent issue."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            ["e", "nonexistent", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 1
        assert (
            "not found" in result.stdout.lower()
            or "not found" in (result.stderr or "").lower()
        )


class TestCreateBodyAlias:
    """Test --body as hidden alias for --description in create."""

    def test_create_with_body(self, tmp_path: Path) -> None:
        """Test that --body sets the description."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                "Body test",
                "--body",
                "description via body",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        issue_id = result.stdout.split(": ")[0].split()[-1]

        show_result = runner.invoke(
            app,
            ["show", issue_id, "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        data = json.loads(show_result.stdout)
        assert data["description"] == "description via body"

    def test_create_body_and_description_conflict(self, tmp_path: Path) -> None:
        """Test that --body and --description together produce an error."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                "Conflict test",
                "--body",
                "b",
                "--description",
                "d",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 1
        assert "Cannot use both" in result.stderr


class TestCreateStatusValidation:
    """Test that --status on create only accepts user-selectable statuses."""

    @pytest.mark.parametrize("sentinel", ["tombstone", "unknown"])
    def test_create_rejects_sentinel_status(
        self,
        tmp_path: Path,
        sentinel: str,
    ) -> None:
        """Neither Status sentinel may be written through --status."""
        from dogcat.storage import JSONLStorage

        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                "Sentinel status",
                "--status",
                sentinel,
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code != 0
        assert f"Invalid status '{sentinel}'" in result.stderr
        # The message has to name the alternatives, not just reject.
        assert "in_progress" in result.stderr
        assert JSONLStorage(str(dogcats_dir / "issues.jsonl")).list() == []

    @pytest.mark.parametrize("sentinel", ["tombstone", "unknown"])
    def test_c_alias_rejects_sentinel_status(
        self,
        tmp_path: Path,
        sentinel: str,
    ) -> None:
        """The quick-create alias shares the check, not just `create`."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            ["c", "Sentinel status", "-s", sentinel, "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code != 0
        assert f"Invalid status '{sentinel}'" in result.stderr

    @pytest.mark.parametrize(
        "status",
        [value for _label, value in STATUS_OPTIONS],
    )
    def test_create_accepts_every_selectable_status(
        self,
        tmp_path: Path,
        status: str,
    ) -> None:
        """Every value in the help text and the completions still round-trips."""
        from dogcat.storage import JSONLStorage

        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(
            app,
            [
                "create",
                f"Status {status}",
                "--status",
                status,
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0, result.stderr
        issue_id = json.loads(result.stdout)["id"]
        stored = JSONLStorage(str(dogcats_dir / "issues.jsonl")).get(issue_id)
        assert stored is not None
        assert stored.status.value == status

    def test_status_completion_omits_sentinels(self) -> None:
        """Completions, help text and parser must have the same set of values."""
        from dogcat.cli._completions import complete_statuses

        offered = {value for value, _help in complete_statuses("")}
        assert offered == {value for _label, value in STATUS_OPTIONS}
        assert "tombstone" not in offered
        assert "unknown" not in offered


class TestCreateSharedStoreNamespace:
    """The namespace of a new issue when .dogcatrc names a shared store (dogcat-1puc).

    The repo also has a local .dogcats/ that contains only config.local.toml.
    """

    @pytest.fixture
    def shared(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """Create store/ and app/, change to app/ and return the shared store."""
        store_repo = tmp_path / "store"
        app_repo = tmp_path / "app"
        for repo in (store_repo, app_repo):
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, capture_output=True, check=True)
        store = store_repo / ".dogcats"

        monkeypatch.chdir(store_repo)
        self._run("init", "--namespace", "issues")
        monkeypatch.chdir(app_repo)
        self._run("init", "--use-existing-folder", str(store))
        local = app_repo / ".dogcats" / "config.local.toml"
        local.parent.mkdir(exist_ok=True)
        local.write_text("")
        return store

    @staticmethod
    def _run(*args: str) -> str:
        result = runner.invoke(app, list(args))
        assert result.exit_code == 0, result.output
        return result.stdout

    @staticmethod
    def _namespaces(store: Path) -> list[str]:
        from dogcat.storage import JSONLStorage

        return [i.namespace for i in JSONLStorage(str(store / "issues.jsonl")).list()]

    def test_create_uses_the_namespace_of_the_store(self, shared: Path) -> None:
        """The issue gets the store's namespace, and list shows it."""
        self._run("create", "Shared issue")

        assert self._namespaces(shared) == ["issues"]
        assert "Shared issue" in self._run("list")

    def test_new_uses_the_namespace_of_the_store(self, shared: Path) -> None:
        """The editor is opened with the store's namespace."""
        with patch("dogcat.tui.editor.new_issue", return_value=None) as editor:
            self._run("new", "Shared issue")

        storage, namespace = editor.call_args[0]
        assert storage.dogcats_dir.resolve() == shared.resolve()
        assert namespace == "issues"

    def test_local_namespace_is_used_before_the_store(self, shared: Path) -> None:
        """A namespace in the repo's config.local.toml is still used first."""
        self._run("config", "set", "namespace", "backend", "--local")
        self._run("create", "Backend issue")

        assert self._namespaces(shared) == ["backend"]

    def test_namespace_option_is_used_first(self, shared: Path) -> None:
        """--namespace is preferred over both config files."""
        self._run("config", "set", "namespace", "backend", "--local")
        self._run("create", "Other issue", "--namespace", "other")

        assert self._namespaces(shared) == ["other"]
