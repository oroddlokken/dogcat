"""Tests for the links between agent sessions and issues."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from dogcat import vibe_sessions
from dogcat.agent_links import (
    AGENT_LINKS_FILENAME,
    AgentLink,
    announce,
    is_tracked,
    read_links,
)
from dogcat.cli import app
from dogcat.config import DogcatConfig, save_config
from dogcat.global_config import save_global_config_value
from dogcat.storage import JSONLStorage
from dogcat.vibe_sessions import VibeSession
from tests.cli_test_helpers import runner

if TYPE_CHECKING:
    from conftest import GitRepo

SESSION = "11111111-aaaa"
VARIABLE = "CLAUDE_CODE_SESSION_ID"


@pytest.fixture(autouse=True)
def _agent_shell(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(VARIABLE, SESSION)
    monkeypatch.setenv("CLAUDE_CODE_MESSAGING_TOKEN", "a-secret")


@pytest.fixture
def store(git_repo: GitRepo, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return the store of a git repo made by an older dcat, that a server shows."""
    monkeypatch.chdir(git_repo.path)
    folder = git_repo.path / ".dogcats"
    folder.mkdir(exist_ok=True)
    (folder / "issues.jsonl").touch()
    (git_repo.path / ".gitignore").write_text(
        ".dogcats/config.local.toml\n.dogcats/.issues.lock\n"
    )
    save_config(str(folder), DogcatConfig(namespace="dc"))
    announce([folder])
    return folder


def dcat(*args: str) -> str:
    result = runner.invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.stdout


def create(*args: str) -> str:
    data = json.loads(dcat("create", "An issue", "--json", *args))
    return f"{data['namespace']}-{data['id']}"


def linked(store: Path) -> list[tuple[str, str]]:
    return [(x.session_id, x.issue_id) for x in read_links(store)]


def git_status(folder: Path) -> str:
    return subprocess.run(
        ["git", "status", "--porcelain", "-uall"],
        cwd=folder,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


class TestRecording:
    """Which commands save a link."""

    def test_update_to_in_progress(self, store: Path) -> None:
        """The link has the session, the full ID and the time."""
        issue = create()
        assert linked(store) == []
        before = datetime.now(UTC)
        dcat("update", issue, "--status", "in_progress")
        (link,) = read_links(store)
        assert link == AgentLink("claude-code", SESSION, issue, link.when)
        assert before <= link.when <= datetime.now(UTC)

    def test_create_in_progress(self, store: Path) -> None:
        """An issue created as in_progress is linked too."""
        issue = create("--status", "in_progress")
        assert linked(store) == [(SESSION, issue)]

    def test_a_partial_id_is_saved_as_the_full_one(self, store: Path) -> None:
        """The command accepts a partial ID."""
        issue = create()
        dcat("update", issue.removeprefix("dc-"), "--status", "in_progress")
        assert linked(store) == [(SESSION, issue)]

    def test_several_issues_in_one_command(self, store: Path) -> None:
        """Each issue gets a link."""
        issues = [create(), create()]
        dcat("update", *issues, "--status", "in_progress")
        assert linked(store) == [(SESSION, issue) for issue in issues]

    def test_again_in_a_new_session_adds_one(
        self, store: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """/clear gives a session a new ID, and the agent sets the status again."""
        issue = create("--status", "in_progress")
        dcat("update", issue, "--status", "in_progress")
        assert linked(store) == [(SESSION, issue)]
        monkeypatch.setenv(VARIABLE, "2222")
        dcat("update", issue, "--status", "in_progress")
        assert linked(store) == [(SESSION, issue), ("2222", issue)]

    def test_other_changes_save_nothing(self, store: Path) -> None:
        """Only in_progress links an issue."""
        issue = create()
        dcat("update", issue, "--priority", "1")
        dcat("update", issue, "--status", "in_review")
        assert not (store / AGENT_LINKS_FILENAME).exists()

    def test_outside_an_agent(
        self, store: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A person's shell has no session ID."""
        monkeypatch.delenv(VARIABLE)
        create("--status", "in_progress")
        assert not (store / AGENT_LINKS_FILENAME).exists()

    def test_a_refused_change_saves_nothing(self, store: Path) -> None:
        """The write hook refuses the change before the link is saved."""
        issue = create()
        save_global_config_value("pre_write_hook", "exit 1")
        result = runner.invoke(app, ["update", issue, "--status", "in_progress"])
        assert result.exit_code == 1
        assert not (store / AGENT_LINKS_FILENAME).exists()

    def test_another_branch_saves_nothing(
        self, store: Path, git_repo: GitRepo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With --branch the store of this checkout is unchanged."""
        # dcat makes a commit too, and git_repo gives an identity only to its own.
        for key in ("AUTHOR", "COMMITTER"):
            monkeypatch.setenv(f"GIT_{key}_NAME", "Test")
            monkeypatch.setenv(f"GIT_{key}_EMAIL", "test@example.com")
        issue = create()
        git_repo.commit_all("x")
        git_repo.git("branch", "other")
        dcat("update", issue, "--status", "in_progress", "--branch", "other")
        assert not (store / AGENT_LINKS_FILENAME).exists()

    def test_only_the_session_id_is_saved(self, store: Path) -> None:
        """The token is not saved, and issues.jsonl has no session ID."""
        create("--status", "in_progress")
        assert "a-secret" not in (store / AGENT_LINKS_FILENAME).read_text()
        assert SESSION not in (store / "issues.jsonl").read_text()


class TestVibeRecording:
    """Vibe sets no session ID in the shell, only VIBE_SESSION."""

    @pytest.fixture(autouse=True)
    def vibe_shell(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Set the shell of a command that Vibe runs, without a Claude Code variable."""
        monkeypatch.delenv(VARIABLE)
        monkeypatch.setenv("VIBE_SESSION", "1")

    def live(self, monkeypatch: pytest.MonkeyPatch, *sessions: VibeSession) -> None:
        """Make ``read_sessions`` return these sessions, as a Vibe home has them."""

        def fake_read(_root: Path, **_kwargs: object) -> list[VibeSession]:
            return list(sessions)

        monkeypatch.setattr(vibe_sessions, "session_root", lambda: Path("/none"))
        monkeypatch.setattr(vibe_sessions, "read_sessions", fake_read)

    @staticmethod
    def session(folder: Path, session_id: str) -> VibeSession:
        """Return a live root session in ``folder``."""
        return VibeSession(
            session_id, "One", folder, "running", None, "Mend the gate", 1, True
        )

    def test_in_progress_links_the_live_session(
        self, store: Path, git_repo: GitRepo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The live session whose folder is the repo is saved with the issue."""
        self.live(monkeypatch, self.session(git_repo.path, "vibe-1"))
        issue = create("--status", "in_progress")
        assert linked(store) == [("vibe-1", issue)]

    def test_a_session_in_a_subfolder_of_the_repo(
        self, store: Path, git_repo: GitRepo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A session started below the repo still counts."""
        self.live(monkeypatch, self.session(git_repo.path / "sub", "vibe-2"))
        issue = create("--status", "in_progress")
        assert linked(store) == [("vibe-2", issue)]

    def test_the_newest_of_several_live_sessions(
        self, store: Path, git_repo: GitRepo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Several live sessions in the repo: the one updated last is linked."""
        older = self.session(git_repo.path, "old")
        newer = self.session(git_repo.path, "new")
        self.live(monkeypatch, older._replace(updated=1), newer._replace(updated=2))
        issue = create("--status", "in_progress")
        assert linked(store) == [("new", issue)]

    def test_no_live_session_in_the_repo(
        self, store: Path, git_repo: GitRepo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An ended session, or one in another repo, links nothing."""
        ended = self.session(git_repo.path, "ended")._replace(live=False)
        elsewhere = self.session(Path("/elsewhere"), "elsewhere")
        self.live(monkeypatch, ended, elsewhere)
        create("--status", "in_progress")
        assert not (store / AGENT_LINKS_FILENAME).exists()

    def test_the_claude_variable_is_preferred(
        self, store: Path, git_repo: GitRepo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A shell that has both variables is a Claude Code session."""
        monkeypatch.setenv(VARIABLE, SESSION)
        self.live(monkeypatch, self.session(git_repo.path, "vibe-1"))
        issue = create("--status", "in_progress")
        assert linked(store) == [(SESSION, issue)]


class TestRemoving:
    """A link is gone when the issue gets another status."""

    @pytest.mark.parametrize(
        "command",
        [["update", "--status", "in_review"], ["defer"], ["close"], ["delete"]],
        ids=["update", "defer", "close", "delete"],
    )
    def test_another_status(self, store: Path, command: list[str]) -> None:
        """The links of other issues stay."""
        issue = create("--status", "in_progress")
        other = create("--status", "in_progress")
        dcat(command[0], issue, *command[1:])
        assert linked(store) == [(SESSION, other)]

    def test_reopen(self, store: Path) -> None:
        """A link that a close in another program left is removed."""
        issue = create("--status", "in_progress")
        links = (store / AGENT_LINKS_FILENAME).read_text()
        dcat("close", issue)
        (store / AGENT_LINKS_FILENAME).write_text(links)
        dcat("reopen", issue)
        assert linked(store) == []

    def test_old_links_are_removed(self, store: Path) -> None:
        """A link is kept for 30 days."""

        def line(name: str, days: int) -> str:
            when = (datetime.now(UTC) - timedelta(days=days)).isoformat()
            record = {"harness": "claude-code", "session_id": name, "when": when}
            return json.dumps({**record, "issue_id": "dc-1"}) + "\n"

        file = store / AGENT_LINKS_FILENAME
        file.write_text(line("old", 31) + line("recent", 29))
        issue = create("--status", "in_progress")
        assert linked(store) == [("recent", "dc-1"), (SESSION, issue)]


class TestOptIn:
    """Links are saved only for the stores of a running ``dcat web --agents``."""

    @pytest.fixture
    def announced(self, store: Path) -> Path:
        """Return the file that the server refreshes."""
        cache = Path(os.environ["XDG_CACHE_HOME"]) / "dogcat"
        (file,) = cache.glob("agent-tracking-*")
        assert file.read_text() == str(store.resolve())
        return file

    def test_no_server(self, store: Path, announced: Path) -> None:
        """Without the flag nothing is saved."""
        announced.unlink()
        create("--status", "in_progress")
        assert not (store / AGENT_LINKS_FILENAME).exists()

    def test_a_server_that_was_killed(self, store: Path, announced: Path) -> None:
        """It cannot remove its file, so the file counts for a minute."""
        for age, tracked in ((40, True), (80, False)):
            when = datetime.now(UTC).timestamp() - age
            os.utime(announced, (when, when))
            assert is_tracked(store) is tracked

    def test_a_server_for_other_repos(self, store: Path, announced: Path) -> None:
        """A repo that the server does not show is not tracked."""
        announced.unlink()
        announce([store.parent / "other" / ".dogcats"])
        assert not is_tracked(store)
        announce([store, store.parent / "other" / ".dogcats"])
        assert is_tracked(store)

    def test_a_cache_folder_that_cannot_be_written(
        self, store: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The server goes on, and nothing is tracked."""
        file = tmp_path / "file"
        file.touch()
        monkeypatch.setenv("XDG_CACHE_HOME", str(file))
        announce([store])
        assert not is_tracked(store)


class TestGit:
    """The file is never listed by git status."""

    def test_a_repo_without_the_line_in_gitignore(self, store: Path) -> None:
        """The pattern is added once to info/exclude, and .gitignore stays as it is."""
        exclude = store.parent / ".git" / "info" / "exclude"
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_text("mine")
        ignored = (store.parent / ".gitignore").read_text()
        create("--status", "in_progress")
        create("--status", "in_progress")
        assert len(linked(store)) == 2
        assert ".agent_links" not in git_status(store)
        assert exclude.read_text() == "mine\n.agent_links*\n"
        assert (store.parent / ".gitignore").read_text() == ignored

    def test_a_repo_with_the_line(self, store: Path) -> None:
        """info/exclude is not changed."""
        with (store.parent / ".gitignore").open("a") as file:
            file.write(".dogcats/.agent_links*\n")
        create("--status", "in_progress")
        assert len(linked(store)) == 1
        assert ".agent_links" not in git_status(store)
        exclude = store.parent / ".git" / "info" / "exclude"
        assert not exclude.exists() or ".agent_links" not in exclude.read_text()

    def test_init_adds_the_line(
        self, git_repo: GitRepo, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A new repo has the pattern in .gitignore."""
        monkeypatch.chdir(git_repo.path)
        dcat("init")
        lines = (git_repo.path / ".gitignore").read_text().splitlines()
        assert ".dogcats/.agent_links*" in lines

    def test_nothing_is_saved_when_git_does_not_ignore_it(
        self, store: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A .gitignore can undo the exclude file."""
        (store.parent / ".gitignore").write_text("!.agent_links*\n")
        with caplog.at_level(logging.WARNING):
            create("--status", "in_progress")
        assert not (store / AGENT_LINKS_FILENAME).exists()
        assert "does not ignore" in caplog.text


class TestShared:
    """A .dogcatrc names a store in another folder."""

    def test_the_file_is_beside_the_issues(
        self, store: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The repo itself gets no .dogcats folder."""
        repo = tmp_path / "with-rc"
        repo.mkdir()
        (repo / ".dogcatrc").write_text(f"{store}\n")
        monkeypatch.setenv("DCAT_RC_WALKUP_UNRESTRICTED", "1")
        monkeypatch.chdir(repo)
        issue = create("--status", "in_progress")
        assert linked(store) == [(SESSION, issue)]
        assert not (repo / ".dogcats").exists()


class TestFailures:
    """A problem with the file never fails the command."""

    def test_the_file_cannot_be_written(
        self, store: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The issue is saved, and a warning is logged."""
        (store / AGENT_LINKS_FILENAME).mkdir()
        with caplog.at_level(logging.WARNING):
            issue = create("--status", "in_progress")
        saved = JSONLStorage(str(store / "issues.jsonl")).get(issue)
        assert saved is not None
        assert saved.status.value == "in_progress"
        assert "were not updated" in caplog.text
        assert read_links(store) == []
        assert not list(store.glob(f"{AGENT_LINKS_FILENAME}.*"))

    def test_a_missing_store_has_no_links(self, tmp_path: Path) -> None:
        """No file gives an empty list."""
        assert read_links(tmp_path / "none") == []

    def test_damaged_lines_are_left_out(self, tmp_path: Path) -> None:
        """The other lines are still read."""
        good = {
            "harness": "claude-code",
            "session_id": "s",
            "issue_id": "dc-1",
            "when": "2026-12-24T10:00:00+00:00",
        }
        bad: list[object] = [
            [],
            "text",
            {**good, "session_id": 5},
            {**good, "issue_id": ""},
            {**good, "when": "yesterday"},
            {**good, "when": None},
            {**good, "when": "2026-12-24T10:00:00"},
            {"harness": "claude-code"},
        ]
        lines = [json.dumps(x).encode() for x in bad]
        content = b"\n".join([b"{cut", b"\xff\xfe", *lines, json.dumps(good).encode()])
        (tmp_path / AGENT_LINKS_FILENAME).write_bytes(content)
        (link,) = read_links(tmp_path)
        assert link.issue_id == "dc-1"
        assert link.when == datetime(2026, 12, 24, 10, tzinfo=UTC)


class TestParallel:
    """Several dcat processes write at the same time."""

    def test_no_link_is_lost(self, store: Path) -> None:
        """Eight processes link eight sessions to one issue."""
        issue = create()
        sessions = [f"session-{n}" for n in range(8)]

        def run(session: str) -> int:
            return subprocess.run(
                [
                    *(sys.executable, "-m", "dogcat", "update", issue),
                    *("--status", "in_progress"),
                ],
                cwd=store.parent,
                env={**os.environ, VARIABLE: session},
                capture_output=True,
                check=False,
            ).returncode

        with ThreadPoolExecutor(8) as pool:
            assert list(pool.map(run, sessions)) == [0] * 8
        assert {x.session_id for x in read_links(store)} == set(sessions)
