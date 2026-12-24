"""The repos that are hidden in this browser. The cookie has their names."""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import unquote

from flask import request

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dogcat.web.stores import Repo, Stores

# repos.js writes it: the names, percent-encoded, with "|" between them.
HIDDEN_COOKIE = "dcat_hidden"


def without_hidden(stores: Stores, repos: Sequence[Repo]) -> list[Repo]:
    """Return the repos that are not hidden.

    A single repo is never hidden. The cookie can have its name, since the servers on
    every port of this host have the same cookies.
    """
    if stores.single:
        return list(repos)
    names = {unquote(x) for x in request.cookies.get(HIDDEN_COOKIE, "").split("|")}
    return [repo for repo in repos if repo.name not in names]
