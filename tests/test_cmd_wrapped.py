"""Tests for ``dcat wrapped``."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import pytest
from cli_test_helpers import runner

from dogcat.cli import app
from dogcat.global_config import save_global_config_value

if TYPE_CHECKING:
    from pathlib import Path

ME, ANN, BOB = "me@example.com", "ann@example.com", "bob"
NOW = datetime.now().astimezone().replace(microsecond=0)


def add_store(folder: Path, *closed: tuple[str, str, datetime]) -> Path:
    """Write a store with a closed issue per (ID, name of the person, time)."""
    store = folder / ".dogcats"
    store.mkdir(parents=True)
    lines = [
        json.dumps(
            {
                "record_type": "issue",
                "namespace": folder.name,
                "id": id_,
                "title": f"Fix {folder.name} [bold]",
                "status": "closed",
                "issue_type": "bug",
                "labels": [folder.name, "cli"],
                "created_at": (when - timedelta(minutes=30)).isoformat(),
                "created_by": who,
                "updated_at": when.isoformat(),
                "closed_at": when.isoformat(),
                "closed_by": who,
            }
        )
        for id_, who, when in closed
    ]
    (store / "issues.jsonl").write_text("".join(f"{line}\n" for line in lines))
    return store


@pytest.fixture(autouse=True)
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return the current folder, with two repos below it."""
    path = (tmp_path / "root").resolve()
    path.mkdir()
    monkeypatch.setenv("HOME", str(path))
    monkeypatch.setattr("dogcat.cli._helpers.get_default_operator", lambda: ME)
    monkeypatch.chdir(path)
    add_store(path / "orchard", ("a", ME, NOW), ("b", ANN, NOW), ("c", BOB, NOW))
    add_store(path / "x" / "y" / "teapot", ("d", ME, NOW), ("e", "me-too", NOW))
    return path


def run(*args: str) -> str:
    result = runner.invoke(app, ["wrapped", *args])
    assert result.exit_code == 0, result.output
    return result.stdout


def data(*args: str) -> dict[str, Any]:
    return json.loads(run("--json", *args))


def error(*args: str) -> str:
    result = runner.invoke(app, ["wrapped", *args])
    assert result.exit_code == 1
    return result.stderr


def test_only_the_current_user_by_default() -> None:
    found = data()
    assert (found["closed"], found["by"]) == (2, [ME])


def test_my_identities() -> None:
    save_global_config_value("my_identities", ["me-too"])
    assert data()["closed"] == 3


def test_everyone() -> None:
    found = data("--everyone")
    assert (found["closed"], found["by"]) == (5, None)
    assert "Top closers" in run("--everyone")
    assert "Top closers" not in run()


def test_by_replaces_the_current_user_and_is_combined() -> None:
    assert data("--by", ANN)["closed"] == 1
    assert data("--by", ANN, "--by", BOB)["closed"] == 2


def test_everyone_with_by_is_an_error() -> None:
    assert "--everyone cannot be combined with --by" in error("--everyone", "--by", ANN)


def test_depth(root: Path) -> None:
    add_store(root / "1" / "2" / "3" / "deep", ("f", ME, NOW))
    assert data()["repos_read"] == 2
    assert data("--depth", "1")["repos_read"] == 1
    assert data("--depth", "4")["repos_read"] == 3


def test_inside_a_repo(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (root / "orchard" / "src").mkdir()
    monkeypatch.chdir(root / "orchard" / "src")
    found = data()
    assert [r["name"] for r in found["repos"]] == ["orchard"]


def test_no_stores(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    empty = root / "empty"
    empty.mkdir()
    monkeypatch.chdir(empty)
    assert "No dogcat repo" in error()
    assert "No dogcat repo" in json.loads(error("--json"))["error"]


def test_a_store_that_cannot_be_read(root: Path) -> None:
    (add_store(root / "broken") / "issues.jsonl").unlink()
    (root / "broken" / ".dogcats" / "issues.jsonl").mkdir()
    result = runner.invoke(app, ["wrapped", "--json"])
    assert json.loads(result.stdout)["closed"] == 2
    assert "skipped broken" in result.stderr


def test_the_last_12_months_by_default(root: Path) -> None:
    add_store(root / "old", ("g", ME, NOW - timedelta(days=400)))
    assert data()["closed"] == 2
    day = (NOW - timedelta(days=400)).date()
    assert data("--from", str(day))["closed"] == 3
    only = data("--from", str(day), "--to", str(day))
    assert (only["closed"], only["from"], only["to"]) == (1, str(day), str(day))
    assert data("--year", str(day.year))["from"] == f"{day.year}-01-01"


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("--from", "soon"), "--from expects YYYY-MM-DD"),
        (("--to", "2026-13-01"), "--to expects YYYY-MM-DD"),
        (("--year", "2025", "--to", "2025-02-01"), "--year cannot be combined"),
        (("--from", "2025-02-02", "--to", "2025-02-01"), "the range starts on"),
    ],
)
def test_errors(args: tuple[str, ...], message: str) -> None:
    assert message in error(*args)


def test_nothing_in_the_range() -> None:
    text = run("--to", "2001-01-01")
    assert "No issues opened, closed or changed" in text
    assert "my_identities" in text
    assert data("--to", "2001-01-01")["persona"] is None


def test_the_cards() -> None:
    text = run()
    for card in (
        "Issues closed",
        "Top repos, of 2",
        "What you closed",
        "Busiest day",
        "Open to close",
        "Rhythm",
        "Your persona",
    ):
        assert card in text
    assert "orchard-a: Fix orchard [bold]" in text
    assert "30m median" in text


def test_a_card_without_data_is_left_out(root: Path) -> None:
    store = add_store(root / "open", ("h", "zoe", NOW))
    file = store / "issues.jsonl"
    record = json.loads(file.read_text())
    record |= {"status": "open", "closed_at": None, "closed_by": None}
    file.write_text(json.dumps(record) + "\n")
    text = run("--by", "zoe")
    assert "Rhythm" in text
    for card in ("Top repos", "What was closed", "Busiest day", "Open to close"):
        assert card not in text


@pytest.mark.parametrize("extra", [(), ("--json",), ("--everyone",)])
def test_hidden_repos_are_named_nowhere(root: Path, extra: tuple[str, ...]) -> None:
    with (root / "orchard" / ".dogcats" / "issues.jsonl").open("a") as f:
        f.write("not json\n")
    broken = root / "x" / "cellar"
    broken.mkdir()
    (broken / ".dogcatrc").write_text("/nowhere/cellar\n")
    result = runner.invoke(app, ["wrapped", "--hide-repos", *extra])
    assert result.exit_code == 0
    assert "Repo 1" in result.stdout
    for word in ("orchard", "teapot", "cellar", "Fix"):
        assert word not in result.output


def test_json() -> None:
    found = data()
    assert found["repos_with_closed"] == 2
    assert found["types"] == [{"name": "bug", "count": 2, "share": 1.0}]
    assert (len(found["weekdays"]), len(found["hours"])) == (7, 24)
    assert found["streak"]["days"] in (1, 2)  # 2 when run just after midnight
    assert found["open_to_close"]["median_seconds"] == 1800
    assert found["persona"]["name"]
