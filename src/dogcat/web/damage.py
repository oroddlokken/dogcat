"""What the pages say about a store with lines, or a whole file, that cannot be read."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, NamedTuple

from dogcat.web.address import short_path

if TYPE_CHECKING:
    from collections.abc import Iterable

    from dogcat.web.stores import Repo

_MAX_RANGES = 8
_LINE_LOGGERS = ("dogcat.storage", "dogcat.event_log")


class Damage(NamedTuple):
    """The text on the repo's own list and board: a sentence, and lines below it."""

    text: str
    details: list[str]


def describe_damage(repo: Repo | None) -> Damage | None:
    """Return which lines of a repo's file cannot be read and why, None without any."""
    if repo is None or not repo.damaged:
        return None
    if repo.unreadable:
        text = f"issues.jsonl cannot be read: {repo.unreadable}."
        return Damage(text, [short_path(repo.file)])
    by_reason: dict[str, list[int]] = {}
    for line in repo.bad_lines:
        by_reason.setdefault(line.reason, []).append(line.number)
    return Damage(
        f"{_count_lines(repo)} of issues.jsonl cannot be read.",
        [
            f"{'Line' if len(numbers) == 1 else 'Lines'} {ranges(numbers)}: {reason}"
            for reason, numbers in by_reason.items()
        ],
    )


def damage_summary(repo: Repo) -> str:
    """Return the damage in a few words, for example "3 lines cannot be read"."""
    what = "file" if repo.unreadable else _count_lines(repo)
    return f"{what} cannot be read"


def ranges(numbers: Iterable[int]) -> str:
    """Return line numbers as text, with ranges. More than eight parts are cut."""
    parts: list[list[int]] = []
    for number in numbers:
        if parts and parts[-1][1] == number - 1:
            parts[-1][1] = number
        else:
            parts.append([number, number])
    texts = [str(a) if a == b else f"{a}–{b}" for a, b in parts]  # noqa: RUF001
    if len(texts) > _MAX_RANGES:
        return f"{', '.join(texts[:_MAX_RANGES])} and more"
    if len(texts) < 2:
        return "".join(texts)
    return f"{', '.join(texts[:-1])} and {texts[-1]}"


def stop_line_warnings() -> None:
    """Stop logging each line that cannot be read, for the process of ``dcat web``.

    A store is read again at every change, which would print the same warnings each
    time. The pages show the lines instead.
    """
    for name in _LINE_LOGGERS:
        logging.getLogger(name).addFilter(_is_not_a_line_warning)


def _is_not_a_line_warning(record: logging.LogRecord) -> bool:
    return not str(record.msg).startswith("Skipping malformed")


def _count_lines(repo: Repo) -> str:
    count = len(repo.bad_lines)
    return f"{count} line{'' if count == 1 else 's'}"
