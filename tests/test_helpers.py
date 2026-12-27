"""Tests for CLI helper functions."""

import os
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.cli._helpers import _find_dogcats_via_worktree, find_dogcats_dir
from dogcat.config import get_namespace, get_namespace_filter
from dogcat.constants import DOGCATRC_FILENAME
from dogcat.storage import JSONLStorage


class TestFindDogcatsViaWorktree:
    """Test the git worktree fallback in _find_dogcats_via_worktree()."""

    def test_finds_dogcats_in_main_worktree(self, tmp_path: Path) -> None:
        """Test finding .dogcats via the main worktree root."""
        # Simulate: main worktree root has .dogcats, and git returns its .git dir
        main_root = tmp_path / "main-repo"
        main_root.mkdir()
        git_dir = main_root / ".git"
        git_dir.mkdir()
        dogcats_dir = main_root / ".dogcats"
        dogcats_dir.mkdir()

        mock_result = type(
            "CompletedProcess",
            (),
            {"returncode": 0, "stdout": str(git_dir) + "\n"},
        )()

        with patch("dogcat.git.subprocess.run", return_value=mock_result):
            result = _find_dogcats_via_worktree()

        assert result == str(dogcats_dir)

    def test_returns_none_when_no_dogcats(self, tmp_path: Path) -> None:
        """Test returns None when main worktree has no .dogcats directory."""
        main_root = tmp_path / "main-repo"
        main_root.mkdir()
        git_dir = main_root / ".git"
        git_dir.mkdir()
        # No .dogcats directory

        mock_result = type(
            "CompletedProcess",
            (),
            {"returncode": 0, "stdout": str(git_dir) + "\n"},
        )()

        with patch("dogcat.git.subprocess.run", return_value=mock_result):
            result = _find_dogcats_via_worktree()

        assert result is None

    def test_returns_none_when_not_in_git_repo(self) -> None:
        """Test returns None when not in a git repository."""
        mock_result = type(
            "CompletedProcess",
            (),
            {"returncode": 128, "stdout": ""},
        )()

        with patch("dogcat.git.subprocess.run", return_value=mock_result):
            result = _find_dogcats_via_worktree()

        assert result is None

    def test_returns_none_when_git_not_installed(self) -> None:
        """Test returns None when git is not installed."""
        with patch(
            "dogcat.git.subprocess.run",
            side_effect=FileNotFoundError,
        ):
            result = _find_dogcats_via_worktree()

        assert result is None

    def test_returns_none_on_os_error(self) -> None:
        """Test returns None on OSError from subprocess."""
        with patch(
            "dogcat.git.subprocess.run",
            side_effect=OSError("permission denied"),
        ):
            result = _find_dogcats_via_worktree()

        assert result is None

    def test_returns_none_when_empty_stdout(self) -> None:
        """Test returns None when git returns empty stdout."""
        mock_result = type(
            "CompletedProcess",
            (),
            {"returncode": 0, "stdout": "  \n"},
        )()

        with patch("dogcat.git.subprocess.run", return_value=mock_result):
            result = _find_dogcats_via_worktree()

        assert result is None


class TestFindDogcatsDirWorktreeFallback:
    """Test that find_dogcats_dir() falls back to worktree check."""

    def test_falls_back_to_worktree_when_no_dogcats_found(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Test that find_dogcats_dir uses worktree fallback at filesystem root."""
        # Use a directory with no .dogcats anywhere up the tree
        isolated = tmp_path / "isolated"
        isolated.mkdir()
        monkeypatch.chdir(isolated)

        main_root = tmp_path / "main-repo"
        main_root.mkdir()
        git_dir = main_root / ".git"
        git_dir.mkdir()
        dogcats = main_root / ".dogcats"
        dogcats.mkdir()

        mock_result = type(
            "CompletedProcess",
            (),
            {"returncode": 0, "stdout": str(git_dir) + "\n"},
        )()

        with patch("dogcat.git.subprocess.run", return_value=mock_result):
            result = find_dogcats_dir(str(isolated))

        assert result == str(dogcats)

    def test_returns_default_when_worktree_also_fails(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Test returns '.dogcats' when worktree fallback also has no .dogcats."""
        isolated = tmp_path / "isolated"
        isolated.mkdir()
        monkeypatch.chdir(isolated)

        mock_result = type(
            "CompletedProcess",
            (),
            {"returncode": 128, "stdout": ""},
        )()

        with patch("dogcat.git.subprocess.run", return_value=mock_result):
            result = find_dogcats_dir(str(isolated))

        assert result == ".dogcats"


class TestRcWalkupBoundary:
    """Walk-up must not trust ancestors above git toplevel / $HOME.

    Regression: a planted ``/tmp/.dogcatrc`` could redirect every dcat
    command running in a child workspace to another store without a message.
    """

    def test_walkup_stops_at_git_toplevel(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A .dogcatrc above the git toplevel is not picked up."""
        # Set up a fake git repo with no .dogcatrc, and an ancestor
        # .dogcatrc that should be ignored.
        attacker_dir = tmp_path / "attacker_dogcats"
        attacker_dir.mkdir()
        ancestor_rc = tmp_path / ".dogcatrc"
        ancestor_rc.write_text(str(attacker_dir))

        repo = tmp_path / "victim_repo"
        repo.mkdir()
        (repo / ".git").mkdir()  # marks toplevel
        sub = repo / "sub"
        sub.mkdir()
        monkeypatch.chdir(sub)

        # Pretend the git toplevel is the repo dir (so the boundary stops here).
        from dogcat.config import get_rc_walkup_boundary

        # Force the boundary to be the repo root by mocking subprocess
        mock_result = type(
            "CompletedProcess",
            (),
            {"returncode": 0, "stdout": str(repo) + "\n"},
        )()
        with patch("subprocess.run", return_value=mock_result):
            boundary = get_rc_walkup_boundary(sub)
        assert boundary == repo.resolve()

    def test_dcat_rc_walkup_unrestricted_disables_boundary(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Setting DCAT_RC_WALKUP_UNRESTRICTED=1 lets walk-up reach root."""
        from dogcat.config import get_rc_walkup_boundary

        monkeypatch.setenv("DCAT_RC_WALKUP_UNRESTRICTED", "1")
        assert get_rc_walkup_boundary(tmp_path) is None

    def test_out_of_tree_target_emits_no_warning(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A same-user rc target outside its own directory prints no warning.

        The documented shared-store setup commits a .dogcatrc pointing at a
        sibling .dogcats/, so an out-of-tree target is the happy path, not a
        warning-worthy event. The walk-up boundary and the
        cross-user refusal remain the real guards.
        """
        from dogcat.config import refuse_if_rc_target_cross_user

        rc_dir = tmp_path / "rc_dir"
        rc_dir.mkdir()
        rc = rc_dir / ".dogcatrc"
        rc.write_text("ignored")

        external = tmp_path / "elsewhere"
        external.mkdir()

        refuse_if_rc_target_cross_user(rc, external)
        assert capsys.readouterr().err == ""

    @staticmethod
    def _make_rc(tmp_path: Path) -> tuple[Path, Path]:
        """Create an in-tree rc file + target so only the uid check matters."""
        rc_dir = tmp_path / "rc_dir"
        rc_dir.mkdir()
        rc = rc_dir / ".dogcatrc"
        rc.write_text("ignored")
        # target is the rc's own directory, so only the uid check applies.
        return rc, rc_dir

    def test_cross_user_ownership_is_refused(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A differing owner uid between rc and target raises ValueError.

        This is the security boundary that stops a .dogcatrc planted by another user
        from redirecting all reads/writes to a foreign store without a message.
        Path.resolve() uses os.lstat, not Path.stat, so patching Path.stat only affects
        the two uid reads.
        """
        from dogcat.config import refuse_if_rc_target_cross_user

        rc, target = self._make_rc(tmp_path)

        class _FakeStat:
            def __init__(self, uid: int) -> None:
                self.st_uid = uid

        def fake_stat(self: Path, *_args: object, **_kwargs: object) -> _FakeStat:
            return _FakeStat(1000 if self.name == ".dogcatrc" else 2000)

        monkeypatch.setattr(Path, "stat", fake_stat)
        with pytest.raises(ValueError, match="different uid"):
            refuse_if_rc_target_cross_user(rc, target)

    def test_cross_user_override_suppresses_refusal(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """DCAT_UNSAFE_CROSS_USER=1 suppresses the cross-user raise."""
        from dogcat.config import refuse_if_rc_target_cross_user

        rc, target = self._make_rc(tmp_path)
        monkeypatch.setenv("DCAT_UNSAFE_CROSS_USER", "1")

        class _FakeStat:
            def __init__(self, uid: int) -> None:
                self.st_uid = uid

        def fake_stat(self: Path, *_args: object, **_kwargs: object) -> _FakeStat:
            return _FakeStat(1000 if self.name == ".dogcatrc" else 2000)

        monkeypatch.setattr(Path, "stat", fake_stat)
        # Differing uids, but the override returns before the check → no raise.
        refuse_if_rc_target_cross_user(rc, target)

    def test_stat_oserror_degrades_to_no_raise(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An OSError reading owner uid degrades to no-raise, not a crash."""
        from dogcat.config import refuse_if_rc_target_cross_user

        rc, target = self._make_rc(tmp_path)

        def fake_stat(_self: Path, *_args: object, **_kwargs: object) -> object:
            msg = "stat failed"
            raise OSError(msg)

        monkeypatch.setattr(Path, "stat", fake_stat)
        # Must not propagate the OSError.
        refuse_if_rc_target_cross_user(rc, target)


_GIT_ENV = {
    **os.environ,
    "GIT_CONFIG_NOSYSTEM": "1",
    "HOME": "/dev/null",
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}


class TestLinkedWorktreeOfRcRepo:
    """A linked worktree uses the .dogcatrc of the main worktree.

    .dogcatrc and .dogcats/config.local.toml are not committed in every repo, so a
    new worktree has neither. The fallback then looked at the main worktree's
    .dogcats/ only, which next to a .dogcatrc contains config.local.toml and no
    issues: ``dcat list`` printed nothing and ``dcat create`` wrote a new issues.jsonl
    there, both without a message.
    """

    def _setup(self, tmp_path: Path) -> tuple[Path, Path, Path]:
        """Return the shared store, the main worktree and a linked worktree."""
        shared = tmp_path / "shared" / ".dogcats"
        shared.mkdir(parents=True)
        (shared / "config.toml").write_text('namespace = "shared"\n')

        repo = tmp_path / "backend-app"
        (repo / ".dogcats").mkdir(parents=True)
        (repo / DOGCATRC_FILENAME).write_text(f"{shared}\n")
        (repo / ".dogcats" / "config.local.toml").write_text(
            'namespace = "backend"\nvisible_namespaces = ["backend"]\n'
        )
        (repo / ".gitignore").write_text(".dogcatrc\n.dogcats/\n")

        worktree = tmp_path / "worktrees" / "feature-x"
        worktree.parent.mkdir()
        for args in (
            ["init", "-q"],
            ["add", ".gitignore"],
            ["commit", "-q", "-m", "Initial"],
            ["worktree", "add", "-q", "-b", "feature", str(worktree)],
        ):
            subprocess.run(
                ["git", *args], cwd=repo, check=True, capture_output=True, env=_GIT_ENV
            )
        return shared, repo, worktree

    def test_worktree_uses_store_of_main_worktree_rc(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The store is the one .dogcatrc names, not the main worktree's .dogcats/."""
        shared, _, worktree = self._setup(tmp_path)
        (worktree / "src").mkdir()

        monkeypatch.chdir(worktree / "src")
        assert find_dogcats_dir() == str(shared)

    def test_worktree_uses_local_config_of_main_worktree(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Namespace and visibility come from config.local.toml next to .dogcatrc."""
        _, _, worktree = self._setup(tmp_path)

        monkeypatch.chdir(worktree)
        resolved = find_dogcats_dir()
        assert get_namespace(resolved) == "backend"
        ns_filter = get_namespace_filter(resolved)
        assert ns_filter is not None
        assert ns_filter("backend")
        assert not ns_filter("shared")

    def test_create_in_worktree_writes_to_shared_store(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """``dcat create`` adds the issue to the shared store, in the repo namespace."""
        shared, repo, worktree = self._setup(tmp_path)

        monkeypatch.chdir(worktree)
        result = CliRunner().invoke(app, ["create", "From a worktree"])

        assert result.exit_code == 0, result.output
        assert not (repo / ".dogcats" / "issues.jsonl").exists()
        issues = JSONLStorage(str(shared / "issues.jsonl")).list()
        assert [(i.namespace, i.title) for i in issues] == [
            ("backend", "From a worktree")
        ]

    def test_worktree_with_own_store_ignores_main_worktree_rc(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A store found on the walk is used with its own config alone."""
        _, _, worktree = self._setup(tmp_path)
        own = worktree / ".dogcats"
        own.mkdir()
        (own / "config.toml").write_text('namespace = "own"\n')

        monkeypatch.chdir(worktree)
        resolved = find_dogcats_dir()
        assert resolved == str(own)
        assert get_namespace(resolved) == "own"

    def test_main_worktree_rc_with_missing_target_exits(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A broken .dogcatrc in the main worktree is an error, as on the walk."""
        _, repo, worktree = self._setup(tmp_path)
        (repo / DOGCATRC_FILENAME).write_text(f"{tmp_path / 'missing'}\n")

        monkeypatch.chdir(worktree)
        with pytest.raises(SystemExit):
            find_dogcats_dir()
        assert "nonexistent directory" in capsys.readouterr().err
