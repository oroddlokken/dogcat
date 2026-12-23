"""Tests for ``dcat web --reload``, with a small app in a temporary folder."""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

pytestmark = pytest.mark.skipif(os.name == "nt", reason="the socket is inherited")

_PARENT = """
import signal, sys
from pathlib import Path
from dogcat.web import reloader
from dogcat.web.address import AddressError, bind, trusted_hosts
folder = Path(sys.argv[1])
signal.signal(signal.SIGINT, signal.default_int_handler)
try:
    sock = bind("127.0.0.1", int(sys.argv[2]))
except AddressError as exc:
    sys.exit(f"Error: {exc}")
print(sock.getsockname()[1], flush=True)
command = [sys.executable, str(folder.parent / "child.py")]
hosts = trusted_hosts("127.0.0.1")
sys.exit(reloader.run_parent(command, sock, watch=folder, hosts=hosts))
"""

_CHILD = """
import os, sys
from pathlib import Path
from dogcat.web import reloader
from dogcat.web.server import serve
here = Path(__file__).parent
sys.path.insert(0, str(here / "code"))
sys.dont_write_bytecode = True
def start():
    with (here / "starts").open("a") as file:
        file.write(f"{os.getpid()}\\n")
    from small import app
    serve(app, reloader.inherited_socket())
reloader.run_child(start)
"""

_APP = """
from flask import Flask, render_template
app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True
@app.get("/")
def start():
    return "one"
@app.get("/page")
def page():
    return render_template("page.html")
"""


class _App:
    """The small app, and the process that runs it."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.code = folder / "code" / "small.py"
        self.template = folder / "code" / "templates" / "page.html"
        self.template.parent.mkdir(parents=True)
        self.code.write_text(_APP)
        self.template.write_text("page")
        (folder / "parent.py").write_text(_PARENT)
        (folder / "child.py").write_text(_CHILD)
        self.port = 0
        self.process: subprocess.Popen[str] | None = None

    def run(self) -> None:
        self.process = subprocess.Popen(
            [
                sys.executable,
                str(self.folder / "parent.py"),
                str(self.folder / "code"),
                "0",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        assert self.process.stdout is not None
        self.port = int(self.process.stdout.readline())

    def get(self, path: str = "/", host: str = "127.0.0.1") -> tuple[int, str]:
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", headers={"Host": host}
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as answer:  # noqa: S310
                return answer.status, answer.read().decode()
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode()
        except OSError as error:
            return 0, str(error)

    def wait(self, done: Callable[[tuple[int, str]], bool]) -> tuple[int, str]:
        end = time.monotonic() + 15
        while not done(answer := self.get()):
            assert time.monotonic() < end, answer
            time.sleep(0.05)
        return answer

    def starts(self) -> list[int]:
        return [int(pid) for pid in (self.folder / "starts").read_text().split()]


@pytest.fixture
def app(tmp_path: Path) -> Iterator[_App]:
    small = _App(tmp_path)
    yield small
    if small.process and small.process.poll() is None:
        small.process.kill()
    if small.process:
        small.process.communicate()


def _is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def _wait_until_gone(pid: int) -> None:
    end = time.monotonic() + 10
    while _is_running(pid):
        assert time.monotonic() < end
        time.sleep(0.05)


def test_change_error_and_fix(app: _App) -> None:
    app.run()
    app.wait(lambda a: a == (200, "one"))

    app.code.write_text(_APP.replace("one", "two"))
    app.wait(lambda a: a == (200, "two"))

    app.code.write_text(_APP + "\ndef broken(<b>\n")
    _, page = app.wait(lambda a: a[0] == 500)
    assert "SyntaxError" in page
    assert "&lt;b&gt;" in page
    assert app.process is not None
    assert app.process.poll() is None
    status, version = app.get("/version")
    assert status == 200
    assert version.startswith("broken-")
    assert app.get(host="evil.example")[0] == 400

    app.code.write_text(_APP.replace("one", "three"))
    app.wait(lambda a: a == (200, "three"))


def test_code_that_is_broken_at_the_start(app: _App) -> None:
    app.code.write_text("import no_such_module")
    app.run()
    _, page = app.wait(lambda a: a[0] == 500)
    assert "no_such_module" in page
    app.code.write_text(_APP)
    app.wait(lambda a: a == (200, "one"))


def test_template_error_is_only_on_its_page(app: _App) -> None:
    app.run()
    app.wait(lambda a: a == (200, "one"))
    app.template.write_text("{% if %}")
    assert app.get("/page")[0] == 500
    assert app.get() == (200, "one")
    app.template.write_text("fixed")
    assert app.get("/page") == (200, "fixed")
    assert len(app.starts()) == 1


def test_several_quick_changes_are_one_restart(app: _App) -> None:
    app.run()
    app.wait(lambda a: a == (200, "one"))
    for number in range(8):
        app.code.write_text(_APP.replace("one", f"text {number}"))
        time.sleep(0.02)
    app.wait(lambda a: a == (200, "text 7"))
    assert len(app.starts()) <= 3  # one, or two when the events arrive late


def test_ctrl_c_leaves_no_process(app: _App) -> None:
    app.run()
    app.wait(lambda a: a == (200, "one"))
    assert app.process is not None
    app.process.send_signal(signal.SIGINT)
    assert app.process.wait(timeout=10) == 0
    _wait_until_gone(app.starts()[0])
    with socket.create_server(("127.0.0.1", app.port)):
        pass


def test_child_exits_when_the_parent_is_killed(app: _App) -> None:
    app.run()
    app.wait(lambda a: a == (200, "one"))
    assert app.process is not None
    app.process.kill()
    _wait_until_gone(app.starts()[0])


def test_used_port_is_an_error(app: _App) -> None:
    with socket.create_server(("127.0.0.1", 0)) as other:
        result = subprocess.run(
            [
                sys.executable,
                str(app.folder / "parent.py"),
                str(app.folder / "code"),
                str(other.getsockname()[1]),
            ],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    assert result.returncode == 1
    assert "is in use" in result.stderr
    assert not (app.folder / "starts").exists()


def test_parent_does_not_import_the_cli() -> None:
    """A broken command module must not stop the parent."""
    probe = (
        "import sys, dogcat.web.reloader; "
        "print([m for m in sys.modules if m.startswith(('dogcat.cli', 'flask'))])"
    )
    result = subprocess.run(
        [sys.executable, "-c", probe], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "[]"


def test_real_command_serves_the_repo(tmp_path: Path) -> None:
    """The module that ``just web`` runs, in a repo without issues."""
    (tmp_path / ".dogcats").mkdir()
    (tmp_path / ".dogcats" / "issues.jsonl").touch()
    process = subprocess.Popen(
        [sys.executable, "-m", "dogcat.web.reloader", "--port", "0"],
        cwd=tmp_path,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert process.stdout is not None
        address = process.stdout.readline().strip()
        with urllib.request.urlopen(address, timeout=20) as answer:  # noqa: S310
            assert b"dev.js" in answer.read()
    finally:
        process.terminate()
        process.wait(timeout=10)
