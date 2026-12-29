"""Tests for dcat stage: stage one issue's records without the rest."""

from __future__ import annotations

import json
import subprocess
import sys
from typing import TYPE_CHECKING, Any

import meteorjson as orjson
import pytest
from conftest import _GIT_TEST_ENV
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.locking import advisory_file_lock
from dogcat.stage import plan_stage
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from pathlib import Path

runner = CliRunner()

STORE = ".dogcats/issues.jsonl"


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env=_GIT_TEST_ENV,
    )
    return result.stdout


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Return a git repo whose initialized .dogcats is committed."""
    _git(tmp_path, "init")
    result = runner.invoke(app, ["init", "--dogcats-dir", str(tmp_path / ".dogcats")])
    assert result.exit_code == 0
    _git(tmp_path, "add", ".dogcats/")
    _git(tmp_path, "commit", "-m", "init")
    return tmp_path


def _dcat(repo: Path, *args: str) -> Any:
    result = runner.invoke(app, [*args, "--dogcats-dir", str(repo / ".dogcats")])
    assert result.exit_code == 0, result.output
    return result


def _create(repo: Path, title: str, *extra: str) -> str:
    data = json.loads(_dcat(repo, "create", title, "--json", *extra).stdout)
    return f"{data['namespace']}-{data['id']}"


def _stage(repo: Path, *ids: str) -> Any:
    return runner.invoke(
        app, ["stage", *ids, "--json", "--dogcats-dir", str(repo / ".dogcats")]
    )


def _commit_all(repo: Path, message: str = "commit") -> None:
    _git(repo, "add", ".dogcats/")
    _git(repo, "commit", "-m", message)


def _index_storage(repo: Path, tmp_path: Path) -> JSONLStorage:
    """Load the staged blob into a scratch copy for assertions."""
    blob = subprocess.run(
        ["git", "-C", str(repo), "show", f":{STORE}"],
        check=True,
        capture_output=True,
        env=_GIT_TEST_ENV,
    ).stdout
    scratch = tmp_path / "scratch" / ".dogcats"
    scratch.mkdir(parents=True)
    (scratch / "issues.jsonl").write_bytes(blob)
    return JSONLStorage(str(scratch / "issues.jsonl"))


def _index_events(repo: Path) -> list[dict[str, Any]]:
    blob = _git(repo, "show", f":{STORE}")
    records = [orjson.loads(line) for line in blob.splitlines() if line.strip()]
    return [r for r in records if r.get("record_type") == "event"]


def _diff_ids(repo: Path, flag: str) -> set[str]:
    out = _dcat(repo, "diff", flag, "--json").stdout
    return {event["issue_id"] for event in json.loads(out)}


class TestStageIsolation:
    """Staging one issue leaves the others in the working tree."""

    def test_staged_and_unstaged_split(self, repo: Path) -> None:
        """Diff --staged lists X only and --unstaged lists Y only."""
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")

        result = _stage(repo, x)

        assert result.exit_code == 0, result.output
        assert json.loads(result.stdout)["staged"] == {x: 2}
        assert _diff_ids(repo, "--staged") == {x}
        assert _diff_ids(repo, "--unstaged") == {y}

    def test_working_tree_untouched(self, repo: Path) -> None:
        """The working file keeps every issue's records."""
        x = _create(repo, "Issue X")
        _create(repo, "Issue Y")
        before = (repo / STORE).read_bytes()

        assert _stage(repo, x).exit_code == 0

        assert (repo / STORE).read_bytes() == before

    def test_blob_contains_events_comments_close_and_deps(
        self, repo: Path, tmp_path: Path
    ) -> None:
        """Every record naming X is staged, and none of Y's are."""
        base = _create(repo, "Committed base")
        _commit_all(repo)
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        _dcat(repo, "comment", x, "add", "-t", "a note")
        _dcat(repo, "dep", x, "add", "--depends-on", base)
        _dcat(repo, "close", x, "--reason", "done")
        _dcat(repo, "update", y, "--status", "in_progress")

        assert _stage(repo, x).exit_code == 0

        staged = _index_storage(repo, tmp_path)
        issue = staged.get(x)
        assert issue is not None
        assert issue.status.value == "closed"
        assert issue.closed_reason == "done"
        assert [c.text for c in issue.comments] == ["a note"]
        assert [d.depends_on_id for d in staged.get_dependencies(x)] == [base]
        assert staged.get(y) is None
        event_ids = {e["issue_id"] for e in _index_events(repo)}
        assert x in event_ids
        assert y not in event_ids

    def test_repeated_stage_accumulates(self, repo: Path) -> None:
        """Staging Y after X keeps X staged, the way git add does."""
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        z = _create(repo, "Issue Z")

        assert _stage(repo, x).exit_code == 0
        assert _stage(repo, y).exit_code == 0

        assert _diff_ids(repo, "--staged") == {x, y}
        assert _diff_ids(repo, "--unstaged") == {z}

    def test_interleaved_issues_stage_in_working_order(self, repo: Path) -> None:
        """Staging X then Y leaves the index byte-equal to the working file.

        X's and Y's writes interleave in the store. The first stage appends X's lines;
        the second must not append Y's after them but restore the working file's order,
        or git keeps showing a diff that dcat diff does not report.
        """
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        _dcat(repo, "update", x, "--title", "Issue X, renamed")
        _dcat(repo, "update", y, "--title", "Issue Y, renamed")
        _dcat(repo, "close", x, "--reason", "done")

        assert _stage(repo, x).exit_code == 0
        assert _stage(repo, y).exit_code == 0

        index = subprocess.run(
            ["git", "-C", str(repo), "show", f":{STORE}"],
            check=True,
            capture_output=True,
            env=_GIT_TEST_ENV,
        ).stdout
        assert index == (repo / STORE).read_bytes()
        assert _diff_ids(repo, "--staged") == {x, y}
        assert _diff_ids(repo, "--unstaged") == set()

    def test_commit_contains_staged_issue_only(self, repo: Path) -> None:
        """A plain git commit after stage leaves Y uncommitted."""
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        assert _stage(repo, x).exit_code == 0

        _git(repo, "commit", "-m", "x only")

        assert _diff_ids(repo, "--staged") == set()
        assert _diff_ids(repo, "--unstaged") == {y}


class TestRecordsNotStaged:
    """A dependency or link to an uncommitted, unstaged issue is not staged."""

    def test_dependency_on_uncommitted_issue_not_staged(
        self, repo: Path, tmp_path: Path
    ) -> None:
        """The dependency is not staged, is named, and nothing dangles."""
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        _dcat(repo, "dep", x, "add", "--depends-on", y)

        result = _stage(repo, x)

        assert result.exit_code == 0, result.output
        held = json.loads(result.stdout)["held_back"]
        assert held == [
            {
                "kind": "dependency",
                "from_id": x,
                "to_id": y,
                "type": "blocks",
                "missing_id": y,
            }
        ]
        staged = _index_storage(repo, tmp_path)
        assert staged.get_dependencies(x) == []
        assert staged.find_dangling_dependencies() == []

    def test_dependency_not_staged_is_named_in_text_output(self, repo: Path) -> None:
        """The text output names the dependency not staged and the missing id."""
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        _dcat(repo, "dep", x, "add", "--depends-on", y)

        result = _dcat(repo, "stage", x)

        assert f"Not staged: dependency {x} → {y}" in result.stdout
        assert f"{y} is not committed or staged" in result.stdout

    def test_restage_with_only_unstaged_dependency_left(self, repo: Path) -> None:
        """Restaging does not claim X is clean while its dependency is not staged."""
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        _dcat(repo, "dep", x, "add", "--depends-on", y)
        _dcat(repo, "stage", x)

        result = _dcat(repo, "stage", x)

        assert f"{x}: nothing more to stage" in result.stdout
        assert f"Not staged: dependency {x} → {y}" in result.stdout

    def test_edge_staged_when_both_ids_staged_together(
        self, repo: Path, tmp_path: Path
    ) -> None:
        """Passing both endpoints in one call stages the dependency."""
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        _dcat(repo, "dep", x, "add", "--depends-on", y)

        result = _stage(repo, x, y)

        assert json.loads(result.stdout)["held_back"] == []
        staged = _index_storage(repo, tmp_path)
        assert [d.depends_on_id for d in staged.get_dependencies(x)] == [y]

    def test_edge_staged_when_other_end_already_staged(
        self, repo: Path, tmp_path: Path
    ) -> None:
        """An endpoint staged by an earlier call counts as present."""
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        _dcat(repo, "dep", x, "add", "--depends-on", y)
        assert _stage(repo, y).exit_code == 0

        result = _stage(repo, x)

        assert json.loads(result.stdout)["held_back"] == []
        staged = _index_storage(repo, tmp_path)
        assert [d.depends_on_id for d in staged.get_dependencies(x)] == [y]

    def test_uncommitted_parent_warned(self, repo: Path) -> None:
        """A parent that is neither committed nor staged is named."""
        parent = _create(repo, "Parent")
        child = _create(repo, "Child", "--parent", parent)

        result = _stage(repo, child)

        assert json.loads(result.stdout)["unstaged_parents"] == {child: parent}


class TestRewriteSinceIndex:
    """A rewritten working file is staged from replayed state."""

    def test_compacted_store_stages_from_state(
        self, repo: Path, tmp_path: Path
    ) -> None:
        """X's changes, including a removed dependency, stage; Y's stay unstaged."""
        x = _create(repo, "Issue X")
        y = _create(repo, "Issue Y")
        base = _create(repo, "Base")
        _dcat(repo, "dep", x, "add", "--depends-on", base)
        _commit_all(repo)
        _dcat(repo, "dep", x, "remove", "--depends-on", base)
        _dcat(repo, "update", x, "--title", "Issue X renamed")
        _dcat(repo, "update", y, "--title", "Issue Y renamed")
        JSONLStorage(str(repo / STORE))._save()  # pyright: ignore[reportPrivateUsage]

        result = _stage(repo, x)

        assert result.exit_code == 0, result.output
        assert json.loads(result.stdout)["rewritten"] is True
        staged = _index_storage(repo, tmp_path)
        staged_x = staged.get(x)
        staged_y = staged.get(y)
        assert staged_x is not None
        assert staged_y is not None
        assert staged_x.title == "Issue X renamed"
        assert staged.get_dependencies(x) == []
        assert staged_y.title == "Issue Y"
        assert _diff_ids(repo, "--staged") == {x}
        assert _diff_ids(repo, "--unstaged") == {y}
        events = [e for e in _index_events(repo) if e["issue_id"] == x]
        assert any(
            e.get("changes", {}).get("title", {}).get("new") == "Issue X renamed"
            for e in events
        )

    def test_compacted_store_keeps_base_lines(self, repo: Path) -> None:
        """The blob starts with the index's bytes, so the commit only appends."""
        x = _create(repo, "Issue X")
        _commit_all(repo)
        committed = _git(repo, "show", f"HEAD:{STORE}")
        _dcat(repo, "update", x, "--title", "Renamed")
        JSONLStorage(str(repo / STORE))._save()  # pyright: ignore[reportPrivateUsage]

        assert _stage(repo, x).exit_code == 0

        assert _git(repo, "show", f":{STORE}").startswith(committed)


class TestStageRemoval:
    """An archived, pruned or moved issue is staged by its removal event."""

    @staticmethod
    def _removals(repo: Path) -> dict[str, str]:
        return {
            e["issue_id"]: e["changes"]["removed"]["new"]
            for e in _index_events(repo)
            if e["event_type"] == "removed"
        }

    @pytest.mark.parametrize("which", ["old", "new"])
    def test_moved_issue(self, repo: Path, tmp_path: Path, which: str) -> None:
        """Either ID stages the move, and references in other issues follow."""
        x, dep = _create(repo, "Issue X"), _create(repo, "Dep")
        child = _create(repo, "Child", "--parent", x)
        _dcat(repo, "update", x, "--depends-on", dep)
        _commit_all(repo)
        _dcat(repo, "update", x, "--namespace", "q", "--title", "Moved")
        _dcat(repo, "update", child, "--title", "Not staged")
        new = f"q-{x.rsplit('-', 1)[1]}"

        result = _stage(repo, x if which == "old" else new)

        assert result.exit_code == 0, result.output
        assert json.loads(result.stdout)["removed"] == {x: f"moved to {new}"}
        staged = _index_storage(repo, tmp_path)
        assert staged.get_issue_ids() == {new, dep, child}
        moved, kid = staged.get(new), staged.get(child)
        assert moved is not None
        assert kid is not None
        assert moved.title == "Moved"
        assert (kid.parent, kid.title) == (new, "Child")
        assert [d.issue_id for d in staged.all_dependencies] == [new]
        assert self._removals(repo) == {x: f"moved to {new}"}
        own = {e["issue_id"] for e in _index_events(repo)} - self._removals(repo).keys()
        assert own == {new, dep, child}

    def test_moved_twice_and_back(self, repo: Path, tmp_path: Path) -> None:
        """Several uncommitted moves are staged as one."""
        x, y = _create(repo, "Issue X"), _create(repo, "Issue Y")
        _commit_all(repo)
        namespace, hash_x = x.rsplit("-", 1)
        hash_y = y.rsplit("-", 1)[1]
        _dcat(repo, "update", x, "--namespace", "q")
        _dcat(repo, "update", f"q-{hash_x}", "--namespace", "r")
        _dcat(repo, "update", y, "--namespace", "q")
        _dcat(repo, "update", f"q-{hash_y}", "--namespace", namespace)

        assert _stage(repo, f"r-{hash_x}", y).exit_code == 0

        ids = _index_storage(repo, tmp_path).get_issue_ids()
        assert ids == {f"r-{hash_x}", y}

    @pytest.mark.parametrize("how", ["archive", "prune"])
    def test_archived_or_pruned_issue(
        self, repo: Path, tmp_path: Path, how: str
    ) -> None:
        """Its lines are dropped, and nothing of other issues is staged."""
        x, z, other = (_create(repo, t) for t in ("Issue X", "Issue Z", "Other"))
        _dcat(repo, "update", x, "--depends-on", z)
        _commit_all(repo)
        for issue_id in (x, z):
            _dcat(repo, "close" if how == "archive" else "delete", issue_id)
        _dcat(repo, how, *(["--yes"] if how == "archive" else []))
        _dcat(repo, "update", other, "--title", "Not staged")

        assert _stage(repo, x).exit_code == 0

        staged = _index_storage(repo, tmp_path)
        assert staged.get_issue_ids() == {z, other}
        assert staged.all_dependencies == []
        unstaged = staged.get(other)
        assert unstaged is not None
        assert unstaged.title == "Other"
        assert self._removals(repo) == {x: f"{how}d"}
        assert x not in {
            e["issue_id"] for e in _index_events(repo) if e["event_type"] != "removed"
        }

    def test_malformed_dependency_in_the_index_is_kept(self, repo: Path) -> None:
        """A record without its fields does not stop the removal of another issue."""
        x = _create(repo, "Issue X")
        bad = '{"record_type":"dependency","issue_id":"t-1"}'
        with (repo / STORE).open("a") as f:
            f.write(bad + "\n")
        _commit_all(repo)
        _dcat(repo, "delete", x)
        _dcat(repo, "prune")

        assert _stage(repo, x).exit_code == 0
        assert bad in _git(repo, "show", f":{STORE}").splitlines()

    def test_everything_staged_equals_the_file(self, repo: Path) -> None:
        """Staging each change one by one leaves no unstaged record."""
        x, other = _create(repo, "Issue X"), _create(repo, "Other")
        _commit_all(repo)
        _dcat(repo, "close", x)
        _dcat(repo, "archive", "--yes")
        _dcat(repo, "update", other, "--title", "New")

        assert _stage(repo, x).exit_code == 0
        assert _stage(repo, other).exit_code == 0

        assert _git(repo, "show", f":{STORE}") == (repo / STORE).read_text()

    def test_output_and_second_run(self, repo: Path) -> None:
        """The text names the removal and the archive, and a second run is a no-op."""
        x = _create(repo, "Issue X")
        _commit_all(repo)
        _dcat(repo, "close", x)
        _dcat(repo, "archive", "--yes")

        first = _dcat(repo, "stage", x.rsplit("-", 1)[1]).stdout
        second = _dcat(repo, "stage", x).stdout

        assert f"Staged the removal of {x} (archived)" in first
        assert ".dogcats/archive/" in first
        assert f"{x}: no uncommitted records" in second


class TestStageErrors:
    """Unknown ids, no-op ids, and stores outside git."""

    def test_unknown_id_errors(self, repo: Path) -> None:
        """An id that is not in the store exits non-zero."""
        result = runner.invoke(
            app, ["stage", "nope", "--dogcats-dir", str(repo / ".dogcats")]
        )
        assert result.exit_code == 1

    def test_unchanged_id_exits_zero_with_message(self, repo: Path) -> None:
        """An already-committed issue reports no records and leaves the index."""
        x = _create(repo, "Issue X")
        _commit_all(repo)
        y = _create(repo, "Issue Y")

        result = _dcat(repo, "stage", x)

        assert f"{x}: no uncommitted records" in result.stdout
        assert _diff_ids(repo, "--staged") == set()
        assert _diff_ids(repo, "--unstaged") == {y}

    def test_store_outside_git_refused(self, tmp_path: Path) -> None:
        """A store with no enclosing repository exits 1 with an error.

        It is not skipped without a message.
        """
        dogcats = tmp_path / ".dogcats"
        assert (
            runner.invoke(app, ["init", "--dogcats-dir", str(dogcats)]).exit_code == 0
        )
        x = _create(tmp_path, "Issue X")

        result = runner.invoke(app, ["stage", x, "--dogcats-dir", str(dogcats)])

        assert result.exit_code == 1
        assert "not inside a git repository" in result.output


class TestStageConcurrency:
    """Several processes stage in one checkout at the same time."""

    def test_parallel_calls_stage_every_issue(self, repo: Path) -> None:
        """Each call exits 0 and the index has the new records of every issue."""
        ids = [_create(repo, f"Issue {n}") for n in range(4)]
        _commit_all(repo)
        for round_number in range(3):
            for full_id in ids:
                _dcat(repo, "comment", full_id, "add", "-t", f"note {round_number}")

            processes = [
                subprocess.Popen(
                    [
                        sys.executable,
                        "-c",
                        "from dogcat.cli import app; app()",
                        "stage",
                        full_id,
                        "--dogcats-dir",
                        str(repo / ".dogcats"),
                    ],
                    cwd=repo,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    env=_GIT_TEST_ENV,
                )
                for full_id in ids
            ]
            outputs = [process.communicate(timeout=25)[0] for process in processes]

            assert [p.returncode for p in processes] == [0] * len(ids), outputs
            assert _git(repo, "show", f":{STORE}") == (repo / STORE).read_text()
            _git(repo, "commit", "-m", f"round {round_number}")

    def test_git_reason_is_printed(self, repo: Path) -> None:
        """A write that git refuses exits 1 with git's own message."""
        x = _create(repo, "Issue X")
        (repo / ".git" / "index.lock").touch()

        result = _stage(repo, x)

        assert result.exit_code == 1
        assert "index.lock" in result.output
        assert "File exists" in result.output

    def test_lock_timeout_is_an_error(
        self, repo: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A lock that another process keeps gives an error and stages nothing."""
        x = _create(repo, "Issue X")
        before = _git(repo, "show", f":{STORE}")
        monkeypatch.setenv("DCAT_LOCK_TIMEOUT_SECS", "0.1")

        with advisory_file_lock(repo / ".git" / "dcat-stage.lock"):
            result = _stage(repo, x)

        assert result.exit_code == 1
        assert "Timed out" in result.output
        assert _git(repo, "show", f":{STORE}") == before


class TestPlanStage:
    """plan_stage over raw bytes, without git."""

    @staticmethod
    def _issue(full_id: str, title: str, **extra: Any) -> bytes:
        namespace, short = full_id.rsplit("-", 1)
        record = {
            "record_type": "issue",
            "namespace": namespace,
            "id": short,
            "title": title,
            "status": "open",
            "priority": 2,
            "issue_type": "task",
            "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00",
            **extra,
        }
        return orjson.dumps(record)

    def test_untracked_base_stages_onto_empty(self) -> None:
        """With nothing in the index the blob is X's lines alone."""
        x = self._issue("dc-aaaa", "X")
        y = self._issue("dc-bbbb", "Y")

        plan = plan_stage(b"", x + b"\n" + y + b"\n", ["dc-aaaa"])

        assert plan.blob == x + b"\n"
        assert plan.staged == {"dc-aaaa": 1}

    def test_no_changes_returns_base(self) -> None:
        """An id with nothing appended leaves the blob byte-identical."""
        base = self._issue("dc-aaaa", "X") + b"\n"

        plan = plan_stage(base, base, ["dc-aaaa"])

        assert plan.blob == base
        assert not plan.changed

    def test_base_without_trailing_newline(self) -> None:
        """A newline is added before appended lines when the base lacks one."""
        base = self._issue("dc-aaaa", "X")
        update = self._issue("dc-aaaa", "X2")

        plan = plan_stage(base, base + b"\n" + update + b"\n", ["dc-aaaa"])

        assert plan.blob == base + b"\n" + update + b"\n"

    def test_interleaved_tail_follows_working_order(self) -> None:
        """A second stage re-emits the first stage's tail in working order."""
        x1 = self._issue("dc-aaaa", "X")
        y1 = self._issue("dc-bbbb", "Y")
        x2 = self._issue("dc-aaaa", "X2")
        y2 = self._issue("dc-bbbb", "Y2")
        head = self._issue("dc-cccc", "Committed") + b"\n"
        working = head + b"".join(line + b"\n" for line in (x1, y1, x2, y2))

        first = plan_stage(head, working, ["dc-aaaa"])
        second = plan_stage(first.blob, working, ["dc-bbbb"])

        assert first.blob == head + x1 + b"\n" + x2 + b"\n"
        assert second.blob == working
        assert second.staged == {"dc-bbbb": 2}
        assert not second.rewritten

    def test_tail_in_working_order_already_appends(self) -> None:
        """A base that is a prefix of the working file keeps its bytes."""
        x1 = self._issue("dc-aaaa", "X")
        y1 = self._issue("dc-bbbb", "Y")
        base = x1 + b"\n"

        plan = plan_stage(base, base + y1 + b"\n", ["dc-bbbb"])

        assert plan.blob == base + y1 + b"\n"

    def test_unknown_record_types_not_staged(self) -> None:
        """A record type this dcat does not model is left in the working tree."""
        base = self._issue("dc-aaaa", "X") + b"\n"
        unknown = orjson.dumps({"record_type": "future", "issue_id": "dc-aaaa"})

        plan = plan_stage(base, base + unknown + b"\n", ["dc-aaaa"])

        assert plan.blob == base
