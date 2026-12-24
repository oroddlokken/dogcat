"""The graph of one repo: its open issues, with arrows for their dependencies.

A blocker is to the left of the issues it blocks. An epic is a box around its subtasks,
so an arrow only ever means "blocks". The browser draws the cards in lines and columns
of a fixed size, which ``static/ui.css`` has too, so the arrows are calculated here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, NamedTuple

from dogcat.models import Status
from dogcat.web.filters import Filter
from dogcat.web.lists import ListRow, urgency

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable

    from dogcat.web.stores import Repo

# In pixels, and the same as under "Graph" in ui.css.
CARD_WIDTH = 226
CARD_HEIGHT = 100
COLUMN_GAP = 44
LINE_GAP = 12
PADDING = 16  # on the left and the right of a box
HEAD_HEIGHT = 52  # the epic at the top of a box, with the space below it
APART = 14  # between the lines with arrows and those without
BOX_END = 4
BOX_GAP = 20

_COLUMNS = 4  # at least, for the issues without arrows
_TIP = 7  # the length of an arrowhead
_RADIUS = 6
_COLUMN = CARD_WIDTH + COLUMN_GAP
_LINE = CARD_HEIGHT + LINE_GAP


@dataclass
class Card:
    """An issue in the graph.

    Attributes:
        row: The issue, with its state. ``row.epic`` is the title of its parent when
            that is not the box around it.
        blocks: How many open issues wait for this one, directly or not.
        subtasks: The number of its subtasks at every level, closed ones included.
        closed: How many of the subtasks are closed.
        dimmed: Whether the chosen type, priority or label leaves it out.
        arrows: Whether an arrow is drawn for each of its open blockers.
    """

    row: ListRow
    blocks: int = 0
    subtasks: int = 0
    closed: int = 0
    dimmed: bool = False
    arrows: bool = False

    @property
    def id(self) -> str:
        """The full ID of the issue."""
        return self.row.issue.full_id


@dataclass
class Line:
    """Cards beside each other, with None for an empty place."""

    cards: list[Card | None]
    apart: bool = False


@dataclass
class Box:
    """An epic with its subtasks. ``head`` is None for the issues without an epic."""

    head: Card | None
    lines: list[Line]


class Arrow(NamedTuple):
    """An arrow from a blocker to the issue that it blocks.

    ``path`` is the "d" of an SVG path. ``active`` is False when the blocker is
    deferred, so that the other issue does not wait for it now.
    """

    blocker: str
    blocked: str
    path: str
    active: bool


@dataclass
class Graph:
    """What the page shows. ``loose`` has the issues that nothing is connected to."""

    boxes: list[Box] = field(default_factory=list[Box])
    arrows: list[Arrow] = field(default_factory=list[Arrow])
    loose: list[Card] = field(default_factory=list[Card])
    width: int = 0
    height: int = 0


def build_graph(repo: Repo, chosen: Filter | None = None) -> Graph:
    """Return the graph of a repo, with every open issue on it exactly once.

    Args:
        repo: The repo.
        chosen: The filter in the address. Connected issues that it leaves out are
            dimmed, so that the others keep their places. The rest are not shown.
    """
    return _Builder(repo, chosen or Filter()).build()


class _Builder:
    def __init__(self, repo: Repo, chosen: Filter) -> None:
        self.repo = repo
        self.chosen = chosen
        issues = {issue.full_id: issue for issue in repo.open}
        self.parents = {
            k: i.parent for k, i in issues.items() if i.parent and i.parent in issues
        }
        self.blockers = {
            k: [b.full_id for b in repo.depends_on(k) if b.full_id in issues]
            for k in issues
        }
        self.blocked: dict[str, list[str]] = {k: [] for k in issues}
        for k, found in self.blockers.items():
            for blocker in found:
                self.blocked[blocker].append(k)
        self.tops = {k: self._top(k) for k in issues}
        self.heads = {k for k in self.parents.values() if self.tops[k] == k}
        states = repo.states()
        self.cards = {
            k: Card(
                ListRow(repo, issue, states[k]),
                blocks=self._waiting(k),
                dimmed=not chosen.chooses(issue),
            )
            for k, issue in issues.items()
        }
        for k in set(self.parents.values()):
            subtasks = repo.subtasks(k)
            self.cards[k].subtasks = len(subtasks)
            self.cards[k].closed = sum(x.status == Status.CLOSED for x in subtasks)
        for k, parent in self.parents.items():
            if parent not in self.heads:
                self.cards[k].row.epic = issues[parent].title
        # An epic is a box, and an arrow to a box would cross the cards in it.
        self.before = {
            k: [] if k in self.heads else [b for b in found if b not in self.heads]
            for k, found in self.blockers.items()
        }
        self.columns = self._columns()
        for k, found in self.before.items():
            # A cycle of dependencies has an arrow to the left, which is not drawn.
            drawn = [b for b in found if self.columns[b] < self.columns[k]]
            self.before[k] = drawn
            self.cards[k].arrows = len(drawn) == len(self.blockers[k])
        self.after: dict[str, list[str]] = {k: [] for k in issues}
        for k, found in self.before.items():
            for blocker in found:
                self.after[blocker].append(k)
        self.width = max(_COLUMNS, *(x + 1 for x in self.columns.values()), 0)

    def build(self) -> Graph:
        connected = {
            k
            for k in self.cards
            if k in self.parents
            or k in self.heads
            or k in self.parents.values()
            or self.blockers[k]
            or self.blocked[k]
        }
        graph = Graph(
            loose=[
                card
                for card in self._sorted(self.cards.keys() - connected)
                if not card.dimmed
            ]
        )
        if not connected:
            return graph
        inside: dict[str, set[str]] = {k: set() for k in self.heads}
        others: set[str] = set()
        for k in connected - self.heads:
            inside.get(self.tops[k], others).add(k)
        for head in self._sorted(self.heads):
            graph.boxes.append(Box(head, self._lines(inside[head.id])))
        if others:
            graph.boxes.append(Box(None, self._lines(others)))
        self._draw(graph)
        return graph

    def _top(self, k: str) -> str:
        """Return the parent of the parent and so on. Two branches can make a cycle."""
        seen = {k}
        while (parent := self.parents.get(k)) and parent not in seen:
            seen.add(parent)
            k = parent
        return k

    def _waiting(self, k: str) -> int:
        seen = {k}
        stack = [k]
        while stack:
            for x in self.blocked[stack.pop()]:
                if x not in seen:
                    seen.add(x)
                    stack.append(x)
        return len(seen) - 1

    def _columns(self) -> dict[str, int]:
        """Return the column of each issue: one more than the last of its blockers.

        In a cycle of dependencies, the first issue that is found in it is to the right
        of its blockers.
        """
        columns: dict[str, int] = {}
        started: set[str] = set()
        for start in sorted(self.before):
            stack = [start]
            while stack:
                k = stack[-1]
                started.add(k)
                missing = [x for x in self.before[k] if x not in started]
                if missing:
                    stack.append(missing[0])
                    continue
                stack.pop()
                known = [columns[x] + 1 for x in self.before[k] if x in columns]
                columns.setdefault(k, max(known, default=0))
        return columns

    def _sorted(self, ids: Iterable[str]) -> list[Card]:
        cards = [self.cards[k] for k in ids]
        return sorted(cards, key=lambda card: (urgency(card.row), card.id))

    def _lines(self, ids: Collection[str]) -> list[Line]:
        """Return the lines of a box: first those with arrows, then the others."""
        linked = [
            card.id
            for card in self._sorted(ids)
            if self.before[card.id] or self.after[card.id]
        ]
        lines = self._chains(linked)
        rest = self._sorted(set(ids) - set(linked))
        for start in range(0, len(rest), self.width):
            cards: list[Card | None] = [*rest[start : start + self.width]]
            lines.append(Line(cards, apart=start == 0 and bool(lines)))
        return lines

    def _chains(self, ids: list[str]) -> list[Line]:
        """Put each issue beside its blockers, or on the next line with room."""
        places: dict[tuple[int, int], str] = {}
        line_of: dict[str, int] = {}
        top = 0
        left = sorted(ids, key=lambda k: self.columns[k])
        while left:
            group = self._linked(left[0], left)
            for k in (x for x in left if x in group):
                near = [line_of[x] for x in self.before[k] if x in line_of]
                line = max(top, round(sum(near) / len(near))) if near else top
                while (line, self.columns[k]) in places:
                    line += 1
                places[line, self.columns[k]] = k
                line_of[k] = line
            top = max(line_of[k] for k in group) + 1
            left = [k for k in left if k not in group]
        lines: list[Line] = []
        for line in range(top):
            last = max(column for at, column in places if at == line)
            found = [places.get((line, column)) for column in range(last + 1)]
            lines.append(Line([self.cards[k] if k else None for k in found]))
        return lines

    def _linked(self, start: str, ids: Collection[str]) -> set[str]:
        """Return the issues that arrows connect with one, in either direction."""
        found = {start}
        stack = [start]
        while stack:
            k = stack.pop()
            for x in (*self.before[k], *self.after[k]):
                if x in ids and x not in found:
                    found.add(x)
                    stack.append(x)
        return found

    def _draw(self, graph: Graph) -> None:
        tops: dict[str, int] = {}
        y = 0
        for box in graph.boxes:
            y += HEAD_HEIGHT if box.head else 0
            for line in box.lines:
                y += APART if line.apart else 0
                tops.update({card.id: y for card in line.cards if card})
                y += _LINE
            y += BOX_END + BOX_GAP
        graph.height = y - BOX_GAP
        graph.width = 2 * PADDING + self.width * _COLUMN - COLUMN_GAP
        for k, found in self.before.items():
            active = self.repo.blockers.get(k, ())
            for x in found:
                start = (self.columns[x], tops[x])
                path = _path(start, (self.columns[k], tops[k]))
                graph.arrows.append(Arrow(x, k, path, x in active))


def _path(start: tuple[int, int], end: tuple[int, int]) -> str:
    """Return the path between two cards, given the column and the top of each."""
    x1 = PADDING + start[0] * _COLUMN + CARD_WIDTH
    y1 = start[1] + CARD_HEIGHT // 2
    x2 = PADDING + end[0] * _COLUMN - _TIP
    y2 = end[1] + CARD_HEIGHT // 2
    # Arrows from different lines go down at different places.
    bend = x1 + 12 + start[1] // _LINE % 4 * 5
    points = [(x1, y1), (bend, y1)]
    if end[0] > start[0] + 1:  # between two lines, past the cards on the way
        lane = end[1] - LINE_GAP // 2
        points += [(bend, lane), (x2 - 20, lane), (x2 - 20, y2)]
    elif y1 != y2:
        points.append((bend, y2))
    return _rounded([*points, (x2, y2)])


def _rounded(points: list[tuple[int, int]]) -> str:
    """Return a path of horizontal and vertical lines with round corners."""
    path = f"M{points[0][0]} {points[0][1]}"
    for before, corner, after in zip(points, points[1:], points[2:], strict=False):
        if before[1] == corner[1] == after[1]:
            continue
        x1, y1 = _toward(corner, before)
        x2, y2 = _toward(corner, after)
        path += f"L{x1:g} {y1:g}Q{corner[0]} {corner[1]} {x2:g} {y2:g}"
    return f"{path}L{points[-1][0]} {points[-1][1]}"


def _toward(corner: tuple[int, int], other: tuple[int, int]) -> tuple[float, float]:
    """Return the point where the round part of a corner starts."""
    x, y = other[0] - corner[0], other[1] - corner[1]
    length = abs(x) + abs(y)
    part = min(_RADIUS, length / 2) / length
    return corner[0] + x * part, corner[1] + y * part
