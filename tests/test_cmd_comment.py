"""Tests for dcat CLI commands."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from typer.testing import CliRunner

from dogcat.cli import app

if TYPE_CHECKING:
    from pathlib import Path

    from typer.testing import Result

runner = CliRunner()


class TestCLIComments:
    """Test comment functionality."""

    def test_comment_add(self, tmp_path: Path) -> None:
        """Test adding a comment to an issue."""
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
                "comment",
                issue_id,
                "add",
                "--text",
                "Test comment",
                "--by",
                "testuser",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "Added comment" in result.stdout

    def test_comment_add_with_short_id_uses_full_id(self, tmp_path: Path) -> None:
        """A shortened issue ID gives the same comment ID prefix (dogcat-6dov)."""
        dogcats_dir = tmp_path / ".dogcats"
        store_args = ["--dogcats-dir", str(dogcats_dir)]
        runner.invoke(app, ["init", *store_args])
        created = runner.invoke(app, ["create", "Test issue", "--json", *store_args])
        issue = json.loads(created.stdout)
        full_id = f"{issue['namespace']}-{issue['id']}"

        for typed_id in (full_id, issue["id"]):
            result = runner.invoke(
                app, ["comment", typed_id, "add", "-t", "text", *store_args]
            )
            assert result.exit_code == 0

        listed = runner.invoke(app, ["comment", full_id, "list", "--json", *store_args])
        ids = [c["id"] for c in json.loads(listed.stdout)]
        assert ids == [f"{full_id}-c1", f"{full_id}-c2"]

    def test_comment_add_accepts_m_flag(self, tmp_path: Path) -> None:
        """`-m` works as an alias for --text on comment add.

        git/gh/hg all use -m for messages, so callers type it by reflex; before the
        alias, `-m` exited 2 with "No such option" and callers that did not check the
        exit code lost the comment (dogcat-3qt2).
        """
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])

        create_result = runner.invoke(
            app,
            ["create", "Test issue", "--dogcats-dir", str(dogcats_dir)],
        )
        issue_id = create_result.stdout.split(": ")[0].split()[-1]

        result = runner.invoke(
            app,
            [
                "comment",
                issue_id,
                "add",
                "-m",
                "Comment via -m",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "Added comment" in result.stdout

        list_result = runner.invoke(
            app,
            ["comment", issue_id, "list", "--dogcats-dir", str(dogcats_dir)],
        )
        assert "Comment via -m" in list_result.stdout

    def test_comment_stores_full_issue_id(self, tmp_path: Path) -> None:
        """Test that comment stores full issue ID, not partial."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(
            app,
            ["init", "--dogcats-dir", str(dogcats_dir)],
        )

        # Create issue and get full ID
        create_result = runner.invoke(
            app,
            ["create", "Test issue", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        issue_data = json.loads(create_result.stdout)
        hash_only = issue_data["id"]  # e.g., "abc1"
        namespace = issue_data["namespace"]  # e.g., "dc"
        full_id = f"{namespace}-{hash_only}"

        # Add comment using partial (hash-only) ID
        result = runner.invoke(
            app,
            [
                "comment",
                hash_only,
                "add",
                "--text",
                "Test comment",
                "--json",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0

        # Get the issue and verify comment has full issue_id
        show_result = runner.invoke(
            app,
            ["show", full_id, "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        show_data = json.loads(show_result.stdout)
        assert len(show_data["comments"]) == 1
        # Comment's issue_id should be the full ID, not the partial
        assert show_data["comments"][0]["issue_id"] == full_id

    def test_comment_list(self, tmp_path: Path) -> None:
        """Test listing comments for an issue."""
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

        # Add comments
        runner.invoke(
            app,
            [
                "comment",
                issue_id,
                "add",
                "--text",
                "First comment",
                "--by",
                "user1",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        runner.invoke(
            app,
            [
                "comment",
                issue_id,
                "add",
                "--text",
                "Second comment",
                "--by",
                "user2",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        result = runner.invoke(
            app,
            ["comment", issue_id, "list", "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "First comment" in result.stdout
        assert "Second comment" in result.stdout

    def test_show_displays_comments(self, tmp_path: Path) -> None:
        """Test that show command displays comments."""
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

        # Add comment
        runner.invoke(
            app,
            [
                "comment",
                issue_id,
                "add",
                "--text",
                "Test comment",
                "--by",
                "testuser",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        result = runner.invoke(
            app,
            ["show", issue_id, "--dogcats-dir", str(dogcats_dir)],
        )
        assert result.exit_code == 0
        assert "Comments:" in result.stdout
        assert "Test comment" in result.stdout

    def test_comment_delete(self, tmp_path: Path) -> None:
        """Test deleting a comment."""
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

        # Add comment
        runner.invoke(
            app,
            [
                "comment",
                issue_id,
                "add",
                "--text",
                "Comment to delete",
                "--by",
                "testuser",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )

        # Get comment ID
        list_result = runner.invoke(
            app,
            ["comment", issue_id, "list", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        comments = json.loads(list_result.stdout)
        comment_id = comments[0]["id"]

        # Delete comment
        result = runner.invoke(
            app,
            [
                "comment",
                issue_id,
                "delete",
                "--comment-id",
                comment_id,
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0
        assert "Deleted comment" in result.stdout


def _add_comment(dogcats_dir: Path, issue_id: str, text: str) -> None:
    """Add a comment to an issue and assert success."""
    result = runner.invoke(
        app,
        [
            "comment",
            issue_id,
            "add",
            "--text",
            text,
            "--by",
            "tester",
            "--dogcats-dir",
            str(dogcats_dir),
        ],
    )
    assert result.exit_code == 0, result.stdout


def _comment_count(dogcats_dir: Path, issue_id: str) -> int:
    """Return the number of comments via the JSON list output."""
    result = runner.invoke(
        app,
        [
            "comment",
            issue_id,
            "list",
            "--json",
            "--dogcats-dir",
            str(dogcats_dir),
        ],
    )
    assert result.exit_code == 0, result.stdout
    return len(json.loads(result.stdout))


class TestCommentLifecycleFlow:
    """Comments must be kept through close/reopen/archive/rename-namespace.

    A regression that wiped comments on a status transition or a
    namespace rename would only show up across this whole flow — each
    step in isolation already had coverage. (dogcat-2mv7)
    """

    def test_comments_survive_full_lifecycle(self, tmp_path: Path) -> None:
        """Three comments added across status transitions are all kept."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])
        create_result = runner.invoke(
            app,
            ["create", "Lifecycle issue", "--dogcats-dir", str(dogcats_dir)],
        )
        issue_id = create_result.stdout.split(": ")[0].split()[-1]

        _add_comment(dogcats_dir, issue_id, "first")

        # Transition: open → in_progress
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
        _add_comment(dogcats_dir, issue_id, "second")

        # Transition: in_progress → closed
        runner.invoke(
            app,
            ["close", issue_id, "--dogcats-dir", str(dogcats_dir)],
        )
        # Comments must still be listed after close.
        assert _comment_count(dogcats_dir, issue_id) == 2

        # Transition: closed → open
        runner.invoke(
            app,
            ["reopen", issue_id, "--dogcats-dir", str(dogcats_dir)],
        )
        _add_comment(dogcats_dir, issue_id, "third")
        assert _comment_count(dogcats_dir, issue_id) == 3

    def test_comments_survive_archive(self, tmp_path: Path) -> None:
        """Archived issues retain every comment in the archive file.

        Reading the archive file directly (rather than the live
        ``issues.jsonl``) is the whole point: a regression that dropped
        comments during the split-rewrite step would only show up here.
        """
        from dogcat.storage import JSONLStorage

        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])
        create_result = runner.invoke(
            app,
            ["create", "To be archived", "--dogcats-dir", str(dogcats_dir)],
        )
        issue_id = create_result.stdout.split(": ")[0].split()[-1]

        _add_comment(dogcats_dir, issue_id, "alpha")
        _add_comment(dogcats_dir, issue_id, "beta")
        _add_comment(dogcats_dir, issue_id, "gamma")

        runner.invoke(app, ["close", issue_id, "--dogcats-dir", str(dogcats_dir)])

        archive_result = runner.invoke(
            app,
            ["archive", "--yes", "--dogcats-dir", str(dogcats_dir)],
        )
        assert archive_result.exit_code == 0, archive_result.stdout

        # Locate the archive file and load it through JSONLStorage.
        archive_dir = dogcats_dir / "archive"
        archive_files = list(archive_dir.glob("closed-*.jsonl"))
        assert len(archive_files) == 1, archive_files
        archived = JSONLStorage(str(archive_files[0]))
        issue = archived.get(issue_id)
        assert issue is not None, "archived issue not loadable"
        comment_texts = [c.text for c in issue.comments]
        assert comment_texts == ["alpha", "beta", "gamma"]

    def test_comments_survive_rename_namespace(self, tmp_path: Path) -> None:
        """rename-namespace preserves every comment on every issue."""
        from dogcat.config import DogcatConfig, save_config

        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])
        save_config(str(dogcats_dir), DogcatConfig.from_dict({"namespace": "old"}))

        create_result = runner.invoke(
            app,
            ["create", "Rename issue", "--dogcats-dir", str(dogcats_dir)],
        )
        issue_id = create_result.stdout.split(": ")[0].split()[-1]

        _add_comment(dogcats_dir, issue_id, "before-rename-1")
        _add_comment(dogcats_dir, issue_id, "before-rename-2")

        result = runner.invoke(
            app,
            [
                "rename-namespace",
                "old",
                "new",
                "--dogcats-dir",
                str(dogcats_dir),
            ],
        )
        assert result.exit_code == 0, result.stdout

        # Issue's full_id now uses the new namespace.
        new_id = issue_id.replace("old-", "new-", 1)
        count = _comment_count(dogcats_dir, new_id)
        assert count == 2, f"expected 2 comments after rename, got {count}"


def _comment_ids(dogcats_dir: Path, issue_id: str) -> list[str]:
    """Return the comment ids in stored order via the JSON list output."""
    result = runner.invoke(
        app,
        ["comment", issue_id, "list", "--json", "--dogcats-dir", str(dogcats_dir)],
    )
    assert result.exit_code == 0, result.stdout
    return [c["id"] for c in json.loads(result.stdout)]


def _delete_comment(dogcats_dir: Path, issue_id: str, comment_id: str) -> Result:
    """Run ``comment delete -c`` and return the raw result."""
    return runner.invoke(
        app,
        [
            "comment",
            issue_id,
            "delete",
            "-c",
            comment_id,
            "--dogcats-dir",
            str(dogcats_dir),
        ],
    )


class TestCommentIdsAfterDelete:
    """Deleting a comment must not free its number for reuse (dogcat-1nx3)."""

    def _issue(self, tmp_path: Path) -> tuple[Path, str]:
        """Init a store with one issue and return (dogcats_dir, issue_id)."""
        dogcats_dir = tmp_path / ".dogcats"
        runner.invoke(app, ["init", "--dogcats-dir", str(dogcats_dir)])
        create_result = runner.invoke(
            app, ["create", "Comment ids", "--dogcats-dir", str(dogcats_dir)]
        )
        return dogcats_dir, create_result.stdout.split(": ")[0].split()[-1]

    def test_add_delete_add_gives_unique_ids(self, tmp_path: Path) -> None:
        """Add, delete the first, add again: the new id is above the highest."""
        dogcats_dir, issue_id = self._issue(tmp_path)
        _add_comment(dogcats_dir, issue_id, "a")
        _add_comment(dogcats_dir, issue_id, "b")
        before = _comment_ids(dogcats_dir, issue_id)
        assert [i.rsplit("-", 1)[1] for i in before] == ["c1", "c2"]

        assert _delete_comment(dogcats_dir, issue_id, before[0]).exit_code == 0
        _add_comment(dogcats_dir, issue_id, "c")

        after = _comment_ids(dogcats_dir, issue_id)
        assert len(after) == len(set(after)) == 2
        # The remaining comment keeps its id; the new one is numbered c3.
        assert after[0] == before[1]
        assert after[1].endswith("-c3")

    def test_delete_latest_then_add_does_not_reuse(self, tmp_path: Path) -> None:
        """After a middle delete, the next id is above the highest remaining one."""
        dogcats_dir, issue_id = self._issue(tmp_path)
        for text in ("a", "b", "c"):
            _add_comment(dogcats_dir, issue_id, text)
        ids = _comment_ids(dogcats_dir, issue_id)
        assert _delete_comment(dogcats_dir, issue_id, ids[1]).exit_code == 0
        _add_comment(dogcats_dir, issue_id, "d")
        after = _comment_ids(dogcats_dir, issue_id)
        assert [i.rsplit("-", 1)[1] for i in after] == ["c1", "c3", "c4"]

    def test_delete_duplicate_id_removes_oldest_and_warns(self, tmp_path: Path) -> None:
        """A store with two comments on one id (pre-fix data) deletes one at a time."""
        from dogcat.models import Comment
        from dogcat.storage import JSONLStorage

        dogcats_dir, issue_id = self._issue(tmp_path)
        storage = JSONLStorage(str(dogcats_dir / "issues.jsonl"))
        issue = storage.get(issue_id)
        assert issue is not None
        dup = f"{issue_id}-c2"
        issue.comments.extend(
            [
                Comment(id=dup, issue_id=issue.full_id, author="t", text="first"),
                Comment(id=dup, issue_id=issue.full_id, author="t", text="second"),
            ]
        )
        storage.update(issue_id, {"comments": issue.comments})

        result = _delete_comment(dogcats_dir, issue_id, dup)
        assert result.exit_code == 0
        assert "1 still use it" in result.stderr
        listed = runner.invoke(
            app,
            ["comment", issue_id, "list", "--json", "--dogcats-dir", str(dogcats_dir)],
        )
        remaining = json.loads(listed.stdout)
        assert [c["text"] for c in remaining] == ["second"]

        result = _delete_comment(dogcats_dir, issue_id, dup)
        assert result.exit_code == 0
        assert "still use it" not in result.stderr
        assert _comment_ids(dogcats_dir, issue_id) == []
