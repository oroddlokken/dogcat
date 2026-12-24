"""The Flask app of the web UI."""

from __future__ import annotations

import hashlib
import secrets
import traceback
from pathlib import Path
from typing import TYPE_CHECKING

from flask import Flask, Response, abort, make_response, render_template, request

from dogcat.web.address import (
    IDENTITY_APP,
    IDENTITY_PATH,
    REFUSED_HOST,
    is_trusted,
    may_edit,
)
from dogcat.web.edit import MAX_REQUEST_BYTES, add_edit

if TYPE_CHECKING:
    from collections.abc import Sequence

    from werkzeug.exceptions import InternalServerError

    from dogcat.web.address import Network
    from dogcat.web.agents import Agents
    from dogcat.web.stores import Stores

# Issue text is Markdown and can contain a remote image, which the browser would
# fetch when the issue is opened. Only the server's own files are allowed.
_CONTENT_SECURITY_POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
    "font-src 'self'; connect-src 'self'; form-action 'self'; base-uri 'none'; "
    "frame-ancestors 'none'"
)


def create_app(
    stores: Stores,
    *,
    agents: Agents | None = None,
    folder: str = "",
    trusted_hosts: Sequence[str] | None = None,
    editors: Sequence[Network] = (),
    reload: bool = False,
) -> Flask:
    """Return the app that shows the given stores.

    Args:
        stores: The stores to show.
        agents: The running agents to show, or None when that is turned off.
        folder: What another ``dcat web`` names when it finds this one on its port.
        trusted_hosts: The Host headers to answer, or None to answer all.
        editors: The networks whose clients can change issues, besides this machine.
        reload: Development mode: templates are read again when they change, open
            pages show changed code, and errors show the traceback.
    """
    app = Flask(__name__, static_folder=None)  # see add_static_files
    app.config["TEMPLATES_AUTO_RELOAD"] = reload
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    app.context_processor(
        lambda: {
            "reload": reload,
            "can_edit": may_edit(request.remote_addr, editors),
        }
    )
    process = secrets.token_hex(4) if reload else ""

    @app.before_request
    def check_request() -> Response | None:
        if not is_trusted(request.headers.get("Host", ""), trusted_hosts):
            return Response(f"{REFUSED_HOST}\n", 400, mimetype="text/plain")
        if request.method in {"GET", "HEAD"}:
            return None
        if request.endpoint != "edit":
            abort(405)
        if not may_edit(request.remote_addr, editors):
            error = f"{request.remote_addr} may not change issues. See --allow-edit."
            return make_response({"error": error}, 403)
        return None

    @app.after_request
    def add_headers(response: Response) -> Response:
        response.headers["Content-Security-Policy"] = _CONTENT_SECURITY_POLICY
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.errorhandler(500)
    def failed(error: InternalServerError) -> tuple[str, int]:
        original = error.original_exception
        if not reload or original is None:
            return "Internal server error", 500
        text = "".join(traceback.format_exception(original))
        return render_template("traceback.html", text=text), 500

    @app.get(IDENTITY_PATH)
    def identity() -> dict[str, str]:
        return {"app": IDENTITY_APP, "folder": folder}

    def current_version() -> str:
        # live.js uses the part before the first hyphen, and dev.js the others.
        value = stores.version()
        if agents:
            value += agents.version()
        return f"{value}-{process}{_files_version(app)}" if reload else value

    @app.get("/version")
    def version() -> Response:
        return Response(current_version(), mimetype="text/plain")

    from dogcat.web.goto import add_goto
    from dogcat.web.pages import add_pages, tabs_for
    from dogcat.web.static_files import add_static_files

    add_static_files(app, reload=reload)
    add_pages(app, stores, current_version, agents)
    add_edit(app, stores)
    add_goto(app, stores, tabs_for(stores, agents))
    return app


def _files_version(app: Flask) -> str:
    """Return a value each for the scripts, the CSS and the templates.

    A value changes when one of the files does. dev.js shows the last two without a
    reload. The font is among the scripts, since the browser has it cached.
    """
    root = Path(app.root_path)
    static = {path: _changed(path) for path in (root / "static").rglob("*")}
    styles = {path: time for path, time in static.items() if path.suffix == ".css"}
    scripts = {path: time for path, time in static.items() if path not in styles}
    templates = {path: _changed(path) for path in (root / "templates").rglob("*")}
    return "-".join(_short_hash(x) for x in (scripts, styles, templates))


def _short_hash(times: dict[Path, int]) -> str:
    text = "\n".join(f"{path} {time}" for path, time in sorted(times.items()))
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def _changed(path: Path) -> int:
    try:
        return path.stat().st_mtime_ns
    except OSError:  # an editor has just replaced the file
        return 0
