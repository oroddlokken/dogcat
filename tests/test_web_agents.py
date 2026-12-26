"""Tests for the running agents in ``dcat web``.

Every session here is invented. No test runs the command of a real harness.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from web_test_helpers import StoreFile

from dogcat.agent_links import AgentLink
from dogcat.models import Status
from dogcat.web import agents as module
from dogcat.web.agents import (
    ADAPTERS,
    Agents,
    HarnessError,
    Session,
    current_recap,
    parse_claude_code,
    parse_vibe,
    read_claude_code,
    running_subagents,
)
from dogcat.web.app import create_app
from dogcat.web.config import (
    HARNESSES,
    ConfigError,
    load_config,
    resolve_agents,
)
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Callable

    from flask.testing import FlaskClient


class _Harness:
    """A harness with sessions that a test sets, two repos, and a clock."""

    def __init__(self, base: Path) -> None:
        self.base = base
        self.now = datetime.now(UTC)
        self.sessions: list[Session] = []
        self.error: Exception | None = None
        farm = StoreFile(base / "farm", "farm")
        self.issue = farm.add("gate", "Mend the gate", status=Status.IN_PROGRESS)
        self.ready = farm.add("hens", "Feed the hens")
        mill = StoreFile(base / "mill", "mill")
        mill.add("sail", "Patch the sail")
        self.sources = [("farm", farm.save()), ("mill", mill.save())]
        self.agents = Agents(
            ["claude-code"],
            [(name, path.parent) for name, path in self.sources],
            self.sources,
            adapters={"claude-code": ("Claude Code", self.read)},
            clock=lambda: self.now,
        )

    def read(self) -> list[Session]:
        if self.error:
            raise self.error
        return self.sessions

    def show(
        self,
        state: str,
        name: str = "Gate work",
        folder: str = "farm",
        subagents: tuple[str, ...] = (),
        recap: str = "",
    ) -> None:
        """Set the only session, and ask for it."""
        self.sessions = [
            Session(f"id-{name}", name, self.base / folder, state, subagents, recap)
        ]
        self.agents.poll()

    def groups(self) -> dict[str, list[str]]:
        return {
            title: [x.name for x in found] for _, title, found in self.agents.grouped()
        }

    def client(self, *, single: bool = False) -> FlaskClient:
        sources = self.sources[:1] if single else self.sources
        stores = Stores(sources, single=single)
        return create_app(stores, agents=self.agents).test_client()

    def html(self, path: str = "/agents", *, single: bool = False) -> str:
        return self.client(single=single).get(path).data.decode()


@pytest.fixture
def harness(tmp_path: Path) -> _Harness:
    return _Harness(tmp_path)


def _which(path: str | None) -> Callable[[str], str | None]:
    """Return a ``shutil.which`` that gives this path, or None, for every command."""

    def which(_: str) -> str | None:
        return path

    return which


class TestClaudeCode:
    """The output of ``claude agents --json``."""

    def test_states(self) -> None:
        """A background session has a state besides its status."""
        rows: list[Any] = [
            {"sessionId": "a", "cwd": "/x", "name": "One", "status": "busy"},
            {"sessionId": "b", "cwd": "/x", "status": "waiting", "waitingFor": "y"},
            {"sessionId": "c", "cwd": "/x", "status": "idle"},
            {"sessionId": "d", "cwd": "/x", "status": "busy", "state": "blocked"},
            {"sessionId": "e", "cwd": "/x", "status": "new"},
            {"sessionId": "f", "cwd": "/x"},
            {"sessionId": 7, "cwd": "/x"},
            {"sessionId": "g"},
            "text",
        ]
        found = parse_claude_code(json.dumps(rows).encode())
        assert [(x.id, x.state) for x in found] == [
            ("a", "working"),
            ("b", "waiting"),
            ("c", "idle"),
            ("d", "waiting"),
            ("e", "unknown"),
            ("f", "unknown"),
        ]
        assert found[0] == Session("a", "One", Path("/x"), "working")

    @pytest.mark.parametrize("output", [b"", b"{}", b"not json", b"\xff"])
    def test_other_output(self, output: bytes) -> None:
        """An older or newer version can print something else."""
        with pytest.raises(HarnessError, match="JSON list"):
            parse_claude_code(output)

    def test_not_installed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The message says that the command is not on PATH."""
        monkeypatch.setattr(module.shutil, "which", _which(None))
        with pytest.raises(HarnessError, match="not on PATH"):
            read_claude_code()

    @pytest.mark.parametrize(
        ("result", "text"),
        [
            (subprocess.TimeoutExpired("claude", 1), "no answer"),
            (PermissionError(13, "Permission denied"), "Permission denied"),
            (subprocess.CompletedProcess([], 3, b"", b"secret"), "code 3"),
        ],
    )
    def test_command_fails(
        self, monkeypatch: pytest.MonkeyPatch, result: object, text: str
    ) -> None:
        """Every way to fail is a HarnessError, without what the command printed."""

        def run(*_: object, **__: object) -> object:
            if isinstance(result, Exception):
                raise result
            return result

        monkeypatch.setattr(module.shutil, "which", _which("/bin/claude"))
        monkeypatch.setattr(module.subprocess, "run", run)
        with pytest.raises(HarnessError, match=text) as caught:
            read_claude_code()
        assert "secret" not in str(caught.value)


def _assistant(stop: str, *tools: str) -> dict[str, Any]:
    blocks = [{"type": "tool_use", "name": x} for x in tools]
    content = [{"type": "text", "text": "Hay"}, *blocks]
    return {"type": "assistant", "message": {"stop_reason": stop, "content": content}}


def _user(content: object) -> dict[str, Any]:
    return {"type": "user", "message": {"content": content}}


_RESULT = _user([{"type": "tool_result", "content": "ok"}])
_STOPPED = _user([{"type": "text", "text": "[Request interrupted by user]"}])


class TestSubagents:
    """The files that Claude Code writes for the subagents of a session."""

    @staticmethod
    def write(
        projects: Path, name: str, *records: object, meta: str | None = None
    ) -> Path:
        """Write the transcript of a subagent of session "s"."""
        path = projects / "-farm" / "s" / "subagents" / f"agent-{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(x) + "\n" for x in records))
        text = json.dumps({"description": name}) if meta is None else meta
        path.with_suffix(".meta.json").write_text(text)
        return path

    @pytest.mark.parametrize(
        ("records", "running"),
        [
            ([], True),
            ([_user("Count the hens")], True),
            ([_assistant("tool_use", "Bash")], True),
            ([_assistant("tool_use", "Bash"), _RESULT], True),
            ([_assistant("tool_use", "Bash"), _RESULT, {"type": "api-request"}], True),
            ([_assistant("end_turn")], False),
            ([_assistant("end_turn"), {"type": "api-request"}, ["x"]], False),
            ([_assistant("tool_use", "SubagentHandback"), _RESULT], False),
            ([_assistant("tool_use", "StructuredOutput"), _RESULT], False),
            ([_assistant("tool_use", "Bash"), _STOPPED], False),
            ([_assistant("end_turn"), _user("Count them again")], True),
        ],
    )
    def test_running(self, tmp_path: Path, records: list[Any], running: bool) -> None:
        """The last message decides, and more work after it starts it again."""
        self.write(tmp_path, "hens", *records)
        assert running_subagents(tmp_path, "s", 0) == (("hens",) if running else ())

    def test_ends_between_two_looks(self, tmp_path: Path) -> None:
        """A transcript that has grown is read again."""
        self.write(tmp_path, "hens", _user("Count the hens"))
        assert running_subagents(tmp_path, "s", 0) == ("hens",)
        self.write(tmp_path, "hens", _user("Count the hens"), _assistant("end_turn"))
        assert running_subagents(tmp_path, "s", 0) == ()

    def test_only_the_end_is_read(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A line that is cut off at the start of the part is skipped."""
        monkeypatch.setattr(module, "_END_OF_TRANSCRIPT", 200)
        self.write(tmp_path, "hens", _user("x" * 500), _assistant("end_turn"))
        assert running_subagents(tmp_path, "s", 0) == ()

    def test_from_before_the_session_was_resumed(self, tmp_path: Path) -> None:
        """Its process is gone, so it does not run although it never ended."""
        path = self.write(tmp_path, "hens", _user("Count the hens"))
        os.utime(path, (1000, 1000))
        assert running_subagents(tmp_path, "s", 1_000_000) == ("hens",)
        assert running_subagents(tmp_path, "s", 1_000_001) == ()

    @pytest.mark.parametrize(
        ("meta", "text"),
        [
            ('{"description": " Mend it ", "agentType": "Explore"}', "Mend it"),
            ('{"description": "", "agentType": "Explore"}', "Explore"),
            ('{"description": 7}', "Subagent"),
            ("[]", "Subagent"),
            ("not json", "Subagent"),
        ],
    )
    def test_description(self, tmp_path: Path, meta: str, text: str) -> None:
        """Something is shown when the file is not as expected."""
        self.write(tmp_path, "hens", meta=meta)
        assert running_subagents(tmp_path, "s", 0) == (text,)

    def test_of_a_workflow(self, tmp_path: Path) -> None:
        """They are in a folder below, and the names are sorted."""
        self.write(tmp_path, "sheep")
        path = tmp_path / "-farm/s/subagents/workflows/w/agent-1.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")
        path.with_suffix(".meta.json").write_text('{"description": "Hens"}')
        assert running_subagents(tmp_path, "s", 0) == ("Hens", "sheep")

    def test_other_sessions(self, tmp_path: Path) -> None:
        """Neither a missing folder nor an odd ID or time is an error."""
        self.write(tmp_path, "hens")
        for session_id in ("other", "*", "../s"):
            assert running_subagents(tmp_path, session_id, 0) == ()
        assert running_subagents(tmp_path, "s", None) == ()
        assert running_subagents(tmp_path / "none", "s", 0) == ()

    def test_in_the_sessions(self, tmp_path: Path) -> None:
        """They are in the session that started them."""
        self.write(tmp_path, "hens")
        rows = [
            {"sessionId": x, "cwd": "/x", "status": "busy", "startedAt": 5}
            for x in ("s", "t")
        ]
        found = parse_claude_code(json.dumps(rows).encode(), tmp_path)
        assert [x.subagents for x in found] == [("hens",), ()]


def _recap(content: object = "Mending the gate.") -> dict[str, Any]:
    return {"type": "system", "subtype": "away_summary", "content": content}


class TestRecap:
    """The recap in the transcript of a session."""

    @staticmethod
    def write(projects: Path, *records: object, folder: str = "-farm") -> Path:
        """Write the transcript of session "s"."""
        path = projects / folder / "s.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(x) + "\n" for x in records))
        return path

    @pytest.mark.parametrize(
        ("records", "text"),
        [
            ([], ""),
            ([_user("Mend it"), _assistant("end_turn")], ""),
            ([_assistant("end_turn"), _recap()], "Mending the gate."),
            ([_recap(), {"type": "ai-title"}, ["x"]], "Mending the gate."),
            ([_recap(), {"type": "system", "subtype": "x"}], "Mending the gate."),
            ([_recap("Old."), _user("Go on"), _recap("New.")], "New."),
            ([_recap(), _user("Go on")], ""),
            ([_recap(), _assistant("tool_use", "Bash")], ""),
            ([_recap("Mending. (turn off recaps in /config)")], "Mending."),
            ([_recap("Mending (the gate).")], "Mending (the gate)."),
            ([_recap(7)], ""),
        ],
    )
    def test_current(self, tmp_path: Path, records: list[Any], text: str) -> None:
        """Only a message makes it outdated, not the other records."""
        self.write(tmp_path, *records)
        assert current_recap(tmp_path, "s") == text

    def test_read_again_only_after_a_change(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The sessions are read every 2 seconds."""
        reads: list[Path] = []
        read = module._from_the_end  # pyright: ignore[reportPrivateUsage]

        def count(path: Path, size: int) -> Any:
            reads.append(path)
            return read(path, size)

        monkeypatch.setattr(module, "_from_the_end", count)
        self.write(tmp_path, _recap())
        assert current_recap(tmp_path, "s") == "Mending the gate."
        assert current_recap(tmp_path, "s") == "Mending the gate."
        assert len(reads) == 1
        self.write(tmp_path, _recap(), _user("Go on"))
        assert current_recap(tmp_path, "s") == ""
        assert len(reads) == 2

    def test_newest_of_two_transcripts(self, tmp_path: Path) -> None:
        """A session can have a transcript in two folders."""
        old = self.write(tmp_path, _recap("Old."), folder="-a")
        self.write(tmp_path, _recap("New."), folder="-b")
        os.utime(old, (1000, 1000))
        assert current_recap(tmp_path, "s") == "New."

    def test_not_readable(self, tmp_path: Path) -> None:
        """Neither a missing file, an odd ID nor a folder is an error."""
        self.write(tmp_path, _recap())
        for session_id in ("other", "*", "../s"):
            assert current_recap(tmp_path, session_id) == ""
        assert current_recap(tmp_path / "none", "s") == ""
        (tmp_path / "-farm" / "t.jsonl").mkdir()
        assert current_recap(tmp_path, "t") == ""

    def test_in_the_sessions(self, tmp_path: Path) -> None:
        """It is in its own session."""
        self.write(tmp_path, _recap())
        rows = [{"sessionId": x, "cwd": "/x", "status": "idle"} for x in ("s", "t")]
        found = parse_claude_code(json.dumps(rows).encode(), tmp_path)
        assert [x.recap for x in found] == ["Mending the gate.", ""]


class TestVibe:
    """The session store that Vibe writes under $VIBE_HOME/logs/session."""

    @staticmethod
    def write(
        root: Path,
        session_id: str,
        *,
        status: str = "running",
        cwd: str | None = "/x",
        title: str | None = "One",
        parent: str | None = None,
        preview: str = "Mend the gate",
        updated: int = 1,
    ) -> None:
        """Write the listing summary of one session."""
        folder = root / "unified" / session_id
        folder.mkdir(parents=True, exist_ok=True)
        session: dict[str, Any] = {
            "id": session_id,
            "status": {"type": status},
            "preview": preview,
            "updatedAt": updated,
        }
        if title is not None:
            session["title"] = title
        if parent is not None:
            session["parentSessionId"] = parent
        entry: dict[str, Any] = {"session": session}
        if cwd is not None:
            entry["metadata"] = {"cwd": cwd}
        (folder / "listing-summary.json").write_text(json.dumps({"entry": entry}))

    def test_states(self, tmp_path: Path) -> None:
        """A live session is working, waiting or idle; an exited one is not listed."""
        self.write(tmp_path, "a", status="running")
        self.write(tmp_path, "b", status="blocked")
        self.write(tmp_path, "c", status="idle")
        self.write(tmp_path, "d", status="running")  # exited: no lease held
        self.write(tmp_path, "e", status="something-new")
        found = parse_vibe(tmp_path, held=lambda x: x in {"a", "b", "c", "e"})
        assert [(x.id, x.state) for x in found] == [
            ("a", "working"),
            ("b", "waiting"),
            ("c", "idle"),
            ("e", "unknown"),
        ]

    def test_name_and_recap(self, tmp_path: Path) -> None:
        """The title is the name, the first prompt the recap, the ID without a title."""
        self.write(tmp_path, "abcdef12", title=None, preview="Mend the gate")
        self.write(tmp_path, "b", title="Hens", preview="")
        found = parse_vibe(tmp_path, held=lambda _: True)
        assert found[0].name == "abcdef12"[:8]
        assert found[0].recap == "Mend the gate"
        assert found[1].name == "Hens"
        assert found[1].recap == ""

    def test_subagents(self, tmp_path: Path) -> None:
        """The live children of a session are its subagents, by their prompt."""
        self.write(tmp_path, "s")
        self.write(
            tmp_path,
            "child-a",
            parent="s",
            title=None,
            preview="Read-only review of the history.\nMore.",
            updated=2,
        )
        self.write(tmp_path, "child-b", parent="s", title="Explorer", updated=3)
        self.write(tmp_path, "child-c", parent="s", updated=4)  # not live
        self.write(tmp_path, "child-d", parent="other", updated=5)
        found = parse_vibe(tmp_path, held=lambda x: x in {"s", "child-a", "child-b"})
        assert [x.id for x in found] == ["s"]
        assert found[0].subagents == (
            "Explorer",
            "Read-only review of the history.",
        )

    def test_long_subagent_prompt_is_cut(self, tmp_path: Path) -> None:
        """The first line of the prompt is cut to a readable length."""
        self.write(tmp_path, "s")
        self.write(tmp_path, "c", parent="s", title=None, preview="x" * 200)
        found = parse_vibe(tmp_path, held=lambda _: True)
        assert found[0].subagents == ("x" * 79 + "…",)

    @pytest.mark.parametrize(
        "content",
        [
            "",
            "not json",
            "[]",
            '{"entry": []}',
            '{"entry": {"session": "x"}}',
            '{"entry": {"session": {"id": "other"}}}',
        ],
    )
    def test_broken_summaries_are_left_out(self, tmp_path: Path, content: str) -> None:
        """A newer or older Vibe can write something else."""
        folder = tmp_path / "unified" / "s"
        folder.mkdir(parents=True)
        (folder / "listing-summary.json").write_text(content)
        assert parse_vibe(tmp_path, held=lambda _: True) == []

    def test_without_a_folder_or_a_store(self, tmp_path: Path) -> None:
        """A session without a working folder cannot be placed in a repo."""
        self.write(tmp_path, "a", cwd=None)
        assert parse_vibe(tmp_path, held=lambda _: True) == []
        assert parse_vibe(tmp_path / "none") == []


class TestSetting:
    """Which harnesses are turned on."""

    def test_every_harness_has_an_adapter(self) -> None:
        """The two lists are in different modules."""
        assert set(HARNESSES) == set(ADAPTERS)

    def test_option_then_variable_then_file(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An empty option turns it off."""
        monkeypatch.delenv("DCAT_WEB_AGENTS", raising=False)
        assert resolve_agents(None) == []
        assert resolve_agents(None, ["claude-code"]) == ["claude-code"]
        monkeypatch.setenv("DCAT_WEB_AGENTS", "claude-code, claude-code")
        assert resolve_agents(None) == ["claude-code"]
        assert resolve_agents("", ["claude-code"]) == []

    def test_unknown_name(self) -> None:
        """The error has the known names."""
        with pytest.raises(ConfigError, match=r"clod.*claude-code"):
            resolve_agents("clod")

    def test_file(self, tmp_path: Path) -> None:
        """The key is a list."""
        file = tmp_path / "dogcatweb.toml"
        file.write_text('agents = ["claude-code"]\n')
        assert load_config(file).agents == ("claude-code",)
        assert not load_config(file).warnings
        file.write_text('agents = "claude-code"\n')
        with pytest.raises(ConfigError, match="agents is not a list"):
            load_config(file)


class TestAgents:
    """The groups, the repos and the version."""

    def test_repo_of_a_session(self, harness: _Harness) -> None:
        """A folder below a repo belongs to it, and other folders are left out."""
        harness.show("working", folder="farm/barn/loft")
        assert [x.repo for x in harness.agents.grouped()[0][2]] == ["farm"]
        for folder in (".", "farmhouse"):
            harness.show("working", folder=folder)
            assert not harness.groups()

    def test_newly_idle_until_ten_minutes(self, harness: _Harness) -> None:
        """The version changes when the time is up, although no status does."""
        harness.show("working")
        harness.show("idle")
        harness.now += timedelta(minutes=9)
        assert harness.groups() == {"Waiting for you": ["Gate work"]}
        before = harness.agents.version()
        harness.now += timedelta(minutes=2)
        assert harness.groups() == {"Idle": ["Gate work"]}
        assert harness.agents.version() != before

    def test_idle_at_the_first_look(self, harness: _Harness) -> None:
        """When it finished is not known, so it does not count as newly idle."""
        harness.show("idle")
        assert harness.groups() == {"Idle": ["Gate work"]}

    def test_new_session(self, harness: _Harness) -> None:
        """It waits for its first prompt, but has not finished anything."""

        def text() -> str:
            return re.sub(r"<[^>]*>", "", harness.html())

        harness.agents.poll()
        harness.show("idle")
        assert harness.groups() == {"Waiting for you": ["Gate work"]}
        assert "Claude Code, started just now" in text()
        harness.agents.poll()
        assert "started just now" in text()
        harness.show("working")
        harness.show("idle")
        assert "Claude Code, finished just now" in text()

    def test_a_failure_keeps_the_times(self, harness: _Harness) -> None:
        """The page has the reason, and a session is not new when it is back."""
        harness.show("working")
        harness.show("idle")
        harness.error = HarnessError("no answer")
        harness.agents.poll()
        assert harness.agents.problems == ("Claude Code: no answer",)
        assert "Claude Code: no answer" in harness.html()
        harness.error = None
        harness.now += timedelta(minutes=11)
        harness.agents.poll()
        assert harness.groups() == {"Idle": ["Gate work"]}

    def test_an_error_in_an_adapter(self, harness: _Harness) -> None:
        """It does not stop the polling, and its text is not shown."""
        harness.error = KeyError("secret")
        harness.agents.poll()
        assert harness.agents.problems == ("Claude Code: KeyError",)


class TestPages:
    """The Agents tab."""

    def test_off(self, harness: _Harness) -> None:
        """Without the setting there is no tab, and no page."""
        client = create_app(Stores(harness.sources)).test_client()
        assert b"tab-agents" not in client.get("/").data
        assert client.get("/agents").status_code == 404

    @pytest.mark.parametrize("single", [False, True])
    def test_without_an_issue(self, harness: _Harness, single: bool) -> None:
        """It is listed, and the number is on every page."""
        harness.show("waiting", name="<b>Gate</b>")
        html = harness.html(single=single)
        assert "Waiting for you (1)" in html
        assert '<div class="ag"><b>&lt;b&gt;Gate' in html
        assert "1 waiting for you" in harness.html("/", single=single)

    def test_no_number_without_waiting(self, harness: _Harness) -> None:
        """The tab is there without it."""
        harness.show("working")
        html = harness.html("/")
        assert "tab-agents" in html
        assert "agn" not in html

    def test_no_agents(self, harness: _Harness) -> None:
        """The page says that there are none."""
        harness.agents.poll()
        assert "No running agents in these repos." in harness.html()
        assert "No running agents in this repo." in harness.html(single=True)

    def test_not_on_repos(self, harness: _Harness) -> None:
        """The Repos page has only the Agents tab, with the only number."""
        harness.show("waiting")
        html = harness.html("/repos")
        assert "Gate work" not in html
        assert html.count('class="agn"') == 1

    def test_issue(self, harness: _Harness, monkeypatch: pytest.MonkeyPatch) -> None:
        """Every issue in progress is a row, and the page opens the newest."""

        def links(path: Path) -> list[AgentLink]:
            if path.parent.name != "farm":
                return []
            made = [(harness.issue, 1), (harness.ready, 2), ("farm-gone", 3)]
            return [
                AgentLink(
                    "claude-code", "id-Gate work", issue_id, harness.now + n * hour
                )
                for issue_id, n in made
            ]

        hour = timedelta(hours=1)
        monkeypatch.setattr(module, "read_links", links)
        harness.show("working")
        html = harness.html()
        assert "<h1>Mend the gate</h1>" in html
        assert "Feed the hens" not in html
        assert harness.issue in html

    @pytest.mark.parametrize("single", [False, True])
    def test_several_issues(
        self, harness: _Harness, monkeypatch: pytest.MonkeyPatch, single: bool
    ) -> None:
        """The agent is there once, with a row that opens each of them."""
        farm = StoreFile(harness.base / "farm", "farm")
        for issue_id, title in (("gate", "Mend the gate"), ("hens", "Feed the hens")):
            farm.add(issue_id, title, status=Status.IN_PROGRESS)
        farm.save()

        def links(path: Path) -> list[AgentLink]:
            ids = [harness.issue, harness.ready] if path.parent.name == "farm" else []
            return [
                AgentLink("claude-code", "id-Gate work", x, harness.now) for x in ids
            ]

        monkeypatch.setattr(module, "read_links", links)
        harness.show("working")
        tab = harness.html(single=single).split('<div class="grp">')[1]
        assert "Working (1)" in tab
        assert tab.count('class="ag"') == 1
        for issue_id in (harness.issue, harness.ready):
            assert f"id={issue_id}" in tab or f"/{issue_id}" in tab
        assert tab.count('class="it d1"') == 2

    @pytest.mark.parametrize("single", [False, True])
    def test_repo_with_an_issue_elsewhere(
        self, harness: _Harness, monkeypatch: pytest.MonkeyPatch, single: bool
    ) -> None:
        """The agent has the repo of its folder, unless only one repo is shown."""

        def links(path: Path) -> list[AgentLink]:
            ids = [harness.issue] if path.parent.name == "farm" else []
            return [
                AgentLink("claude-code", "id-Gate work", x, harness.now) for x in ids
            ]

        monkeypatch.setattr(module, "read_links", links)
        folder = "farm" if single else "mill"
        harness.show("working", folder=folder)
        tab = harness.html(single=single).split('<div class="grp">')[1]
        row, issues = tab.split('<div class="ag">')[1].split("</div>", 1)
        assert harness.issue in issues
        assert ("<span>mill</span>" in row) is not single
        assert ('class="rn' in row) is not single

    def test_subagents(self, harness: _Harness) -> None:
        """The number and what each does, and an open page is told when one ends."""
        harness.show("working", subagents=("Count <hens>", "Mend"))
        html = harness.html()
        assert "Claude Code, 2 subagents" in html
        assert '<span class="sa">Count &lt;hens&gt;</span>' in html
        before = harness.agents.version()
        harness.show("working", subagents=("Mend",))
        assert harness.agents.version() != before
        assert "1 subagent<" in harness.html()

    def test_recap(self, harness: _Harness) -> None:
        """It is below the name, and an open page is told when it is outdated."""
        harness.show("idle", recap="Mend <it>")
        assert "<b>Gate work</b><p>Mend &lt;it&gt;</p>" in harness.html()
        before = harness.agents.version()
        harness.show("idle")
        assert harness.agents.version() != before
        assert "<b>Gate work</b><small>" in harness.html()

    def test_version(self, harness: _Harness) -> None:
        """The version changes with the status, but not while a session works on."""
        client = harness.client()
        harness.show("working")
        before = client.get("/version").data
        harness.now += timedelta(minutes=5)
        harness.agents.poll()
        assert client.get("/version").data == before
        harness.show("waiting")
        assert client.get("/version").data != before


class TestOnIssues:
    """The line on a card or row, and in the open issue."""

    @pytest.fixture
    def linked(self, harness: _Harness, monkeypatch: pytest.MonkeyPatch) -> _Harness:
        """Return a harness whose session has started both issues of the farm."""

        def links(path: Path) -> list[AgentLink]:
            ids = [harness.issue, harness.ready] if path.parent.name == "farm" else []
            return [
                AgentLink("claude-code", "id-Gate work", x, harness.now) for x in ids
            ]

        monkeypatch.setattr(module, "read_links", links)
        return harness

    @pytest.mark.parametrize("single", [False, True])
    def test_card_row_and_issue(self, linked: _Harness, single: bool) -> None:
        """The issue that is not in progress has no line."""
        linked.show("waiting")
        board = linked.html("/", single=single)
        assert board.count('class="ln agf"') == 1
        assert '<span class="w">waiting for you</span>' in board
        page = linked.html(f"/i/farm?id={linked.issue}", single=single)
        assert page.count('class="ln agf"') == 1
        assert '<p class="by-agent"><b>Gate work</b>' in page
        other = linked.html(f"/i/farm?id={linked.ready}", single=single)
        assert "by-agent" not in other

    def test_hidden_repo(self, linked: _Harness) -> None:
        """Hiding a repo leaves out its issues, but not its agents and what they do."""
        linked.show("waiting")
        client = linked.client()
        client.set_cookie("dcat_hidden", "farm")
        html = client.get("/agents").data.decode()
        assert "<b>Gate work</b>" in html
        assert "<b>Mend the gate</b>" in html
        board = client.get("/").data.decode()
        assert "1 waiting for you" in board
        assert "Mend the gate" not in board

    def test_words(self, linked: _Harness) -> None:
        """Working has no word, and a finished turn has its time."""

        def line() -> str:
            text = linked.html("/").split('class="ln agf">')[1].split("</small>")[0]
            return " ".join(re.sub(r"<[^>]*>", "", text).split())

        linked.show("working")
        assert line() == "Claude Code"
        linked.show("working", subagents=("Count the hens",))
        assert line() == "Claude Code, 1 subagent"
        linked.show("idle")
        assert line() == "Claude Code finished just now"
        linked.now += timedelta(minutes=11)
        assert line().startswith("Claude Code idle, ")
        linked.show("unknown")
        assert line().startswith("Claude Code unknown status, ")

    def test_gone_with_the_session(self, linked: _Harness) -> None:
        """A link alone shows nothing."""
        linked.show("working")
        linked.sessions = []
        linked.agents.poll()
        assert "agf" not in linked.html("/")
