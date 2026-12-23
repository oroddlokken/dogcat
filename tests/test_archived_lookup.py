"""Tests for ``dcat show --archived`` and ``dcat search --archived``."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, cast

import meteorjson as orjson
import pytest
from cli_test_helpers import _init_with_namespace, runner

from dogcat.archive_reader import IssueArchive
from dogcat.cli import app
from dogcat.models import Issue, Status, issue_to_dict
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from pathlib import Path

    from typer.testing import Result


def _dcat(dogcats: Path, *args: str) -> Result:
    return runner.invoke(app, [*args, "--dogcats-dir", str(dogcats)])


def _write_archive(dogcats: Path, name: str, *lines: Issue | bytes) -> Path:
    path = dogcats / "archive" / name
    path.parent.mkdir(exist_ok=True)
    data = [
        orjson.dumps(issue_to_dict(x)) if isinstance(x, Issue) else x for x in lines
    ]
    path.write_bytes(b"\n".join(data) + b"\n")
    return path


def _closed(issue_id: str, title: str, **fields: Any) -> Issue:
    issue = Issue(id=issue_id, namespace="t", title=title, **fields)
    issue.status = Status.CLOSED
    issue.closed_at = issue.updated_at
    return issue


@pytest.fixture
def dogcats(tmp_path: Path) -> Path:
    """Store with t-live open, and t-one, t-two (linked, dependent) archived."""
    path = tmp_path / ".dogcats"
    _init_with_namespace(path, "t")
    store = JSONLStorage(str(path / "issues.jsonl"))
    store.create(Issue(id="live", namespace="t", title="Live walrus"))
    store.create(
        Issue(id="one", namespace="t", title="First", description="An old walrus")
    )
    store.create(Issue(id="two", namespace="t", title="Second"))
    store.add_dependency("t-one", "t-two", "blocks")
    store.add_link("t-two", "t-one")
    store.close("t-one", reason="done")
    store.close("t-two", reason="done")
    assert _dcat(path, "archive", "--yes").exit_code == 0
    assert JSONLStorage(str(path / "issues.jsonl")).get_issue_ids() == {"t-live"}
    return path


class TestShow:
    """``dcat show`` with and without the option."""

    @pytest.mark.parametrize("issue_id", ["t-one", "one"])
    def test_finds_archived_issue(self, dogcats: Path, issue_id: str) -> None:
        """A full or partial ID shows the archived issue and its relations."""
        result = _dcat(dogcats, "show", issue_id, "--archived")

        assert result.exit_code == 0, result.output
        assert "An old walrus" in result.stdout
        assert "Archived: closed-" in result.stdout
        assert "→ ✓ [2] t-two: Second" in result.stdout
        assert "← t-two (relates_to)" in result.stdout

    def test_without_option_names_it(self, dogcats: Path) -> None:
        """Without the option the issue is not found, and the error names it."""
        result = _dcat(dogcats, "show", "t-one")

        assert result.exit_code == 1
        assert "t-one not found" in result.output
        assert "--archived" in result.output

    def test_no_hint_without_archive(self, tmp_path: Path) -> None:
        """A store that never archived anything gets the plain error."""
        path = tmp_path / ".dogcats"
        _init_with_namespace(path, "t")

        assert "--archived" not in _dcat(path, "show", "t-x").output
        assert "--archived" not in _dcat(path, "search", "x").output

    def test_json_marks_archived_only(self, dogcats: Path) -> None:
        """Only the archived issue has the ``archived`` key."""
        result = _dcat(dogcats, "show", "t-one", "t-live", "--archived", "--json")

        one, live = [json.loads(x) for x in result.stdout.splitlines()]
        assert one["archived"] is True
        assert "archived" not in live

    def test_history_of_archived_issue(self, dogcats: Path) -> None:
        """The events are read from the archive file, oldest first."""
        result = _dcat(
            dogcats, "show", "t-one", "--archived", "--include-history", "--json"
        )

        history = json.loads(result.stdout)["history"]
        assert [e["event_type"] for e in history] == ["created", "closed"]

    def test_lists_archived_children(self, dogcats: Path) -> None:
        """An open parent lists its archived children only with the option."""
        _write_archive(
            dogcats, "closed-b.jsonl", _closed("kid", "Kid", parent="t-live")
        )

        with_option = _dcat(dogcats, "show", "t-live", "--archived").stdout
        kid = next(x for x in with_option.splitlines() if "t-kid" in x)
        assert kid.endswith("[archived]")
        assert "Kid" not in _dcat(dogcats, "show", "t-live").stdout
        assert "(Live walrus)" in _dcat(dogcats, "show", "t-kid", "--archived").stdout

    def test_live_issue_is_preferred(self, dogcats: Path) -> None:
        """An ID in both places shows the live issue, unmarked."""
        _write_archive(dogcats, "closed-b.jsonl", _closed("live", "Old copy"))

        result = _dcat(dogcats, "show", "t-live", "--archived")

        assert "Live walrus" in result.stdout
        assert "Archived:" not in result.stdout


class TestSearch:
    """``dcat search`` with and without the option."""

    def test_finds_and_marks_archived(self, dogcats: Path) -> None:
        """Archived matches are found without ``--status closed``."""
        lines = _dcat(dogcats, "search", "walrus", "--archived").stdout.splitlines()

        assert "Found 2 issue(s)" in lines[0]
        assert next(x for x in lines if "t-one" in x).endswith("[archived]")
        assert "[archived]" not in next(x for x in lines if "t-live" in x)

    def test_json(self, dogcats: Path) -> None:
        """JSON results have the key on the archived issue only."""
        result = _dcat(dogcats, "search", "walrus", "--archived", "--json")

        found = {x["id"]: x.get("archived") for x in json.loads(result.stdout)}
        assert found == {"one": True, "live": None}

    def test_filters_apply(self, dogcats: Path) -> None:
        """The filters select among archived issues too."""
        result = _dcat(
            dogcats, "search", "walrus", "--archived", "--status", "open", "--json"
        )

        assert [x["id"] for x in json.loads(result.stdout)] == ["live"]

    def test_live_closed_issue_stays_hidden(self, dogcats: Path) -> None:
        """The option does not add closed issues that are not archived."""
        _dcat(dogcats, "close", "t-live")

        result = _dcat(dogcats, "search", "walrus", "--archived", "--json")

        assert [x["id"] for x in json.loads(result.stdout)] == ["one"]

    def test_without_option(self, dogcats: Path) -> None:
        """Without the option, only a hint tells about the archive."""
        result = _dcat(dogcats, "search", "old walrus")

        assert "No issues found" in result.stdout
        assert "--archived" in result.stdout


class TestArchiveIsReadOnly:
    """The archive is opened on request, and only for reading."""

    @pytest.mark.parametrize(
        "args",
        [
            ("show", "t-live"),
            ("show", "t-live", "--include-history"),
            ("show", "t-one"),
            ("search", "walrus"),
            ("search", "nothing here"),
            ("list",),
        ],
    )
    def test_not_opened_without_option(
        self, dogcats: Path, monkeypatch: pytest.MonkeyPatch, args: tuple[str, ...]
    ) -> None:
        """No command opens an archive file unless it has the option."""
        from pathlib import Path as RealPath

        opened: list[RealPath] = []
        real_open = RealPath.open

        def tracking_open(self: RealPath, *a: Any, **kw: Any) -> Any:
            opened.append(self)
            return cast("Any", real_open(self, *a, **kw))

        monkeypatch.setattr(RealPath, "open", tracking_open)

        _dcat(dogcats, *args)

        assert opened, "the probe has to see the store being opened"
        assert not [p for p in opened if p.parent.name == "archive"]

    @pytest.mark.parametrize(
        "args",
        [
            ("update", "t-one", "--title", "Changed"),
            ("close", "t-one"),
            ("reopen", "t-one"),
            ("delete", "t-one"),
            ("comment", "t-one", "add", "-t", "Hello"),
        ],
    )
    def test_write_commands_do_not_find_it(
        self, dogcats: Path, args: tuple[str, ...]
    ) -> None:
        """A write command fails, and both files keep their bytes."""
        files = [dogcats / "issues.jsonl", *(dogcats / "archive").iterdir()]
        before = [p.read_bytes() for p in files]

        assert _dcat(dogcats, *args).exit_code != 0

        assert [p.read_bytes() for p in files] == before


class TestIssueArchive:
    """Reading several, repeated and damaged files."""

    def test_latest_update_is_used(self, dogcats: Path) -> None:
        """The newest copy is used, whichever file it is in."""
        old, new = _closed("dup", "Old"), _closed("dup", "New")
        old.updated_at = new.updated_at.replace(year=2020)
        _write_archive(dogcats, "closed-a.jsonl", new)
        _write_archive(dogcats, "closed-b.jsonl", old)

        archive = IssueArchive(dogcats)

        issue = archive.get("t-dup")
        assert issue is not None
        assert issue.title == "New"
        assert archive.file_of("t-dup").name == "closed-a.jsonl"

    def test_malformed_lines_are_skipped(
        self, dogcats: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Broken lines are logged, and the rest of the file is read."""
        _write_archive(
            dogcats,
            "closed-b.jsonl",
            b"{cut off",
            b"[1, 2]",
            b"\xff\xfe",
            b'{"record_type":"issue","id":"x"}',
            b'{"record_type":"link","from_id":"t-a","to_id":"t-b"}',
            b'{"record_type":"from_the_future","x":1}',
            _closed("ok", "Fine walrus"),
        )

        result = _dcat(dogcats, "search", "Fine walrus", "--archived", "--json")

        assert result.exit_code == 0, result.output
        assert [x["id"] for x in json.loads(result.stdout)] == ["ok"]
        assert caplog.text.count("Skipping malformed JSONL line") == 5
