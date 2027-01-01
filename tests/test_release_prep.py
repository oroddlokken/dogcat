"""Tests for scripts/release-prep against a local bare-repo remote.

Two cases are the v0.14.2 failure: a release branch that exists on the
remote but not in the clone, and a rejected branch push that had already
published its RC tag. The others are the v0.17.0-rc.1 failure: a tag
pushed for a commit that then failed CI.
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Sequence

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
SCRIPT = SCRIPTS / "release-prep"

_GIT_ENV = {
    **os.environ,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
    "GIT_TERMINAL_PROMPT": "0",
}

CHANGELOG = "# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- Something\n"


def _git(cwd: Path, *args: str, check: bool = True) -> str:
    """Run git in cwd and return stdout."""
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=check,
        env=_GIT_ENV,
    )
    return result.stdout.strip()


def _make_gh_stub(
    bin_dir: Path, *, runs: str | None = None, watch: str = "exit 0"
) -> None:
    """Put a `gh` on PATH that reports no PR and creates a fake one.

    A real gh would try to reach GitHub. ``runs`` is the list of CI runs on main, one
    "commit id" per line, and by default main has one. ``watch`` is the body of
    ``gh run watch``.
    """
    bin_dir.mkdir(parents=True, exist_ok=True)
    stub = bin_dir / "gh"
    stub.write_text(
        "#!/usr/bin/env bash\n"
        'if [[ "$1 $2" == "pr create" ]]; then\n'
        '    echo "https://example.invalid/pr/1"\n'
        "    exit 0\n"
        "fi\n"
        'if [[ "$1 $2" == "run list" ]]; then\n'
        + (
            '    echo "$(git rev-parse main) 1"\n'
            if runs is None
            else f"    printf '%s' '{runs}'\n"
        )
        + "    exit 0\n"
        "fi\n"
        f'if [[ "$1 $2" == "run watch" ]]; then\n    {watch}\nfi\n'
        "exit 1\n",
    )
    stub.chmod(0o755)


def _make_just_stub(bin_dir: Path, body: str) -> None:
    """Put a `just` on PATH, in place of the lint and test recipes."""
    stub = bin_dir / "just"
    stub.write_text(f"#!/usr/bin/env bash\n{body}\n")
    stub.chmod(0o755)


def _commit(repo: Path, name: str, *, push: bool = True) -> str:
    """Commit a file on main and return the commit."""
    path = repo / name
    path.parent.mkdir(exist_ok=True)
    path.write_text("x\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", f"Add {name}")
    if push:
        _git(repo, "push", "origin", "main")
    return _git(repo, "rev-parse", "HEAD")


def _assert_nothing_published(remote: Path) -> None:
    """Assert that the remote has neither a tag nor a release branch."""
    assert _git(remote, "tag", "-l") == ""
    assert _git(remote, "branch", "--list", "release/*") == ""


def _make_watch_gh_stub(bin_dir: Path, counter: Path) -> None:
    """Put a ``gh`` on PATH whose check rollup fills only on the second poll.

    The counter file is kept between invocations, which is how one stub reports
    an empty rollup once and a registered check after that.
    """
    bin_dir.mkdir(parents=True, exist_ok=True)
    stub = bin_dir / "gh"
    stub.write_text(
        "#!/usr/bin/env bash\n"
        'args="$*"\n'
        'case "$args" in\n'
        '    *"--json state,reviewDecision"*) exit 1 ;;\n'
        '    *"--json statusCheckRollup"*)\n'
        f"        n=$(cat {counter} 2>/dev/null || echo 0)\n"
        f'        n=$((n + 1)); echo "$n" > {counter}\n'
        '        if [[ "$n" -ge 2 ]]; then echo 1; else echo 0; fi ;;\n'
        '    *"--json state"*) echo MERGED ;;\n'
        '    "pr checks"*)\n'
        f"        n=$(cat {counter} 2>/dev/null || echo 0)\n"
        '        if [[ "$n" -ge 2 ]]; then exit 0; fi\n'
        '        echo "no checks reported on the branch" >&2; exit 1 ;;\n'
        '    "pr create"*) echo "https://example.invalid/pr/1" ;;\n'
        '    "run list -w ci.yml"*) echo "$(git rev-parse main) 1" ;;\n'
        '    "run list"*) echo 12345 ;;\n'
        '    "run watch"*) exit 0 ;;\n'
        "    *) exit 1 ;;\n"
        "esac\n",
    )
    stub.chmod(0o755)
    # The poll sleeps 5s between tries; the script resolves sleep through PATH.
    naptime = bin_dir / "sleep"
    naptime.write_text("#!/usr/bin/env bash\nexit 0\n")
    naptime.chmod(0o755)


def _run_script(
    repo: Path, bin_dir: Path, args: Sequence[str]
) -> subprocess.CompletedProcess[str]:
    """Run release-prep in repo with the gh stub ahead of the real PATH."""
    env = {
        **_GIT_ENV,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "CI_RUN_ATTEMPTS": "1",
    }
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


@pytest.fixture
def remote_and_clone(tmp_path: Path) -> tuple[Path, Path]:
    """Build a bare remote plus a clone on main with a CHANGELOG."""
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "--bare", "--initial-branch=main", str(remote))

    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "--initial-branch=main")
    _git(repo, "remote", "add", "origin", str(remote))
    (repo / "CHANGELOG.md").write_text(CHANGELOG)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "Initial")
    _git(repo, "push", "-u", "origin", "main")
    return remote, repo


class TestRemoteOnlyBranch:
    """A release branch on the remote that the clone does not have."""

    def test_reuses_remote_branch_instead_of_forking(
        self,
        tmp_path: Path,
        remote_and_clone: tuple[Path, Path],
    ) -> None:
        """The rerun builds on the remote tip and pushes without a conflict.

        Checking only `refs/heads/<branch>` made this case create the branch again,
        from main, and produced a sibling of the remote tip that no push could
        fast-forward.
        """
        remote, repo = remote_and_clone

        # Previous RC, cut elsewhere: branch and tag exist only on the remote.
        _git(repo, "checkout", "-b", "release/v9.9.9")
        (repo / "CHANGELOG.md").write_text(
            CHANGELOG.replace(
                "## [Unreleased]", "## [Unreleased]\n\n## 9.9.9 (2026-01-01)"
            ),
        )
        _git(repo, "commit", "-am", "Prepare changelog for v9.9.9")
        _git(repo, "tag", "-a", "v9.9.9-rc.1", "-m", "rc1")
        _git(repo, "push", "origin", "release/v9.9.9", "--tags")
        _git(repo, "checkout", "main")
        _git(repo, "branch", "-D", "release/v9.9.9")
        _git(repo, "tag", "-d", "v9.9.9-rc.1")

        # A fix is committed to main after that RC, which is why we cut another.
        (repo / "fix.txt").write_text("fix\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-m", "Fix something")
        _git(repo, "push", "origin", "main")

        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir)
        result = _run_script(repo, bin_dir, ["-W", "--skip-checks", "9.9.9"])

        assert result.returncode == 0, result.stdout + result.stderr

        remote_tip = _git(remote, "rev-parse", "release/v9.9.9")
        assert _git(repo, "rev-parse", "release/v9.9.9") == remote_tip
        # The branch contains the fix, so it was re-cut from main rather than left at
        # the previous RC.
        assert "fix.txt" in _git(repo, "ls-tree", "--name-only", remote_tip)
        assert _git(remote, "rev-parse", "v9.9.9-rc.2^{}") == remote_tip


class TestRejectedBranchPush:
    """A branch push the remote refuses must not leave a tag behind."""

    @pytest.mark.parametrize("follow_tags", ["false", "true"])
    def test_rejected_push_publishes_no_tag(
        self,
        tmp_path: Path,
        remote_and_clone: tuple[Path, Path],
        follow_tags: str,
    ) -> None:
        """`push --tags` used to send the RC tag even when the branch failed.

        With `push.followTags` set, a plain push of the branch sends it too.
        """
        remote, repo = remote_and_clone
        _git(repo, "config", "push.followTags", follow_tags)

        # The remote branch contains a commit this clone's branch does not, so the
        # non-fast-forward push is rejected.
        _git(repo, "checkout", "-b", "release/v9.9.8")
        (repo / "theirs.txt").write_text("theirs\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-m", "Their release work")
        _git(repo, "push", "origin", "release/v9.9.8")
        _git(repo, "checkout", "main")
        # Rewind the local branch so it no longer contains the remote tip.
        _git(repo, "branch", "-f", "release/v9.9.8", "main")

        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir)
        result = _run_script(repo, bin_dir, ["-W", "--skip-checks", "9.9.8"])

        assert result.returncode != 0, result.stdout
        assert _git(remote, "tag", "-l", "v9.9.8-rc.1") == ""
        assert _git(repo, "tag", "-l", "v9.9.8-rc.1") == ""
        assert _git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"


class TestCheckout:
    """The release branch is checked out in this clone, and undone on exit."""

    def test_success_returns_to_the_original_branch(
        self, tmp_path: Path, remote_and_clone: tuple[Path, Path]
    ) -> None:
        """A run started on another branch does not release that branch's commits."""
        _, repo = remote_and_clone
        _git(repo, "checkout", "-b", "feature")
        _commit(repo, "feature.txt", push=False)
        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir)

        result = _run_script(repo, bin_dir, ["-W", "--skip-checks", "9.9.6"])

        assert result.returncode == 0, result.stdout + result.stderr
        released = _git(repo, "ls-tree", "--name-only", "release/v9.9.6")
        assert "feature.txt" not in released
        assert _git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "feature"
        assert len(_git(repo, "worktree", "list").splitlines()) == 1

    def test_detached_head_returns_to_the_same_commit(
        self, tmp_path: Path, remote_and_clone: tuple[Path, Path]
    ) -> None:
        """There is no branch name to return to."""
        _, repo = remote_and_clone
        commit = _git(repo, "rev-parse", "HEAD")
        _git(repo, "checkout", "--detach")
        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir)

        result = _run_script(repo, bin_dir, ["-W", "--skip-checks", "9.9.6"])

        assert result.returncode == 0, result.stdout + result.stderr
        assert _git(repo, "rev-parse", "HEAD") == commit
        assert _git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD"

    def test_dirty_tree_stops_before_any_branch(
        self, tmp_path: Path, remote_and_clone: tuple[Path, Path]
    ) -> None:
        """The edit would otherwise be in the release commit."""
        remote, repo = remote_and_clone
        (repo / "CHANGELOG.md").write_text("edited\n")
        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir)

        result = _run_script(repo, bin_dir, ["-W", "--skip-checks", "9.9.6"])

        assert result.returncode != 0
        assert "dirty" in result.stderr
        assert (repo / "CHANGELOG.md").read_text() == "edited\n"
        assert _git(repo, "branch", "--list", "release/*") == ""
        _assert_nothing_published(remote)


class TestWatchPhase:
    """The wait for the pull request's checks, which runs without -W."""

    @pytest.mark.parametrize("registers", [True, False])
    def test_waits_for_the_first_check_to_register(
        self,
        tmp_path: Path,
        remote_and_clone: tuple[Path, Path],
        *,
        registers: bool,
    ) -> None:
        """An empty rollup means the check has not registered, not that it failed."""
        _, repo = remote_and_clone
        counter = tmp_path / "rollup-calls"
        bin_dir = tmp_path / "bin"
        _make_watch_gh_stub(bin_dir, counter)
        if not registers:
            stub = bin_dir / "gh"
            stub.write_text(stub.read_text().replace("-ge 2", "-ge 999"))

        result = _run_script(repo, bin_dir, ["--skip-checks", "9.9.5"])

        calls = counter.read_text().strip()
        if registers:
            assert result.returncode == 0, result.stdout + result.stderr
            assert calls == "2"
            assert "All checks passed" in result.stdout
        else:
            assert result.returncode != 0
            assert calls == "30"
            assert "No check registered" in result.stderr
        assert _git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"


class TestMainCi:
    """Nothing is pushed before CI has passed on main."""

    def test_failed_ci_publishes_nothing(
        self, tmp_path: Path, remote_and_clone: tuple[Path, Path]
    ) -> None:
        """A failed run stops the release and is named."""
        remote, repo = remote_and_clone
        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir, watch="exit 1")

        result = _run_script(repo, bin_dir, ["-W", "--skip-checks", "9.9.7"])

        assert result.returncode != 0
        assert "gh run view 1 --log-failed" in result.stderr
        _assert_nothing_published(remote)

    def test_missing_run_publishes_nothing(
        self, tmp_path: Path, remote_and_clone: tuple[Path, Path]
    ) -> None:
        """The run of an earlier commit does not count when code changed since."""
        remote, repo = remote_and_clone
        tested = _git(repo, "rev-parse", "HEAD")
        _commit(repo, "code.txt")
        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir, runs=f"{tested} 1")

        result = _run_script(repo, bin_dir, ["-W", "--skip-checks", "9.9.7"])

        assert result.returncode != 0
        assert "No CI run on main" in result.stderr
        _assert_nothing_published(remote)

    def test_unpushed_main_publishes_nothing(
        self, tmp_path: Path, remote_and_clone: tuple[Path, Path]
    ) -> None:
        """CI has not tested a commit that is only in the clone."""
        remote, repo = remote_and_clone
        _commit(repo, "code.txt", push=False)
        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir)

        result = _run_script(repo, bin_dir, ["-W", "--skip-checks", "9.9.7"])

        assert result.returncode != 0
        assert "not pushed" in result.stderr
        _assert_nothing_published(remote)

    def test_issue_changes_use_the_run_before_them(
        self, tmp_path: Path, remote_and_clone: tuple[Path, Path]
    ) -> None:
        """ci.yml does not run for a push that changes only .dogcats/."""
        remote, repo = remote_and_clone
        tested = _commit(repo, "code.txt")
        _commit(repo, ".dogcats/issues.jsonl")
        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir, runs=f"{tested} 1")

        result = _run_script(repo, bin_dir, ["-W", "--skip-checks", "9.9.7"])

        assert result.returncode == 0, result.stdout + result.stderr
        assert _git(remote, "tag", "-l") == "v9.9.7-rc.1"

    def test_local_checks_run_during_the_wait(
        self, tmp_path: Path, remote_and_clone: tuple[Path, Path]
    ) -> None:
        """CI finishes here only after the local tests have started."""
        remote, repo = remote_and_clone
        started = tmp_path / "started"
        bin_dir = tmp_path / "bin"
        _make_gh_stub(
            bin_dir,
            watch=f"for _ in $(seq 100); do [[ -e '{started}' ]] && exit 0;"
            " sleep 0.1; done; exit 1",
        )
        _make_just_stub(bin_dir, f"[[ $1 != test-all ]] || touch '{started}'")

        result = _run_script(repo, bin_dir, ["-W", "9.9.7"])

        assert result.returncode == 0, result.stdout + result.stderr
        assert _git(remote, "tag", "-l") == "v9.9.7-rc.1"

    def test_failed_local_check_stops_the_wait(
        self, tmp_path: Path, remote_and_clone: tuple[Path, Path]
    ) -> None:
        """The script ends at once, and does not wait for a run that is in progress."""
        remote, repo = remote_and_clone
        bin_dir = tmp_path / "bin"
        _make_gh_stub(bin_dir, watch="exec sleep 25")
        _make_just_stub(bin_dir, "sleep 0.5; exit 1")

        start = time.monotonic()
        result = _run_script(repo, bin_dir, ["-W", "9.9.7"])

        assert result.returncode != 0
        assert time.monotonic() - start < 20
        _assert_nothing_published(remote)


class TestCodeHash:
    """scripts/ci-code-hash decides which code CI does not test again."""

    @pytest.mark.parametrize(
        ("name", "same"),
        [
            ("CHANGELOG.md", True),
            (".dogcats/issues.jsonl", True),
            ("code.txt", False),
            ("docs/CHANGELOG.md", False),
        ],
    )
    def test_only_the_changelog_and_issues_are_left_out(
        self, remote_and_clone: tuple[Path, Path], name: str, *, same: bool
    ) -> None:
        """Any other changed file gives another hash."""
        _, repo = remote_and_clone
        _commit(repo, "other.txt", push=False)

        def code_hash() -> str:
            return subprocess.run(
                [str(SCRIPTS / "ci-code-hash")],
                cwd=repo,
                capture_output=True,
                text=True,
                check=True,
                env=_GIT_ENV,
            ).stdout

        before = code_hash()
        _commit(repo, name, push=False)

        assert (code_hash() == before) is same
