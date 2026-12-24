"""Tests for the global config key ``my_identities``."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, ClassVar

import pytest
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.cli._completions import complete_config_values
from dogcat.cli._helpers import my_identities
from dogcat.global_config import get_global_config_path, load_global_config
from dogcat.models import Issue
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from pathlib import Path

runner = CliRunner()

CURRENT = "current@example.com"


@pytest.fixture(autouse=True)
def _operator(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("dogcat.cli._helpers.get_default_operator", lambda: CURRENT)


def _write_global(text: str) -> None:
    path = get_global_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_no_config_is_the_current_operator() -> None:
    """Without the key, only the current operator is the user."""
    assert load_global_config().my_identities == []
    assert my_identities() == {CURRENT}


def test_several_identities_are_added_to_the_current_operator() -> None:
    """The result is a union, also when the current operator is listed."""
    _write_global(f'my_identities = ["me@work.example", "me", "{CURRENT}"]\n')
    assert my_identities() == {"me@work.example", "me", CURRENT}


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ('"me@work.example"', set[str]()),
        ("42", set[str]()),
        ("{ a = 1 }", set[str]()),
        ('[1, "", "  ", ["x"], " me "]', {"me"}),
    ],
)
def test_malformed_values_are_ignored(value: str, expected: set[str]) -> None:
    """A value of the wrong type is dropped; valid entries beside it are kept."""
    _write_global(f"my_identities = {value}\n")
    assert my_identities() == {CURRENT, *expected}


def test_set_get_and_unset(temp_dogcats_dir: Path) -> None:
    """The key can be set, read and unset; ``get`` also works without ``--global``."""
    done = runner.invoke(
        app, ["config", "set", "--global", "my_identities", "me@work.example, me"]
    )
    assert done.exit_code == 0, done.output
    assert load_global_config().my_identities == ["me@work.example", "me"]

    for scope in (["--global"], []):
        got = runner.invoke(app, ["config", "get", *scope, "my_identities", "--json"])
        assert json.loads(got.stdout) == {
            "my_identities": ["me@work.example", "me"],
            "set": True,
        }

    done = runner.invoke(app, ["config", "unset", "--global", "my_identities"])
    assert done.exit_code == 0, done.output
    got = runner.invoke(app, ["config", "get", "--global", "my_identities", "--json"])
    assert json.loads(got.stdout) == {"my_identities": [], "set": False}
    assert temp_dogcats_dir.is_dir()


@pytest.mark.parametrize("scope", [[], ["--local"]])
def test_set_in_a_repo_is_rejected(temp_dogcats_dir: Path, scope: list[str]) -> None:
    """The key is global-only, so nothing is written to a repo's config."""
    result = runner.invoke(app, ["config", "set", *scope, "my_identities", "me"])
    assert result.exit_code == 2
    assert "global-only" in result.output
    assert not list(temp_dogcats_dir.iterdir())


def test_completion_offers_owners(temp_dogcats_dir: Path) -> None:
    """The value completes from the owners in the current store."""
    storage = JSONLStorage(str(temp_dogcats_dir / "issues.jsonl"), create_dir=True)
    storage.create(Issue(id="a", title="A", owner="me@work.example"))
    storage.create(Issue(id="b", title="B", owner="other@example.com"))

    class Ctx:
        params: ClassVar[dict[str, Any]] = {"key": "my_identities"}

    assert complete_config_values(Ctx(), [], "me") == [("me@work.example", "owner")]
