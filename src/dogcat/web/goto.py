"""Cmd+K: finds pages, repos and issues by a part of their name."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from flask import request, url_for

from dogcat.web.hidden import without_hidden

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from flask import Flask

    from dogcat.models import Issue
    from dogcat.web.stores import Repo, Stores

_MAX_MATCHES = 20
_MAX_REPOS = 6


def add_goto(app: Flask, stores: Stores, tabs: Sequence[tuple[str, str]]) -> None:
    """Add the address that the Cmd+K field asks. ``tabs`` has endpoints and names."""

    @app.get("/go")
    def go() -> list[dict[str, str]]:
        repos = without_hidden(stores, stores.repos())
        return find(repos, tabs, request.args.get("q", ""))


def find(
    repos: Iterable[Repo], tabs: Sequence[tuple[str, str]], query: str
) -> list[dict[str, str]]:
    """Return at most 20 matches: pages, repos, then issues.

    Every word has to match, anywhere and in any order. Open issues are before closed
    ones, and matches at the start of a word before others. Without words, there are
    only pages and repos.
    """
    words = [re.compile(re.escape(word), re.IGNORECASE) for word in query.split()]
    # An underscore ends a word here, as in the search.
    starts = [
        re.compile(r"(?<![^\W_])" + word.pattern, re.IGNORECASE) for word in words
    ]

    def matches(text: str) -> bool:
        return all(word.search(text) for word in words)

    def order(hit: tuple[Repo, Issue]) -> tuple[bool, bool, int, float]:
        issue = hit[1]
        name = _name(issue)
        return (
            _is_closed(issue),
            not all(start.search(name) for start in starts),
            issue.priority,
            -issue.updated_at.timestamp(),
        )

    repos = sorted(repos, key=_last_change, reverse=True)
    found = [
        _match(name, "page", url_for(endpoint))
        for endpoint, name in tabs
        if matches(name)
    ]
    named = [repo for repo in repos if matches(repo.name)][:_MAX_REPOS]
    for repo in named:
        note = "cannot be read" if repo.unreadable else f"{len(repo.open)} open"
        found.append(_match(repo.name, note, url_for("repo", name=repo.name)))
    if words:
        hits = [
            (repo, issue)
            for repo in repos
            for issue in repo.issues.values()
            if matches(_name(issue))
        ]
        hits.sort(key=order)
        for repo, issue in hits[: _MAX_MATCHES - len(found)]:
            note = ("closed, " if _is_closed(issue) else "") + issue.full_id
            url = url_for("issue", name=repo.name, id=issue.full_id)
            found.append(_match(issue.title, note, url))
    return found


def _match(text: str, note: str, url: str) -> dict[str, str]:
    return {"text": text, "note": note, "url": url}


def _name(issue: Issue) -> str:
    return f"{issue.full_id} {issue.title}"


def _is_closed(issue: Issue) -> bool:
    return issue.status.value == "closed"


def _last_change(repo: Repo) -> float:
    return repo.changed.timestamp() if repo.changed else 0
