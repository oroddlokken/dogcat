"""``dcat web --reload``: restart the server when its code changes.

The parent process listens on the port, watches the code and runs the server in a child
process, which inherits the socket. When the child cannot start, the parent answers on
the same socket with the traceback until a change makes the child start.

The parent has to survive every error in the code that is being developed, so at module
scope this file imports only the standard library, ``dogcat.web.address`` and
``dogcat.web.config``. ``just web``
runs it with ``python -m dogcat.web.reloader``, which does not import ``dogcat.cli`` in
the parent.
"""

from __future__ import annotations

import argparse
import contextlib
import html
import os
import queue
import signal
import socket
import subprocess
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import IO, TYPE_CHECKING, Any

from dogcat.web.address import (
    REFUSED_HOST,
    AddressError,
    bind,
    exposure_warning,
    format_url,
    is_trusted,
    resolve_address,
    trusted_hosts,
)
from dogcat.web.config import EXCLUDE_NEEDS_DEPTH, ConfigError, read_address

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

SOCKET_VARIABLE = "DCAT_WEB_SOCKET"
# Set for a child that starts again, so that it does not repeat the warnings.
RESTART_VARIABLE = "DCAT_WEB_RESTART"
# The child's exit code for an exception in the code. Other codes are the command's own,
# for example 1 when there is no store.
CODE_ERROR = 70
_QUIET_SECONDS = 0.2
_OUTPUT_LINES = 400

_PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>dcat web cannot start</title>
<style>
:root {{ color-scheme: light dark }}
body {{ font: 15px/1.45 system-ui; margin: 24px }}
pre {{ font: 13px/1.5 ui-monospace, Menlo, monospace; white-space: pre-wrap }}
</style>
<h1>dcat web cannot start</h1>
<pre>{text}</pre>
<script>
setInterval(async () => {{
  if (document.hidden) return;
  try {{
    const answer = await fetch("/version", {{ cache: "no-store" }});
    if ((await answer.text()) !== "{version}") location.reload();
  }} catch {{}}
}}, 1000);
</script>
</html>
"""


def inherited_socket() -> socket.socket | None:
    """Return the socket from the parent process, or None without ``--reload``."""
    number = os.environ.get(SOCKET_VARIABLE)
    return socket.socket(fileno=int(number)) if number else None


def run_child(start: Callable[[], object]) -> None:
    """Run the server in the child process, and exit when the parent is gone.

    ``start`` also imports the code, so that a SyntaxError is caught here.
    """
    threading.Thread(target=_exit_with_parent, daemon=True).start()
    try:
        start()
    except KeyboardInterrupt:
        sys.exit(0)
    except Exception:
        traceback.print_exc()
        sys.stderr.flush()
        sys.exit(CODE_ERROR)


def _exit_with_parent() -> None:
    # The parent never writes to this pipe. Reading ends when the parent has exited,
    # also when it was killed.
    with contextlib.suppress(OSError):
        while os.read(0, 1024):
            pass
    os._exit(0)


class _ErrorServer:
    """Answers on the socket with the output of a child that did not start."""

    def __init__(self, sock: socket.socket, hosts: Sequence[str] | None, text: str):
        version = f"broken-{time.time_ns()}"
        page = _PAGE.format(text=html.escape(text), version=version).encode()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if not is_trusted(self.headers.get("Host", ""), hosts):
                    self.send_error(400, explain=REFUSED_HOST)
                    return
                is_version = self.path.partition("?")[0] == "/version"
                body = version.encode() if is_version else page
                kind = "text/plain" if is_version else "text/html"
                self.send_response(200 if is_version else 500)
                self.send_header("Content-Type", f"{kind}; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                pass

        class Server(ThreadingHTTPServer):
            def get_request(self) -> tuple[socket.socket, Any]:
                connection, address = super().get_request()
                # waitress makes the shared socket non-blocking, and on macOS an
                # accepted connection gets that setting too.
                connection.setblocking(True)
                return connection, address

            def handle_error(self, request: Any, client_address: Any) -> None:
                pass

        self._server = Server(("", 0), Handler, bind_and_activate=False)
        self._server.socket.close()
        self._server.socket = sock.dup()
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        )
        self._thread.start()

    def close(self) -> None:
        self._server.shutdown()
        self._thread.join()
        self._server.server_close()


def run_parent(
    command: Sequence[str],
    sock: socket.socket,
    *,
    watch: Path,
    hosts: Sequence[str] | None = None,
) -> int:
    """Run ``command`` again after each change to a Python file below ``watch``.

    Returns the exit code for the parent process: 0 after Ctrl+C, or that of the first
    child when it exits with an error of the command itself.
    """
    # An item is None for a changed file, or the child that exited.
    events: queue.Queue[subprocess.Popen[str] | None] = queue.Queue()
    observer = _watch(watch, lambda: events.put(None))
    sock.set_inheritable(True)
    child: subprocess.Popen[str] | None = None
    errors: _ErrorServer | None = None
    first = True
    warned = False
    try:
        while True:
            output: list[str] = []
            child = _start(command, sock, output, events, restart=warned)
            event = events.get()
            while event is not None and event is not child:
                event = events.get()
            if event is not child:
                warned = True
            else:
                code = child.wait()
                if first and code != CODE_ERROR and code >= 0:
                    return code
                text = "".join(output) or f"The server exited with code {code}."
                errors = _ErrorServer(sock, hosts, text)
                while events.get() is not None:
                    pass
            _wait_until_quiet(events)
            first = False
            if errors:
                errors.close()
                errors = None
            _stop(child)
    except KeyboardInterrupt:
        return 0
    finally:
        if errors:
            errors.close()
        if child:
            _stop(child)
        observer.stop()
        observer.join()


def _watch(folder: Path, changed: Callable[[], None]) -> Any:
    from watchdog.events import FileSystemEvent, FileSystemEventHandler
    from watchdog.observers import Observer

    class Handler(FileSystemEventHandler):
        def on_any_event(self, event: FileSystemEvent) -> None:
            if event.event_type not in {"created", "modified", "moved", "deleted"}:
                return
            paths = (os.fsdecode(event.src_path), os.fsdecode(event.dest_path or ""))
            if any(path.endswith(".py") for path in paths):
                changed()

    observer = Observer()
    observer.schedule(Handler(), str(folder), recursive=True)
    observer.start()
    return observer


def _wait_until_quiet(events: queue.Queue[subprocess.Popen[str] | None]) -> None:
    """Return when no file has changed for a moment, so several changes are one."""
    with contextlib.suppress(queue.Empty):
        while True:
            events.get(timeout=_QUIET_SECONDS)


def _start(
    command: Sequence[str],
    sock: socket.socket,
    output: list[str],
    events: queue.Queue[subprocess.Popen[str] | None],
    *,
    restart: bool,
) -> subprocess.Popen[str]:
    child = subprocess.Popen(  # noqa: S603
        list(command),
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        pass_fds=[sock.fileno()],
        env={
            **os.environ,
            SOCKET_VARIABLE: str(sock.fileno()),
            RESTART_VARIABLE: "1" if restart else "",
            "PYTHONUNBUFFERED": "1",
        },
    )

    def read(stream: IO[str]) -> None:
        for line in stream:
            sys.stderr.write(line)
            sys.stderr.flush()
            output.append(line)
            del output[:-_OUTPUT_LINES]
        child.wait()
        events.put(child)

    assert child.stderr is not None  # noqa: S101
    threading.Thread(target=read, args=(child.stderr,), daemon=True).start()
    return child


def _stop(child: subprocess.Popen[str]) -> None:
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
    if child.stdin:
        with contextlib.suppress(OSError):
            child.stdin.close()


def reload(
    host: str | None,
    port: int | None,
    depth: int | None = None,
    allowed: Sequence[str] = (),
    exclude: Sequence[str] = (),
    agents: str | None = None,
    editors: Sequence[str] = (),
) -> int:
    """Run ``dcat web`` with these options in a child that restarts on changes."""
    try:
        host, port = resolve_address(host, port, *read_address(depth))
        sock = bind(host, port)
    except (AddressError, ConfigError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    signal.signal(signal.SIGTERM, _interrupt)
    if warning := exposure_warning(host):
        print(f"Warning: {warning}", file=sys.stderr)
    print(format_url(host, sock.getsockname()[1]), flush=True)
    # The child has the host of the socket, also when the file has changed since.
    command = [sys.executable, "-m", "dogcat.web.reloader", "--child"]
    command += ["--host", host, "--port", str(port)]
    command += ["--depth", str(depth)] if depth is not None else []
    # With "=", a pattern that starts with a hyphen is not read as an option.
    command += [f"--exclude={pattern}" for pattern in exclude]
    command += [f"--agents={agents}"] if agents is not None else []
    for name in allowed:
        command += ["--allow-host", name]
    for network in editors:
        command += ["--allow-edit", network]
    with sock:
        return run_parent(
            command,
            sock,
            watch=Path(__file__).resolve().parents[1],
            hosts=trusted_hosts(host, allowed),
        )


def _interrupt(*_: object) -> None:
    raise KeyboardInterrupt


def _serve_command(arguments: Sequence[str]) -> None:
    # dogcat.cli logs a warning and drops a command module that cannot be imported. This
    # import raises the error itself.
    from dogcat.cli import _cmd_web, app

    _ = _cmd_web
    app(["web", *arguments])


def main() -> None:
    """Run the parent, or the child when the first argument is ``--child``."""
    arguments = sys.argv[1:]
    if arguments[:1] == ["--child"]:
        run_child(lambda: _serve_command(arguments[1:]))
        return
    parser = argparse.ArgumentParser(prog="just web", allow_abbrev=False)
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    parser.add_argument("--depth", type=int)
    parser.add_argument("--exclude", action="append", default=[])
    parser.add_argument("--allow-host", action="append", default=[])
    parser.add_argument("--allow-edit", action="append", default=[])
    parser.add_argument("--agents")
    parser.add_argument("--reload", action="store_true", help=argparse.SUPPRESS)
    # The parent and the child both run in this folder, so the child does not get it.
    parser.add_argument("-C", "--repo", type=Path)
    chosen = parser.parse_args(arguments)
    if chosen.depth is not None and chosen.depth < 0:
        parser.error("--depth is not 0 or more")
    if chosen.exclude and chosen.depth is None:
        parser.error(EXCLUDE_NEEDS_DEPTH)
    if chosen.repo is not None:
        try:
            os.chdir(chosen.repo.expanduser())
        except OSError as exc:
            print(f"Error: -C {chosen.repo}: {exc.strerror}", file=sys.stderr)
            sys.exit(1)
    sys.exit(
        reload(
            chosen.host,
            chosen.port,
            chosen.depth,
            chosen.allow_host,
            chosen.exclude,
            chosen.agents,
            chosen.allow_edit,
        )
    )


if __name__ == "__main__":
    main()
