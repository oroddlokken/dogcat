"""The sessions of Mistral Vibe, read from the files it writes under ``$VIBE_HOME``.

Vibe has no command that lists its sessions, so they are read from the store it
writes while it runs: ``logs/session/unified/<id>/listing-summary.json`` has the
status, the working folder, the title and a preview of the first prompt of a
session, and a lease in ``logs/session/active/<id>.lock`` is held only while a
live process has the session open. The format is not documented and can change:
a session whose files cannot be read is left out, and nothing is reported.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, cast

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

VIBE_HOME_VARIABLE = "VIBE_HOME"
# The variable that Vibe sets in the shell of the commands it runs. It has no
# session ID, only this marker.
VIBE_SESSION_VARIABLE = "VIBE_SESSION"


class VibeSession(NamedTuple):
    """A saved session, as ``listing-summary.json`` describes it.

    ``status`` is what Vibe reports: ``running``, ``blocked`` (waiting for the
    user), ``idle``, ``failed`` or ``archived``. ``updated`` is when it was last
    written, in milliseconds. ``live`` is whether a live process has its lease.
    """

    id: str
    title: str
    folder: Path | None
    status: str
    parent: str | None
    preview: str
    updated: int
    live: bool


def session_root() -> Path:
    """Return the folder with the sessions: ``$VIBE_HOME/logs/session``."""
    home = os.environ.get(VIBE_HOME_VARIABLE) or "~/.vibe"
    return Path(home).expanduser() / "logs" / "session"


def read_sessions(
    root: Path, *, held: Callable[[str], bool] | None = None
) -> list[VibeSession]:
    """Return every saved session under ``root``, children included, oldest first.

    A folder whose summary cannot be read is left out. A session is live when
    ``held`` says its lease is held; by default the lease file says so, and a
    lease that cannot be checked counts as held, so a session in use is never
    treated as closed.

    Args:
        root: The ``logs/session`` folder of a Vibe home.
        held: Whether a live process has the lease of a session, by ID.
    """
    unified = root / "unified"
    active = root / "active"

    def is_held(session_id: str) -> bool:
        if held is not None:
            return held(session_id)
        return _lease_held(active / f"{session_id}.lock")

    try:
        folders = sorted(unified.iterdir())
    except OSError:
        return []
    found: list[VibeSession] = []
    for folder in folders:
        if not folder.is_dir():
            continue
        entry = _entry(folder / "listing-summary.json")
        if entry is None:
            continue
        session = entry.get("session")
        if not isinstance(session, dict):
            continue
        session = cast("dict[str, Any]", session)
        session_id = session.get("id")
        if (
            not isinstance(session_id, str)
            or not session_id
            or session_id != folder.name
        ):
            continue
        raw_metadata = entry.get("metadata")
        metadata = (
            cast("dict[str, Any]", raw_metadata)
            if isinstance(raw_metadata, dict)
            else {}
        )
        cwd = metadata.get("cwd")
        raw_status = session.get("status")
        status = (
            cast("dict[str, Any]", raw_status) if isinstance(raw_status, dict) else {}
        )
        parent = session.get("parentSessionId")
        updated = session.get("updatedAt")
        found.append(
            VibeSession(
                session_id,
                str(session.get("title") or ""),
                Path(cwd).expanduser() if isinstance(cwd, str) and cwd else None,
                str(status.get("type") or ""),
                parent if isinstance(parent, str) else None,
                str(session.get("preview") or ""),
                updated if isinstance(updated, int) else 0,
                is_held(folder.name),
            )
        )
    return sorted(found, key=lambda x: x.updated)


def _entry(path: Path) -> dict[str, Any] | None:
    """Return the entry of a listing summary, or None."""
    try:
        data: Any = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    record = cast("dict[str, Any]", data)
    entry = record.get("entry")
    return cast("dict[str, Any]", entry) if isinstance(entry, dict) else None


def _lease_held(path: Path) -> bool:
    """Return whether a live process has the lease file.

    On POSIX the lock itself says so, which also catches a process that died
    without removing its files. Elsewhere the file's presence is all there is.
    A lease that cannot be opened counts as held.
    """
    if os.name != "posix":
        return path.exists()
    import fcntl

    try:
        fd = os.open(path, os.O_RDWR)
    except OSError:
        return path.exists()
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return True
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    finally:
        os.close(fd)


def live_session_in(sessions: Sequence[VibeSession], repo: Path) -> VibeSession | None:
    """Return the live session that runs in ``repo``, the newest one if several.

    Vibe sets no session ID in the shell of the commands it runs, so the session
    of a command is the live one whose working folder is the repo the command
    ran in. None when there is none.
    """
    try:
        repo = repo.resolve()
    except (OSError, RuntimeError):
        return None
    candidates = [
        x
        for x in sessions
        if x.live
        and x.parent is None
        and x.folder is not None
        and _inside(x.folder, repo)
    ]
    return max(candidates, key=lambda x: x.updated, default=None)


def _inside(folder: Path, repo: Path) -> bool:
    """Return whether a session folder is the repo or a folder below it."""
    try:
        return repo in {folder.resolve(), *folder.resolve().parents}
    except (OSError, RuntimeError):
        return folder == repo or repo in folder.parents
