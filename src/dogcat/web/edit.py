"""Change an issue from ``dcat web``.

The only module of the web UI that writes to a store. It reads the store again for each
change and never uses the storage of a snapshot in ``stores.py``. The pages find the
change as they find one by another process: the file is not the same as before.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, NamedTuple, cast
from urllib.parse import urlsplit

from flask import request

from dogcat.agent_links import record_status_by_person
from dogcat.constants import (
    MAX_DESC_LEN,
    MAX_TITLE_LEN,
    PRIORITY_OPTIONS,
    STATUS_OPTIONS,
    TYPE_OPTIONS,
    parse_status_value,
)
from dogcat.models import Status, UpdateRequest, enum_wire_value, strip_control_bytes
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from flask import Flask

    from dogcat.models import Issue
    from dogcat.web.stores import Repo, Stores

# Room for the longest text that is accepted, also when JSON escapes every character.
MAX_REQUEST_BYTES = 12 * MAX_DESC_LEN
_KEYS = {"field", "value", "reason"}


class EditError(Exception):
    """A change that is refused. The message is shown on the page."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


class Option(NamedTuple):
    """One value in the menu of a field. ``small`` is shown after ``text``."""

    value: Any
    text: str
    small: str = ""


def saved_value(issue: Issue, field: str) -> Any:
    """Return the value in the store, also one that a newer dcat has written."""
    if field == "status":
        return enum_wire_value(issue.status, issue.unknown_values, "status")
    if field == "type":
        return enum_wire_value(issue.issue_type, issue.unknown_values, "issue_type")
    return issue.title if field == "title" else issue.priority


def edit_options(issue: Issue, field: str) -> list[Option]:
    """Return the values of a menu, and the saved one last when it is not known."""
    if field == "priority":
        options = [
            Option(value, f"P{value}", label.partition(" - ")[2].lower())
            for label, value in PRIORITY_OPTIONS
        ]
    else:
        known = STATUS_OPTIONS if field == "status" else TYPE_OPTIONS
        options = [Option(value, value.replace("_", " ")) for _, value in known]
    saved = saved_value(issue, field)
    if all(option.value != saved for option in options):
        text = f"P{saved}" if field == "priority" else str(saved)
        options.append(Option(saved, text))
    return options


def add_edit(app: Flask, stores: Stores) -> None:
    """Add the route that changes an issue, and what the templates need for the menus.

    ``app.py`` refuses a request from a client that may not edit before it gets here.
    """
    app.add_template_global(edit_options)
    app.add_template_global(saved_value)

    @app.post("/edit/<path:name>")
    def edit(name: str) -> tuple[dict[str, str], int]:
        try:
            _check_origin()
            repo = stores.get(name)
            if not repo:
                raise EditError(404, f"There is no repo {name}.")
            change_issue(
                repo, request.args.get("id", ""), request.get_json(silent=True)
            )
        except EditError as exc:
            return {"error": str(exc)}, exc.status
        return {}, 200


def _check_origin() -> None:
    """Refuse a request that a page of another website has sent.

    The Host header has been checked already, so the name of this server is known. The
    scheme is not compared: behind a proxy with https the server gets http.
    """
    origin = urlsplit(request.headers.get("Origin", "")).netloc.lower()
    if not origin or origin != request.headers.get("Host", "").lower():
        raise EditError(403, "The request is not from a page of this server.")


def change_issue(repo: Repo, issue_id: str, change: object) -> None:
    """Save one field of an issue, under the identity of the repo's folder.

    Args:
        repo: The repo of the issue.
        issue_id: The full ID.
        change: ``field``, ``value``, and with the status "closed" also ``reason``.

    Raises:
        EditError: When nothing was written.
    """
    field, value, reason = _read(change)
    if repo.damaged:
        raise _damaged(repo)
    try:
        storage = JSONLStorage(str(repo.file))
        if storage._bad_lines:
            raise _damaged(repo)
        # The full ID only: get() also finds an issue by a part of its ID.
        issue = storage.get(issue_id) if issue_id else None
        if not issue or issue.full_id != issue_id:
            raise EditError(404, f"{issue_id or 'The issue'} is not in {repo.name}.")
        if issue.status == Status.TOMBSTONE:
            raise EditError(409, f"{issue_id} is deleted.")
        if saved_value(issue, field) == value:
            return
        by = next(iter(repo.me), None)
        if value == Status.CLOSED.value:
            storage.close(issue_id, reason=reason, closed_by=by)
        else:
            updates = {"issue_type" if field == "type" else field: value}
            storage.update(
                issue_id, UpdateRequest.from_dict({**updates, "updated_by": by})
            )
    except ValueError as exc:
        raise EditError(409, str(exc)) from exc
    except (RuntimeError, OSError) as exc:  # the lock, the write hook or the disk
        raise EditError(503, str(exc)) from exc
    if field == "status":
        record_status_by_person(storage, issue_id, value)


def _damaged(repo: Repo) -> EditError:
    # Any write drops the lines that cannot be read, so it is not done from a page.
    return EditError(
        409,
        f"The file of {repo.name} is damaged, so it cannot be changed here. "
        "Run dcat doctor in the repo.",
    )


def _read_title(value: object) -> str:
    """Return the title as one line. The limits are those of ``dcat edit``."""
    if not isinstance(value, str):
        raise EditError(400, "The title is not a text.")
    # A pasted text can have several lines.
    title = (strip_control_bytes(re.sub(r"[\r\n\t]+", " ", value)) or "").strip()
    if not title:
        raise EditError(400, "The title cannot be empty.")
    if len(title) > MAX_TITLE_LEN:
        text = f"The title is {len(title)} characters; the limit is {MAX_TITLE_LEN}."
        raise EditError(400, text)
    return title


def _read(change: object) -> tuple[str, Any, str | None]:
    """Return the field, its new value and the close reason of a request."""
    if not isinstance(change, dict):
        raise EditError(400, "The request is not a JSON object.")
    values = cast("dict[str, Any]", change)
    if unknown := sorted(values.keys() - _KEYS):
        raise EditError(400, f"Unknown key: {unknown[0]}.")
    field, value, reason = (values.get(x) for x in ("field", "value", "reason"))
    if field == "status" and isinstance(value, str):
        try:
            parse_status_value(value)
        except ValueError as exc:
            raise EditError(400, str(exc)) from exc
    elif field == "priority":
        # A bool is an int, and True == 1.
        if type(value) is not int or value not in [x for _, x in PRIORITY_OPTIONS]:
            raise EditError(400, f"Invalid priority: {value}.")
    elif field == "type":
        if value not in [x for _, x in TYPE_OPTIONS]:
            raise EditError(400, f"Invalid type: {value}.")
    elif field == "title":
        value = _read_title(value)
    else:
        raise EditError(400, f"The field {field} cannot be changed here.")
    if reason is None:
        return field, value, None
    if value != Status.CLOSED.value or not isinstance(reason, str):
        raise EditError(400, "A reason is a text, and only for the status closed.")
    if len(reason) > MAX_DESC_LEN:
        raise EditError(400, f"The reason is longer than {MAX_DESC_LEN} characters.")
    # JSONLStorage.close does not do this.
    return field, value, (strip_control_bytes(reason) or "").strip() or None
