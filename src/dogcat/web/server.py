"""Run the web UI with waitress."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from waitress.server import create_server

from dogcat.web.damage import stop_line_warnings
from dogcat.web.edit import MAX_REQUEST_BYTES

if TYPE_CHECKING:
    import socket

    from flask import Flask

    from dogcat.web.agents import Agents
    from dogcat.web.stores import Stores


def serve(
    app: Flask,
    sock: socket.socket,
    stores: Stores | None = None,
    agents: Agents | None = None,
) -> None:
    """Answer requests on a listening socket until Ctrl+C.

    Args:
        app: The app.
        sock: The listening socket.
        stores: The stores to read in the background, before a page asks for them.
        agents: The agents to ask for in the background.
    """
    # A short queue is normal when several pages ask at once, so it is not logged.
    logging.getLogger("waitress.queue").setLevel(logging.ERROR)
    stop_line_warnings()
    if stores:
        stores.load_in_background()
    if agents:
        agents.poll_in_background()
    server = create_server(  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        app, sockets=[sock], threads=8, max_request_body_size=MAX_REQUEST_BYTES
    )
    try:
        server.run()  # pyright: ignore[reportUnknownMemberType]
    except KeyboardInterrupt:
        pass
    finally:
        server.close()  # pyright: ignore[reportUnknownMemberType]
