"""What the issue page shows, for ``templates/issue.html``."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, NamedTuple

from flask import url_for
from markupsafe import Markup

from dogcat.web.references import Key, References, says_more
from dogcat.web.text import (
    describe_changes,
    is_web_address,
    render_line,
    render_markdown,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from dogcat.models import Comment, Issue
    from dogcat.web.stores import Change, Repo

_LONG_COMMENT = 700
_MANY_CLOSED = 5


class Linked(NamedTuple):
    """Another issue in the same repo, or only its ID when the repo does not have it."""

    full_id: str
    issue: Issue | None = None
    state: str = ""


class Connected(NamedTuple):
    """An issue that external references lead to, in any of the repos."""

    repo: str
    full_id: str
    title: str
    state: str


class ShownComment(NamedTuple):
    """A comment, folded when it is long and not the newest."""

    comment: Comment
    text: Markup
    folded: bool


class ShownChange(NamedTuple):
    """A line of the history."""

    when: datetime
    text: Markup


@dataclass
class IssueView:
    """The open issue."""

    repo: Repo
    issue: Issue
    state: str
    state_text: str
    manual: bool
    dates: list[tuple[str, datetime]]
    blocked_by: list[Linked] | None
    close_reason: Markup | None
    texts: list[tuple[str, Markup]]
    comments: list[ShownComment]
    history: list[ShownChange]
    parent: Linked | None = None
    open_subtasks: list[Linked] = field(default_factory=list[Linked])
    closed_subtasks: list[Linked] = field(default_factory=list[Linked])
    links: list[tuple[str, list[Linked]]] = field(
        default_factory=list[tuple[str, list[Linked]]]
    )
    reference: Markup | None = None
    connected: list[Connected] = field(default_factory=list[Connected])

    @property
    def fold_subtasks(self) -> bool:
        """Whether the closed subtasks are too many to show at once."""
        return len(self.closed_subtasks) > _MANY_CLOSED

    @property
    def has_side(self) -> bool:
        """Whether the right column has more than the history."""
        return bool(
            self.parent
            or self.open_subtasks
            or self.closed_subtasks
            or self.links
            or self.reference
        )


def build_issue(
    repo: Repo,
    issue: Issue,
    repos: Iterable[Repo],
    states_of: Callable[[Repo], dict[str, str]],
    *,
    newest_first: bool = False,
    references: References | None = None,
) -> IssueView:
    """Collect what the page of an issue shows.

    Args:
        repo: The repo of the issue.
        issue: The issue, which can be a deleted one.
        repos: The repos whose issue IDs become links in the text.
        states_of: Returns the states of a repo's issues.
        newest_first: The order of the comments.
        references: The external references between the repos.
    """
    full_id = issue.full_id
    references = references or References()
    states = states_of(repo)
    state = states[full_id]
    others = [repo, *(other for other in repos if other.name != repo.name)]

    def id_link(name: str) -> Markup | None:
        home = next((other for other in others if name in other.issues), None)
        if home is None or name == full_id:
            return None
        its_state = states_of(home)[name].replace("_", " ")
        return Markup('<a class="{}" href="{}" title="{} ({})">{}</a>').format(
            "ref shut" if its_state == "closed" else "ref",
            url_for("issue", name=home.name, id=name),
            home.issues[name].title,
            its_state,
            name,
        )

    def linked(name: str) -> Linked:
        found = repo.issues.get(name) or repo.deleted.get(name)
        return Linked(name, found, states.get(name, ""))

    def link_all(issues: Iterable[Issue]) -> list[Linked]:
        return [linked(other.full_id) for other in issues]

    blockers = repo.blockers.get(full_id, ()) if state not in _FINISHED else ()
    needs = link_all(repo.depends_on(full_id))
    needed_by = link_all(repo.needed_by(full_id))
    blocks = [x for x in needed_by if full_id in repo.blockers.get(x.full_id, ())]
    duplicates = link_all(repo.duplicates(full_id))
    apart = {issue.duplicate_of, *(x.full_id for x in duplicates)}
    subtasks = link_all(repo.subtasks(full_id))
    sections = [
        (
            "Also depends on" if blockers else "Depends on",
            [x for x in needs if x.full_id not in blockers],
        ),
        ("Blocks", blocks),
        ("Needed by", [x for x in needed_by if x not in blocks]),
        (
            "Related",
            [x for x in link_all(repo.related(full_id)) if x.full_id not in apart],
        ),
        ("Duplicate of", [linked(issue.duplicate_of)] if issue.duplicate_of else []),
        ("Duplicates", duplicates),
    ]
    texts = (
        ("", issue.description),
        ("Acceptance criteria", issue.acceptance),
        ("Design", issue.design),
        ("Notes", issue.notes),
    )
    return IssueView(
        repo=repo,
        issue=issue,
        state=state,
        state_text=_state_text(issue, state),
        manual=is_manual(issue),
        dates=_dates(issue),
        blocked_by=(
            [linked(name) for name in blockers]
            if blockers or state == "blocked"
            else None
        ),
        close_reason=(
            render_markdown(issue.closed_reason, id_link)
            if issue.closed_reason
            else None
        ),
        texts=[(name, render_markdown(text, id_link)) for name, text in texts if text],
        comments=_comments(issue, id_link, newest_first=newest_first),
        history=[
            ShownChange(change.when, render_line(_change_text(change), id_link))
            for change in repo.history(full_id)
        ],
        parent=linked(issue.parent) if issue.parent else None,
        open_subtasks=[x for x in subtasks if x.state != "closed"],
        closed_subtasks=[x for x in subtasks if x.state == "closed"],
        links=[(name, items) for name, items in sections if items],
        reference=_reference(repo, issue, id_link, references),
        connected=_connected(Key(repo.name, full_id), references, states_of),
    )


_FINISHED = ("closed", "deleted")


def is_manual(issue: Issue) -> bool:
    """Return whether the issue needs a person."""
    return bool(issue.metadata.get("manual") or issue.metadata.get("no_agent"))


def _state_text(issue: Issue, state: str) -> str:
    if state != "snoozed" or issue.snoozed_until is None:
        return state.replace("_", " ")
    until = issue.snoozed_until.astimezone()
    this_year = until.year == datetime.now().astimezone().year
    return f"snoozed until {until.day} {until:%B}{'' if this_year else f' {until:%Y}'}"


def _dates(issue: Issue) -> list[tuple[str, datetime]]:
    """Return when it was created and updated, only one of them for the same day."""
    created = issue.created_at.astimezone()
    updated = issue.updated_at.astimezone()
    dates: list[tuple[str, datetime]] = []
    if created == updated or created.date() != updated.date():
        dates.append(("created", created))
    if created != updated:
        dates.append(("updated", updated))
    return dates


def _comments(
    issue: Issue, link: Callable[[str], Markup | None], *, newest_first: bool
) -> list[ShownComment]:
    last = len(issue.comments) - 1
    comments = [
        ShownComment(
            comment,
            render_markdown(comment.text, link),
            number != last and len(comment.text) > _LONG_COMMENT,
        )
        for number, comment in enumerate(issue.comments)
    ]
    return comments[::-1] if newest_first else comments


def _change_text(change: Change) -> str:
    created = change.kind == "created"
    text = "created" if created else describe_changes(change.fields) or change.kind
    return f"{change.by}: {text}" if change.by else text


def _connected(
    key: Key, references: References, states_of: Callable[[Repo], dict[str, str]]
) -> list[Connected]:
    """Return the issues that references lead to, with one for each pair.

    When this issue is the one that is shown for a pair, the others are all there.
    """
    chain = references.chain(key)
    if not chain:
        return []
    pairs = references.pairs(states_of)
    shown: dict[Key, None] = {}
    for one in chain:
        same = pairs.get(one, one)
        shown[one if same == key else same] = None
    return [
        Connected(
            one.repo,
            one.full_id,
            references.issue(one).title,
            states_of(references.repos[one.repo])[one.full_id],
        )
        for one in shown
        if one != key
    ]


def _reference(
    repo: Repo,
    issue: Issue,
    link: Callable[[str], Markup | None],
    references: References,
) -> Markup | None:
    """Return the reference as written, when it says more than the known IDs."""
    text = (issue.external_ref or "").strip()
    if not says_more(text, references, repo):
        return None
    if is_web_address(text):
        return Markup('<a class="ref" href="{0}">{0}</a>').format(text)
    return render_line(text, link)
