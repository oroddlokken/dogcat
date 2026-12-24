"""The running coding agents, read from each harness that the user has turned on.

An adapter is a function that returns the live sessions of one harness. To add one,
write the function, add it to ``ADAPTERS`` and add its name to ``HARNESSES`` in
``config.py``.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import threading
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from dogcat.agent_links import announce, read_links

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

WAITING, WORKING, IDLE, UNKNOWN = "waiting", "working", "idle", "unknown"
GROUPS = (
    (WAITING, "Waiting for you"),
    (WORKING, "Working"),
    (IDLE, "Idle"),
    (UNKNOWN, "Unknown status"),
)
# A session that has finished its turn is in "Waiting for you" for this long.
NEWLY_IDLE = timedelta(minutes=10)

_POLL_SECONDS = 2.0
_POLL_SECONDS_WITHOUT_PAGE = 15.0
_PAGE_IS_OPEN = timedelta(seconds=10)  # an open page asks for /version every second
_FIRST_POLL_SECONDS = 2.0
_COMMAND_SECONDS = 10


class HarnessError(Exception):
    """The sessions of a harness cannot be read. The message is shown on the page."""


class Session(NamedTuple):
    """A live session, as an adapter returns it.

    ``state`` is one of the first values in ``GROUPS``.
    """

    id: str
    name: str
    folder: Path
    state: str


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
        links: The repo and ID of the issues it has set to in progress, newest first.
    """

    harness: str
    title: str
    id: str
    name: str
    repo: str
    state: str
    since: datetime | None = None
    links: tuple[tuple[str, str], ...] = ()

    def finished(self, now: datetime) -> bool:
        """Return whether it has finished its turn a short time ago."""
        return (
            self.state == IDLE
            and self.since is not None
            and now - self.since < NEWLY_IDLE
        )

    def group(self, now: datetime) -> str:
        """Return the key of its group in ``GROUPS``."""
        return WAITING if self.finished(now) else self.state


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
    return parse_claude_code(result.stdout)


def parse_claude_code(output: bytes) -> list[Session]:
    """Return the sessions in the output of ``claude agents --json``.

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
        sessions.append(Session(session_id, name, Path(folder), state or UNKNOWN))
    return sessions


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

# The name in the settings, to the name in the pages and the adapter.
ADAPTERS: dict[str, tuple[str, Callable[[], list[Session]]]] = {
    "claude-code": ("Claude Code", read_claude_code),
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
        self._seen: dict[tuple[str, str], tuple[str, datetime | None]] = {}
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
        seen: dict[tuple[str, str], tuple[str, datetime | None]] = {}
        agents: list[Agent] = []
        for session in sessions:
            key = (harness, session.id)
            before = self._seen.get(key)
            if before and before[0] == session.state:
                seen[key] = before
            else:
                seen[key] = (session.state, None if first else now)
            if repo := self._repo_of(session.folder):
                agents.append(
                    Agent(harness, title, session.id, session.name, repo, *seen[key])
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
            (x.harness, x.id, x.name, x.repo, x.state, x.group(now), x.links)
            for x in self._agents
        ]
        text = repr((sorted(marks), self._problems))
        return hashlib.sha256(text.encode()).hexdigest()[:16]
