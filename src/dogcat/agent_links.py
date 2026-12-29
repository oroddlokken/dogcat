"""Which agent session works on which issue, in a local file that git ignores.

No agent harness reports the issue that a session works on, so dcat records it: when a
command run from an agent's shell sets an issue to in_progress, the session is saved
with the ID of the issue — from the session ID in the shell's environment, or for Vibe,
which sets none, the live session in the repo. ``dcat web`` matches the sessions with
those that are running.

Links are recorded only for the stores that a running ``dcat web --agents`` shows. It
calls :func:`announce` again and again to say which those are. A failure here is logged
and never fails the command that changed the issue.
"""

from __future__ import annotations

import contextlib
import hashlib
import logging
import os
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import meteorjson as orjson

from dogcat.constants import LOCK_FILENAME
from dogcat.locking import advisory_file_lock

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from dogcat.storage import JSONLStorage

_logger = logging.getLogger(__name__)

# One JSON object per line. The name does not end in .jsonl, because .gitattributes and
# `dcat git rebase` take every .jsonl file in .dogcats/ for a part of the store.
AGENT_LINKS_FILENAME = ".agent_links"
# Also matches the temporary file of a write that was killed.
AGENT_LINKS_IGNORE = ".agent_links*"

# The variable that each harness sets in the shell of the commands it runs. Only the
# session ID is read: other variables of a harness can be secrets. Vibe sets no
# session ID, only VIBE_SESSION, so its session is found by the repo it runs in.
_SESSION_VARIABLES = (("claude-code", "CLAUDE_CODE_SESSION_ID"),)
_VIBE_MARKER = "VIBE_SESSION"

# A server that was killed or stopped does not count after this. dcat web announces its
# stores at least every 15 seconds, and a restart takes a few more.
_ANNOUNCED = timedelta(seconds=60)
_ANNOUNCEMENTS = "agent-tracking-*"

# A link older than this is removed at the next write.
_KEPT = timedelta(days=30)


@dataclass(frozen=True)
class AgentLink:
    """A session that set an issue to in_progress.

    The link says nothing about now: the session can have ended, and the issue can have
    another status. ``issue_id`` is the full ID, and ``when`` has a time zone.
    """

    harness: str
    session_id: str
    issue_id: str
    when: datetime


def read_links(dogcats_dir: Path) -> list[AgentLink]:
    """Return the links of a store, oldest first. Never raises.

    ``dogcats_dir`` is the folder of issues.jsonl. A missing file gives no links, and a
    line that cannot be read is left out.
    """
    try:
        lines = (dogcats_dir / AGENT_LINKS_FILENAME).read_bytes().splitlines()
    except OSError:
        return []
    links = [link for line in lines if (link := _parse(line))]
    return sorted(links, key=lambda link: link.when)


def _parse(line: bytes) -> AgentLink | None:
    try:
        data: Any = orjson.loads(line)
        if not isinstance(data, dict):
            return None
        record = cast("dict[str, Any]", data)
        harness, session = record["harness"], record["session_id"]
        issue = record["issue_id"]
        when = datetime.fromisoformat(record["when"])
    except (ValueError, KeyError, TypeError):
        return None
    texts = (harness, session, issue)
    if when.tzinfo is None or not all(isinstance(x, str) and x for x in texts):
        return None
    return AgentLink(harness, session, issue, when)


def record_status(storage: JSONLStorage, issue_id: str, status: str) -> None:
    """Update the links after a command has set the status of an issue.

    Call it when the change is saved. in_progress links the issue to the session whose
    shell runs this process. Any other status removes the issue's links, so that a later
    in_progress, set by someone else, does not name this session again.

    Does nothing for ``--branch``: that change is not in the store of this checkout.
    """
    from dogcat.branch_store import BranchStorage

    if isinstance(storage, BranchStorage):
        return
    folder = Path(storage.dogcats_dir)
    try:
        if status == "in_progress":
            _record(folder, issue_id)
        elif (folder / AGENT_LINKS_FILENAME).exists():
            _rewrite(folder, lambda links: [x for x in links if x.issue_id != issue_id])
    except (OSError, RuntimeError, ValueError) as exc:
        _logger.warning("The agent links of %s were not updated: %s", issue_id, exc)


def record_status_by_person(storage: JSONLStorage, issue_id: str, status: str) -> None:
    """Update the links after a person has set the status in the TUI or ``dcat web``.

    An agent's shell can have started the program, and its environment then names that
    agent. in_progress therefore links nothing here. Any other status removes the
    issue's links, as in :func:`record_status`.
    """
    if status != "in_progress":
        record_status(storage, issue_id, status)


def _record(folder: Path, issue_id: str) -> None:
    session = next(
        ((name, value) for name, key in _SESSION_VARIABLES if (value := _env(key))),
        None,
    )
    if session is None and _env(_VIBE_MARKER):
        session = _vibe_session(folder)
    if not session or not is_tracked(folder):
        return
    if not (folder / AGENT_LINKS_FILENAME).exists() and not _make_ignored(folder):
        _logger.warning(
            "The agent session of %s was not recorded, because git does not ignore "
            "%s. Add '%s' to .gitignore.",
            issue_id,
            folder / AGENT_LINKS_FILENAME,
            AGENT_LINKS_IGNORE,
        )
        return
    new = AgentLink(*session, issue_id, datetime.now(UTC))

    def add(links: list[AgentLink]) -> list[AgentLink]:
        key = (new.harness, new.session_id, new.issue_id)
        return [
            *(x for x in links if (x.harness, x.session_id, x.issue_id) != key),
            new,
        ]

    _rewrite(folder, add)


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


def _vibe_session(folder: Path) -> tuple[str, str] | None:
    """Return the harness name and ID of the live Vibe session in the store's repo.

    Vibe sets no session ID in the shell of the commands it runs, so the session
    of a command is the live one whose working folder is the repo the store is
    in. None when there is none.
    """
    from dogcat import vibe_sessions

    found = vibe_sessions.live_session_in(
        vibe_sessions.read_sessions(vibe_sessions.session_root()), folder.parent
    )
    return ("vibe", found.id) if found else None


def _cache_folder() -> Path:
    base = os.environ.get("XDG_CACHE_HOME")
    return (Path(base) if base else Path.home() / ".cache") / "dogcat"


def announce(stores: Sequence[Path]) -> None:
    """Say that a running server shows the agents of these stores.

    The file is in the cache folder of the user, since the server writes to no store. It
    counts for a minute. A failure is only logged.
    """
    text = "\n".join(sorted(str(path.resolve()) for path in stores))
    name = hashlib.sha256(text.encode()).hexdigest()[:16]
    folder = _cache_folder()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".agent-tracking.", dir=folder)
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(text)
        Path(temporary).replace(folder / _ANNOUNCEMENTS.replace("*", name))
    except OSError as exc:
        _logger.warning("dcat commands cannot record agent sessions: %s", exc)


def is_tracked(dogcats_dir: Path) -> bool:
    """Return whether a running ``dcat web --agents`` shows this store."""
    store = str(dogcats_dir.resolve())
    oldest = datetime.now(UTC).timestamp() - _ANNOUNCED.total_seconds()
    for path in _cache_folder().glob(_ANNOUNCEMENTS):
        try:
            if path.stat().st_mtime < oldest:
                continue
            if store in path.read_text(encoding="utf-8").split("\n"):
                return True
        except (OSError, ValueError):
            continue
    return False


def _rewrite(
    folder: Path, change: Callable[[list[AgentLink]], list[AgentLink]]
) -> None:
    """Replace the file under the store's lock, without the links that are too old."""
    path = folder / AGENT_LINKS_FILENAME
    with advisory_file_lock(folder / LOCK_FILENAME):
        oldest = datetime.now(UTC) - _KEPT
        links = [x for x in change(read_links(folder)) if x.when >= oldest]
        fd, name = tempfile.mkstemp(prefix=f"{AGENT_LINKS_FILENAME}.", dir=folder)
        try:
            with os.fdopen(fd, "wb") as file:
                for link in links:
                    record = {
                        "harness": link.harness,
                        "session_id": link.session_id,
                        "issue_id": link.issue_id,
                        "when": link.when.isoformat(),
                    }
                    file.write(orjson.dumps(record) + b"\n")
            Path(name).replace(path)
        except BaseException:
            with contextlib.suppress(OSError):
                Path(name).unlink()
            raise


def _make_ignored(folder: Path) -> bool:
    """Return whether the file stays out of git, after excluding it if necessary.

    Also true outside a git repo.

    Repos made before this file existed do not have it in .gitignore. The pattern is
    written to .git/info/exclude, which is not committed, so no tracked file changes.
    """
    from dogcat import git

    folder = folder.resolve()
    path = str(folder / AGENT_LINKS_FILENAME)
    if git.repo_root(folder) is None or git.is_path_ignored(path, cwd=folder):
        return True
    common = git.common_dir(folder)
    if common is None:
        return False
    # Git gives a path relative to the folder it ran in.
    exclude = folder / common / "info" / "exclude"
    exclude.parent.mkdir(exist_ok=True)
    text = exclude.read_text() if exclude.exists() else ""
    start = "" if not text or text.endswith("\n") else "\n"
    with exclude.open("a") as file:
        file.write(f"{start}{AGENT_LINKS_IGNORE}\n")
    return git.is_path_ignored(path, cwd=folder)
