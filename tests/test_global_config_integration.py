"""End-to-end tests for global config fallback in storage resolution.

XDG_CONFIG_HOME isolation comes from the autouse ``_isolate_global_config``
fixture in conftest.py; ``save_global_config_value`` writes there.
"""

from __future__ import annotations

import os
import subprocess
from typing import TYPE_CHECKING

from typer.testing import CliRunner

from dogcat.cli import find_dogcats_dir
from dogcat.config import get_namespace, get_namespace_filter
from dogcat.global_config import save_global_config_value

if TYPE_CHECKING:
    from pathlib import Path

    import pytest

runner = CliRunner()


def _git_init(path: Path) -> None:
    """Minimal git init; enough for rev-parse --show-toplevel to answer."""
    subprocess.run(
        ["git", "init", "-q"],
        cwd=path,
        check=True,
        capture_output=True,
        env={**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/dev/null"},
    )


class TestGlobalConfigStorageFallback:
    """Storage resolution priority: local .dogcats > .dogcatrc > global."""

    def test_local_dogcats_takes_precedence_over_global(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A local .dogcats/ in cwd is preferred over global default_storage."""
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        save_global_config_value("default_storage", str(global_store))

        repo = tmp_path / "repo"
        local_store = repo / ".dogcats"
        local_store.mkdir(parents=True)

        monkeypatch.chdir(repo)
        assert find_dogcats_dir() == str(local_store)

    def test_rc_takes_precedence_over_global(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A walk-up .dogcatrc is preferred over global default_storage."""
        from dogcat.constants import DOGCATRC_FILENAME

        global_store = tmp_path / "global" / ".dogcats"
        global_store.mkdir(parents=True)
        save_global_config_value("default_storage", str(global_store))

        rc_target = tmp_path / "rc" / ".dogcats"
        rc_target.mkdir(parents=True)
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / DOGCATRC_FILENAME).write_text(str(rc_target) + "\n")

        monkeypatch.chdir(repo)
        assert find_dogcats_dir() == str(rc_target)

    def test_global_used_when_nothing_local(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """No local .dogcats and no .dogcatrc → fall back to global default_storage."""
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        save_global_config_value("default_storage", str(global_store))

        repo = tmp_path / "repo"
        repo.mkdir()
        monkeypatch.chdir(repo)

        assert find_dogcats_dir() == str(global_store)

    def test_global_fallback_prints_stderr_notice(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Using the global default store prints one notice on stderr."""
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        save_global_config_value("default_storage", str(global_store))

        repo = tmp_path / "repo"
        repo.mkdir()
        monkeypatch.chdir(repo)

        find_dogcats_dir()
        find_dogcats_dir()
        err = capsys.readouterr().err
        assert err.count("using global default_storage") == 1
        assert str(global_store) in err
        assert "'repo'" in err  # derived namespace is part of the notice

    def test_global_ignored_when_path_does_not_exist(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """default_storage points to missing dir → fall through to .dogcats default."""
        save_global_config_value("default_storage", str(tmp_path / "does-not-exist"))

        repo = tmp_path / "repo"
        repo.mkdir()
        monkeypatch.chdir(repo)
        assert find_dogcats_dir() == ".dogcats"

    def test_global_ignored_when_path_is_a_file(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """default_storage points to a regular file, fall through to .dogcats."""
        not_a_dir = tmp_path / "shared-as-file"
        not_a_dir.write_text("not a directory")
        save_global_config_value("default_storage", str(not_a_dir))

        repo = tmp_path / "repo"
        repo.mkdir()
        monkeypatch.chdir(repo)
        assert find_dogcats_dir() == ".dogcats"

    def test_no_global_config_is_unchanged(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """When no global config file exists, behavior matches current dcat."""
        repo = tmp_path / "repo"
        repo.mkdir()
        monkeypatch.chdir(repo)
        assert find_dogcats_dir() == ".dogcats"


class TestGlobalConfigNamespace:
    """Namespace derivation when the global default store is used."""

    def test_namespace_uses_cwd_dir_slug(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Global default store used → namespace is the cwd folder slug."""
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        save_global_config_value("default_storage", str(global_store))

        repo = tmp_path / "læring"
        repo.mkdir()
        monkeypatch.chdir(repo)

        resolved = find_dogcats_dir()
        assert resolved == str(global_store)
        assert get_namespace(resolved) == "laering"

    def test_cwd_slug_takes_precedence_over_shared_store_config_namespace(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The shared store's own namespace must not be used in cwd-derived mode."""
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        (global_store / "config.toml").write_text('namespace = "shared"\n')
        save_global_config_value("default_storage", str(global_store))

        repo = tmp_path / "læring"
        repo.mkdir()
        monkeypatch.chdir(repo)

        assert get_namespace(find_dogcats_dir()) == "laering"

    def test_unsluggable_cwd_falls_back_to_shared_store_namespace(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """When cwd is not sluggable, fall through to the shared store's namespace."""
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        (global_store / "config.toml").write_text('namespace = "shared"\n')
        save_global_config_value("default_storage", str(global_store))

        repo = tmp_path / "测试"
        repo.mkdir()
        monkeypatch.chdir(repo)

        assert get_namespace(find_dogcats_dir()) == "shared"

    def test_local_config_overrides_cwd_slug(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A repo with .dogcatrc + config.local.toml resolves via rc, not global."""
        from dogcat.constants import DOGCATRC_FILENAME

        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        (global_store / "config.toml").write_text('namespace = "shared"\n')
        save_global_config_value("default_storage", str(global_store))

        repo = tmp_path / "læring"
        repo.mkdir()
        (repo / DOGCATRC_FILENAME).write_text(str(global_store) + "\n")
        (repo / ".dogcats").mkdir()
        (repo / ".dogcats" / "config.local.toml").write_text('namespace = "custom"\n')

        monkeypatch.chdir(repo)
        assert get_namespace(find_dogcats_dir()) == "custom"


class TestFallbackNamespaceUsesRepoRoot:
    """Inside a git repo the fallback namespace comes from the repo root.

    dcat run from myrepo/src/ must not create a 'src' namespace — with generic
    subdirectory names, issues from unrelated repos would be stored under one shared
    namespace.
    """

    def _setup_store(self, tmp_path: Path) -> Path:
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        save_global_config_value("default_storage", str(global_store))
        return global_store

    def test_subdir_uses_repo_root_name(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """From myrepo/src the namespace is 'myrepo', not 'src'."""
        global_store = self._setup_store(tmp_path)
        repo = tmp_path / "myrepo"
        (repo / "src").mkdir(parents=True)
        _git_init(repo)

        monkeypatch.chdir(repo / "src")
        resolved = find_dogcats_dir()
        assert resolved == str(global_store)
        assert get_namespace(resolved) == "myrepo"

    def test_repo_root_uses_own_name(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """From the repo root itself the namespace is the root's name."""
        self._setup_store(tmp_path)
        repo = tmp_path / "myrepo"
        repo.mkdir()
        _git_init(repo)

        monkeypatch.chdir(repo)
        assert get_namespace(find_dogcats_dir()) == "myrepo"

    def test_stderr_notice_names_repo_root_slug(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """The notice about the global default store names the repo-root namespace."""
        self._setup_store(tmp_path)
        repo = tmp_path / "myrepo"
        (repo / "src").mkdir(parents=True)
        _git_init(repo)

        monkeypatch.chdir(repo / "src")
        find_dogcats_dir()
        err = capsys.readouterr().err
        assert "'myrepo'" in err
        assert "'src'" not in err

    def test_namespace_filter_uses_repo_root_slug(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Default filtering follows the repo-root namespace, not the subdir."""
        self._setup_store(tmp_path)
        repo = tmp_path / "myrepo"
        (repo / "tests").mkdir(parents=True)
        _git_init(repo)

        monkeypatch.chdir(repo / "tests")
        ns_filter = get_namespace_filter(find_dogcats_dir())
        assert ns_filter is not None
        assert ns_filter("myrepo")
        assert not ns_filter("tests")


def _add_worktree(repo: Path, worktree: Path) -> None:
    """Commit once in ``repo`` and add a linked worktree at ``worktree``."""
    env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/dev/null"}
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.com"]
    for args in (
        [*identity, "commit", "-q", "--allow-empty", "-m", "Initial"],
        ["worktree", "add", "-q", "-b", "feature", str(worktree)],
    ):
        subprocess.run(
            ["git", *args], cwd=repo, check=True, capture_output=True, env=env
        )


class TestFallbackNamespaceInLinkedWorktree:
    """A linked worktree has the namespace of its repo, not of its own folder.

    A worktree folder is named after a branch or a task. A namespace derived from it
    would hide every issue of the repo from ``dcat list``, and new issues would be
    created under a namespace that no other checkout shows.
    """

    def _setup(self, tmp_path: Path) -> tuple[Path, Path]:
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        save_global_config_value("default_storage", str(global_store))
        repo = tmp_path / "myrepo"
        repo.mkdir()
        _git_init(repo)
        worktree = tmp_path / "worktrees" / "feature-x"
        worktree.parent.mkdir()
        _add_worktree(repo, worktree)
        return global_store, worktree

    def test_worktree_uses_main_worktree_name(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """From a linked worktree the namespace is 'myrepo', not 'feature-x'."""
        global_store, worktree = self._setup(tmp_path)

        monkeypatch.chdir(worktree)
        resolved = find_dogcats_dir()
        assert resolved == str(global_store)
        assert get_namespace(resolved) == "myrepo"

    def test_worktree_subdir_uses_main_worktree_name(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """From a subdirectory of a linked worktree the namespace is still 'myrepo'."""
        _, worktree = self._setup(tmp_path)
        (worktree / "src").mkdir()

        monkeypatch.chdir(worktree / "src")
        assert get_namespace(find_dogcats_dir()) == "myrepo"

    def test_worktree_filter_and_notice_use_main_worktree_name(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """The default filter and the stderr notice name 'myrepo' too."""
        _, worktree = self._setup(tmp_path)

        monkeypatch.chdir(worktree)
        ns_filter = get_namespace_filter(find_dogcats_dir())
        assert ns_filter is not None
        assert ns_filter("myrepo")
        assert not ns_filter("feature-x")
        err = capsys.readouterr().err
        assert "'myrepo'" in err
        assert "'feature-x'" not in err

    def test_submodule_keeps_its_own_name(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """A .git file whose common dir is not named .git changes nothing."""
        self._setup(tmp_path)
        checkout = tmp_path / "vendored"
        checkout.mkdir()
        _git_init(checkout)
        git_dir = tmp_path / "super" / ".git" / "modules" / "vendored"
        git_dir.parent.mkdir(parents=True)
        (checkout / ".git").rename(git_dir)
        (checkout / ".git").write_text(f"gitdir: {git_dir}\n")

        monkeypatch.chdir(checkout)
        assert get_namespace(find_dogcats_dir()) == "vendored"


class TestGlobalDefaultStoreUsedOnlyWithoutLocalStore:
    """Repos NOT resolved via the fallback keep pre-global-config semantics.

    Regression tests for the path-equality detection the first version
    of this feature used: pointing at the same directory as the global
    store must not by itself switch a repo into cwd-slug mode.
    """

    def test_rc_repo_without_local_namespace_uses_store_namespace(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """.dogcatrc → same store as global: namespace comes from store config."""
        from dogcat.constants import DOGCATRC_FILENAME

        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        (global_store / "config.toml").write_text('namespace = "shared"\n')
        save_global_config_value("default_storage", str(global_store))

        repo = tmp_path / "some-repo"
        repo.mkdir()
        (repo / DOGCATRC_FILENAME).write_text(str(global_store) + "\n")

        monkeypatch.chdir(repo)
        resolved = find_dogcats_dir()
        assert resolved == str(global_store)
        assert get_namespace(resolved) == "shared"

    def test_store_home_repo_keeps_own_namespace(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Running inside the store's home dir uses the store's own config."""
        home = tmp_path / "tracker"
        store = home / ".dogcats"
        store.mkdir(parents=True)
        (store / "config.toml").write_text('namespace = "issues"\n')
        save_global_config_value("default_storage", str(store))

        monkeypatch.chdir(home)
        resolved = find_dogcats_dir()
        assert resolved == str(store)
        assert get_namespace(resolved) == "issues"
        # No rc, no fallback, no visible/hidden config → unfiltered view.
        assert get_namespace_filter(resolved) is None


class TestGlobalVisibleNamespaces:
    """Global visible_namespaces applies only in fallback mode."""

    def test_fallback_filters_to_derived_namespace(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Fallback mode with no configured visibility filters to the slug."""
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        save_global_config_value("default_storage", str(global_store))

        repo = tmp_path / "repo"
        repo.mkdir()
        monkeypatch.chdir(repo)

        ns_filter = get_namespace_filter(find_dogcats_dir())
        assert ns_filter is not None
        assert ns_filter("repo")
        assert not ns_filter("other")

    def test_fallback_layers_global_visible_namespaces(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Global visible_namespaces extend the derived namespace in fallback mode."""
        global_store = tmp_path / "shared" / ".dogcats"
        global_store.mkdir(parents=True)
        save_global_config_value("default_storage", str(global_store))
        save_global_config_value("visible_namespaces", ["misc"])

        repo = tmp_path / "repo"
        repo.mkdir()
        monkeypatch.chdir(repo)

        ns_filter = get_namespace_filter(find_dogcats_dir())
        assert ns_filter is not None
        assert ns_filter("repo")
        assert ns_filter("misc")
        assert not ns_filter("other")
