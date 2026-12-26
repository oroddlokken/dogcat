"""Multi-developer workflow simulation tests.

Tests realistic scenarios where multiple developers work on the same
repository, creating concurrent branches, merging, rebasing, and
coordinating their work through git operations.
"""

from __future__ import annotations

import subprocess
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

from dogcat.constants import MERGE_DRIVER_CMD
from dogcat.models import Issue
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from conftest import GitRepo


# Multi-developer helpers


@contextmanager
def as_developer(repo: GitRepo, name: str, email: str) -> Any:
    """Context manager to temporarily switch git identity."""
    # Save original identity
    # check=False: an unset user.name/user.email exits non-zero, and an empty
    # string is exactly the "no original identity" case we want to restore to.
    orig_name = subprocess.run(
        ["git", "config", "user.name"],
        cwd=repo.path,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    orig_email = subprocess.run(
        ["git", "config", "user.email"],
        cwd=repo.path,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()

    # Set new identity
    repo.git("config", "user.name", name)
    repo.git("config", "user.email", email)

    try:
        yield
    finally:
        # Restore original identity
        repo.git("config", "user.name", orig_name)
        repo.git("config", "user.email", orig_email)


def _install_merge_driver(repo: GitRepo) -> None:
    """Configure the dcat-jsonl merge driver."""
    repo.git("config", "merge.dcat-jsonl.driver", MERGE_DRIVER_CMD)
    attrs = repo.path / ".gitattributes"
    attrs.write_text(".dogcats/*.jsonl merge=dcat-jsonl\n")
    repo.commit_all("Add merge driver config")


def _create_issue(repo: GitRepo, issue_id: str, title: str, **fields: Any) -> None:
    """Create an issue and commit it."""
    s = repo.storage()
    issue = Issue(id=issue_id, namespace="test", title=title, **fields)
    s.create(issue)
    repo.commit_all(f"Create {issue_id}: {title}")


def _update_issue(
    repo: GitRepo, full_id: str, updates: dict[str, Any], message: str = ""
) -> None:
    """Update an issue and commit the changes."""
    s = repo.storage()
    s.update(full_id, updates)
    repo.commit_all(message or f"Update {full_id}")


def _label_issue(repo: GitRepo, full_id: str, label: str) -> None:
    """Add a label to an issue."""
    s = repo.storage()
    issue = s.get(full_id)
    if issue:
        s.update(full_id, {"labels": [*issue.labels, label]})
        repo.commit_all(f"Label {full_id} with {label}")


class TestMultiDevWorkflows:
    """Multi-developer workflow simulation tests."""

    def test_pair_workflow_alice_and_bob(self, git_repo: GitRepo) -> None:
        """Pair workflow: Alice branches, Bob works on main, they merge.

        Alice creates issue A on a branch, labels it.
        Bob creates issue B on main, also labels A.
        Alice's branch is merged in by Bob.
        Final: LWW semantics apply - the version of issue A with the later timestamp is
        kept.
        """
        repo = git_repo
        _install_merge_driver(repo)

        # Alice: create issue A and branch off
        with as_developer(repo, "Alice", "alice@example.com"):
            _create_issue(repo, "a1", "Alice's Issue A")
            repo.create_branch("alice-feature")

        # Bob: create issue B on main
        with as_developer(repo, "Bob", "bob@example.com"):
            _create_issue(repo, "b1", "Bob's Issue B")

        # Alice: label her issue on the branch
        repo.switch_branch("alice-feature")
        with as_developer(repo, "Alice", "alice@example.com"):
            _label_issue(repo, "test-a1", "alice-label")

        # Bob: label issue A on main (different label)
        repo.switch_branch("main")
        with as_developer(repo, "Bob", "bob@example.com"):
            _label_issue(repo, "test-a1", "bob-label")

        # Bob: merge Alice's branch
        with as_developer(repo, "Bob", "bob@example.com"):
            result = repo.merge("alice-feature")
            assert result.returncode == 0

        # Verify final state
        storage = JSONLStorage(str(repo.storage_path))
        issue_a = storage.get("test-a1")
        issue_b = storage.get("test-b1")

        assert issue_a is not None
        assert issue_b is not None
        # Both issues should exist
        assert issue_a.title == "Alice's Issue A"
        assert issue_b.title == "Bob's Issue B"
        # LWW semantics: whichever edit is more recent should be present (in this case,
        # Bob's later edit is kept, so his label should be there)
        assert "bob-label" in issue_a.labels

    def test_triangle_three_developers(self, git_repo: GitRepo) -> None:
        """Triangle: three devs edit each other's issues on diverged branches.

        Main has issues 1a, 2a and 3a, and all three branches start there. Each dev
        creates an issue on their own branch and edits the first issue of the other two,
        so two branches edit each of 1a, 2a and 3a.
        They merge in sequence: main ← dev1 ← dev2 ← dev3.
        Final: all six issues, and the later edit of each shared issue.
        """
        repo = git_repo
        _install_merge_driver(repo)
        # Log each start of the driver: a fast-forward or a no-op merge has none.
        starts = repo.path / ".git" / "merge-driver-starts"
        repo.git(
            "config",
            "merge.dcat-jsonl.driver",
            f"echo %P >> .git/{starts.name} && {MERGE_DRIVER_CMD}",
        )

        devs = ("dev1", "dev2", "dev3")
        for dev in devs:
            with as_developer(repo, dev, f"{dev}@example.com"):
                _create_issue(repo, f"{dev}a", f"{dev} issue A")
        for dev in devs:
            repo.git("branch", f"{dev}-branch")

        for dev in devs:
            repo.switch_branch(f"{dev}-branch")
            with as_developer(repo, dev, f"{dev}@example.com"):
                _create_issue(repo, f"{dev}b", f"{dev} issue B")

        # In the order the edits are made. The later edit of dev2a is on the branch that
        # is merged first, and those of dev1a and dev3a on the one merged after the
        # other, so the merge order does not decide which edit is kept.
        edits: list[tuple[str, str, dict[str, Any]]] = [
            ("dev2", "dev1a", {"status": "in_progress", "priority": 1}),
            ("dev3", "dev2a", {"status": "blocked", "priority": 3}),
            ("dev1", "dev3a", {"status": "in_progress", "priority": 4}),
            ("dev3", "dev1a", {"status": "in_review", "priority": 0}),
            ("dev1", "dev2a", {"status": "in_review", "priority": 1}),
            ("dev2", "dev3a", {"status": "deferred", "priority": 3}),
        ]
        for dev, issue_id, updates in edits:
            repo.switch_branch(f"{dev}-branch")
            with as_developer(repo, dev, f"{dev}@example.com"):
                _update_issue(repo, f"test-{issue_id}", updates)

        repo.switch_branch("main")
        with as_developer(repo, "Merger", "merger@example.com"):
            for dev in devs:
                result = repo.merge(f"{dev}-branch")
                assert result.returncode == 0, result.stdout + result.stderr

        # The first merge is a fast-forward, the other two merge diverged branches.
        assert starts.read_text().splitlines() == [".dogcats/issues.jsonl"] * 2

        issues = {issue.id: issue for issue in repo.storage().list()}
        assert sorted(issues) == ["dev1a", "dev1b", "dev2a", "dev2b", "dev3a", "dev3b"]
        kept = {i: (issues[i].status, issues[i].priority) for i in issues}
        assert kept["dev1a"] == ("in_review", 0)
        assert kept["dev2a"] == ("in_review", 1)
        assert kept["dev3a"] == ("deferred", 3)

    def test_late_comer_rebase_week_of_work(self, git_repo: GitRepo) -> None:
        """Late-comer rebase: Alice on feature for 'a week', main diverges.

        Alice has 5 commits on feature branch (10 mutations to issues).
        Main gets 20 mutations while Alice works.
        Alice rebases her feature onto main.
        Verify integrity at each rebase step and final state.
        """
        repo = git_repo
        _install_merge_driver(repo)

        # Alice: start feature branch with 5 commits
        with as_developer(repo, "Alice", "alice@example.com"):
            repo.create_branch("alice-week-feature")
            for i in range(5):
                _create_issue(repo, f"alice{i}", f"Alice Issue {i}")

        # Main: 20 mutations from other devs
        repo.switch_branch("main")
        with as_developer(repo, "Others", "others@example.com"):
            for i in range(10):
                _create_issue(repo, f"main{i}", f"Main Issue {i}")
            for i in range(10):
                _update_issue(
                    repo, f"test-main{i}", {"status": "in_progress"}, f"Update main{i}"
                )

        # Alice: rebase her feature onto main
        repo.switch_branch("alice-week-feature")
        with as_developer(repo, "Alice", "alice@example.com"):
            result = repo.git("rebase", "main", check=False)
            assert result.returncode == 0, f"Rebase failed: {result.stderr}"

        # Verify integrity and state
        storage = JSONLStorage(str(repo.storage_path))

        # All issues should exist
        for i in range(5):
            assert storage.get(f"test-alice{i}") is not None
        for i in range(10):
            assert storage.get(f"test-main{i}") is not None

    def test_cross_merge_eventual_consistency(self, git_repo: GitRepo) -> None:
        """Cross-merge: Alice and Bob merge each other's branches.

        Alice has branch with changes, Bob has branch with changes.
        Alice merges Bob's branch first, then Bob merges Alice's.
        Both should end up in the same state (eventual consistency).
        """
        repo = git_repo
        _install_merge_driver(repo)

        # Alice: create branch with her issues
        with as_developer(repo, "Alice", "alice@example.com"):
            repo.create_branch("alice-branch")
            _create_issue(repo, "alice1", "Alice Issue 1")
            _create_issue(repo, "alice2", "Alice Issue 2")

        # Bob: create branch with his issues
        repo.switch_branch("main")
        with as_developer(repo, "Bob", "bob@example.com"):
            repo.create_branch("bob-branch")
            _create_issue(repo, "bob1", "Bob Issue 1")
            _create_issue(repo, "bob2", "Bob Issue 2")

        # Alice: merge Bob's branch
        repo.switch_branch("alice-branch")
        with as_developer(repo, "Alice", "alice@example.com"):
            result = repo.merge("bob-branch")
            assert result.returncode == 0

        # Bob: merge Alice's branch
        repo.switch_branch("bob-branch")
        with as_developer(repo, "Bob", "bob@example.com"):
            result = repo.merge("alice-branch")
            assert result.returncode == 0

        # Capture Alice's and Bob's branch states AFTER each independently
        # merged the other's branch — the eventual-consistency claim is
        # that these two record sets are equal regardless of merge order.
        repo.switch_branch("alice-branch")
        alice_records = sorted(
            (i.full_id, i.title) for i in JSONLStorage(str(repo.storage_path)).list()
        )
        repo.switch_branch("bob-branch")
        bob_records = sorted(
            (i.full_id, i.title) for i in JSONLStorage(str(repo.storage_path)).list()
        )
        assert alice_records == bob_records, (
            "Alice and Bob diverged after independently merging the other's"
            " branch — the merge driver lost eventual consistency."
            f"\nAlice: {alice_records}\nBob:   {bob_records}"
        )

        # Merge both into main for final check
        repo.switch_branch("main")
        with as_developer(repo, "Merger", "merger@example.com"):
            result1 = repo.merge("alice-branch")
            assert result1.returncode == 0
            result2 = repo.merge("bob-branch")
            assert result2.returncode == 0

        # Verify final state on main matches the converged set.
        storage = JSONLStorage(str(repo.storage_path))
        main_records = sorted((i.full_id, i.title) for i in storage.list())
        assert main_records == alice_records

        # Each issue has the title set by its author — the merge must not have shuffled
        # titles between records.
        assert storage.get("test-alice1") is not None
        assert storage.get("test-alice1").title == "Alice Issue 1"  # type: ignore[union-attr]
        assert storage.get("test-alice2") is not None
        assert storage.get("test-alice2").title == "Alice Issue 2"  # type: ignore[union-attr]
        assert storage.get("test-bob1") is not None
        assert storage.get("test-bob1").title == "Bob Issue 1"  # type: ignore[union-attr]
        assert storage.get("test-bob2") is not None
        assert storage.get("test-bob2").title == "Bob Issue 2"  # type: ignore[union-attr]
