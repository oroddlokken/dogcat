"""Text from issues as HTML: Markdown, links on issue IDs, and changed fields.

Only this module marks text from a store as safe HTML, and only after escaping it.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from markdown_it import MarkdownIt
from markupsafe import Markup, escape

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    # Returns the link for an issue ID, or None when the ID gets no link.
    IdLink = Callable[[str], Markup | None]

# The seconds in each unit of time, and its short name.
UNITS = ((86400 * 365, "y"), (86400 * 30, "mo"), (86400, "d"), (3600, "h"), (60, "m"))

# HTML in the text is shown as text, and markdown-it does not make links of
# "javascript:" and similar addresses.
_MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")
_TAG = re.compile(r"(<[^>]+>)")
# Words with a hyphen; the stores decide which of them are IDs.
_MAYBE_ID = re.compile(r"(?<![\w-])\w+(?:-\w+)+(?![\w-])")
_TASK = re.compile(r"(<li>\s*(?:<p>)?)\[([ xX])\] ")
_FIELD_NAMES = {
    "acceptance": "acceptance criteria",
    "closed_reason": "close reason",
    "external_ref": "external reference",
    "issue_type": "type",
    "metadata.manual": "manual",
}
_LONG_FIELDS = {"description", "acceptance", "design", "notes", "closed_reason"}


def render_markdown(text: str, link: IdLink) -> Markup:
    """Return Markdown as HTML, with a link on each known issue ID."""
    html = _MARKDOWN.render(text).replace("<pre>", '<pre tabindex="0">')
    html = _TASK.sub(_checkbox, html)
    return _link_ids(html, link)


def render_line(text: str, link: IdLink) -> Markup:
    """Return plain text as HTML, with a link on each known issue ID."""
    return _link_ids(str(escape(text)), link)


def is_web_address(text: str) -> bool:
    """Return whether the text is one http or https address."""
    return re.fullmatch(r"https?://\S+", text) is not None


def describe_changes(fields: Mapping[str, Mapping[str, Any]]) -> str:
    """Return changed fields in words, for example "priority P1 → P2, labels + ux"."""
    return ", ".join(
        _describe(name, change.get("old"), change.get("new"))
        for name, change in fields.items()
    )


def field_name(field: str) -> str:
    """Return the name of a field as it is written in a page."""
    return _FIELD_NAMES.get(field, field.replace("_", " "))


def time_ago(moment: datetime) -> str:
    """Return how long ago a time was, for example "5mo ago"."""
    seconds = (datetime.now(UTC) - moment.astimezone()).total_seconds()
    found = (f"{int(seconds // n)}{unit} ago" for n, unit in UNITS if seconds >= n)
    return next(found, "just now")


def _checkbox(match: re.Match[str]) -> str:
    checked = "" if match[2] == " " else " checked"
    return f'{match[1]}<input type="checkbox" aria-label="Done"{checked} disabled>'


def _link_ids(html: str, link: IdLink) -> Markup:
    """Put links on IDs, except in tags, in other links and in code blocks."""

    def replace(match: re.Match[str]) -> str:
        return str(link(match[0]) or match[0])

    parts: list[str] = []
    inside = 0
    for part in _TAG.split(html):
        if part.startswith("<"):
            inside += bool(re.match(r"<(a|pre)\b", part))
            inside -= bool(re.match(r"</(a|pre)>", part))
            parts.append(part)
        else:
            parts.append(part if inside else _MAYBE_ID.sub(replace, part))
    return Markup("".join(parts))  # noqa: S704


def _describe(field: str, old: Any, new: Any) -> str:
    name = field_name(field)
    if field in _LONG_FIELDS:
        return f"{'added' if not old else 'changed' if new else 'removed'} {name}"
    if field == "metadata.manual":
        return "manual" if new else "no longer manual"
    if field == "labels":
        return _describe_labels(old or [], new or [])
    if new in (None, ""):
        return f"removed {name} {_value(field, old)}"
    if old in (None, ""):
        return f"{name} {_value(field, new)}"
    return f"{name} {_value(field, old)} → {_value(field, new)}"


def _describe_labels(old: list[str], new: list[str]) -> str:
    changes = [f"+ {label}" for label in new if label not in old]
    changes += [f"− {label}" for label in old if label not in new]  # noqa: RUF001
    return f"labels {', '.join(changes)}" if changes else "changed order of labels"


def _value(field: str, value: Any) -> str:
    if field == "priority":
        return f"P{value}"
    if field == "title":
        return f"“{value}”"
    if field == "status":
        return str(value).replace("_", " ")
    if field == "snoozed_until":
        try:
            return f"{datetime.fromisoformat(str(value)).astimezone():%Y-%m-%d}"
        except ValueError:
            return str(value)
    return str(value)
