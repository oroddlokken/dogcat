"""The files in ``static/``, which the browser keeps until their content changes.

Their address, ``/static/<version>/ui.js``, has a version made from the content of them
all. It is in the path and not in a query, so that a relative address in a file, such as
``import "./list.js"``, has it too.
"""

from __future__ import annotations

import hashlib
import mimetypes
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

from flask import Response, abort, g

if TYPE_CHECKING:
    from collections.abc import Mapping

    from flask import Flask

_CACHE_FOREVER = "max-age=31536000, immutable"


class _Files(NamedTuple):
    version: str
    content: Mapping[str, bytes]


def content_version(content: Mapping[str, bytes]) -> str:
    """Return a value that changes when a name or the content of a file does."""
    digest = hashlib.sha256()
    for name, data in sorted(content.items()):
        digest.update(f"{name}\0{len(data)}\0".encode())
        digest.update(data)
    return digest.hexdigest()[:12]


def versioned_response(
    data: bytes, mimetype: str, *, asked: str, version: str
) -> Response:
    """Return an answer that the browser keeps if it asked for the right version.

    An open page from before an upgrade asks for the old one. It gets the file as it is
    now, but must not save that under the old address.
    """
    response = Response(data, mimetype=mimetype)
    if asked == version:
        response.headers["Cache-Control"] = _CACHE_FOREVER
    return response


def add_static_files(app: Flask, *, reload: bool) -> None:
    """Add the endpoint ``static``, for ``url_for('static', filename=...)``.

    The files are read once, so that a version always has the same content, also after
    an upgrade of dcat while the server runs. With ``reload`` each request reads them.
    """
    folder = Path(app.root_path) / "static"
    at_start = _read(folder)

    def current() -> _Files:
        # Once per request: with two versions in a page, a module would be loaded twice.
        if "static_files" not in g:
            g.static_files = _read(folder) if reload else at_start
        return g.static_files

    @app.url_defaults
    def add_version(endpoint: str, values: dict[str, Any]) -> None:
        if endpoint == "static":
            values.setdefault("version", current().version)

    @app.get("/static/<version>/<path:filename>")
    def static(version: str, filename: str) -> Response:
        files = current()
        data = files.content.get(filename)
        if data is None:
            abort(404)
        kind = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        return versioned_response(data, kind, asked=version, version=files.version)


def _read(folder: Path) -> _Files:
    content: dict[str, bytes] = {}
    for path in folder.rglob("*"):
        try:
            content[path.relative_to(folder).as_posix()] = path.read_bytes()
        except OSError:  # a folder, or an editor has just replaced the file
            continue
    return _Files(content_version(content), content)
