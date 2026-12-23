"""Tests for finding every store below a directory."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

from dogcat.find_stores import FoundStore, find_stores

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a start directory that the upward search does not leave.

    HOME is the boundary of the upward search outside a git repo.
    """
    path = (tmp_path / "root").resolve()
    path.mkdir()
    monkeypatch.setenv("HOME", str(path))
    monkeypatch.delenv("DCAT_RC_WALKUP_UNRESTRICTED", raising=False)
    return path


def make_store(folder: Path) -> Path:
    store = folder / ".dogcats"
    store.mkdir(parents=True)
    (store / "issues.jsonl").touch()
    return store


def folders(found: list[FoundStore], root: Path) -> list[str]:
    return [f.folder.relative_to(root).as_posix() for f in found]


def test_repos_at_different_depths(root: Path) -> None:
    for name in ("b", "a/one", "a/two/deep"):
        make_store(root / name)
    found = find_stores(root)
    assert folders(found, root) == ["a/one", "a/two/deep", "b"]
    assert [f.store for f in found] == [f.folder / ".dogcats" for f in found]


def test_a_repo_inside_a_repo(root: Path) -> None:
    make_store(root / "outer")
    make_store(root / "outer/inner")
    assert folders(find_stores(root), root) == ["outer", "outer/inner"]


def test_depth_limit(root: Path) -> None:
    for name in ("1", "1/2", "1/2/3", "1/2/3/4"):
        make_store(root / name)
    assert folders(find_stores(root), root) == ["1", "1/2", "1/2/3"]
    assert folders(find_stores(root, 1), root) == ["1"]


@pytest.mark.parametrize("depth", [0, -1])
def test_depth_zero_is_the_start_directory_only(root: Path, depth: int) -> None:
    make_store(root)
    make_store(root / "below")
    assert folders(find_stores(root, depth), root) == ["."]


@pytest.mark.parametrize("name", [".hidden", "node_modules", "venv", "build"])
def test_skipped_directories(root: Path, name: str) -> None:
    make_store(root / name / "repo")
    make_store(root / "repo")
    assert folders(find_stores(root), root) == ["repo"]


def test_symlinked_directory_is_not_followed(root: Path, tmp_path: Path) -> None:
    make_store(tmp_path / "elsewhere")
    make_store(root / "repo")
    (root / "link").symlink_to(tmp_path / "elsewhere")
    (root / "loop").symlink_to(root)
    assert folders(find_stores(root), root) == ["repo"]


def test_symlinked_start_directory(root: Path, tmp_path: Path) -> None:
    make_store(root / "repo")
    link = tmp_path / "link"
    link.symlink_to(root)
    assert folders(find_stores(link), root) == ["repo"]


def test_a_shared_store_is_returned_once(root: Path) -> None:
    store = make_store(root / "a")
    (root / "b").mkdir()
    (root / "b/.dogcats").symlink_to(store)
    assert find_stores(root) == [FoundStore(root / "a", store)]


def test_start_directory_is_a_repo(root: Path) -> None:
    make_store(root)
    make_store(root / "sub")
    assert folders(find_stores(root), root) == [".", "sub"]


def test_relative_start(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    make_store(root / "repo")
    monkeypatch.chdir(root)
    assert folders(find_stores("."), root) == ["repo"]


def test_subfolder_of_a_repo(root: Path) -> None:
    store = make_store(root / "repo")
    sub = root / "repo/src/pkg"
    sub.mkdir(parents=True)
    assert find_stores(sub) == [FoundStore(root / "repo", store)]


def test_subfolder_of_a_repo_with_a_dogcatrc(root: Path) -> None:
    store = make_store(root / "shared")
    sub = root / "repo/src"
    sub.mkdir(parents=True)
    (root / "repo/.dogcatrc").write_text("../shared/.dogcats\n")
    assert find_stores(sub) == [FoundStore(root / "repo", store)]


@pytest.mark.skipif(
    not hasattr(os, "geteuid") or os.geteuid() == 0,
    reason="root can read every directory",
)
@pytest.mark.parametrize("mode", [0o000, 0o400])
def test_unreadable_directory(root: Path, mode: int) -> None:
    make_store(root / "locked")
    make_store(root / "repo")
    (root / "locked").chmod(mode)
    try:
        assert folders(find_stores(root), root) == ["repo"]
    finally:
        (root / "locked").chmod(0o700)


def test_nothing_found(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An empty result, also when a global default_storage is configured."""
    default = make_store(root.parent / "default")
    config = root.parent / "xdg/dogcat/config.toml"
    config.parent.mkdir(parents=True)
    config.write_text(f'default_storage = "{default}"\n')
    monkeypatch.setenv("XDG_CONFIG_HOME", str(root.parent / "xdg"))
    (root / "empty").mkdir()
    assert find_stores(root) == []


def point(folder: Path, target: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / ".dogcatrc").write_text(target)


def test_dogcatrc_below_the_start_folder(
    root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store = make_store(tmp_path / "elsewhere")
    point(root / "repo", f"{store}\n")
    assert find_stores(root) == [FoundStore(root / "repo", store.resolve())]
    assert capsys.readouterr() == ("", "")


def test_dogcatrc_is_preferred_over_a_store_beside_it(
    root: Path, tmp_path: Path
) -> None:
    store = make_store(tmp_path / "elsewhere")
    make_store(root / "repo")
    point(root / "repo", str(store))
    assert find_stores(root) == [FoundStore(root / "repo", store.resolve())]


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (b"", "file is empty"),
        (b"\x00", "NUL byte"),
        (b"\xff\xfe", "decode"),
        (b"../gone/.dogcats", "missing directory"),
    ],
)
def test_broken_dogcatrc_is_a_warning(root: Path, content: bytes, reason: str) -> None:
    """The folder is skipped, also with a store beside the file."""
    make_store(root / "broken")
    (root / "broken/.dogcatrc").write_bytes(content)
    make_store(root / "broken/below")
    make_store(root / "repo")
    warnings: list[str] = []
    found = find_stores(root, warn=warnings.append)
    assert folders(found, root) == ["broken/below", "repo"]
    assert len(warnings) == 1
    assert str(root / "broken/.dogcatrc") in warnings[0]
    assert reason in warnings[0]


def test_dogcatrc_with_a_target_of_another_user(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(_rc: Path, _target: Path) -> None:
        msg = "different uid"
        raise ValueError(msg)

    monkeypatch.setattr("dogcat.find_stores.refuse_if_rc_target_cross_user", refuse)
    make_store(root / "repo")
    point(root / "other", "../repo/.dogcats")
    warnings: list[str] = []
    assert folders(find_stores(root, warn=warnings.append), root) == ["repo"]
    assert "different uid" in warnings[0]


def test_warnings_are_printed_on_stderr_by_default(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    point(root / "broken", "")
    assert find_stores(root, search_upward=False) == []
    out, err = capsys.readouterr()
    assert out == ""
    assert err.startswith("Warning: ")


def test_folders_that_share_a_store(root: Path) -> None:
    """The folder that contains the store is preferred over the ones that name it."""
    point(root / "a", "../b/.dogcats")
    store = make_store(root / "b")
    point(root / "c", "../b/.dogcats")
    assert find_stores(root) == [FoundStore(root / "b", store)]


def test_folders_that_share_a_store_outside_the_search(
    root: Path, tmp_path: Path
) -> None:
    store = make_store(tmp_path / "elsewhere")
    point(root / "a", str(store))
    point(root / "b", str(store))
    assert find_stores(root) == [FoundStore(root / "a", store.resolve())]


@pytest.mark.parametrize(
    ("exclude", "expected"),
    [
        (["archive"], ["forks/a", "forks/b", "repo"]),
        (["archive/"], ["forks/a", "forks/b", "repo"]),
        (["forks/*"], ["archive", "archive/old", "repo"]),
        (["forks"], ["archive", "archive/old", "repo"]),
        (["archive", "forks/a"], ["forks/b", "repo"]),
        (["old", "a"], ["archive", "archive/old", "forks/a", "forks/b", "repo"]),
    ],
)
def test_exclude(root: Path, exclude: list[str], expected: list[str]) -> None:
    for name in ("archive", "archive/old", "forks/a", "forks/b", "repo"):
        make_store(root / name)
    assert folders(find_stores(root, exclude=exclude), root) == expected


def test_exclude_does_not_apply_to_the_start_folder(root: Path) -> None:
    make_store(root)
    make_store(root / "repo")
    assert folders(find_stores(root, exclude=["*"]), root) == ["."]


def test_no_upward_search(root: Path) -> None:
    make_store(root / "repo")
    sub = root / "repo/src"
    sub.mkdir()
    assert find_stores(sub, search_upward=False) == []
