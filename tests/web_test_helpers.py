"""Stores for the tests of ``dcat web``, and a server for those in a browser.

Every name and text here is invented. dogcat is public, so never copy an issue from a
real store into this file.
"""

from __future__ import annotations

import json
import socket
import threading
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from werkzeug.serving import make_server

from dogcat.models import Comment, Issue, IssueType, Status
from dogcat.models_serde import issue_to_dict
from dogcat.web.address import trusted_hosts
from dogcat.web.app import create_app

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from playwright.sync_api import Page

    from dogcat.web.agents import Agents
    from dogcat.web.stores import Stores

CLOSED_ISSUES = 240
_LONG_TEXT = "The lamp has to turn at the same speed all night. " * 20


def show_closed(page: Page, address: str) -> None:
    """Make Latest show closed issues, as its button does."""
    page.context.add_cookies([{"name": "dcat_closed", "value": "show", "url": address}])


class StoreFile:
    """The records of one store. :meth:`save` writes them to its issues.jsonl."""

    def __init__(self, folder: Path, namespace: str) -> None:
        self.folder = folder
        self.namespace = namespace
        self.records: list[dict[str, Any]] = []
        self._now = datetime.now(UTC)

    def add(self, short_id: str, title: str, *, days: float = 1, **fields: Any) -> str:
        """Add an issue that was changed ``days`` ago, and return its full ID."""
        changed = self._now - timedelta(days=days)
        times: dict[str, Any] = {
            "created_at": changed - timedelta(days=3),
            "updated_at": changed,
        }
        if fields.get("status") == Status.CLOSED:
            times["closed_at"] = changed
        full_id = f"{self.namespace}-{short_id}"
        fields["comments"] = [
            Comment(f"{full_id}-c{n}", full_id, "Kim", text, changed)
            for n, text in enumerate(fields.get("comments", ()), 1)
        ]
        issue = Issue(
            id=short_id, title=title, namespace=self.namespace, **{**times, **fields}
        )
        self.records.append(issue_to_dict(issue))
        return full_id

    def depend(self, issue_id: str, on: str) -> None:
        """Let one issue be blocked by another."""
        self._connect("dependency", issue_id=issue_id, depends_on_id=on, type="blocks")

    def link(self, from_id: str, to_id: str) -> None:
        """Link two issues."""
        self._connect("link", from_id=from_id, to_id=to_id, link_type="relates_to")

    def _connect(self, record_type: str, **fields: str) -> None:
        created = self._now.isoformat()
        self.records.append(
            {"record_type": record_type, "created_at": created, **fields}
        )

    def save(self, *extra_lines: str) -> Path:
        """Write the store, with lines that are not records at the end."""
        store = self.folder / ".dogcats"
        store.mkdir(parents=True, exist_ok=True)
        lines = [json.dumps(record) for record in self.records]
        text = "\n".join([*lines, *extra_lines])
        (store / "issues.jsonl").write_text(f"{text}\n" if text else "")
        return store


def make_stores(base: Path) -> list[tuple[str, Path]]:
    """Write the stores that several tests use, and return their names and paths.

    ``orchard`` has most states, ``lighthouse`` refers to it, ``teapot`` has no open
    issues and ``cellar`` has lines that cannot be read.
    """
    return [
        ("orchard", _orchard(base / "orchard")),
        ("lighthouse", _lighthouse(base / "lighthouse")),
        ("teapot", _teapot(base / "teapot")),
        ("cellar", _cellar(base / "cellar")),
    ]


def _orchard(folder: Path) -> Path:
    s = StoreFile(folder, "orchard")
    epic = s.add("epic", "Harvest the apples", issue_type=IssueType.EPIC, priority=1)
    ladder = s.add(
        "ladr",
        "Repair the ladder",
        parent=epic,
        status=Status.IN_PROGRESS,
        labels=["tools", "wood"],
        days=0.1,
    )
    pick = s.add("pick", "Pick the upper branches", parent=epic, labels=["fruit"])
    s.depend(pick, ladder)
    s.add("sort", "Sort by size", parent=pick, priority=3)
    for number in range(7):
        s.add(f"row{number}", f"Prune row {number}", parent=epic, status=Status.CLOSED)
    s.add("revw", "Count the crates", status=Status.IN_REVIEW, days=2)
    s.add("drft", "Plant pears", status=Status.DRAFT)
    s.add("dfrd", "Dig a well", status=Status.DEFERRED)
    s.add("hand", "Wait for rain", status=Status.BLOCKED)
    s.add(
        "snoz",
        "Order seeds",
        snoozed_until=datetime.now(UTC) + timedelta(days=30),
    )
    press = s.add(
        "pres",
        "Clean the press",
        priority=0,
        issue_type=IssueType.BUG,
        description=(
            f"See {ladder}.\n\n- [ ] rinse\n- [x] drain\n\n"
            f"| part | size |\n|---|---|\n| lid | 40 |\n\n```\n{ladder}\n```\n"
        ),
        acceptance="No rust.",
        comments=[_LONG_TEXT, _LONG_TEXT, "Rinsed twice."],
    )
    s.link(press, ladder)
    s.add("same", "Wash the press", duplicate_of=press)
    s.add("mark", 'Label <b>"every"</b> & all crates', metadata={"manual": True})
    s.add("gone", "Buy a tractor", status=Status.TOMBSTONE)
    for number in range(CLOSED_ISSUES):
        s.add(
            f"c{number:03}",
            f"Fill crate {number}",
            status=Status.CLOSED,
            days=5 + number / 4,
            closed_reason="Filled." if number % 2 else None,
        )
    return s.save()


def _lighthouse(folder: Path) -> Path:
    s = StoreFile(folder, "lighthouse")
    s.add("lamp", "Replace the lamp", priority=1, external_ref="orchard-pres", days=3)
    s.add("ladr", "Repair the ladder", external_ref="orchard-ladr", days=4)
    s.add("stai", "Paint the stairs " + "and the railing " * 8, priority=4, days=40)
    return s.save()


def _teapot(folder: Path) -> Path:
    s = StoreFile(folder, "teapot")
    s.add("lid", "Find the lid", status=Status.CLOSED)
    return s.save()


def _cellar(folder: Path) -> Path:
    s = StoreFile(folder, "cellar")
    s.add("jars", "Count the jars")
    return s.save("<<<<<<< HEAD", "=======", ">>>>>>> other", '{"record_type": "iss')


@contextmanager
def running(stores: Stores, agents: Agents | None = None) -> Generator[str]:
    """Serve the stores on a free port, and give the address."""
    app = create_app(stores, trusted_hosts=trusted_hosts("127.0.0.1"), agents=agents)
    # http.server asks DNS for the name of an address that it binds itself, and that can
    # take longer than the timeout of a test.
    sock = socket.create_server(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    server = make_server("127.0.0.1", port, app, threaded=True, fd=sock.fileno())
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
    )
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
        sock.close()
