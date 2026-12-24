"""The filter field, and the type, priority and label filters."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import TYPE_CHECKING, NamedTuple

from dogcat.models import is_manual_issue

if TYPE_CHECKING:
    from collections.abc import Callable, Hashable, Iterable, Mapping

    from dogcat.models import Issue

TEXT_KEY = "flt"
# Not a value of "label", since a label can have any name.
_NO_LABEL_KEY = "nolabel"
_CHOICE_KEYS = ("type", "pri", "label", _NO_LABEL_KEY)
_MANY_LABELS = 12


@dataclass(frozen=True)
class Filter:
    """What the address of a list or a board asks for.

    Attributes:
        text: The text in the filter field. The browser hides the rows that do not
            match; the server uses it for the lists that load in batches.
        key: "type", "pri", "label" or "nolabel", the kind of filter, or "".
        value: The chosen type, priority or label. With "nolabel" it is not used.
    """

    text: str = ""
    key: str = ""
    value: str = ""

    @property
    def name(self) -> str:
        """The chosen filter as a button names it, "" without one."""
        if self.key == _NO_LABEL_KEY:
            return "No label"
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
        if self.key == _NO_LABEL_KEY:
            return not issue.labels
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
    """One filter in the left column."""

    text: str
    issues: int
    address: dict[str, str]
    chosen: bool


def read_filter(arguments: Mapping[str, str], *, choices: bool) -> Filter:
    """Return the filter in an address, without ``choices`` only its text."""
    text = arguments.get(TEXT_KEY, "").strip()
    if choices:
        for key in _CHOICE_KEYS:
            if value := arguments.get(key):
                return Filter(text, key, "1" if key == _NO_LABEL_KEY else value)
    return Filter(text)


def filter_links(
    issues: Iterable[tuple[Hashable, Issue]], chosen: Filter | None
) -> list[tuple[str, list[FilterLink]]]:
    """Return the sections of the left column, each with a heading and its links.

    Args:
        issues: The open issues that are counted, each with the key of its row. Issues
            that are the same work have the same key, and count once for each value.
        chosen: The filter in use, None on a page that has no filters.
    """
    issues = list(issues)

    def count(values: Callable[[Issue], Iterable[str]]) -> Counter[str]:
        # A dict keeps the order, so that equal counts are always sorted the same way.
        found = dict.fromkeys((key, x) for key, issue in issues for x in values(issue))
        return Counter(value for _, value in found)

    types = count(lambda issue: [issue.issue_type.value])
    priorities = count(lambda issue: [str(issue.priority)])
    labels = count(lambda issue: issue.labels)
    unlabelled = count(lambda issue: [] if issue.labels else ["1"])
    rows = len({key for key, _ in issues})
    text = Filter(chosen.text) if chosen else Filter()

    def link(key: str, value: str, count: int) -> FilterLink:
        its = Filter(text.text, key, value)
        return FilterLink(its.name, count, its.address, chosen == its)

    every = FilterLink("All open", rows, text.address, chosen == text)
    sections = [
        ("", [every]),
        ("Type", [link("type", *x) for x in types.most_common()]),
        ("Priority", [link("pri", *x) for x in sorted(priorities.items())]),
        (
            "Label",
            [
                *(link("label", *x) for x in labels.most_common(_MANY_LABELS)),
                *(link(_NO_LABEL_KEY, *x) for x in unlabelled.items()),
            ],
        ),
    ]
    return [(title, links) for title, links in sections if links]
