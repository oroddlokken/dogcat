"""Tests for dcat CLI commands."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from dogcat.cli import app

runner = CliRunner()


class TestCLILabel:
    """Test label command."""

    def test_label_add(self, tmp_path: Path) -> None:
        """Test adding a label."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        create_result = runner.invoke(
            app,
            ["create", "Test issue", "--dogcats-dir", str(dogcats_dir)],
        )
        issue_id = create_result.stdout.split(": ")[0].split()[-1]

        result = runner.invoke(
            app,
            [
                "label",
                issue_id,
                "add",
                "--label",
                "urgent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "Added label" in result.stdout

    def test_label_remove(self, tmp_path: Path) -> None:
        """Test removing a label."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        create_result = runner.invoke(
            app,
            [
                "create",
                "Test issue",
                "--labels",
                "urgent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        issue_id = create_result.stdout.split(": ")[0].split()[-1]

        result = runner.invoke(
            app,
            [
                "label",
                issue_id,
                "remove",
                "--label",
                "urgent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "Removed label" in result.stdout

    def test_label_add_emits_event(self, tmp_path: Path) -> None:
        """`dcat label add` should record a labels change in dcat history."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])
        create_result = runner.invoke(
            app,
            ["create", "Track me", "--dogcats-dir", str(dogcats_dir)],
        )
        issue_id = create_result.stdout.split(": ")[0].split()[-1]

        runner.invoke(
            app,
            [
                "label",
                issue_id,
                "add",
                "--label",
                "urgent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        result = runner.invoke(
            app,
            ["history", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        events = json.loads(result.stdout)
        label_changes = [ev for ev in events if "labels" in ev.get("changes", {})]
        assert label_changes, f"expected a labels event, got {events}"
        assert label_changes[0]["changes"]["labels"]["new"] == ["urgent"]

    def test_label_remove_emits_event(self, tmp_path: Path) -> None:
        """`dcat label remove` should record a labels change in dcat history."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])
        create_result = runner.invoke(
            app,
            [
                "create",
                "Track me",
                "--labels",
                "urgent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        issue_id = create_result.stdout.split(": ")[0].split()[-1]

        runner.invoke(
            app,
            [
                "label",
                issue_id,
                "remove",
                "--label",
                "urgent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        result = runner.invoke(
            app,
            ["history", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        events = json.loads(result.stdout)
        # Find the update event (not the create)
        update_changes = [
            ev["changes"]
            for ev in events
            if ev["event_type"] == "updated" and "labels" in ev.get("changes", {})
        ]
        assert update_changes, f"expected a labels update event, got {events}"
        assert update_changes[0]["labels"]["old"] == ["urgent"]
        assert update_changes[0]["labels"]["new"] == []

    def test_label_list(self, tmp_path: Path) -> None:
        """Test listing labels."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        create_result = runner.invoke(
            app,
            [
                "create",
                "Test issue",
                "--labels",
                "urgent,backend",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        issue_id = create_result.stdout.split(": ")[0].split()[-1]

        result = runner.invoke(
            app,
            [
                "label",
                issue_id,
                "list",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "urgent" in result.stdout
        assert "backend" in result.stdout

    def test_update_manual(self, tmp_path: Path) -> None:
        """Test updating issue with --manual flag."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # Create issue without manual
        create_result = runner.invoke(
            app,
            ["create", "Test issue", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        data = json.loads(create_result.stdout)
        issue_id = data["id"]
        assert data["metadata"] == {}

        # Update to set manual
        runner.invoke(
            app,
            ["update", issue_id, "--manual", "--dogcats-dir", str(dogcats_dir)],
        )

        # Verify manual is set
        show_result = runner.invoke(
            app,
            ["show", issue_id, "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        data = json.loads(show_result.stdout)
        assert data["metadata"]["manual"] is True

        # Update to remove manual
        runner.invoke(
            app,
            ["update", issue_id, "--no-manual", "--dogcats-dir", str(dogcats_dir)],
        )

        # Verify manual is removed
        show_result = runner.invoke(
            app,
            ["show", issue_id, "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        data = json.loads(show_result.stdout)
        assert "manual" not in data["metadata"]


class TestLabelsCommand:
    """Test dcat labels command."""

    def test_labels_shows_all(self, tmp_path: Path) -> None:
        """Test that labels command shows all labels with counts."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        runner.invoke(
            app,
            [
                "create",
                "Issue 1",
                "--labels",
                "backend,urgent",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        runner.invoke(
            app,
            [
                "create",
                "Issue 2",
                "--labels",
                "backend,frontend",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        result = runner.invoke(app, ["labels", "--dogcats-dir", str(dogcats_dir)])
        assert result.exit_code == 0
        assert "backend (2)" in result.stdout
        assert "urgent (1)" in result.stdout
        assert "frontend (1)" in result.stdout

    def test_labels_json(self, tmp_path: Path) -> None:
        """Test labels command with --json output."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        runner.invoke(
            app,
            [
                "create",
                "Issue 1",
                "--labels",
                "backend",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        result = runner.invoke(
            app,
            ["labels", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        import json

        data = json.loads(result.stdout)
        assert len(data) == 1
        assert data[0]["label"] == "backend"
        assert data[0]["count"] == 1

    def test_labels_empty(self, tmp_path: Path) -> None:
        """Test labels command with no labels."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        result = runner.invoke(app, ["labels", "--dogcats-dir", str(dogcats_dir)])
        assert result.exit_code == 0
        # Both label empty states now read "No labels"; the two used to
        # differ by one word for the same condition.
        assert "No labels" in result.stdout


class TestLabelAuthor:
    """The name saved when a label is added or removed."""

    @pytest.mark.parametrize("action", ["add", "remove"])
    @pytest.mark.parametrize(
        ("by_args", "expected"),
        [([], "me@example.com"), (["--by", "carol"], "carol")],
    )
    def test_author_is_not_the_previous_editor(
        self, tmp_path: Path, action: str, by_args: list[str], expected: str
    ) -> None:
        """The issue and the event name who changed the label."""
        dogcats_dir = tmp_path / ".dogcats"
        store = ["--dogcats-dir", str(dogcats_dir)]
        runner.invoke(app, ["init", *store])
        created = runner.invoke(app, ["create", "Test", "--labels", "old", *store])
        issue_id = created.stdout.split(": ")[0].split()[-1]
        runner.invoke(app, ["update", issue_id, "--title", "x", "--by", "bob", *store])

        name = "new" if action == "add" else "old"
        with patch(
            "dogcat.cli._cmd_label.get_default_operator",
            return_value="me@example.com",
        ):
            result = runner.invoke(
                app, ["label", issue_id, action, "-l", name, *by_args, *store]
            )
        assert result.exit_code == 0

        lines = (dogcats_dir / "issues.jsonl").read_text().splitlines()
        records = [json.loads(line) for line in lines]
        issue = [r for r in records if r.get("record_type") == "issue"][-1]
        event = [r for r in records if r.get("record_type") == "event"][-1]
        assert issue["updated_by"] == expected
        assert event["by"] == expected
