"""Tests for the values that --type and --exclude-type accept."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import pytest
import typer.main
from cli_test_helpers import _create_issue, _init_with_namespace, runner

from dogcat.cli import app
from dogcat.constants import TYPE_VALUES_HELP

if TYPE_CHECKING:
    from pathlib import Path

    import click
    from typer.testing import Result

# Commands where --type sets a value or names another kind of type.
_NOT_FILTERS = {"create", "add", "new", "c", "update", "dep", "link"}
_ARGUMENTS = {"search": ["Issue"]}


def _commands_with(option: str) -> list[str]:
    group = cast("click.Group", typer.main.get_command(app))
    return sorted(
        name
        for name, command in group.commands.items()
        if name not in _NOT_FILTERS and any(option in p.opts for p in command.params)
    )


_CASES = [
    (name, option)
    for option in ("--type", "--exclude-type")
    for name in _commands_with(option)
]


@pytest.fixture
def store(tmp_path: Path) -> Path:
    """Return a store with one task."""
    dogcats_dir = tmp_path / ".dogcats"
    _init_with_namespace(dogcats_dir)
    _create_issue(dogcats_dir, "Issue one")
    return dogcats_dir


def _run(store: Path, name: str, *args: str) -> Result:
    return runner.invoke(
        app, [name, *_ARGUMENTS.get(name, []), *args, "--dogcats-dir", str(store)]
    )


def _add_newer_type(store: Path) -> None:
    """Give a second issue a type that this dcat does not have."""
    _create_issue(store, "Issue from the future", type="bug")
    path = store / "issues.jsonl"
    text = path.read_text()
    assert '"issue_type":"bug"' in text
    path.write_text(text.replace('"issue_type":"bug"', '"issue_type":"spike"'))


def test_the_commands_are_found() -> None:
    """The parametrized tests cover the commands that have the options."""
    assert {
        ("list", "--type"),
        ("search", "--type"),
        ("export", "--type"),
        ("random", "--exclude-type"),
        ("pr", "--exclude-type"),
    } <= set(_CASES)


@pytest.mark.parametrize(("name", "option"), _CASES)
def test_an_invalid_type_is_an_error(store: Path, name: str, option: str) -> None:
    """The command exits non-zero and prints the valid types."""
    result = _run(store, name, option, "bogus")
    assert result.exit_code != 0
    assert "Invalid type 'bogus'" in result.output
    assert TYPE_VALUES_HELP in result.output


@pytest.mark.parametrize("name", ["list", "search", "ready", "pr"])
def test_an_invalid_type_is_an_error_with_json(store: Path, name: str) -> None:
    """With --json the error is JSON on stderr, and stdout is empty."""
    result = _run(store, name, "--exclude-type", "bogus", "--json")
    assert result.exit_code != 0
    assert result.stdout == ""
    assert "Invalid type 'bogus'" in json.loads(result.stderr)["error"]


@pytest.mark.parametrize("name", ["list", "search", "ready"])
def test_a_valid_type_without_issues_is_empty(store: Path, name: str) -> None:
    """A valid type that no issue has is not an error."""
    result = _run(store, name, "--type", "epic", "--json")
    assert result.exit_code == 0
    assert json.loads(result.stdout) == []


@pytest.mark.parametrize("name", ["list", "search", "ready"])
def test_a_type_from_a_newer_dcat_is_a_filter(store: Path, name: str) -> None:
    """A type that only the store has selects and excludes its issues."""
    _add_newer_type(store)
    only = _run(store, name, "--type", "spike", "--json")
    assert only.exit_code == 0, only.output
    assert "Issue from the future" in only.stdout
    assert "Issue one" not in only.stdout
    without = _run(store, name, "--exclude-type", "spike", "--json")
    assert without.exit_code == 0, without.output
    assert "Issue from the future" not in without.stdout
    assert "Issue one" in without.stdout


def test_a_type_used_only_by_a_hidden_issue_is_accepted(store: Path) -> None:
    """The whole store is checked, not only the issues the command shows."""
    _add_newer_type(store)
    result = _run(store, "in-progress", "--type", "spike", "--json")
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == []
