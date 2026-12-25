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
_VIEWS = (("board", "Board"), ("graph", "Graph"), ("metrics", "Metrics"))


def add_goto(app: Flask, stores: Stores, tabs: Sequence[tuple[str, str]]) -> None:
    """Add the address that the Cmd+K field asks. ``tabs`` has endpoints and names."""

    @app.get("/go")
    def go() -> list[dict[str, str]]:
        repos = without_hidden(stores, stores.repos())
        query = request.args.get("q", "")
        return find(repos, tabs, query, request.args.get("repo", ""))


def find(
    repos: Iterable[Repo],
    tabs: Sequence[tuple[str, str]],
    query: str,
    current: str = "",
) -> list[dict[str, str]]:
    """Return at most 20 matches: pages, repos and their views, then issues.

    Every word has to match, anywhere and in any order. Matches at the start of a word
    are before others, and then those of the repo with the name ``current``. Open issues
    are before closed ones. Without words, there are only pages and repos.
    """
    words = [re.compile(re.escape(word), re.IGNORECASE) for word in query.split()]
    # An underscore ends a word here, as in the search.
    starts = [
        re.compile(r"(?<![^\W_])" + word.pattern, re.IGNORECASE) for word in words
    ]

    def matches(text: str) -> bool:
        return all(word.search(text) for word in words)

    def starts_word(text: str) -> bool:
        return all(start.search(text) for start in starts)

    def names_view(repo: Repo, view: str) -> bool:
        """Whether one word is in the view and all others are in the repo's name."""
        name = f"{repo.name},"
        return any(
            word.search(view)
            and (len(words) > 1 or repo.name == current)
            and all(x.search(name) for x in words[:n] + words[n + 1 :])
            for n, word in enumerate(words)
        )

    def order(hit: tuple[Repo, Issue]) -> tuple[bool, bool, int, float]:
        issue = hit[1]
        return (
            _is_closed(issue),
            not starts_word(_name(issue)),
            issue.priority,
            -issue.updated_at.timestamp(),
        )

    repos = sorted(repos, key=_last_change, reverse=True)
    # The sorts are stable: equal ones stay in the order of the last change.
    repos.sort(key=lambda repo: (not starts_word(repo.name), repo.name != current))
    ranked = [
        (not starts_word(name), True, _match(name, "page", url_for(endpoint)))
        for endpoint, name in tabs
        if matches(name)
    ]
    for repo in [repo for repo in repos if matches(repo.name)][:_MAX_REPOS]:
        note = "cannot be read" if repo.unreadable else f"{len(repo.open)} open"
        match = _match(repo.name, note, url_for("repo", name=repo.name))
        ranked.append((not starts_word(repo.name), repo.name != current, match))
    views = [
        (
            not starts_word(f"{repo.name}, {view}"),
            repo.name != current,
            _match(f"{repo.name}, {view}", "page", url_for(endpoint, repo=repo.name)),
        )
        for repo in repos
        for endpoint, view in _VIEWS
        if names_view(repo, view)
    ]
    ranked += sorted(views, key=lambda x: x[:2])[:_MAX_REPOS]
    if words:
        ranked.sort(key=lambda x: x[:2])
    found = [match for _, _, match in ranked]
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
