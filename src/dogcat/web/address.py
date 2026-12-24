"""The address of ``dcat web``: which one to use, and whether it is free.

The parent process of ``--reload`` imports this module and has to keep running while
other modules are broken, so it imports only the standard library.
"""

from __future__ import annotations

import http.client
import json
import os
import socket
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 48042
HOST_VARIABLE = "DCAT_WEB_HOST"
PORT_VARIABLE = "DCAT_WEB_PORT"
IDENTITY_PATH = "/identity"
IDENTITY_APP = "dcat web"

# Addresses for listening on every network interface, each with the address to use for
# such a server from this machine.
_EVERY_INTERFACE = {"0.0.0.0": "127.0.0.1", "::": "::1"}  # noqa: S104


class AddressError(Exception):
    """The chosen address cannot be used. The message is shown to the user."""


def resolve_address(
    host: str | None,
    port: int | None,
    file_host: str | None = None,
    file_port: int | None = None,
) -> tuple[str, int]:
    """Return the host and port: the flags, the variables, the file, the defaults."""
    host = host or os.environ.get(HOST_VARIABLE) or file_host or DEFAULT_HOST
    if port is None:
        value = os.environ.get(PORT_VARIABLE)
        default = DEFAULT_PORT if file_port is None else file_port
        try:
            port = int(value) if value else default
        except ValueError:
            msg = f"{PORT_VARIABLE} is not a number: {value}"
            raise AddressError(msg) from None
    if not 0 <= port <= 65535:
        msg = f"Port {port} is not between 0 and 65535."
        raise AddressError(msg)
    return host.strip("[]"), port


def format_url(host: str, port: int) -> str:
    """Return the address as a URL, with brackets around an IPv6 host."""
    return f"http://{f'[{host}]' if ':' in host else host}:{port}"


def trusted_hosts(host: str, allowed: Sequence[str] = ()) -> list[str] | None:
    """Return the host names a request may have, or None when they are unknown.

    ``allowed`` has the names of ``--allow-host``.

    There is no login, so without this check another website could read the issues
    through DNS rebinding. A server on every interface can be reached by names that
    are not known here, so nothing is checked there.
    """
    if host in _EVERY_INTERFACE:
        return None
    chosen = [_host_name(name) for name in (host, *allowed)]
    return list(
        dict.fromkeys(["localhost", "127.0.0.1", "[::1]", *filter(None, chosen)])
    )


def _host_name(text: str) -> str:
    """Return a name as in a Host header, in lower case and without a port."""
    text = text.strip().lower()
    if text.count(":") > 1 and not text.startswith("["):
        return f"[{text}]"
    name, colon, port = text.rpartition(":")
    return name if colon and port.isdigit() else text


def is_trusted(header: str, hosts: Sequence[str] | None) -> bool:
    """Return whether a request with this Host header is answered.

    Flask's TRUSTED_HOSTS is not used, because it refuses ``[::1]`` with a port.
    """
    if hosts is None:
        return True
    return _host_name(header) in hosts


def exposure_warning(host: str) -> str | None:
    """Return the warning for a host that listens on every interface."""
    if host not in _EVERY_INTERFACE:
        return None
    return (
        f"With {host} the server listens on every network interface, "
        "and there is no login."
    )


def short_path(path: Path) -> str:
    """Return the path with ``~`` in place of the home folder."""
    with suppress(ValueError, RuntimeError):
        return str(Path("~") / path.relative_to(Path.home()))
    return str(path)


def bind(host: str, port: int) -> socket.socket:
    """Return a socket that listens on the address.

    Raises:
        AddressError: When the port is in use or the address cannot be used.
    """
    reachable = _EVERY_INTERFACE.get(host, host)
    # On macOS a bind to 127.0.0.1 succeeds while another program listens on 0.0.0.0
    # with the same port, so ask first whether something answers.
    if port and _answers(reachable, port):
        raise AddressError(_in_use(reachable, port))
    try:
        family, kind, proto, _, address = socket.getaddrinfo(
            host,
            port,
            type=socket.SOCK_STREAM,
            flags=socket.AI_PASSIVE,
        )[0]
        sock = socket.socket(family, kind, proto)
    except OSError as exc:
        msg = f"Cannot listen on {host}: {exc.strerror}"
        raise AddressError(msg) from exc
    try:
        if os.name != "nt":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if host == "::":
            sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        sock.bind(address)
        sock.listen(128)
    except OSError as exc:
        sock.close()
        import errno

        if exc.errno == errno.EADDRINUSE:
            raise AddressError(_in_use(reachable, port)) from exc
        msg = f"Cannot listen on {format_url(host, port)}: {exc.strerror}"
        raise AddressError(msg) from exc
    return sock


def _answers(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def _in_use(host: str, port: int) -> str:
    folder = _running_folder(host, port)
    if folder:
        url = format_url(host, port)
        return f"{IDENTITY_APP} is already running for {folder}: {url}"
    return f"Port {port} is in use. Use --port to choose another."


def _running_folder(host: str, port: int) -> str | None:
    """Return the folder of the ``dcat web`` on the address, or None for others."""
    connection = http.client.HTTPConnection(host, port, timeout=2)
    try:
        connection.request("GET", IDENTITY_PATH)
        answer = json.loads(connection.getresponse().read(10_000))
    except (OSError, http.client.HTTPException, ValueError):
        return None
    finally:
        connection.close()
    if not isinstance(answer, dict) or answer.get("app") != IDENTITY_APP:  # pyright: ignore[reportUnknownMemberType]
        return None
    return str(answer.get("folder"))  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]
