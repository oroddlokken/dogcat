"""Tests for the store reader of the web UI (dogcat-452c)."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

import meteorjson as orjson
import pytest

from dogcat.models import Comment, Issue, IssueType, Status, issue_to_dict
from dogcat.storage import JSONLStorage
from dogcat.web import stores as web_stores
from dogcat.web.app import create_app
from dogcat.web.stores import Repo, Stores

if TYPE_CHECKING:
    from collections.abc import Callable

NOW = datetime.now().astimezone()


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    path = tmp_path / "shop" / ".dogcats"
    path.mkdir(parents=True)
    return path


@pytest.fixture
def store(folder: Path) -> JSONLStorage:
    storage = JSONLStorage(str(folder / "issues.jsonl"))
    (folder / "issues.jsonl").touch()
    return storage


def add(store: JSONLStorage, key: str, **fields: Any) -> str:
    fields = {"title": f"Issue {key}", "namespace": "shop", **fields}
    return store.create(Issue(id=key, **fields)).full_id


def read(folder: Path) -> Repo:
    repo = Stores([("shop", folder)]).get("shop", history=True)
    assert repo is not None
    return repo


def append(folder: Path, *lines: bytes) -> None:
    with (folder / "issues.jsonl").open("ab") as f:
        f.write(b"".join(lines))


def ids(issues: list[Issue]) -> list[str]:
    return [i.id for i in issues]


def test_each_state(store: JSONLStorage, folder: Path) -> None:
    for status in ("draft", "in_progress", "in_review", "deferred", "closed"):
        add(store, status, status=Status(status))
    add(store, "ready")
    add(store, "wait")
    store.add_dependency("shop-wait", "shop-ready", "blocks")
    add(store, "later", snoozed_until=NOW + timedelta(days=2))
    add(store, "past", snoozed_until=NOW - timedelta(days=2))
    add(store, "child", parent="shop-deferred")
    add(store, "gone")
    store.delete("shop-gone")

    repo = read(folder)
    assert repo.states() == {
        "shop-draft": "draft",
        "shop-in_progress": "in_progress",
        "shop-in_review": "in_review",
        "shop-deferred": "deferred",
        "shop-closed": "closed",
        "shop-ready": "ready",
        "shop-wait": "blocked",
        "shop-later": "snoozed",
        "shop-past": "ready",
        "shop-child": "parent_deferred",
        "shop-gone": "deleted",
    }
    assert repo.blockers == {"shop-wait": ("shop-ready",)}
    assert list(repo.deleted) == ["shop-gone"]
    assert "shop-gone" not in repo.issues
    assert "shop-closed" not in {i.full_id for i in repo.open}
    assert len(repo.open) == 9


def test_unknown_status_is_kept(folder: Path) -> None:
    record = issue_to_dict(Issue(id="new", namespace="shop", title="Newer"))
    record["status"] = "paused"
    append(folder, orjson.dumps(record) + b"\n")
    repo = read(folder)
    assert repo.states() == {"shop-new": "unknown"}
    assert [i.full_id for i in repo.open] == ["shop-new"]


def test_blocked_without_open_blockers(store: JSONLStorage, folder: Path) -> None:
    add(store, "done", status=Status.CLOSED)
    add(store, "stuck", status=Status.BLOCKED)
    store.add_dependency("shop-stuck", "shop-done", "blocks")
    repo = read(folder)
    assert repo.states()["shop-stuck"] == "blocked"
    assert "shop-stuck" not in repo.blockers


def test_snooze_ends_without_a_reload(store: JSONLStorage, folder: Path) -> None:
    end = datetime.now().astimezone() + timedelta(seconds=0.6)
    add(store, "nap", snoozed_until=end)
    repo = read(folder)
    assert repo.states()["shop-nap"] == "snoozed"
    time.sleep(max(0.0, (end - datetime.now().astimezone()).total_seconds()) + 0.05)
    assert repo.states()["shop-nap"] == "ready"


def test_every_namespace_is_included(store: JSONLStorage, folder: Path) -> None:
    add(store, "a1")
    add(store, "b1", namespace="other")
    assert set(read(folder).issues) == {"shop-a1", "other-b1"}


def test_subtasks_at_every_level(store: JSONLStorage, folder: Path) -> None:
    add(store, "epic", issue_type=IssueType.EPIC)
    add(store, "one", parent="shop-epic")
    add(store, "two", parent="shop-epic")
    add(store, "one-a", parent="shop-one")
    add(store, "one-a-x", parent="shop-one-a")
    add(store, "gone", parent="shop-epic")
    store.delete("shop-gone")
    repo = read(folder)
    assert ids(repo.subtasks("shop-epic")) == ["one", "one-a", "one-a-x", "two"]
    assert repo.subtasks("shop-two") == []


def test_parent_cycle_ends(folder: Path) -> None:
    for key, parent in (("a", "shop-b"), ("b", "shop-a")):
        issue = Issue(id=key, namespace="shop", title=key, parent=parent)
        append(folder, orjson.dumps(issue_to_dict(issue)) + b"\n")
    repo = read(folder)
    assert ids(repo.subtasks("shop-a")) == ["b"]


def test_both_directions(store: JSONLStorage, folder: Path) -> None:
    for key in ("a", "b", "c"):
        add(store, key)
    add(store, "copy", duplicate_of="shop-a")
    store.add_dependency("shop-a", "shop-b", "blocks")
    store.add_link("shop-a", "shop-c")
    store.add_link("shop-c", "shop-a", "mentions")
    repo = read(folder)
    assert ids(repo.depends_on("shop-a")) == ["b"]
    assert ids(repo.needed_by("shop-b")) == ["a"]
    assert ids(repo.related("shop-a")) == ["c"]
    assert ids(repo.related("shop-c")) == ["a"]
    assert ids(repo.duplicates("shop-a")) == ["copy"]


def test_history_and_changes(store: JSONLStorage, folder: Path) -> None:
    add(store, "a", created_by="ann")
    store.update("shop-a", {"priority": 1, "updated_by": "bo"})
    comment = Comment(id="1", issue_id="shop-a", author="cy", text="Hello")
    store.update("shop-a", {"comments": [comment]})
    store.close("shop-a", closed_by="di")
    repo = read(folder)

    history = repo.history("shop-a")
    assert [x.kind for x in history] == ["closed", "updated", "created"]
    assert history[1].fields == {"priority": {"old": 2, "new": 1}}
    assert history[1].by == "bo"
    assert sorted(x.kind for x in repo.changes) == [
        "closed",
        "commented",
        "created",
        "updated",
    ]
    assert [x.when for x in repo.changes] == sorted(
        (x.when for x in repo.changes), reverse=True
    )
    said = next(x for x in repo.changes if x.kind == "commented")
    assert said.by == "cy"
    assert said.comment is not None
    assert said.comment.text == "Hello"
    assert repo.changed == repo.issues["shop-a"].updated_at


def test_issue_without_events(folder: Path) -> None:
    """A store from before the event log still has when an issue was created."""
    issue = Issue(id="old", namespace="shop", title="Old", owner="ann")
    append(folder, orjson.dumps(issue_to_dict(issue)) + b"\n")
    (created,) = read(folder).history("shop-old")
    assert (created.kind, created.by) == ("created", "ann")


def test_deleted_issue_has_history_but_no_changes(
    store: JSONLStorage, folder: Path
) -> None:
    add(store, "gone")
    store.delete("shop-gone")
    repo = read(folder)
    assert repo.history("shop-gone")[0].kind == "deleted"
    assert repo.changes == ()


def test_malformed_event_is_skipped(store: JSONLStorage, folder: Path) -> None:
    add(store, "a", created_by="ann")
    event = b'{"record_type":"event","event_type":"updated","issue_id":"shop-a",'
    append(
        folder,
        event + b'"timestamp":"soon","changes":{}}\n',
        event + b'"timestamp":"2026-01-01T00:00:00+00:00","changes":7}\n',
    )
    assert [x.kind for x in read(folder).history("shop-a")] == ["created"]


def test_reasons(store: JSONLStorage, folder: Path) -> None:
    add(store, "a")
    start = len((folder / "issues.jsonl").read_bytes().splitlines())
    append(
        folder,
        b"<<<<<<< HEAD\n",
        b"=======\n",
        b">>>>>>> laptop\n",
        b"\n",
        b"nonsense\n",
        b'{"id":"b","namespace":"shop"}\n',
        b'{"id":"c","names',
    )
    repo = read(folder)
    assert repo.bad_lines == (
        (start + 1, "merge conflict markers"),
        (start + 2, "merge conflict markers"),
        (start + 3, "merge conflict markers"),
        (start + 5, "not valid JSON"),
        (start + 6, "not a valid record"),
        (start + 7, "cut off"),
    )
    assert repo.damaged
    assert not repo.unreadable
    assert list(repo.issues) == ["shop-a"]


def test_file_without_json(folder: Path) -> None:
    append(folder, b"hello\n")
    repo = read(folder)
    assert repo.unreadable == "the file contains no valid JSON"
    assert repo.bad_lines == ()


@pytest.mark.parametrize("content", [b"", b"\n\n"])
def test_empty_file_is_not_damaged(folder: Path, content: bytes) -> None:
    append(folder, content)
    repo = read(folder)
    assert not repo.damaged
    assert repo.issues == {}
    assert repo.changed is None


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read every file")
def test_unreadable_file_until_chmod(store: JSONLStorage, folder: Path) -> None:
    add(store, "a")
    stores = Stores([("shop", folder)])
    (folder / "issues.jsonl").chmod(0)
    repo = stores.repos(history=True)[0]
    assert repo.unreadable == "permission denied"
    assert (repo.issues, repo.states(), repo.history("shop-a")) == ({}, {}, ())
    (folder / "issues.jsonl").chmod(0o644)
    assert not stores.repos()[0].damaged


@pytest.mark.skipif(os.geteuid() == 0, reason="root can open every folder")
def test_folder_without_permission(store: JSONLStorage, folder: Path) -> None:
    add(store, "a")
    folder.chmod(0)
    try:
        stores = Stores([("shop", folder)])
        stores.version()
        assert stores.repos()[0].unreadable == "permission denied"
    finally:
        folder.chmod(0o755)


def test_missing_folder_and_missing_file(tmp_path: Path, folder: Path) -> None:
    stores = Stores([("none", tmp_path / "none"), ("shop", folder)])
    none, shop = stores.repos()
    assert none.unreadable == "no such file or directory"
    assert not shop.damaged


def test_no_identity(store: JSONLStorage, folder: Path) -> None:
    add(store, "a", created_by="kim")
    assert read(folder).me == frozenset()


def test_names_and_order(tmp_path: Path) -> None:
    stores = Stores([("b", tmp_path / "b"), ("a", tmp_path / "a")], single=True)
    assert stores.names == ("b", "a")
    assert stores.single
    assert [r.name for r in stores.repos()] == ["b", "a"]
    assert stores.get("c") is None


def test_change_by_another_process(store: JSONLStorage, folder: Path) -> None:
    add(store, "a")
    stores = Stores([("shop", folder)])
    before, version = stores.repos()[0], stores.version()
    code = (
        "import sys; from dogcat.storage import JSONLStorage; "
        "JSONLStorage(sys.argv[1]).close('shop-a')"
    )
    subprocess.run(
        [sys.executable, "-c", code, str(folder / "issues.jsonl")], check=True
    )
    assert stores.version() != version
    after = stores.repos()[0]
    assert after.states()["shop-a"] == "closed"
    assert before.states()["shop-a"] == "ready"


def test_unchanged_store_is_read_once(
    store: JSONLStorage, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    add(store, "a")
    reads: list[str] = []

    def counted(path: str) -> JSONLStorage:
        reads.append(path)
        time.sleep(0.05)
        return JSONLStorage(path)

    monkeypatch.setattr(web_stores, "JSONLStorage", counted)
    stores = Stores([("shop", folder)])
    version = stores.version()
    assert reads == []
    barrier = threading.Barrier(8)

    def visit(_: int) -> Repo:
        barrier.wait()
        return stores.repos()[0]

    with ThreadPoolExecutor(8) as pool:
        seen = list(pool.map(visit, range(8)))
    assert all(repo is seen[0] for repo in seen)
    assert len(reads) == 1
    assert stores.version() == version


def test_only_the_changed_store_is_read(tmp_path: Path) -> None:
    folders = [tmp_path / name / ".dogcats" for name in ("a", "b")]
    written = [JSONLStorage(str(f / "issues.jsonl"), create_dir=True) for f in folders]
    for s in written:
        add(s, "x")
    stores = Stores([("a", folders[0]), ("b", folders[1])])
    a, b = stores.repos()
    add(written[1], "y")
    a2, b2 = stores.repos()
    assert a2 is a
    assert b2 is not b


def test_file_missing_for_a_moment(store: JSONLStorage, folder: Path) -> None:
    add(store, "a")
    stores = Stores([("shop", folder)])
    before, version = stores.repos()[0], stores.version()
    file = folder / "issues.jsonl"
    content = file.read_bytes()
    file.unlink()
    assert stores.version() == version
    assert stores.repos()[0] is before
    file.write_bytes(content + b"\n")
    assert stores.version() != version
    assert stores.repos()[0] is not before


def test_file_removed_after_the_stat(
    store: JSONLStorage, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    add(store, "a")
    stores = Stores([("shop", folder)])
    before = stores.repos()[0]
    add(store, "b")

    def removed(path: str) -> JSONLStorage:
        Path(path).unlink()
        return JSONLStorage(path)

    monkeypatch.setattr(web_stores, "JSONLStorage", removed)
    assert stores.repos()[0] is before


def test_reading_changes_nothing_on_disk(store: JSONLStorage, folder: Path) -> None:
    """No lock file, no compaction, and a malformed last line is left as it is."""
    add(store, "a")
    add(store, "b")
    store.add_dependency("shop-a", "shop-b", "blocks")
    append(folder, b'{"id":"c"')
    (folder / ".issues.lock").unlink()

    def contents() -> dict[str, tuple[bytes, int]]:
        return {
            p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in folder.iterdir()
        }

    before = contents()
    stores = Stores([("shop", folder)])
    stores.version()
    for repo in stores.repos(history=True):
        repo.states()
        for issue_id in repo.issues:
            repo.subtasks(issue_id)
            repo.depends_on(issue_id)
            repo.needed_by(issue_id)
            repo.related(issue_id)
            repo.duplicates(issue_id)
            repo.history(issue_id)
    assert list(before) == ["issues.jsonl"]
    assert contents() == before


def count_event_reads(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    reads: list[Path] = []
    real = web_stores._read_events

    def counted(path: Path) -> Any:
        reads.append(path)
        time.sleep(0.02)
        return real(path)

    monkeypatch.setattr(web_stores, "_read_events", counted)
    return reads


def test_events_are_read_once_when_asked_for(
    store: JSONLStorage, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    add(store, "a")
    reads = count_event_reads(monkeypatch)
    stores = Stores([("shop", folder)])
    plain = stores.repos()[0]
    assert reads == []
    with pytest.raises(RuntimeError, match="history=True"):
        plain.history("shop-a")
    barrier = threading.Barrier(6)

    def visit(_: int) -> Repo:
        barrier.wait()
        return stores.repos(history=True)[0]

    with ThreadPoolExecutor(6) as pool:
        seen = list(pool.map(visit, range(6)))
    assert all(repo is plain for repo in seen)
    assert len(reads) == 1
    assert [x.kind for x in plain.history("shop-a")] == ["created"]


@pytest.mark.parametrize("asked_before", [False, True])
def test_store_changes_between_the_issues_and_the_events(
    store: JSONLStorage,
    folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    asked_before: bool,
) -> None:
    """The issues are read again, so that both are from the same file."""
    add(store, "a")
    stores = Stores([("shop", folder)])
    if asked_before:
        stores.repos()
    real = web_stores._read_events
    changes = iter([lambda: store.close("shop-a", closed_by="di")])

    def changed(path: Path) -> Any:
        next(changes, lambda: None)()
        return real(path)

    monkeypatch.setattr(web_stores, "_read_events", changed)
    repo = stores.repos(history=True)[0]
    assert repo.states()["shop-a"] == "closed"
    assert [x.kind for x in repo.history("shop-a")] == ["closed", "created"]
    assert stores.repos()[0] is repo


def test_store_that_changes_at_every_read_has_a_history(
    store: JSONLStorage, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The page is not kept waiting, and the next request reads the events again."""
    add(store, "a")
    real = web_stores._read_events
    busy = True

    def changed(path: Path) -> Any:
        if busy:
            append(folder, b"\n")
        return real(path)

    monkeypatch.setattr(web_stores, "_read_events", changed)
    stores = Stores([("shop", folder)])
    first = stores.repos(history=True)[0]
    assert [x.kind for x in first.history("shop-a")] == ["created"]
    busy = False
    kept = stores.repos(history=True)[0]
    assert kept is not first
    assert stores.repos(history=True)[0] is kept


def test_history_while_the_file_is_missing(store: JSONLStorage, folder: Path) -> None:
    """Only what the issues say themselves; the events are read when it is back."""
    add(store, "a", created_by="ann")
    store.update("shop-a", {"priority": 1})
    stores = Stores([("shop", folder)])
    stores.repos()
    file = folder / "issues.jsonl"
    content = file.read_bytes()
    file.unlink()
    (created,) = stores.repos(history=True)[0].history("shop-a")
    assert (created.kind, created.by) == ("created", "ann")
    file.write_bytes(content)
    kinds = [x.kind for x in stores.repos(history=True)[0].history("shop-a")]
    assert kinds == ["updated", "created"]


def test_only_pages_with_history_read_events(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The board reads none, also after a change; an open issue reads its own repo."""
    folders = {name: tmp_path / name / ".dogcats" for name in ("a", "b")}
    written = {
        name: JSONLStorage(str(path / "issues.jsonl"), create_dir=True)
        for name, path in folders.items()
    }
    for s in written.values():
        add(s, "x")
    reads = count_event_reads(monkeypatch)
    client = create_app(Stores(list(folders.items()))).test_client()
    client.get("/")
    add(written["b"], "y")
    assert "Issue y" in client.get("/").get_data(as_text=True)
    client.get("/board?repo=b")
    assert reads == []
    page = client.get("/?open=b/shop-x").get_data(as_text=True)
    assert "History (1)" in page
    assert reads == [folders["b"]]
    client.get("/latest")
    assert reads == [folders["b"], folders["a"]]


def test_closed_issues_are_collected_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only those of a store that has changed are collected and sorted again."""
    folders = [tmp_path / name / ".dogcats" for name in ("a", "b")]
    written = [JSONLStorage(str(f / "issues.jsonl"), create_dir=True) for f in folders]
    for s in written:
        for key in ("x", "y"):
            add(s, key, status=Status.CLOSED)
    built: list[str] = []
    real = web_stores.ClosedIssue

    def counted(key: Any, *rest: Any) -> Any:
        built.append(key.repo)
        return real(key, *rest)

    monkeypatch.setattr(web_stores, "ClosedIssue", counted)
    client = create_app(Stores([("a", folders[0]), ("b", folders[1])])).test_client()
    for path in ("/", "/?flt=issue", "/closed", "/r/a", "/board?repo=b"):
        client.get(path)
    assert sorted(built) == ["a", "a", "b", "b"]
    built.clear()
    written[1].reopen("shop-x")
    client.get("/")
    assert built == ["b"]


def wait_until(done: Callable[[], bool]) -> None:
    end = time.monotonic() + 10
    while not done():
        assert time.monotonic() < end
        time.sleep(0.01)


def test_background_load(
    tmp_path: Path, folder: Path, store: JSONLStorage, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unreadable store and an unexpected error do not stop the others."""
    add(store, "a")
    bad = tmp_path / "bad" / ".dogcats"
    bad.mkdir(parents=True)
    (bad / "issues.jsonl").write_text("hello\n")
    odd = tmp_path / "odd" / ".dogcats"
    odd.mkdir(parents=True)
    (odd / "issues.jsonl").touch()
    reads: list[str] = []

    def counted(path: str) -> JSONLStorage:
        reads.append(path)
        if "odd" in path and len(reads) < 3:
            raise KeyError(path)
        return JSONLStorage(path)

    monkeypatch.setattr(web_stores, "JSONLStorage", counted)
    stores = Stores([("odd", odd), ("bad", bad), ("shop", folder)])
    stores.load_in_background()
    wait_until(lambda: stores._sources["shop"]._loaded is not None)
    assert len(reads) == 3
    _, unreadable, shop = stores.repos()
    assert unreadable.unreadable == "the file contains no valid JSON"
    assert list(shop.issues) == ["shop-a"]
    assert len(reads) == 4  # only the store with the error is read again


def test_request_during_the_background_load(
    store: JSONLStorage, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It waits for the store that is being read, and gets a complete page."""
    add(store, "a")
    started, go_on = threading.Event(), threading.Event()
    reads: list[str] = []

    def slow(path: str) -> JSONLStorage:
        reads.append(path)
        started.set()
        assert go_on.wait(10)
        return JSONLStorage(path)

    monkeypatch.setattr(web_stores, "JSONLStorage", slow)
    stores = Stores([("shop", folder)])
    client = create_app(stores).test_client()
    stores.load_in_background()
    assert started.wait(10)
    with ThreadPoolExecutor(1) as pool:
        page = pool.submit(client.get, "/")
        time.sleep(0.05)
        assert not page.done()
        go_on.set()
        assert "Issue a" in page.result(10).get_data(as_text=True)
    assert len(reads) == 1


def test_background_load_does_not_delay_the_end(folder: Path) -> None:
    code = (
        "import sys, time; from pathlib import Path; from dogcat.web import stores;"
        "stores.JSONLStorage = lambda path: time.sleep(60);"
        "Path(sys.argv[1], 'issues.jsonl').touch();"
        "stores.Stores([('shop', Path(sys.argv[1]))]).load_in_background()"
    )
    subprocess.run([sys.executable, "-c", code, str(folder)], check=True, timeout=20)
