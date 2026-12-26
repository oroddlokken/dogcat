"""The running coding agents, read from each harness that the user has turned on.

An adapter is a function that returns the live sessions of one harness. To add one,
write the function, add it to ``ADAPTERS`` and add its name to ``HARNESSES`` in
``config.py``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from glob import escape
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from dogcat import vibe_sessions
from dogcat.agent_links import announce, read_links

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence

WAITING, WORKING, IDLE, UNKNOWN = "waiting", "working", "idle", "unknown"
GROUPS = (
    (WAITING, "Waiting for you"),
    (WORKING, "Working"),
    (IDLE, "Idle"),
    (UNKNOWN, "Unknown status"),
)
# A session that is new or has finished its turn is in "Waiting for you" for this long.
NEWLY_IDLE = timedelta(minutes=10)

_POLL_SECONDS = 2.0
_POLL_SECONDS_WITHOUT_PAGE = 15.0
_PAGE_IS_OPEN = timedelta(seconds=10)  # an open page asks for /version every second
_FIRST_POLL_SECONDS = 2.0
_COMMAND_SECONDS = 10
_END_OF_TRANSCRIPT = 512 * 1024  # bytes


class HarnessError(Exception):
    """The sessions of a harness cannot be read. The message is shown on the page."""


class Session(NamedTuple):
    """A live session, as an adapter returns it.

    ``state`` is one of the first values in ``GROUPS``, and ``subagents`` has the
    description of each running one. ``recap`` says what the session is about, or is
    empty.
    """

    id: str
    name: str
    folder: Path
    state: str
    subagents: tuple[str, ...] = ()
    recap: str = ""


@dataclass(frozen=True)
class Agent:
    """A live session in one of the repos that are shown.

    Attributes:
        harness: The name in the settings, for example "claude-code".
        title: The name in the pages, for example "Claude Code".
        id: The ID of the session.
        name: What the harness calls the session. It can change.
        repo: The name of the repo whose folder the session runs in.
        state: What the harness reports.
        since: When it was first seen in this state, or None when it already was in it
            at the first look.
        new: Whether it has been idle since it was first seen, after the first look.
        subagents: The description of each running subagent.
        recap: What the session is about, or empty.
        links: The repo and ID of the issues it has set to in progress, newest first.
    """

    harness: str
    title: str
    id: str
    name: str
    repo: str
    state: str
    since: datetime | None = None
    new: bool = False
    subagents: tuple[str, ...] = ()
    recap: str = ""
    links: tuple[tuple[str, str], ...] = ()

    def newly_idle(self, now: datetime) -> bool:
        """Return whether it finished its turn, or started, a short time ago."""
        return (
            self.state == IDLE
            and self.since is not None
            and now - self.since < NEWLY_IDLE
        )

    def group(self, now: datetime) -> str:
        """Return the key of its group in ``GROUPS``."""
        return WAITING if self.newly_idle(now) else self.state


def read_claude_code() -> list[Session]:
    """Return the sessions that ``claude agents --json`` lists.

    Raises:
        HarnessError: When the command fails or prints something else.
    """
    command = shutil.which("claude")
    if not command:
        msg = "claude is not on PATH"
        raise HarnessError(msg)
    try:
        result = subprocess.run(  # noqa: S603
            [command, "agents", "--json"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=_COMMAND_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        msg = f"claude agents --json gave no answer in {_COMMAND_SECONDS} seconds"
        raise HarnessError(msg) from None
    except OSError as exc:
        msg = f"claude cannot be run: {exc.strerror}"
        raise HarnessError(msg) from exc
    if result.returncode:
        msg = f"claude agents --json exited with code {result.returncode}"
        raise HarnessError(msg)
    config = os.environ.get("CLAUDE_CONFIG_DIR")
    projects = (Path(config) if config else Path.home() / ".claude") / "projects"
    return parse_claude_code(result.stdout, projects)


def parse_claude_code(output: bytes, projects: Path | None = None) -> list[Session]:
    """Return the sessions in the output of ``claude agents --json``.

    Args:
        output: What the command printed.
        projects: The folder with the transcripts, for the subagents and recaps.

    Raises:
        HarnessError: When it is not a JSON list.
    """
    try:
        found = json.loads(output)
    except ValueError:
        found = None
    if not isinstance(found, list):
        msg = "claude agents --json did not print a JSON list"
        raise HarnessError(msg)
    sessions: list[Session] = []
    for item in cast("list[Any]", found):
        if not isinstance(item, dict):
            continue
        entry = cast("dict[str, Any]", item)
        session_id, folder = entry.get("sessionId"), entry.get("cwd")
        if not isinstance(session_id, str) or not isinstance(folder, str):
            continue
        # Only a background session has "state".
        state = _CLAUDE_STATES.get(str(entry.get("state") or entry.get("status")))
        name = str(entry.get("name") or session_id[:8])
        subagents = (
            running_subagents(projects, session_id, entry.get("startedAt"))
            if projects
            else ()
        )
        sessions.append(
            Session(
                session_id,
                name,
                Path(folder),
                state or UNKNOWN,
                subagents,
                current_recap(projects, session_id) if projects else "",
            )
        )
    return sessions


def current_recap(projects: Path, session_id: str) -> str:
    """Return the recap of a Claude Code session, or "" without a current one.

    Claude Code writes a recap when the user has been away for a while. It is outdated
    when the session has a newer message. The command does not have it, so it is read
    from the transcript. The format is not documented and can change: when the file
    cannot be read there is no recap, and nothing is reported.

    Args:
        projects: The folder with the transcripts.
        session_id: The ID of the session.
    """
    if "/" in session_id:
        return ""
    try:
        found = [(x.stat(), x) for x in projects.glob(f"*/{escape(session_id)}.jsonl")]
        if not found:
            return ""
        stat, path = max(found, key=lambda x: x[0].st_mtime_ns)
        return _last_recap(path, stat.st_size, stat.st_mtime_ns)
    except OSError:
        return ""


@lru_cache(maxsize=1024)
def _last_recap(path: Path, size: int, _changed: int) -> str:
    """Return the recap that no message follows. Cached like :func:`_has_ended`."""
    for entry in _from_the_end(path, size):
        if entry.get("type") in {"user", "assistant"}:
            return ""
        if entry.get("type") == "system" and entry.get("subtype") == "away_summary":
            text = entry.get("content")
            return _RECAP_HINT.sub("", text).strip() if isinstance(text, str) else ""
    return ""


def running_subagents(
    projects: Path, session_id: str, started_at: object
) -> tuple[str, ...]:
    """Return the description of each running subagent of a Claude Code session.

    The command does not list them, so they are read from the files that Claude Code
    writes for itself. The format is not documented and can change: a file that cannot
    be read is left out, and nothing is reported.

    Args:
        projects: The folder with the transcripts.
        session_id: The ID of the session.
        started_at: When its process started, in milliseconds. A transcript that is
            older is from before the session was resumed.
    """
    if "/" in session_id or not isinstance(started_at, int | float):
        return ()
    found: list[str] = []
    try:
        # Those of a workflow are in a folder below.
        paths = list(
            projects.glob(f"*/{escape(session_id)}/subagents/**/agent-*.jsonl")
        )
    except OSError:
        return ()
    for path in paths:
        try:
            stat = path.stat()
            if stat.st_mtime * 1000 < started_at:
                continue
            if not _has_ended(path, stat.st_size, stat.st_mtime_ns):
                found.append(_description(path.with_suffix(".meta.json")))
        except OSError:
            continue
    return tuple(sorted(found, key=str.lower))


def _description(path: Path) -> str:
    try:
        meta = json.loads(path.read_bytes())
    except (OSError, ValueError):
        meta = None
    if isinstance(meta, dict):
        values = cast("dict[str, Any]", meta)
        for key in ("description", "agentType"):
            if isinstance(text := values.get(key), str) and text.strip():
                return text.strip()
    return "Subagent"


@lru_cache(maxsize=1024)
def _has_ended(path: Path, size: int, _changed: int) -> bool:
    """Return whether the last message in the transcript of a subagent ends its work.

    The size and the time of the last change are the key of the cache, so a transcript
    is read again only after a change.
    """
    for entry in _from_the_end(path, size):
        message = entry.get("message")
        if entry.get("type") not in {"user", "assistant"} or not isinstance(
            message, dict
        ):
            continue
        ended = _ends(entry["type"], cast("dict[str, Any]", message))
        if ended is not None:
            return ended
    return False


def _from_the_end(path: Path, size: int) -> Iterator[dict[str, Any]]:
    """Yield the records in the last part of a transcript, the last one first."""
    with path.open("rb") as file:
        file.seek(max(0, size - _END_OF_TRANSCRIPT))
        lines = file.read().splitlines()
    for line in reversed(lines):
        try:
            record = json.loads(line)
        except ValueError:  # cut off at the start, or not written in full yet
            continue
        if isinstance(record, dict):
            yield cast("dict[str, Any]", record)


def _ends(role: str, message: dict[str, Any]) -> bool | None:
    """Return whether a message ends the work, or None if the one before decides."""
    content = message.get("content")
    blocks = [
        cast("dict[str, Any]", x)
        for x in (cast("list[Any]", content) if isinstance(content, list) else [])
        if isinstance(x, dict)
    ]
    if role == "assistant":
        return message.get("stop_reason") == "end_turn" or any(
            x.get("type") == "tool_use" and x.get("name") in _LAST_TOOLS for x in blocks
        )
    texts = [content] if isinstance(content, str) else [x.get("text") for x in blocks]
    if any(isinstance(x, str) and x.startswith(_INTERRUPTED) for x in texts):
        return True
    # A tool result follows the call. Another message gives the subagent more work.
    return None if any(x.get("type") == "tool_result" for x in blocks) else False


# A subagent calls one of these to return its result.
_LAST_TOOLS = {"SubagentHandback", "StructuredOutput"}
_INTERRUPTED = "[Request interrupted by user"
# Most recaps end with "(turn off recaps in /config)".
_RECAP_HINT = re.compile(r"\s*\([^()]*recaps in /config\)\s*$")


_CLAUDE_STATES = {
    "busy": WORKING,
    "waiting": WAITING,
    "idle": IDLE,
    "working": WORKING,
    "blocked": WAITING,
    "done": IDLE,
    "failed": IDLE,
    "stopped": IDLE,
}


def read_vibe() -> list[Session]:
    """Return the sessions that Vibe saves under ``$VIBE_HOME/logs/session``.

    Vibe has no command that lists them, so they are read from the files it
    writes while it runs. A missing folder means no sessions, not an error.
    """
    return parse_vibe(vibe_sessions.session_root())


def parse_vibe(
    root: Path, *, held: Callable[[str], bool] | None = None
) -> list[Session]:
    """Return the live root sessions of a Vibe session store.

    Vibe keeps every session it has ever run, so only a session whose lease a
    live process has is listed: one whose TUI has exited is not shown at all,
    whatever its last status was. The live child sessions of a session are its
    subagents.

    Args:
        root: The ``logs/session`` folder of a Vibe home.
        held: Whether a live process has the lease of a session, by ID.
    """
    found = vibe_sessions.read_sessions(root, held=held)
    sessions: list[Session] = []
    for item in found:
        if item.parent is not None or item.folder is None or not item.live:
            continue
        state = _VIBE_STATES.get(item.status, UNKNOWN)
        subagents = tuple(
            sorted(
                (
                    _subagent_description(child)
                    for child in found
                    if child.parent == item.id and child.live
                ),
                key=str.lower,
            )
        )
        sessions.append(
            Session(
                item.id,
                item.title or item.id[:8],
                item.folder,
                state,
                subagents,
                item.preview,
            )
        )
    return sessions


_VIBE_STATES = {
    "running": WORKING,
    "blocked": WAITING,
    "idle": IDLE,
    "failed": IDLE,
    "archived": IDLE,
}

# A subagent's preview is its whole prompt; the first line says what it does.
_SUBAGENT_TEXT = 80


def _subagent_description(child: vibe_sessions.VibeSession) -> str:
    """Return what a running subagent of a Vibe session does."""
    if child.title:
        return child.title
    first = child.preview.splitlines()[0].strip() if child.preview else ""
    if len(first) > _SUBAGENT_TEXT:
        first = first[: _SUBAGENT_TEXT - 1].rstrip() + "…"
    return first or "Subagent"


# The name in the settings, to the name in the pages and the adapter.
ADAPTERS: dict[str, tuple[str, Callable[[], list[Session]]]] = {
    "claude-code": ("Claude Code", read_claude_code),
    "vibe": ("Vibe", read_vibe),
}


class Agents:
    """The agents of the repos that are shown. Safe to use from several threads."""

    def __init__(
        self,
        harnesses: Sequence[str],
        folders: Sequence[tuple[str, Path]],
        stores: Sequence[tuple[str, Path]] = (),
        *,
        adapters: Mapping[str, tuple[str, Callable[[], list[Session]]]] = ADAPTERS,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        """Take the harnesses to ask; nothing is run before :meth:`poll`.

        Args:
            harnesses: Names in ``adapters``.
            folders: A repo name and a folder of that repo. A repo can have several.
            stores: A repo name and the path of its .dogcats folder, for the links.
            adapters: The name in the pages and the function, per harness.
            clock: Returns the time.
        """
        self._adapters = [(name, *adapters[name]) for name in harnesses]
        self._folders = [(name, folder.resolve()) for name, folder in folders]
        self._stores = list(stores)
        self._clock = clock
        self._polling = threading.Lock()
        self._polled = threading.Event()
        self._wake = threading.Event()
        self._asked: datetime | None = None
        self._agents: tuple[Agent, ...] = ()
        self._problems: tuple[str, ...] = ()
        self._seen: dict[tuple[str, str], tuple[str, datetime | None, bool]] = {}
        self._read_before: set[str] = set()

    def poll_in_background(self) -> None:
        """Start asking the harnesses again and again, less often without a page."""
        threading.Thread(target=self._run, name="agents", daemon=True).start()

    def _run(self) -> None:
        while True:
            # dcat commands record the session of an agent only while this is repeated.
            announce([path for _, path in self._stores])
            self.poll()
            open_page = self._page_is_open()
            self._wake.wait(_POLL_SECONDS if open_page else _POLL_SECONDS_WITHOUT_PAGE)
            self._wake.clear()

    def _page_is_open(self) -> bool:
        asked = self._asked
        return asked is not None and self._clock() - asked < _PAGE_IS_OPEN

    def poll(self) -> None:
        """Ask every harness once."""
        with self._polling:
            agents: list[Agent] = []
            problems: list[str] = []
            for harness, title, read in self._adapters:
                try:
                    sessions = read()
                except HarnessError as exc:
                    problems.append(f"{title}: {exc}")
                except Exception as exc:  # one adapter must not stop the rest
                    problems.append(f"{title}: {type(exc).__name__}")
                else:
                    agents += self._known(harness, title, sessions)
            self._agents = tuple(self._with_links(agents))
            self._problems = tuple(problems)
            self._polled.set()

    def _known(self, harness: str, title: str, sessions: list[Session]) -> list[Agent]:
        """Return the agents of one harness that are in a repo that is shown."""
        now = self._clock()
        first = harness not in self._read_before
        self._read_before.add(harness)
        seen: dict[tuple[str, str], tuple[str, datetime | None, bool]] = {}
        agents: list[Agent] = []
        for session in sessions:
            key = (harness, session.id)
            before = self._seen.get(key)
            if before and before[0] == session.state:
                seen[key] = before
            else:
                new = not first and not before and session.state == IDLE
                seen[key] = (session.state, None if first else now, new)
            if repo := self._repo_of(session.folder):
                agents.append(
                    Agent(
                        harness,
                        title,
                        session.id,
                        session.name,
                        repo,
                        *seen[key],
                        subagents=session.subagents,
                        recap=session.recap,
                    )
                )
        others = {k: v for k, v in self._seen.items() if k[0] != harness}
        self._seen = {**others, **seen}
        return agents

    def _repo_of(self, folder: Path) -> str | None:
        """Return the repo that contains the folder, the innermost one of several."""
        try:
            folder = folder.resolve()
        except (OSError, RuntimeError):
            return None
        around = {folder, *folder.parents}
        found = [
            (len(path.parts), name) for name, path in self._folders if path in around
        ]
        return max(found)[1] if found else None

    def _with_links(self, agents: list[Agent]) -> list[Agent]:
        if not agents:
            return agents
        links = [
            (name, link) for name, path in self._stores for link in read_links(path)
        ]
        links.sort(key=lambda x: x[1].when, reverse=True)
        return [
            replace(
                agent,
                links=tuple(
                    (name, link.issue_id)
                    for name, link in links
                    if (link.harness, link.session_id) == (agent.harness, agent.id)
                ),
            )
            for agent in agents
        ]

    def grouped(self) -> list[tuple[str, str, list[Agent]]]:
        """Return the key, the heading and the agents of each group that has any."""
        # The first page after the start waits for the first answer.
        self._polled.wait(_FIRST_POLL_SECONDS)
        now = self._clock()
        agents = sorted(
            self._agents, key=lambda x: (x.state != WAITING, x.name.lower())
        )
        groups = [
            (key, title, [x for x in agents if x.group(now) == key])
            for key, title in GROUPS
        ]
        return [group for group in groups if group[2]]

    @property
    def problems(self) -> tuple[str, ...]:
        """Why a harness could not be read, a text for each."""
        return self._problems

    def version(self) -> str:
        """Return a value that changes when a page about the agents does.

        It starts no command. A page that asks is open, so the harnesses are asked more
        often from now on.
        """
        if not self._page_is_open():
            self._wake.set()
        now = self._asked = self._clock()
        marks = [
            (
                *(x.harness, x.id, x.name, x.repo, x.state, x.group(now)),
                *(x.new, x.subagents, x.recap, x.links),
            )
            for x in self._agents
        ]
        text = repr((sorted(marks), self._problems))
        return hashlib.sha256(text.encode()).hexdigest()[:16]
