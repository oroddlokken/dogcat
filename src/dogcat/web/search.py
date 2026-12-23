"""Search in every repo.

Every word has to match, anywhere, in any order and without regard to case. These are
the rules of the filter field too, and are not those of ``dcat search``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from markupsafe import Markup, escape

from dogcat.web.lists import Group, ListRow
from dogcat.web.references import merge_pairs

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Mapping

    from dogcat.models import Issue
    from dogcat.web.references import Key
    from dogcat.web.stores import Repo

SEARCH_BATCH = 50
# What the checkboxes add: the name in the address, the label, and the states.
INCLUDE = {
    "parked": (
        "Deferred, snoozed, draft",
        ("deferred", "parent_deferred", "snoozed", "draft"),
    ),
    "closed": ("Closed", ("closed",)),
    "deleted": ("Deleted", ("deleted",)),
}
_BEFORE_MATCH = 60
_AFTER_MATCH = 90


@dataclass
class SearchGroup(Group):
    """Matches under one heading. ``key`` counts its batches in the address."""

    key: str = "k"


@dataclass
class Results:
    """The answer to a search.

    ``counts`` has the number of matches that each checkbox adds, and ``matches`` is the
    number of all matches, also those that no chosen checkbox adds.
    """

    groups: list[SearchGroup] = field(default_factory=list[SearchGroup])
    counts: dict[str, int] = field(default_factory=dict[str, int])
    matches: int = 0


def read_include(text: str) -> tuple[str, ...]:
    """Return the known names in a value like "parked.closed"."""
    chosen = text.split(".")
    return tuple(name for name in INCLUDE if name in chosen)


def search_issues(
    repos: Iterable[Repo],
    query: str,
    include: Collection[str] = (),
    batches: Mapping[str, int] | None = None,
    pairs: Mapping[Key, Key] | None = None,
) -> Results:
    """Search the issues of every repo.

    Args:
        repos: The repos.
        query: The words.
        include: The keys of INCLUDE whose issues are shown.
        batches: How many batches are shown, by the key of a group.
        pairs: The issues that are the same work, which are one row.
    """
    words = query.split()
    if not words:
        return Results()
    anywhere = [re.compile(re.escape(word), re.IGNORECASE) for word in words]
    # An underscore ends a word here, so "port" is at the start of a word in "web_port".
    starts = [
        re.compile(r"(?<![^\W_])" + re.escape(word), re.IGNORECASE) for word in words
    ]
    rows: list[ListRow] = []
    text_of: dict[int, str] = {}
    for repo in repos:
        states = repo.states()
        for issue in (*repo.issues.values(), *repo.deleted.values()):
            text = " ".join([_name(issue), *_texts(issue)])
            if _all_match(anywhere, text):
                row = ListRow(repo, issue, states[issue.full_id], when=issue.updated_at)
                rows.append(row)
                text_of[id(issue)] = text
    rows.sort(key=lambda row: row.issue.updated_at, reverse=True)
    rows = merge_pairs(rows, pairs or {})
    hits = [(row, text_of[id(row.issue)]) for row in rows]

    hidden = {
        state
        for name, (_, states) in INCLUDE.items()
        if name not in include
        for state in states
    }
    in_title: list[ListRow] = []
    in_text: list[tuple[ListRow, str]] = []
    for row, text in hits:
        if row.state in hidden:
            continue
        if _all_match(anywhere, _name(row.issue)):
            in_title.append(row)
        else:
            in_text.append((row, text))
    # The sort keeps the newest first among equals.
    in_title.sort(key=lambda row: not _all_match(starts, _name(row.issue)))
    in_text.sort(key=lambda hit: not _all_match(starts, hit[1]))

    batches = batches or {}
    groups = [
        _group("In the title", "k", in_title, batches),
        _group("In the text", "kt", [row for row, _ in in_text], batches),
    ]
    for group in groups:
        for row in group.rows:
            row.title = mark(row.issue.title, anywhere)
            if group.key == "kt":
                row.excerpt = _excerpt(row.issue, anywhere)
    return Results(
        groups=[group for group in groups if group.rows],
        counts={
            name: sum(row.state in states for row, _ in hits)
            for name, (_, states) in INCLUDE.items()
        },
        matches=len(hits),
    )


def mark(text: str, patterns: Iterable[re.Pattern[str]]) -> Markup:
    """Return the text as HTML, with each match in a <mark>."""
    spans = sorted(match.span() for x in patterns for match in x.finditer(text))
    parts: list[Markup] = []
    done = 0
    for start, end in spans:
        if start < done:  # two words match the same letters
            continue
        parts += [
            escape(text[done:start]),
            Markup("<mark>{}</mark>").format(text[start:end]),
        ]
        done = end
    return Markup("").join([*parts, escape(text[done:])])


def _group(
    title: str, key: str, rows: list[ListRow], batches: Mapping[str, int]
) -> SearchGroup:
    shown = rows[: SEARCH_BATCH * batches.get(key, 1)]
    more = min(SEARCH_BATCH, len(rows) - len(shown))
    return SearchGroup(title, shown, len(rows), more=more, key=key)


def _name(issue: Issue) -> str:
    return f"{issue.full_id} {issue.title}"


def _texts(issue: Issue) -> list[str]:
    """Return the texts of an issue in the order in which an excerpt is taken."""
    texts = [
        issue.description,
        issue.acceptance,
        issue.design,
        issue.notes,
        issue.closed_reason,
        *(comment.text for comment in issue.comments),
        " ".join(issue.labels),
    ]
    return [text for text in texts if text]


def _all_match(patterns: Iterable[re.Pattern[str]], text: str) -> bool:
    return all(pattern.search(text) for pattern in patterns)


def _excerpt(issue: Issue, patterns: list[re.Pattern[str]]) -> Markup | None:
    """Return the text around the first match, without the signs of Markdown."""
    for text in _texts(issue):
        plain = " ".join(re.sub(r"[`*#|>]+", " ", text).split())
        found = next((m for x in patterns if (m := x.search(plain))), None)
        if found is None:
            continue
        start = max(0, found.start() - _BEFORE_MATCH)
        if start:  # at the start of a word, but not after the match
            space = plain.find(" ", start, found.start())
            start = space + 1 if space >= 0 else found.start()
        end = min(len(plain), found.end() + _AFTER_MATCH)
        return Markup("{}{}{}").format(
            "…" if start else "",
            mark(plain[start:end], patterns),
            "…" if end < len(plain) else "",
        )
    return None
