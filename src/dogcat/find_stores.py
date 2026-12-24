"""Find the dogcat stores below a directory.

Every other lookup in dogcat resolves one store by searching upward. This module is for
commands that read several repos at once.
"""

from __future__ import annotations

import sys
from fnmatch import fnmatchcase
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from dogcat.config import parse_dogcatrc, refuse_if_rc_target_cross_user
from dogcat.constants import DOGCATRC_FILENAME, DOGCATS_DIR_NAME

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence

DEFAULT_DEPTH = 3

# Installed packages and build output. Hidden directories are skipped by their name.
SKIPPED_DIR_NAMES = frozenset(
    {
        "__pycache__",
        "build",
        "dist",
        "node_modules",
        "out",
        "site-packages",
        "target",
        "venv",
        "virtualenv",
    },
)


class FoundStore(NamedTuple):
    """A store, and the folder it was found in."""

    folder: Path
    store: Path


def _warn_on_stderr(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def find_stores(
    start: str | Path,
    depth: int = DEFAULT_DEPTH,
    *,
    exclude: Sequence[str] = (),
    search_upward: bool = True,
    warn: Callable[[str], None] = _warn_on_stderr,
) -> list[FoundStore]:
    """Return the stores in ``start`` and at most ``depth`` levels below it.

    Hidden directories, :data:`SKIPPED_DIR_NAMES`, symlinked directories and directories
    that cannot be read are skipped. Each resolved store path is returned once. The
    order is by path, with a folder before the folders in it.

    A folder with a ``.dogcatrc`` has the store that the file names, also when there is
    a ``.dogcats`` beside it. When the file is broken, or names a missing
    directory or one of another user, ``warn`` gets a message and that folder has no
    store. When several folders have the same store, the result has the folder that
    contains it, or else the first one.

    ``exclude`` has patterns such as ``archive`` and ``forks/*``, matched against the
    path relative to ``start``. An excluded folder is not searched further down.

    When nothing is found and ``search_upward`` is true, the upward search of
    ``walkup_find_store`` is used, so a start directory inside a repo gives that repo.
    The global ``default_storage`` is never used.

    Raises:
        SystemExit: From the upward search, when it finds a ``.dogcatrc`` that is
            broken or names a missing directory.
    """
    root = Path(start).resolve()
    patterns = [pattern.rstrip("/") for pattern in exclude]
    found: dict[Path, FoundStore] = {}
    for folder in _folders(root, depth, root, patterns):
        store = _store_in(folder, warn)
        if store is None:
            continue
        if store not in found or store == folder / DOGCATS_DIR_NAME:
            found[store] = FoundStore(folder, store)
    if not found and search_upward:
        above = find_store_above(root)
        return [] if above is None else [above]
    return sorted(found.values())


def _folders(
    folder: Path, depth: int, root: Path, exclude: Sequence[str]
) -> Iterator[Path]:
    """Yield ``folder`` and the folders to search below it."""
    yield folder
    if depth <= 0:
        return
    try:
        children = sorted(k for k in folder.iterdir() if _is_searched(k))
    except OSError:
        return
    for child in children:
        path = child.relative_to(root).as_posix()
        if not any(fnmatchcase(path, pattern) for pattern in exclude):
            yield from _folders(child, depth - 1, root, exclude)


def _is_searched(path: Path) -> bool:
    if path.name.startswith(".") or path.name in SKIPPED_DIR_NAMES:
        return False
    try:
        return path.is_dir() and not path.is_symlink()
    except OSError:
        return False


def _store_in(folder: Path, warn: Callable[[str], None]) -> Path | None:
    """Return the resolved store of ``folder`` itself, or None."""
    rc = folder / DOGCATRC_FILENAME
    try:
        has_rc = rc.is_file()
    except OSError:
        return None
    if has_rc:
        try:
            return _rc_target(rc)
        except (OSError, RuntimeError, ValueError) as e:
            warn(f"skipped {rc}: {e}")
            return None
    candidate = folder / DOGCATS_DIR_NAME
    try:
        return candidate.resolve() if candidate.is_dir() else None
    except (OSError, RuntimeError):  # RuntimeError: a symlink loop, before Python 3.13
        return None


def _rc_target(rc: Path) -> Path:
    target = parse_dogcatrc(rc)
    refuse_if_rc_target_cross_user(rc, target)
    if not target.is_dir():
        msg = f"it names a missing directory: {target}"
        raise ValueError(msg)
    return target


def find_store_above(root: Path) -> FoundStore | None:
    """Return the store that the upward search finds from ``root``, or None.

    Raises:
        SystemExit: When the search finds a ``.dogcatrc`` that is broken or names a
            missing directory.
    """
    # Imported here because dogcat.cli imports every command module, and those
    # may import this one.
    from dogcat.cli._helpers import walkup_find_store

    store = walkup_find_store(str(root))
    if store is None:
        return None
    # walkup_find_store returns only the store, which a .dogcatrc can put anywhere.
    # It stopped at the first folder with either name, so look for that folder again.
    folder = next(
        p
        for p in (root, *root.parents)
        if (p / DOGCATRC_FILENAME).is_file() or (p / DOGCATS_DIR_NAME).is_dir()
    )
    return FoundStore(folder, Path(store).resolve())


def unique_names(
    folders: Sequence[Path], chosen: Mapping[Path, str] | None = None
) -> list[str]:
    """Return a unique name per folder, in the order of ``folders``.

    The name is the folder's own name, or the shortest path end that differs:
    ``git/api`` and ``work/api`` keep the parent, since both folders are called ``api``.

    ``chosen`` has the names that the user gave. When several folders were given the
    same one, each also has its path end: ``billing (git/api)``.
    """
    ends = [_shortest_end(folder, folders) for folder in folders]
    given = [(chosen or {}).get(folder) for folder in folders]
    fixed = {
        name if given.count(name) == 1 else f"{name} ({end})"
        for name, end in zip(given, ends, strict=True)
        if name
    }
    names: list[str] = []
    for folder, name, end in zip(folders, given, ends, strict=True):
        if name:
            names.append(name if given.count(name) == 1 else f"{name} ({end})")
            continue
        size = end.count("/") + 1
        while _path_end(folder, size) in fixed and size < len(folder.parts) - 1:
            size += 1
        names.append(_path_end(folder, size))
    return names


def _shortest_end(folder: Path, folders: Sequence[Path]) -> str:
    others = [other.parts for other in folders if other != folder]
    size = 1
    while size < len(folder.parts) and any(
        parts[-size:] == folder.parts[-size:] for parts in others
    ):
        size += 1
    return _path_end(folder, size)


def _path_end(folder: Path, size: int) -> str:
    return Path(*folder.parts[-size:]).as_posix().strip("/") or "root"
