"""Tests for ``dcat web``: the address, the errors and what the server refuses."""

from __future__ import annotations

import queue
import signal
import socket
import subprocess
import sys
import threading
import urllib.request
from contextlib import contextmanager
from typing import TYPE_CHECKING

import pytest
from cli_test_helpers import _create_issue, _init_with_namespace

from dogcat.web.address import (
    AddressError,
    exposure_warning,
    is_trusted,
    resolve_address,
    trusted_hosts,
)
from dogcat.web.app import create_app
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from flask.testing import FlaskClient


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    folder = tmp_path / "shop"
    folder.mkdir()
    _init_with_namespace(folder / ".dogcats", "shop")
    _create_issue(folder / ".dogcats", "Sell <b>apples</b>")
    return folder


@pytest.fixture
def client(repo: Path) -> FlaskClient:
    stores = Stores([("shop", repo / ".dogcats")], single=True)
    return create_app(stores, trusted_hosts=trusted_hosts("127.0.0.1")).test_client()


# A shell starts a background job with SIGINT ignored, and child processes inherit that,
# so a test run in the background would otherwise never stop the server.
_START = """
import signal
signal.signal(signal.SIGINT, signal.default_int_handler)
from dogcat.app import main
main()
"""


def _command(*args: str) -> list[str]:
    return [sys.executable, "-c", _START, "web", *args]


@contextmanager
def _running(folder: Path, *args: str) -> Generator[tuple[str, subprocess.Popen[str]]]:
    """Start ``dcat web`` and give the first line that it prints."""
    process = subprocess.Popen(
        _command(*args),
        cwd=folder,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    lines: queue.Queue[str] = queue.Queue()
    assert process.stdout is not None
    read = process.stdout.readline
    threading.Thread(target=lambda: lines.put(read()), daemon=True).start()
    try:
        yield lines.get(timeout=20).strip(), process
    finally:
        process.kill()
        process.communicate()


def _fails(folder: Path, *args: str) -> str:
    result = subprocess.run(
        _command(*args),
        cwd=folder,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert "Traceback" not in result.stderr
    return result.stderr


class TestCommand:
    """The command in a process of its own."""

    def test_prints_the_address_and_names_its_folder_to_a_second_one(
        self, repo: Path
    ) -> None:
        """The address is all it prints, and a second one names the folder."""
        inside = repo / "src"
        inside.mkdir()
        with _running(inside, "--port", "0") as (address, process):
            assert address.startswith("http://127.0.0.1:")
            with urllib.request.urlopen(address, timeout=10) as answer:  # noqa: S310
                assert b"Sell &lt;b&gt;apples" in answer.read()
            error = _fails(repo, "--port", address.rpartition(":")[2])
            assert error == (
                f"Error: dcat web is already running for {repo}: {address}\n"
            )
            process.send_signal(signal.SIGINT)
            rest, errors = process.communicate(timeout=10)
        assert (rest, errors, process.returncode) == ("", "", 0)

    def test_port_of_another_program(self, repo: Path) -> None:
        """The hint is about --port."""
        with socket.create_server(("127.0.0.1", 0)) as other:
            port = other.getsockname()[1]
            error = _fails(repo, "--port", str(port))
        assert error == f"Error: Port {port} is in use. Use --port to choose another.\n"

    def test_no_store(self, tmp_path: Path) -> None:
        """The error suggests --depth."""
        assert "dcat web --depth 2" in _fails(tmp_path)

    @pytest.mark.parametrize("extra", [(), ("--reload",)])
    def test_exclude_without_depth(self, repo: Path, extra: tuple[str, ...]) -> None:
        """--exclude is never ignored without a message."""
        assert "--exclude needs --depth" in _fails(repo, "--exclude", "x", *extra)

    @pytest.mark.parametrize("extra", [(), ("--reload",)])
    def test_exclude(self, repo: Path, extra: tuple[str, ...]) -> None:
        """An excluded repo is not shown, also in the child process of --reload."""
        for name in ("blog", "-old"):
            _init_with_namespace(repo.parent / name / ".dogcats", "other")
            _create_issue(repo.parent / name / ".dogcats", f"Issue of {name}")
        options = ("--port", "0", "--depth", "1", "--exclude", "blog", "--exclude=-old")
        with _running(repo.parent, *options, *extra) as (address, process):
            with urllib.request.urlopen(address, timeout=20) as answer:  # noqa: S310
                page = answer.read()
            process.terminate()
            process.wait(timeout=10)
        assert b"apples" in page
        assert b"Issue of" not in page


class TestAddress:
    """Which address is used."""

    def test_flag_then_variable_then_default(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Each one is preferred over the next."""
        monkeypatch.delenv("DCAT_WEB_HOST", raising=False)
        monkeypatch.delenv("DCAT_WEB_PORT", raising=False)
        assert resolve_address(None, None) == ("127.0.0.1", 48042)
        monkeypatch.setenv("DCAT_WEB_HOST", "localhost")
        monkeypatch.setenv("DCAT_WEB_PORT", "5001")
        assert resolve_address(None, None) == ("localhost", 5001)
        assert resolve_address("::1", 5002) == ("::1", 5002)

    @pytest.mark.parametrize("value", ["many", "70000"])
    def test_port_variable_that_is_not_a_port(
        self, monkeypatch: pytest.MonkeyPatch, value: str
    ) -> None:
        """The error has the value."""
        monkeypatch.setenv("DCAT_WEB_PORT", value)
        with pytest.raises(AddressError, match=value):
            resolve_address(None, None)

    @pytest.mark.parametrize(
        "host",
        ["0.0.0.0", "0", "0.0", "::", "0:0:0:0:0:0:0:0"],  # noqa: S104
    )
    def test_every_interface_warns_and_checks_names(self, host: str) -> None:
        """A page that uses DNS rebinding has a domain name, never an IP address."""
        warning = exposure_warning(host) or ""
        assert "no login" in warning
        assert "--allow-host" in warning
        hosts = trusted_hosts(host, ["laptop.example"])
        for name in (
            "10.0.0.5",
            "10.0.0.5:48042",
            "[fd7a::1]",
            "[fd7a::1]:48042",
            "localhost:48042",
            "laptop.example",
            "laptop.example:48042",
        ):
            assert is_trusted(name, hosts), name
        for name in ("evil.example", "evil.example:48042", "", "10.0.0.5.evil.example"):
            assert not is_trusted(name, hosts), name

    @pytest.mark.parametrize("host", ["127.0.0.1", "10.0.0.5", "::1", "localhost"])
    def test_one_interface_has_no_warning(self, host: str) -> None:
        """Only the chosen address is listened on."""
        assert exposure_warning(host) is None

    def test_trusted_names(self) -> None:
        """Local names and the chosen host, with any port."""
        hosts = trusted_hosts("10.0.0.5")
        for name in ("localhost", "127.0.0.1:1", "[::1]", "[::1]:48042", "10.0.0.5:1"):
            assert is_trusted(name, hosts), name
        for name in ("evil.example", "evil.example:48042", "", "localhost.evil:1"):
            assert not is_trusted(name, hosts), name


class TestApp:
    """What the server answers and refuses."""

    def test_foreign_host_is_refused(self, client: FlaskClient) -> None:
        """After DNS rebinding, a request has the name of the other website."""
        for path in ("/", "/version", "/identity"):
            answer = client.get(path, headers={"Host": "evil.example"})
            assert answer.status_code == 400
            assert b"--allow-host" in answer.data

    @pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
    def test_only_get_and_head(self, client: FlaskClient, method: str) -> None:
        """Nothing can be sent to the server."""
        assert client.open("/", method=method).status_code == 405
        assert client.head("/").status_code == 200

    def test_policy_allows_only_own_files(self, client: FlaskClient) -> None:
        """No other host and no inline code."""
        policy = client.get("/").headers["Content-Security-Policy"]
        assert "default-src 'none'" in policy
        assert "http" not in policy
        assert "unsafe" not in policy

    def test_version_changes_with_the_store(
        self, client: FlaskClient, repo: Path
    ) -> None:
        """Another process writes to the store."""
        before = client.get("/version").data
        assert client.get("/version").data == before
        _create_issue(repo / ".dogcats", "Sell pears")
        assert client.get("/version").data != before
        assert b"Sell pears" in client.get("/").data

    @pytest.mark.parametrize("reload", [False, True])
    def test_traceback_only_with_reload(self, repo: Path, reload: bool) -> None:
        """The text of an exception can be private."""
        app = create_app(Stores([("shop", repo / ".dogcats")]), reload=reload)

        @app.get("/fail")
        def fail() -> str:
            msg = "secret detail"
            raise ValueError(msg)

        answer = app.test_client().get("/fail")
        assert answer.status_code == 500
        assert (b"secret detail" in answer.data) is reload
        assert (b"dev.js" in app.test_client().get("/").data) is reload
        if not reload:
            assert answer.data == b"Internal server error"
