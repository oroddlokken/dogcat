"""Test for a stash of issue changes that is popped on another branch.

The branch has changed the same file, so git runs the merge driver.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dogcat.constants import MERGE_DRIVER_CMD
from dogcat.models import Issue
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from conftest import GitRepo


def _install_merge_driver(repo: GitRepo) -> None:
    """Configure the dcat-jsonl merge driver in a git repo."""
    repo.git("config", "merge.dcat-jsonl.driver", MERGE_DRIVER_CMD)
    attrs = repo.path / ".gitattributes"
    attrs.write_text(".dogcats/*.jsonl merge=dcat-jsonl\n")
    repo.commit_all("Add merge driver config")


class TestGitStash:
    """Tests for stash/pop/apply with dogcat files."""

    def test_stash_across_branch_switch(self, git_repo: GitRepo) -> None:
        """Stash changes, switch branches, pop on new branch."""
        repo = git_repo
        _install_merge_driver(repo)

        # Create issue on main
        s = repo.storage()
        s.create(Issue(id="mainissue", namespace="test", title="Main Issue"))
        repo.commit_all("Create main issue")

        s = repo.storage()
        s.update("test-mainissue", {"status": "in_progress"})

        # Stash and switch branch
        result = repo.git("stash")
        assert result.returncode == 0

        repo.create_branch("feature-branch")
        repo.switch_branch("feature-branch")

        # Create different issue on feature branch
        s = repo.storage()
        s.create(Issue(id="featureissue", namespace="test", title="Feature Issue"))
        repo.commit_all("Create feature issue")

        # Pop stash from feature branch
        result = repo.git("stash", "pop")
        assert result.returncode == 0, f"Stash pop failed: {result.stdout}"

        # Verify both issues exist and main issue has stashed changes
        storage = JSONLStorage(str(repo.dogcats_dir / "issues.jsonl"))
        issues = storage.list()
        main_issue = next((i for i in issues if i.id == "mainissue"), None)
        feature_issue = next((i for i in issues if i.id == "featureissue"), None)

        assert main_issue is not None
        assert main_issue.status == "in_progress", "Stashed changes should be applied"
        assert feature_issue is not None, "Feature branch issue should exist"
