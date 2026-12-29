"""Tests for the option value ``-``, which reads the text from stdin."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from cli_test_helpers import runner

from dogcat.cli import app
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from pathlib import Path

    from typer.testing import Result

    from dogcat.models import Issue

TEXT = "First line with `code`, $HOME and \"quotes\"\n\n  Indented: 'æøå'\n"
FIELDS = [
    ("--description", "description"),
    ("--body", "description"),
    ("--notes", "notes"),
    ("--design", "design"),
    ("--acceptance", "acceptance"),
]


@pytest.fixture
def store(tmp_path: Path) -> Path:
    """Return the directory of a store with one issue."""
    path = tmp_path / ".dogcats"
    assert _run(path, "init").exit_code == 0
    assert _run(path, "create", "Existing").exit_code == 0
    return path


def _run(store: Path, *args: str, stdin: str | bytes | None = None) -> Result:
    return runner.invoke(app, [*args, "--dogcats-dir", str(store)], input=stdin)


def _issues(store: Path) -> list[Issue]:
    return JSONLStorage(str(store / "issues.jsonl")).list()


def _only(store: Path) -> Issue:
    (issue,) = _issues(store)
    return issue


@pytest.mark.parametrize(("option", "field"), FIELDS)
@pytest.mark.parametrize("command", ["create", "c", "add"])
def test_create_reads_stdin(store: Path, command: str, option: str, field: str) -> None:
    """The new issue has the piped text, without the final newline."""
    result = _run(store, command, "Piped", option, "-", stdin=TEXT)

    assert result.exit_code == 0, result.output
    (issue,) = [i for i in _issues(store) if i.title == "Piped"]
    assert getattr(issue, field) == TEXT[:-1]


@pytest.mark.parametrize(("option", "field"), FIELDS)
def test_update_reads_stdin(store: Path, option: str, field: str) -> None:
    """The updated issue has the piped text."""
    result = _run(store, "update", _only(store).full_id, option, "-", stdin=TEXT)

    assert result.exit_code == 0, result.output
    assert getattr(_only(store), field) == TEXT[:-1]


def test_comment_reads_stdin(store: Path) -> None:
    """The comment has the piped text."""
    issue_id = _only(store).full_id
    result = _run(store, "comment", issue_id, "add", "-t", "-", stdin=TEXT)

    assert result.exit_code == 0, result.output
    assert [c.text for c in _only(store).comments] == [TEXT[:-1]]


def test_close_reads_stdin_once_for_every_issue(store: Path) -> None:
    """Each closed issue has the piped reason."""
    assert _run(store, "create", "Second").exit_code == 0
    ids = [i.full_id for i in _issues(store)]
    result = _run(store, "close", *ids, "--reason", "-", stdin=TEXT)

    assert result.exit_code == 0, result.output
    assert [i.closed_reason for i in _issues(store)] == [TEXT[:-1]] * 2


@pytest.mark.parametrize("command", ["delete", "remove"])
def test_delete_reads_stdin(store: Path, command: str) -> None:
    """The deleted issue has the piped reason."""
    issue_id = _only(store).full_id
    result = _run(store, command, issue_id, "--reason", "-", stdin=TEXT)

    assert result.exit_code == 0, result.output
    deleted = JSONLStorage(str(store / "issues.jsonl")).get(issue_id)
    assert deleted is not None
    assert deleted.deleted_reason == TEXT[:-1]


@pytest.mark.parametrize(
    ("stdin", "stored"),
    [("a\n\n", "a\n"), ("a\r\n", "a"), ("a", "a")],
)
def test_one_final_newline_is_removed(store: Path, stdin: str, stored: str) -> None:
    """Only the last newline is removed."""
    _run(store, "update", _only(store).full_id, "--notes", "-", stdin=stdin)

    assert _only(store).notes == stored


def _calls(issue_id: str) -> list[tuple[str, list[str]]]:
    return [
        ("--description", ["create", "New", "-d", "-"]),
        ("--notes", ["update", issue_id, "--notes", "-"]),
        ("--text", ["comment", issue_id, "add", "-t", "-"]),
        ("--reason", ["close", issue_id, "--reason", "-"]),
        ("--reason", ["delete", issue_id, "--reason", "-"]),
    ]


@pytest.mark.parametrize("stdin", [None, "", "\n", b"\xff\xfe"])
def test_unusable_stdin_writes_nothing(store: Path, stdin: str | bytes | None) -> None:
    """Empty or undecodable stdin exits 1, names the option, and writes nothing."""
    before = (store / "issues.jsonl").read_bytes()
    for option, args in _calls(_only(store).full_id):
        result = _run(store, *args, stdin=stdin)
        assert result.exit_code == 1, args
        assert option in result.stderr
    assert (store / "issues.jsonl").read_bytes() == before


def test_terminal_as_stdin_writes_nothing(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A terminal exits 1 instead of waiting for input."""

    def _isatty(_self: Any) -> bool:
        return True

    monkeypatch.setattr("typer.testing._NamedTextIOWrapper.isatty", _isatty)
    before = (store / "issues.jsonl").read_bytes()
    for option, args in _calls(_only(store).full_id):
        result = _run(store, *args, stdin=TEXT)
        assert result.exit_code == 1, args
        assert f"{option} - reads stdin, but no text is piped" in result.stderr
    assert (store / "issues.jsonl").read_bytes() == before


@pytest.mark.parametrize("command", ["create", "update"])
def test_two_options_cannot_read_stdin(store: Path, command: str) -> None:
    """Two values that are ``-`` exit 1, name the next step, and write nothing."""
    before = (store / "issues.jsonl").read_bytes()
    target = "New" if command == "create" else _only(store).full_id
    result = _run(store, command, target, "-d", "-", "--notes", "-", stdin=TEXT)

    assert result.exit_code == 1
    assert "--description" in result.stderr
    assert "dcat update <id> --notes -" in result.stderr
    assert (store / "issues.jsonl").read_bytes() == before


@pytest.mark.parametrize("args", [("prime", "--opinionated"), ("guide",)])
def test_guides_state_the_limit(
    store: Path, monkeypatch: pytest.MonkeyPatch, args: tuple[str, ...]
) -> None:
    """Both guides say that one option per command can be ``-``, and what to do."""
    monkeypatch.chdir(store.parent)
    result = runner.invoke(app, [*args])

    assert result.exit_code == 0, result.output
    assert "Only one option per command can be" in result.output
    assert "dcat update <id> --acceptance - <<'EOF'" in result.output


def test_stdin_is_not_read_without_a_dash(store: Path) -> None:
    """Text that only contains a dash is stored as it is."""
    result = _run(store, "create", "New", "-d", "- item", stdin=TEXT)

    assert result.exit_code == 0, result.output
    (issue,) = [i for i in _issues(store) if i.title == "New"]
    assert issue.description == "- item"
