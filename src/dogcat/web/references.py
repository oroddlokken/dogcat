"""Issues in different repos that belong together.

An issue names others in its external reference. Two issues are the same work when one
names only the other, and their titles and states are the same.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, NamedTuple, TypeVar

from dogcat.models import Status

if TYPE_CHECKING:
    from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence

    from dogcat.models import Issue
    from dogcat.web.lists import ListRow
    from dogcat.web.stores import Repo

    RowT = TypeVar("RowT", bound=ListRow)

# Words with a hyphen; the stores decide which of them are IDs.
_MAYBE_ID = re.compile(r"(?<![\w-])\w+(?:-\w+)+(?![\w-])")
_ADDRESS = re.compile(r"\S*://\S*")
_PREFIX = re.compile(r"^\S+: ")


class Key(NamedTuple):
    """An issue in one of the repos. The same ID can be in two of them."""

    repo: str
    full_id: str


@dataclass(frozen=True)
class References:
    """The external references between the issues of some repos.

    Attributes:
        repos: The repos by name, as they were when this was built.
        near: Each issue to those it names and those that name it.
        same_title: Issues whose reference is only the ID of an issue in another repo
            with the same title, to that issue. They are a pair while their states are
            the same.
    """

    repos: Mapping[str, Repo] = field(default_factory=dict[str, "Repo"])
    near: Mapping[Key, Sequence[Key]] = field(
        default_factory=dict[Key, "Sequence[Key]"]
    )
    same_title: Mapping[Key, Key] = field(default_factory=dict[Key, Key])

    def issue(self, key: Key) -> Issue:
        """Return an issue."""
        return self.repos[key.repo].issues[key.full_id]

    def find(self, full_id: str, home: Repo) -> Key | None:
        """Return the issue with an ID, in ``home`` if it is there."""
        return _find(full_id, home, self.repos.values())

    def chain(self, key: Key) -> list[Key]:
        """Return every issue connected with this one, nearest first."""
        found = [key]
        seen = {key}
        for one in found:
            for other in self.near.get(one, ()):
                if other not in seen:
                    seen.add(other)
                    found.append(other)
        return found[1:]

    def pairs(self, states_of: Callable[[Repo], Mapping[str, str]]) -> dict[Key, Key]:
        """Return each issue that is the same work as another, to the one that is shown.

        That one is also in the answer, as itself. It is the issue that is named, or the
        older one when they name each other.

        Args:
            states_of: Returns the states of a repo's issues. It is only called for
                issues with the status open, whose state depends on the clock.
        """

        def state(key: Key) -> str:
            status = self.issue(key).status
            if status != Status.OPEN:
                return status.value
            return states_of(self.repos[key.repo])[key.full_id]

        up = {
            one: other
            for one, other in self.same_title.items()
            if state(one) == state(other)
        }
        found: dict[Key, Key] = {}
        for one in up:
            path = [one]
            while (other := up.get(path[-1])) and other not in path:
                path.append(other)
            shown = path[-1]
            if other:  # a circle
                circle = path[path.index(other) :]
                shown = min(circle, key=lambda key: (self.issue(key).created_at, key))
            found[one] = found[shown] = shown
        return found


class ReferenceCache:
    """Builds the references again only when a store has been read again."""

    def __init__(self) -> None:
        self._built: tuple[Sequence[Repo], References] | None = None

    def get(self, repos: Sequence[Repo]) -> References:
        """Return the references between the repos."""
        built = self._built
        if (
            built
            and len(built[0]) == len(repos)
            and all(old is new for old, new in zip(built[0], repos, strict=True))
        ):
            return built[1]
        references = build_references(repos)
        self._built = (repos, references)
        return references


def build_references(repos: Sequence[Repo]) -> References:
    """Read the external reference of every issue."""
    near: dict[Key, dict[Key, None]] = {}
    same_title: dict[Key, Key] = {}
    for repo in repos:
        for full_id, issue in repo.issues.items():
            text = (issue.external_ref or "").strip()
            if not text:
                continue
            key = Key(repo.name, full_id)
            # An ID in a URL is part of the address of something else.
            for name in _MAYBE_ID.findall(_ADDRESS.sub(" ", text)):
                other = _find(name, repo, repos)
                if other and other != key:
                    near.setdefault(key, {})[other] = None
                    near.setdefault(other, {})[key] = None
            only = _find(text, repo, repos)
            if only and only.repo != repo.name:
                named = next(x for x in repos if x.name == only.repo)
                if _bare(issue) == _bare(named.issues[only.full_id]):
                    same_title[key] = only
    return References(
        {repo.name: repo for repo in repos},
        {key: tuple(others) for key, others in near.items()},
        same_title,
    )


def says_more(text: str, references: References, home: Repo) -> bool:
    """Return whether a reference has more than the IDs of known issues."""

    def without_known(match: re.Match[str]) -> str:
        return "" if references.find(match[0], home) else match[0]

    return re.search(r"\w", _MAYBE_ID.sub(without_known, text)) is not None


def merge_pairs(
    rows: Iterable[RowT],
    pairs: Mapping[Key, Key],
    apart: Callable[[RowT], Hashable] = lambda _: None,
) -> list[RowT]:
    """Return the rows with one for each pair, at the place of the first of them.

    Args:
        rows: The rows, sorted.
        pairs: What :meth:`References.pairs` returned.
        apart: Rows with different answers stay apart, also when they are a pair.
    """
    groups: dict[tuple[Key, Hashable], list[RowT]] = {}
    for row in rows:
        key = Key(row.repo.name, row.issue.full_id)
        groups.setdefault((pairs.get(key, key), apart(row)), []).append(row)
    merged: list[RowT] = []
    for (shown, _), group in groups.items():
        row = next(
            (x for x in group if (x.repo.name, x.issue.full_id) == shown), group[0]
        )
        row.pair = [x for x in group if x is not row]
        merged.append(row)
    return merged


def _find(full_id: str, home: Repo, repos: Iterable[Repo]) -> Key | None:
    if full_id in home.issues:
        return Key(home.name, full_id)
    return next((Key(x.name, full_id) for x in repos if full_id in x.issues), None)


def _bare(issue: Issue) -> str:
    """Return the title without a prefix like "slug: "."""
    return _PREFIX.sub("", issue.title).strip()
