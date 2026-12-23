"""The filter field, and the type, priority and label filters of a single repo."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import TYPE_CHECKING, NamedTuple

from dogcat.models import is_manual_issue

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from dogcat.models import Issue

TEXT_KEY = "flt"
_CHOICE_KEYS = ("type", "pri", "label")
_MANY_LABELS = 12


@dataclass(frozen=True)
class Filter:
    """What the address of a list or a board asks for.

    Attributes:
        text: The text in the filter field. The browser hides the rows that do not
            match; the server uses it for the lists that load in batches.
        key: "type", "pri" or "label", the kind of filter of a single repo, or "".
        value: The chosen type, priority or label.
    """

    text: str = ""
    key: str = ""
    value: str = ""

    @property
    def name(self) -> str:
        """The chosen filter as a button names it, "" without one."""
        return f"P{self.value}" if self.key == "pri" else self.value

    @property
    def address(self) -> dict[str, str]:
        """The part of an address that keeps this filter."""
        chosen = {self.key: self.value} if self.key else {}
        return {**chosen, **({TEXT_KEY: self.text} if self.text else {})}

    def chooses(self, issue: Issue) -> bool:
        """Return whether the chosen type, priority or label leaves the issue."""
        if self.key == "type":
            return issue.issue_type.value == self.value
        if self.key == "pri":
            return str(issue.priority) == self.value
        return self.key != "label" or self.value in issue.labels

    def matches(self, texts: Iterable[str]) -> bool:
        """Return whether every word of the text is in one of ``texts``.

        Args:
            texts: The :func:`filter_text` of each issue that a row stands for.
        """
        words = self.text.lower().split()
        if not words:
            return True
        texts = list(texts)
        return all(any(word in text for text in texts) for word in words)


def filter_text(issue: Issue, state: str) -> str:
    """Return what the filter field looks in for an issue, in lower case."""
    parts = [
        issue.full_id,
        issue.title,
        issue.issue_type.value,
        f"p{issue.priority}",
        *issue.labels,
        state.replace("_", " "),
        *(["manual"] if is_manual_issue(issue.metadata) else []),
    ]
    return " ".join(parts).lower()


class FilterLink(NamedTuple):
    """One choice in the left column of a single repo."""

    text: str
    issues: int
    address: dict[str, str]
    chosen: bool


def read_filter(arguments: Mapping[str, str], *, choices: bool) -> Filter:
    """Return the filter in an address; ``choices`` only for a single repo."""
    text = arguments.get(TEXT_KEY, "").strip()
    if choices:
        for key in _CHOICE_KEYS:
            if value := arguments.get(key):
                return Filter(text, key, value)
    return Filter(text)


def filter_links(
    issues: Iterable[Issue], chosen: Filter | None
) -> list[tuple[str, list[FilterLink]]]:
    """Return the sections of the left column, each with a heading and its links.

    Args:
        issues: The open issues, which the counts are of.
        chosen: The filter in use, None on a page that has no filters.
    """
    issues = list(issues)
    types = Counter(issue.issue_type.value for issue in issues)
    priorities = Counter(str(issue.priority) for issue in issues)
    labels = Counter(label for issue in issues for label in issue.labels)
    text = Filter(chosen.text) if chosen else Filter()

    def link(key: str, value: str, count: int) -> FilterLink:
        its = Filter(text.text, key, value)
        return FilterLink(its.name, count, its.address, chosen == its)

    every = FilterLink("All open", len(issues), text.address, chosen == text)
    sections = [
        ("", [every]),
        ("Type", [link("type", *x) for x in types.most_common()]),
        ("Priority", [link("pri", *x) for x in sorted(priorities.items())]),
        ("Label", [link("label", *x) for x in labels.most_common(_MANY_LABELS)]),
    ]
    return [(title, links) for title, links in sections if links]
