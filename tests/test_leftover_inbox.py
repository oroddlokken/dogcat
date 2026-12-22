"""A store may still contain the files of the removed inbox feature.

Releases up to 0.14 wrote proposals to ``inbox.jsonl`` and archived them to
``archive/inbox-closed-*.jsonl``. dcat no longer reads either file, and no command may
change or delete them. The records are written here as text, not through the old storage
class, so the tests describe the files that other repositories have.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.config import load_config, load_local_config

if TYPE_CHECKING:
    from pathlib import Path

runner = CliRunner()

_NAMESPACE = "proj"
_PROPOSAL_TITLE = "Leftover proposal"


def _proposal(proposal_id: str, status: str) -> str:
    return json.dumps(
        {
            "record_type": "proposal",
            "dcat_version": "0.14.4",
            "namespace": _NAMESPACE,
            "id": proposal_id,
            "title": _PROPOSAL_TITLE,
            "status": status,
            "created_at": "2026-01-01T10:00:00+00:00",
            "updated_at": "2026-01-02T10:00:00+00:00",
            "closed_at": "2026-01-02T10:00:00+00:00" if status == "closed" else None,
        }
    )


# One proposal of each status, an event, and a malformed line: the records that prune,
# archive, rename-namespace and repair-jsonl used to act on.
_INBOX = "\n".join(
    [
        _proposal("aaaa", "open"),
        _proposal("bbbb", "closed"),
        _proposal("cccc", "tombstone"),
        json.dumps(
            {
                "record_type": "event",
                "event_type": "created",
                "issue_id": f"{_NAMESPACE}-inbox-aaaa",
                "timestamp": "2026-01-01T10:00:00+00:00",
                "by": "someone@example.com",
                "title": _PROPOSAL_TITLE,
                "changes": {},
            }
        ),
        "NOT JSON",
        "",
    ]
)


def _run(store: Path, *args: str) -> str:
    result = runner.invoke(app, [*args, "--dogcats-dir", str(store)])
    assert result.exit_code == 0, result.output
    return result.output


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create a store with an open, a closed and a deleted issue, and an inbox."""
    monkeypatch.chdir(tmp_path)
    dogcats_dir = tmp_path / ".dogcats"
    _run(dogcats_dir, "init", "--namespace", _NAMESPACE)
    _run(dogcats_dir, "create", "Open issue")
    for title, command in (("Closed issue", "close"), ("Deleted issue", "delete")):
        issue = json.loads(_run(dogcats_dir, "create", title, "--json"))
        _run(dogcats_dir, command, f"{issue['namespace']}-{issue['id']}")

    (dogcats_dir / "inbox.jsonl").write_text(_INBOX)
    archive_dir = dogcats_dir / "archive"
    archive_dir.mkdir(exist_ok=True)
    (archive_dir / "inbox-closed-2026-01-03T10-00-00.jsonl").write_text(_INBOX)
    return dogcats_dir


@pytest.mark.parametrize(
    "args",
    [
        ("list",),
        ("ready",),
        ("history",),
        ("status",),
        ("namespaces",),
        ("export",),
        ("export", "--format", "jsonl"),
        ("archive", "--yes"),
        ("prune",),
        ("doctor",),
        ("doctor", "--fix"),
        ("repair-jsonl",),
        ("rename-namespace", _NAMESPACE, "renamed"),
    ],
    ids=" ".join,
)
def test_command_leaves_the_inbox_files_unchanged(
    store: Path, args: tuple[str, ...]
) -> None:
    """The command succeeds, prints no proposal, and both files keep their bytes."""
    output = _run(store, *args)

    assert _PROPOSAL_TITLE not in output
    assert (store / "inbox.jsonl").read_bytes() == _INBOX.encode()
    archived = sorted((store / "archive").glob("inbox-closed-*.jsonl"))
    assert [p.read_bytes() for p in archived] == [_INBOX.encode()]
    assert not (store / "inbox.jsonl.bad").exists()


@pytest.mark.usefixtures("git_repo_at_store")
def test_diff_leaves_the_inbox_unchanged_and_unmentioned(store: Path) -> None:
    """``dcat diff`` compares issues only."""
    output = _run(store, "diff")

    assert "Open issue" in output
    assert _PROPOSAL_TITLE not in output
    assert (store / "inbox.jsonl").read_bytes() == _INBOX.encode()


@pytest.fixture
def git_repo_at_store(store: Path) -> None:
    """Make the store's parent directory a git repository without commits."""
    import subprocess

    subprocess.run(["git", "init"], cwd=store.parent, capture_output=True, check=True)


def test_doctor_prints_one_note_that_is_not_a_check(store: Path) -> None:
    """The leftover file gets one line; the JSON checks do not contain it."""
    output = _run(store, "doctor")

    assert [line for line in output.splitlines() if "inbox" in line] == [
        f"Note: dcat no longer reads {store / 'inbox.jsonl'}. You can delete the file."
    ]
    report = json.loads(_run(store, "doctor", "--json"))
    assert report["status"] == "ok"
    assert not [name for name in report["checks"] if "inbox" in name]


def test_doctor_prints_no_note_without_the_file(store: Path) -> None:
    """A store without ``inbox.jsonl`` gets no note."""
    (store / "inbox.jsonl").unlink()

    assert "inbox" not in _run(store, "doctor")


def test_inbox_remote_config_key_is_kept(store: Path) -> None:
    """An ``inbox_remote`` written by an older dcat survives a config write."""
    local_config = store / "config.local.toml"
    local_config.write_text('inbox_remote = "~/git/inbox"\n')

    result = runner.invoke(app, ["config", "set", "--local", "git_tracking", "false"])

    assert result.exit_code == 0, result.output
    assert load_local_config(str(store))["inbox_remote"] == "~/git/inbox"
    assert load_config(str(store)).extra == {"inbox_remote": "~/git/inbox"}


def test_allow_creating_namespaces_config_key_is_kept(store: Path) -> None:
    """The web form's config key in ``config.toml`` survives a config write."""
    shared_config = store / "config.toml"
    shared_config.write_text(
        f'namespace = "{_NAMESPACE}"\nallow_creating_namespaces = true\n'
    )

    result = runner.invoke(app, ["config", "set", "git_tracking", "false"])

    assert result.exit_code == 0, result.output
    assert "allow_creating_namespaces = true" in shared_config.read_text()
    assert load_config(str(store)).extra == {"allow_creating_namespaces": True}


@pytest.mark.parametrize("command", ["inbox", "propose", "web"])
def test_removed_command_is_unknown(command: str) -> None:
    """The removed commands get Typer's own error, and help does not list them."""
    result = runner.invoke(app, [command])

    assert result.exit_code == 2
    assert "No such command" in result.output
    assert command not in {c.name for c in app.registered_commands}
    assert command not in {g.name for g in app.registered_groups}


class TestPrimeInboxFlag:
    """``dcat prime --inbox`` is in users' hooks, so it is accepted and ignored."""

    def test_flag_changes_nothing(self, store: Path) -> None:
        """The guide is the same with and without the flag."""
        with_flag = runner.invoke(app, ["prime", "--opinionated", "--inbox"])
        without_flag = runner.invoke(app, ["prime", "--opinionated"])

        assert with_flag.exit_code == 0, with_flag.output
        assert "DOGCAT WORKFLOW GUIDE" in with_flag.output
        assert "inbox" not in with_flag.output.lower()
        assert with_flag.output == without_flag.output
        assert store.exists()

    def test_flag_is_hidden(self) -> None:
        """``dcat prime --help`` does not list the flag."""
        result = runner.invoke(app, ["prime", "--help"])

        assert result.exit_code == 0
        assert "inbox" not in result.output.lower()

    def test_replay_accepts_flags_saved_by_an_older_dcat(self, store: Path) -> None:
        """Saved flags that contain ``inbox`` still replay the other flags."""
        from dogcat.cli._cmd_docs import _save_prime_flags

        _save_prime_flags(str(store), opinionated=True, inbox=True)

        replayed = runner.invoke(app, ["prime", "--replay"])
        direct = runner.invoke(app, ["prime", "--opinionated"])

        assert replayed.exit_code == 0, replayed.output
        assert replayed.output == direct.output
