"""How many store loads, issue objects, fsyncs and git processes a command uses.

Counts are exact where timings vary too much for CI. When a change raises a number here
on purpose, change the number in the same commit and say why.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import pytest
from typer.testing import CliRunner

import dogcat._lazy_issues as lazy_mod
from dogcat.cli import app
from dogcat.cli._helpers import get_default_operator
from dogcat.models import Issue
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from conftest import GitRepo

ISSUE_COUNT = 5


@dataclass
class Costs:
    """What one command did."""

    loads: int = 0
    issues_built: int = 0
    fsyncs: int = 0
    git_processes: int = 0


@pytest.fixture
def costs(git_repo: GitRepo, monkeypatch: pytest.MonkeyPatch) -> Costs:
    """Count from here on; the store in ``git_repo`` has ISSUE_COUNT issues."""
    storage = git_repo.storage()
    for i in range(ISSUE_COUNT):
        storage.create(Issue(id=f"i{i}", namespace="t", title=f"Issue {i}"))
    git_repo.commit_all("Seed")
    monkeypatch.chdir(git_repo.path)

    # Cached for the process, so an earlier test would hide its git process.
    get_default_operator.cache_clear()

    counted = Costs()
    real_load = JSONLStorage._load
    real_build = lazy_mod.dict_to_issue
    real_fsync = os.fsync
    real_popen = subprocess.Popen.__init__

    def load(self: JSONLStorage, **kwargs: Any) -> None:
        counted.loads += 1
        real_load(self, **kwargs)

    def build(data: dict[str, Any]) -> Issue:
        counted.issues_built += 1
        return real_build(data)

    def fsync(fd: int) -> None:
        counted.fsyncs += 1
        real_fsync(fd)

    def popen(self: Any, args: Any, *rest: Any, **kwargs: Any) -> None:
        if args[0] == "git":
            counted.git_processes += 1
        real_popen(self, args, *rest, **kwargs)

    monkeypatch.setattr(JSONLStorage, "_load", load)
    monkeypatch.setattr(lazy_mod, "dict_to_issue", build)
    monkeypatch.setattr(os, "fsync", fsync)
    monkeypatch.setattr(subprocess.Popen, "__init__", popen)
    return counted


@pytest.mark.parametrize(
    ("args", "expected"),
    # Costs: loads, issues built, fsyncs, git processes
    [
        pytest.param(["show", "t-i0"], Costs(1, 1, 0, 1), id="show"),
        pytest.param(["list"], Costs(1, ISSUE_COUNT, 0, 1), id="list"),
        pytest.param(
            ["update", "t-i0", "--title", "New"], Costs(1, 1, 1, 2), id="update"
        ),
        pytest.param(
            ["close", "t-i0", "t-i1", "t-i2"], Costs(1, 3, 1, 2), id="close-several"
        ),
        pytest.param(["doctor"], Costs(1, 0, 0, 1), id="doctor"),
    ],
)
def test_command_costs(costs: Costs, args: list[str], expected: Costs) -> None:
    """Each command does only the work it needs."""
    result = CliRunner().invoke(app, args)

    assert "Traceback" not in result.output
    assert costs == expected
