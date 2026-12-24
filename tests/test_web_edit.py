"""Tests for changing an issue from ``dcat web``: what is saved and what is refused."""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

import pytest
from web_test_helpers import StoreFile

from dogcat.global_config import get_global_config_path
from dogcat.models import Issue, IssueType, Status
from dogcat.storage import JSONLStorage
from dogcat.web.address import may_edit, trusted_hosts
from dogcat.web.app import create_app
from dogcat.web.config import (
    ConfigError,
    Identity,
    WebConfig,
    load_config,
    resolve_editors,
)
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from werkzeug.test import TestResponse

_ORIGIN = {"Origin": "http://localhost"}


class _Shop:
    """Two repos with an identity each, and a client of the server for both."""

    def __init__(self, base: Path) -> None:
        self.stores = {name: self._write(base / name) for name in ("shop", "farm")}
        stores = Stores(
            list(self.stores.items()),
            identities={
                name: Identity(base / name, f"{name}@example.com")
                for name in self.stores
            },
        )
        app = create_app(
            stores,
            trusted_hosts=trusted_hosts("127.0.0.1"),
            editors=resolve_editors(["100.64.0.0/10"]),
        )
        self.client = app.test_client()

    @staticmethod
    def _write(folder: Path) -> Path:
        store = StoreFile(folder, folder.name)
        store.add("aaa1", "Sell apples")
        store.add("aaa2", "Sell pears", status=Status.CLOSED, closed_reason="Sold.")
        store.add("gone", "Buy a tractor", status=Status.TOMBSTONE)
        return store.save()

    def storage(self, name: str = "shop") -> JSONLStorage:
        return JSONLStorage(str(self.stores[name] / "issues.jsonl"))

    def issue(self, short_id: str = "aaa1", name: str = "shop") -> Issue:
        issue = self.storage(name).get(f"{name}-{short_id}")
        assert issue
        return issue

    def content(self, name: str = "shop") -> bytes:
        return (self.stores[name] / "issues.jsonl").read_bytes()

    def edit(
        self,
        field: str,
        value: Any,
        *,
        short_id: str = "aaa1",
        name: str = "shop",
        client: str = "127.0.0.1",
        headers: dict[str, str] | None = None,
        **more: Any,
    ) -> TestResponse:
        return self.client.post(
            f"/edit/{name}?id={name}-{short_id}",
            json={"field": field, "value": value, **more},
            headers=_ORIGIN if headers is None else headers,
            environ_base={"REMOTE_ADDR": client},
        )


@pytest.fixture
def shop(tmp_path: Path) -> _Shop:
    return _Shop(tmp_path)


def _last_event(shop: _Shop, name: str = "shop") -> dict[str, Any]:
    records = [json.loads(line) for line in shop.content(name).splitlines()]
    return [x for x in records if x["record_type"] == "event"][-1]


class TestSaved:
    """What a change writes."""

    def test_each_field(self, shop: _Shop) -> None:
        """The other fields stay as they are."""
        for field, value in (
            ("status", "in_progress"),
            ("priority", 0),
            ("type", "bug"),
        ):
            answer = shop.edit(field, value)
            assert (answer.status_code, answer.json) == (200, {})
        issue = shop.issue()
        assert issue.status == Status.IN_PROGRESS
        assert issue.priority == 0
        assert issue.issue_type == IssueType.BUG
        assert issue.title == "Sell apples"

    def test_identity_of_the_repo(self, shop: _Shop) -> None:
        """Not the one of the folder where the server was started."""
        for name in ("shop", "farm"):
            assert shop.edit("priority", 4, name=name).status_code == 200
            assert _last_event(shop, name)["by"] == f"{name}@example.com"
            assert shop.issue(name=name).updated_by == f"{name}@example.com"

    def test_only_the_field_that_was_sent(self, shop: _Shop) -> None:
        """Another process has changed the issue since the page was loaded."""
        assert b"Sell apples" in shop.client.get("/i/shop?id=shop-aaa1").data
        shop.storage().update("shop-aaa1", {"title": "Sell plums", "priority": 1})
        assert shop.edit("type", "chore").status_code == 200
        issue = shop.issue()
        assert (issue.title, issue.priority) == ("Sell plums", 1)

    @pytest.mark.parametrize(
        ("reason", "saved"),
        [(None, None), ("  ", None), (" Sold\x1b out. ", "Sold out.")],
    )
    def test_close(self, shop: _Shop, reason: str | None, saved: str | None) -> None:
        """A reason without text is no reason."""
        more: dict[str, Any] = {} if reason is None else {"reason": reason}
        assert shop.edit("status", "closed", **more).status_code == 200
        issue = shop.issue()
        assert issue.status == Status.CLOSED
        assert issue.closed_at is not None
        assert issue.closed_reason == saved
        assert issue.closed_by == "shop@example.com"
        assert _last_event(shop)["event_type"] == "closed"

    @pytest.mark.parametrize(
        ("sent", "saved"),
        [
            ("Sell <b>plums</b>", "Sell <b>plums</b>"),
            (" Sell\r\nplums\x1b ", "Sell plums"),
            ("x" * 500, "x" * 500),
        ],
    )
    def test_title(self, shop: _Shop, sent: str, saved: str) -> None:
        """It is one line, and is only text on the page."""
        assert shop.edit("title", sent).status_code == 200
        assert shop.issue().title == saved
        assert _last_event(shop)["changes"]["title"]["new"] == saved
        assert b"<b>plums" not in shop.client.get("/i/shop?id=shop-aaa1").data

    def test_reopen(self, shop: _Shop) -> None:
        """What the close saved is removed."""
        assert shop.edit("status", "open", short_id="aaa2").status_code == 200
        issue = shop.issue("aaa2")
        assert issue.status == Status.OPEN
        assert (issue.closed_at, issue.closed_reason) == (None, None)

    def test_the_saved_value_writes_nothing(self, shop: _Shop) -> None:
        """Not even an event."""
        before = shop.content()
        assert shop.edit("status", "open").status_code == 200
        assert shop.edit("status", "closed", short_id="aaa2").status_code == 200
        assert shop.content() == before

    def test_the_next_page_has_it(self, shop: _Shop) -> None:
        """Open pages ask for the version, and the next page is new."""
        version = shop.client.get("/version").data
        shop.edit("priority", 0)
        assert shop.client.get("/version").data != version
        assert b"priority P2" in shop.client.get("/i/shop?id=shop-aaa1").data

    def test_parallel_changes(self, shop: _Shop) -> None:
        """Requests and a ``dcat`` process each change something else."""
        storage = shop.storage()
        for number in range(12):
            storage.create(
                Issue(id=f"n{number:03}", title=f"Crate {number}", namespace="shop")
            )
        code = (
            "import sys; from dogcat.storage import JSONLStorage\n"
            "for n in range(12):\n"
            "    JSONLStorage(sys.argv[1]).update(f'shop-n{n:03}', {'owner': 'Kim'})\n"
        )
        path = str(shop.stores["shop"] / "issues.jsonl")
        other = subprocess.Popen([sys.executable, "-c", code, path])
        changes = [
            (field, value, f"n{number:03}")
            for number in range(12)
            for field, value in (("priority", 0), ("type", "bug"))
        ]

        def send(change: tuple[str, Any, str]) -> int:
            field, value, short_id = change
            return shop.edit(field, value, short_id=short_id).status_code

        with ThreadPoolExecutor(8) as pool:
            assert set(pool.map(send, changes)) == {200}
        assert other.wait(timeout=30) == 0
        for number in range(12):
            issue = shop.issue(f"n{number:03}")
            found = (issue.priority, issue.issue_type, issue.owner)
            assert found == (0, IssueType.BUG, "Kim")


class TestRefused:
    """Nothing is written, and the answer says why."""

    @pytest.mark.parametrize(
        ("field", "value", "more", "text"),
        [
            ("notes", "New", {}, "notes"),
            ("title", " \n ", {}, "empty"),
            ("title", "x" * 501, {}, "501"),
            ("title", 7, {}, "title"),
            (None, "New", {}, "field"),
            ("status", "tombstone", {}, "tombstone"),
            ("status", 1, {}, "status"),
            ("priority", 5, {}, "priority: 5"),
            ("priority", "1", {}, "priority"),
            ("priority", True, {}, "priority"),
            ("type", "wish", {}, "wish"),
            ("type", ["bug"], {}, "type"),
            ("type", "bug", {"reason": "x"}, "reason"),
            ("status", "closed", {"reason": 1}, "reason"),
            ("status", "closed", {"reason": "x" * 50_001}, "longer"),
            ("status", "closed", {"by": "me"}, "Unknown key: by"),
        ],
    )
    def test_values(
        self, shop: _Shop, field: str, value: Any, more: dict[str, Any], text: str
    ) -> None:
        """Unknown fields, wrong values and wrong types."""
        before = shop.content()
        answer = shop.edit(field, value, **more)
        assert answer.status_code == 400
        assert text in (answer.json or {})["error"]
        assert shop.content() == before

    @pytest.mark.parametrize("body", ["", "[]", "{", '"x"'])
    def test_other_bodies(self, shop: _Shop, body: str) -> None:
        """The body is not a JSON object."""
        answer = shop.client.post(
            "/edit/shop?id=shop-aaa1",
            data=body,
            headers=_ORIGIN,
            content_type="application/json",
        )
        assert answer.status_code == 400

    def test_a_form_cannot_be_sent(self, shop: _Shop) -> None:
        """A form is what another website can send without asking first."""
        data = {"field": "priority", "value": "0"}
        url = "/edit/shop?id=shop-aaa1"
        assert shop.client.post(url, data=data, headers=_ORIGIN).status_code == 400

    def test_a_large_body(self, shop: _Shop) -> None:
        """It is refused before it is read."""
        answer = shop.edit("status", "closed", reason="x" * 700_000)
        assert answer.status_code == 413
        assert shop.issue().status == Status.OPEN

    @pytest.mark.parametrize(
        ("short_id", "status"), [("gone", 409), ("none", 404), ("aaa", 404)]
    )
    def test_issues(self, shop: _Shop, short_id: str, status: int) -> None:
        """A deleted one, a missing one, and a part of an ID."""
        before = shop.content()
        answer = shop.edit("priority", 0, short_id=short_id)
        assert answer.status_code == status
        assert f"shop-{short_id}" in (answer.json or {})["error"]
        assert shop.content() == before

    def test_unknown_repo(self, shop: _Shop) -> None:
        """The name is looked up in the list of repos."""
        answer = shop.client.post("/edit/barn?id=barn-1", json={}, headers=_ORIGIN)
        assert answer.status_code == 404

    @pytest.mark.parametrize(
        "headers",
        [
            {},
            {"Origin": "null"},
            {"Origin": "http://evil.example"},
            {"Origin": "http://localhost:8000"},
            {"Origin": "http://localhost.evil.example"},
        ],
    )
    def test_other_websites(self, shop: _Shop, headers: dict[str, str]) -> None:
        """A browser always sends the Origin of the page."""
        before = shop.content()
        assert shop.edit("priority", 0, headers=headers).status_code == 403
        assert shop.content() == before

    def test_dns_rebinding(self, shop: _Shop) -> None:
        """The two headers are the same, and the name is not one of this server."""
        headers = {"Origin": "http://evil.example", "Host": "evil.example"}
        assert shop.edit("priority", 0, headers=headers).status_code == 400
        assert shop.issue().priority == 2

    def test_https_in_front_of_the_server(self, shop: _Shop) -> None:
        """A proxy can add https, so the scheme is not compared."""
        headers = {"Origin": "https://localhost"}
        assert shop.edit("priority", 0, headers=headers).status_code == 200

    @pytest.mark.parametrize("path", ["/", "/i/shop?id=shop-aaa1", "/version"])
    def test_other_addresses(self, shop: _Shop, path: str) -> None:
        """Only one route writes."""
        assert shop.client.post(path, json={}, headers=_ORIGIN).status_code == 405

    def test_damaged_file(self, shop: _Shop) -> None:
        """A write would drop the line that cannot be read."""
        path = shop.stores["shop"] / "issues.jsonl"
        path.write_bytes(shop.content() + b"<<<<<<< HEAD\n")
        before = shop.content()
        answer = shop.edit("priority", 0)
        assert answer.status_code == 409
        assert "dcat doctor" in (answer.json or {})["error"]
        assert shop.content() == before
        assert b"ed-status" not in shop.client.get("/i/shop?id=shop-aaa1").data

    def test_write_hook(self, shop: _Shop) -> None:
        """The hook of the global config decides, and its text is shown."""
        path = get_global_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("pre_write_hook = \"echo 'Not today' >&2; exit 1\"\n")
        before = shop.content()
        answer = shop.edit("priority", 0)
        assert answer.status_code == 409
        assert "Not today" in (answer.json or {})["error"]
        assert shop.content() == before
        path.write_text('pre_write_hook = "cat > /dev/null"\n')
        assert shop.edit("priority", 0).status_code == 200


class TestClients:
    """Who can edit: this machine, and the networks of ``--allow-edit``."""

    @pytest.mark.parametrize(
        ("client", "allowed"),
        [
            ("127.0.0.1", True),
            ("::1", True),
            ("100.66.1.2", True),
            ("::ffff:100.66.1.2", True),
            ("192.168.1.9", False),
            ("::ffff:192.168.1.9", False),
            ("fd7a::1", False),
        ],
    )
    def test_routes_and_pages(self, shop: _Shop, client: str, allowed: bool) -> None:
        """A page without the menus is for a client that would be refused."""
        page = shop.client.get(
            "/i/shop?id=shop-aaa1", environ_base={"REMOTE_ADDR": client}
        ).data
        assert (b"ed-status" in page) is allowed
        assert (b"edit.js" in page) is allowed
        answer = shop.edit("priority", 0, client=client)
        assert answer.status_code == (200 if allowed else 403)
        assert shop.issue().priority == (0 if allowed else 2)
        if not allowed:
            assert "--allow-edit" in (answer.json or {})["error"]

    def test_a_header_is_not_the_client(self, shop: _Shop) -> None:
        """Anyone can send these headers."""
        headers = {**_ORIGIN, "X-Forwarded-For": "127.0.0.1", "Forwarded": "for=::1"}
        answer = shop.edit("priority", 0, client="192.168.1.9", headers=headers)
        assert answer.status_code == 403

    def test_networks(self) -> None:
        """IPv4, IPv6 and a single address."""
        networks = resolve_editors(["10.1.2.3/8", " fd7a::/16", "192.168.1.9"])
        for client in ("10.9.9.9", "fd7a::1", "192.168.1.9"):
            assert may_edit(client, networks), client
        for client in ("11.0.0.1", "fd7b::1", "192.168.1.8", "", None, "unknown"):
            assert not may_edit(client, networks), client

    @pytest.mark.parametrize("text", ["", "laptop", "10.0.0.0/33", "10.0.0"])
    def test_not_a_network(self, text: str) -> None:
        """The message names the option."""
        with pytest.raises(ConfigError, match="--allow-edit"):
            resolve_editors([text])

    def test_file(self, tmp_path: Path) -> None:
        """The option is used in place of the file."""
        path = tmp_path / "dogcatweb.toml"
        path.write_text('allow_edit = ["10.0.0.0/8"]\n')
        config = load_config(path)
        assert config.warnings == ()
        assert may_edit("10.1.1.1", resolve_editors(None, config.allow_edit))
        chosen = resolve_editors(["fd7a::/16"], config.allow_edit)
        assert not may_edit("10.1.1.1", chosen)
        assert WebConfig().allow_edit == ()
        path.write_text('allow_edit = "10.0.0.0/8"\n')
        with pytest.raises(ConfigError, match="allow_edit is not a list"):
            load_config(path)


class TestMenus:
    """What the menus have."""

    def test_an_unknown_value_is_the_last_choice(self, tmp_path: Path) -> None:
        """A newer dcat wrote it. It stays until something else is chosen."""
        store = StoreFile(tmp_path / "shop", "shop")
        store.add("aaa1", "Sell apples")
        store.records[0] |= {"status": "paused", "issue_type": "wish"}
        app = create_app(Stores([("shop", store.save())]))
        html = app.test_client().get("/i/shop?id=shop-aaa1").get_data(as_text=True)
        assert 'value="paused" aria-pressed="true">paused<' in html
        assert 'value="wish" aria-pressed="true">wish<' in html

    def test_a_deleted_issue_has_none(self, shop: _Shop) -> None:
        """It cannot be changed."""
        page = shop.client.get("/i/shop?id=shop-gone").data
        assert b"Buy a tractor" in page
        assert b"ed-status" not in page
