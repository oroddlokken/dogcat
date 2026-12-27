"""The pages of the web UI.

The pages are rendered inside ``templates/frame.html``, most of them as a list, a board
or a graph with the open issue beside it.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from flask import Response, make_response, render_template, request, url_for
from markupsafe import Markup

from dogcat.web.activity import build_activity
from dogcat.web.board import SORT_ORDERS, build_columns, read_sort
from dogcat.web.damage import damage_summary, describe_damage
from dogcat.web.filters import Filter, filter_links, read_filter
from dogcat.web.flow import build_flow
from dogcat.web.graph import build_graph
from dogcat.web.hidden import without_hidden
from dogcat.web.issue_view import IssueView, build_issue
from dogcat.web.latest import (
    CLOSED_PAGE_BATCH,
    LATEST_BATCH,
    closed_days,
    latest_days,
    ready_groups,
)
from dogcat.web.lists import (
    DEFAULT_GROUPING,
    GROUPINGS,
    Group,
    ListRow,
    group_issues,
)
from dogcat.web.metrics import TIMESPANS, build_metrics, read_timespan
from dogcat.web.open_work import build_open_work
from dogcat.web.overview import build_overview
from dogcat.web.ready_markdown import (
    MARKDOWN_TYPE,
    prefers_markdown,
    ready_markdown,
)
from dogcat.web.references import Key, ReferenceCache
from dogcat.web.search import INCLUDE, read_include, search_issues
from dogcat.web.static_files import content_version, versioned_response
from dogcat.web.text import UNITS, time_ago

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence

    from flask import Flask

    from dogcat.models import Issue
    from dogcat.web.agents import Agent, Agents
    from dogcat.web.stores import Repo, Stores

THEME_COOKIE = "dcat_theme"
ORDER_COOKIE = "dcat_order"
GROUPING_COOKIE = "dcat_list"
INCLUDE_COOKIE = "dcat_inc"
PAIRS_COOKIE = "dcat_pairs"
SORT_COOKIE = "dcat_sort"
SIDE_COOKIE = "dcat_side"
CLOSED_COOKIE = "dcat_closed"
_MAX_BATCHES = 500

_TABS_MANY = (
    ("start", "Board"),
    ("ready", "Ready"),
    ("latest", "Latest"),
    ("closed", "Closed"),
    ("metrics", "Metrics"),
)
_TABS_SINGLE = (
    ("start", "Board"),
    ("issues", "Issues"),
    ("graph", "Graph"),
    ("latest", "Latest"),
    ("closed", "Closed"),
    ("metrics", "Metrics"),
)
_TEXT_ONLY_TABS = ("latest", "closed")
_MIXED_TABS = ("start", "latest", "ready", "closed", "metrics", "search")
# The value of "view" in the address, and the name.
_METRICS_VIEWS = (
    (None, "Overview"),
    ("flow", "Flow"),
    ("activity", "Activity"),
    ("open", "Open work"),
)


def add_pages(
    app: Flask,
    stores: Stores,
    version: Callable[[], str],
    agents: Agents | None = None,
) -> None:
    """Add the pages to the app. ``agents`` is None when they are not shown."""
    app.add_template_filter(ago)
    app.add_template_filter(lasted)
    app.add_template_filter(words)
    app.add_template_filter(damage_summary)
    # The golden angle gives neighbours distant hues.
    hues = {name: f"hue{number}" for number, name in enumerate(stores.names)}
    rules = "".join(
        f".hue{number} {{ --h: {number * 137 % 360}; }}\n"
        for number in range(len(hues))
    ).encode()
    colours_version = content_version({"repos.css": rules})

    references = ReferenceCache()

    def shown_repos(*, history: bool = False) -> list[Repo]:
        """Return the repos that are not hidden in this browser."""
        return without_hidden(stores, stores.repos(history=history))

    def pairs() -> dict[Key, Key]:
        """Return the issues that are one row, none when each has its own."""
        return {} if _two_rows() else same_work()

    def same_work() -> dict[Key, Key]:
        """Return the issues that are the same work, whatever this browser shows."""
        if stores.single:
            return {}
        return references.get(stores.repos()).pairs(_remember_states())

    def counted(
        repos: Sequence[Repo], *, ready: bool = False
    ) -> list[tuple[Key, Issue]]:
        """Return the open issues, or the ready ones, each with the key of its row."""
        same = pairs() if len(repos) > 1 else {}
        found: list[tuple[Key, Issue]] = []
        for repo in repos:
            states = repo.states() if ready else {}
            for issue in repo.open:
                if not ready or states[issue.full_id] == "ready":
                    key = Key(repo.name, issue.full_id)
                    found.append((same.get(key, key), issue))
        return found

    def filter_url(
        tab: str, repo: Repo | None, *, view: str
    ) -> Callable[[Mapping[str, str]], str]:
        """Return a function that gives the address of this page with a filter."""
        place: dict[str, Any] = {}
        if stores.single:
            endpoint = {"board": "start", "graph": "graph"}.get(view, "issues")
        elif repo:
            endpoint = view or "repo"
            place = {"repo" if view else "name": repo.name}
        else:
            endpoint = "ready" if tab == "ready" else "start"

        def with_filter(address: Mapping[str, str]) -> str:
            values: dict[str, Any] = {**place, **address}
            return url_for(endpoint, **values)

        return with_filter

    def agent_groups() -> list[tuple[str, str, list[tuple[Agent, list[ListRow]]]]]:
        """Return the key, the heading, and the agents with their issues, per group."""
        if not agents:
            return []
        rows = started_issues()
        return [
            (key, title, [(agent, list(rows(agent))) for agent in found])
            for key, title, found in agents.grouped()
        ]

    def started_issues() -> Callable[[Agent], Iterator[ListRow]]:
        """Return a function that gives the issues in progress of an agent."""
        repos = {repo.name: repo for repo in stores.repos()}
        states_of = _remember_states()

        def rows(agent: Agent) -> Iterator[ListRow]:
            for name, full_id in agent.links:
                repo = repos.get(name)
                issue = repo.issues.get(full_id) if repo else None
                if repo and issue and states_of(repo)[full_id] == "in_progress":
                    yield ListRow(repo, issue, "in_progress")

        return rows

    def agents_by_issue() -> dict[tuple[str, str], list[tuple[str, Agent]]]:
        """Return the agents of each issue in progress, with the key of their group.

        The key is the name of the repo and the ID.
        """
        if not agents:
            return {}
        rows = started_issues()
        found: dict[tuple[str, str], list[tuple[str, Agent]]] = {}
        for key, _, group in agents.grouped():
            for agent in group:
                for row in rows(agent):
                    place = (row.repo.name, row.issue.full_id)
                    found.setdefault(place, []).append((key, agent))
        return found

    def page(
        template: str, title: str, tab: str, *, repo: Repo | None = None, **values: Any
    ) -> str:
        # Asked for before the stores, so that a change in between is not missed.
        shown = version()
        every = sorted(stores.repos(), key=_last_change, reverse=True)
        repos = without_hidden(stores, every)
        single = repos[0] if stores.single else None
        theme = request.cookies.get(THEME_COOKIE, "")
        view = "board" if "columns" in values else "graph" if "graph" in values else ""
        issue_view: IssueView | None = values.get("view")
        defaults: dict[str, Any] = {
            "title": title,
            "tab": tab,
            "repo": repo,
            "query": "",
            "version": shown,
            "theme": theme if theme in {"light", "dark"} else "",
            "single": single,
            "damaged": [r for r in repos if r.damaged],
            "damage": describe_damage(single if single and single.unreadable else repo),
            "tabs": tabs_for(stores, agents),
            "agent_groups": agent_groups(),
            "agents_by_issue": agents_by_issue(),
            "agent_problems": agents.problems if agents else (),
            "mixed_tabs": _MIXED_TABS,
            "busy": [r for r in repos if r.open],
            "idle": [r for r in repos if not r.open and not r.unreadable],
            # Those with open issues first, as in the left column.
            "choices": sorted(every, key=lambda r: not r.open),
            "hidden": [r for r in every if r not in repos],
            "total": len({key for key, _ in counted(repos)}),
            "hues": hues,
            "colours_version": colours_version,
            "groupings": GROUPINGS,
            "grouping": _grouping(),
            "pairs": "two" if _two_rows() else "one",
            "filter": None,
            "filter_sections": [],
            "filter_url": filter_url(tab, repo, view=view),
            "side": request.cookies.get(SIDE_COOKIE, ""),
            "open_value": _open_value(every, issue_view) if issue_view else "",
        }
        # Latest and Closed have only the text, so no link is marked there.
        chosen = None if tab in _TEXT_ONLY_TABS else values.get("filter")
        only = single or repo
        if (single or chosen) and not (only and only.unreadable):
            shown_issues = counted([only] if only else repos, ready=tab == "ready")
            defaults["filter_sections"] = filter_links(shown_issues, chosen)
        return render_template(template, **{**defaults, **values})

    def view_of(shown: ListRow | None) -> IssueView | None:
        if not shown:
            return None
        # Only the open issue needs events, so those of other repos are not read. This
        # can be a newer snapshot than the one of the list, which has no history then.
        repo = stores.get(shown.repo.name, history=True)
        full_id = shown.issue.full_id
        issue = repo.issues.get(full_id) or repo.deleted.get(full_id) if repo else None
        if not repo or not issue:  # removed from the file since the list was made
            return None
        repos = [repo if x.name == repo.name else x for x in stores.repos()]
        return build_issue(
            repo,
            issue,
            repos,
            _remember_states(),
            newest_first=_newest_first(),
            references=references.get(repos),
        )

    def listing(
        title: str,
        tab: str,
        groups: Sequence[Group],
        *,
        repo: Repo | None = None,
        chosen: ListRow | None = None,
        empty: str = "No issues.",
        query: str = "",
        template: str = "list.html",
        **values: Any,
    ) -> str:
        only = stores.repos()[0] if stores.single else repo
        if only and only.unreadable:
            template = "unreadable.html"
        if empty and not repo and not shown_repos():
            empty = "Every repo is hidden."
        first = next((group.rows[0] for group in groups if group.rows), None)
        shown = chosen or _opened(stores) or first
        return page(
            template,
            shown.issue.title if shown and shown is not first else title,
            tab,
            repo=repo,
            heading=title,
            groups=groups,
            chosen=shown,
            view=view_of(shown),
            newest_first=_newest_first(),
            alone=chosen is not None,
            empty=empty,
            query=query,
            **values,
        )

    def missing(text: str, repo: Repo | None = None) -> tuple[str, int]:
        return page("missing.html", "Not found", "", repo=repo, text=text), 404

    def asked_filter() -> Filter:
        return read_filter(request.args, choices=True)

    def repo_list(repo: Repo, chosen: ListRow | None = None) -> str:
        asked = asked_filter()
        groups = group_issues(repo, _grouping(), _batches(), asked)
        found = "No open issues with this filter." if asked.key else "No open issues."
        return listing(
            repo.name,
            "issues",
            groups,
            repo=repo,
            chosen=chosen,
            empty=found if repo.issues else "No issues.",
            filter=asked,
            no_open=found,
        )

    def board_page(title: str, tab: str, repo: Repo | None = None) -> str:
        shown = _opened(stores)
        sort = read_sort(request.cookies.get(SORT_COOKIE, ""))
        columns = build_columns(
            [repo] if repo else shown_repos(),
            name_epics=repo is not None,
            batches=_batches(),
            chosen=asked_filter(),
            pairs={} if repo else pairs(),
            sort=sort,
        )
        return page(
            "board.html",
            shown.issue.title if shown else title,
            tab,
            repo=repo,
            heading=title,
            columns=columns,
            sort=sort,
            sorts=SORT_ORDERS,
            filter=asked_filter(),
            chosen=shown,
            view=view_of(shown),
            newest_first=_newest_first(),
        )

    def graph_page(title: str, repo: Repo) -> str:
        shown = _opened(stores)
        asked = asked_filter()
        found = "No open issues with this filter." if asked.key else "No open issues."
        return page(
            "graph.html",
            shown.issue.title if shown else title,
            "graph",
            repo=repo,
            heading=title,
            graph=build_graph(repo, asked),
            empty=found if repo.issues else "No issues.",
            filter=asked,
            chosen=shown,
            view=view_of(shown),
            newest_first=_newest_first(),
        )

    @app.get("/repos-<version>.css")
    def colours(version: str) -> Response:
        return versioned_response(
            rules, "text/css", asked=version, version=colours_version
        )

    @app.get("/")
    def start() -> str:
        only = stores.repos()[0] if stores.single else None
        return board_page("Board", "start", only)

    @app.get("/board")
    def board() -> str | tuple[str, int]:
        name = request.args.get("repo", "")
        found = stores.get(name)
        if not name:
            return start()
        if not found:
            return missing(_no_repo(name))
        tab = "start" if stores.single else "board"
        return board_page(f"{name} board", tab, found)

    @app.get("/graph")
    def graph() -> str | tuple[str, int]:
        if stores.single:
            return graph_page("Graph", stores.repos()[0])
        name = request.args.get("repo", "")
        found = stores.get(name)
        if not found:
            return missing(_no_repo(name))
        return graph_page(f"{name} graph", found)

    @app.get("/metrics")
    def metrics() -> str | tuple[str, int]:
        name = "" if stores.single else request.args.get("repo", "")
        found = stores.get(name, history=True) if name else None
        if name and not found:
            return missing(_no_repo(name))
        repos = [found] if found else shown_repos(history=True)
        numbers = build_metrics(repos, {} if found else pairs())
        if not repos:
            empty = "Every repo is hidden."
        elif numbers.timelines or all(repo.unreadable for repo in repos):
            empty = ""
        else:
            empty = "No issues."
        view = request.args.get("view")
        template, build = {
            "flow": ("metrics_flow.html", build_flow),
            "activity": ("metrics_activity.html", build_activity),
            "open": ("metrics_open_work.html", build_open_work),
        }.get(view or "", ("metrics.html", build_overview))
        if template == "metrics.html":
            view = None
        timespan = read_timespan(request.args)
        return page(
            template,
            f"{name} metrics" if found else "Metrics",
            "metrics",
            repo=found,
            shown=build(numbers, repos, request.args) if numbers.timelines else None,
            empty=empty,
            metrics_views=_METRICS_VIEWS,
            metrics_view=view,
            timespan=timespan if view in (None, "flow") else None,
            timespans=TIMESPANS,
            metrics_kept={"view": view, "span": timespan.key},
        )

    @app.get("/r/<path:name>")
    def repo(name: str) -> str | tuple[str, int]:
        found = stores.get(name)
        if not found:
            return missing(_no_repo(name))
        return repo_list(found)

    @app.get("/i/<path:name>")
    def issue(name: str) -> str | tuple[str, int]:
        found = stores.get(name)
        if not found:
            return missing(_no_repo(name))
        full_id = request.args.get("id", "")
        item = found.issues.get(full_id) or found.deleted.get(full_id)
        if not item:
            return missing(f"{full_id} is not in {name}.", found)
        chosen = ListRow(found, item, found.states()[full_id])
        return repo_list(found, chosen)

    @app.get("/latest")
    def latest() -> str:
        asked = read_filter(request.args, choices=False)
        repos = shown_repos(history=True)
        shown = _closed_shown()
        days, left = latest_days(repos, _batches(), pairs(), asked, with_closed=shown)
        any_closed = any(repo.closed for repo in repos)
        return listing(
            "Latest",
            "latest",
            days,
            template="latest.html",
            left=left,
            more=min(left, LATEST_BATCH),
            empty="No open issues." if any_closed and not shown else "No issues.",
            any_closed=any_closed,
            closed_shown=shown,
            filter=asked,
        )

    def ready_page() -> str:
        asked = asked_filter()
        groups = ready_groups(shown_repos(), pairs(), asked)
        found = "No ready issues with this filter." if asked.key else "No ready issues."
        return listing("Ready", "ready", groups, empty=found, filter=asked)

    @app.get("/ready")
    def ready() -> Response:
        markdown = prefers_markdown(request.accept_mimetypes)
        response = ready_text() if markdown else make_response(ready_page())
        response.vary.add("Accept")
        return response

    @app.get("/ready.md")
    def ready_text() -> Response:
        """Return the ready issues of every repo. No cookie changes the answer."""
        asked = asked_filter()
        repos = stores.repos()
        groups = ready_groups(repos, same_work(), asked)
        folders = [(repo, stores.folder(repo.name)) for repo in repos]
        text = ready_markdown(groups, folders, asked)
        return Response(text, mimetype=MARKDOWN_TYPE)

    @app.get("/closed")
    def closed() -> str:
        asked = read_filter(request.args, choices=False)
        days, left = closed_days(shown_repos(), _batches(), pairs(), asked)
        return listing(
            "Closed",
            "closed",
            days,
            template="closed.html",
            left=left,
            more=min(left, CLOSED_PAGE_BATCH),
            empty="No closed issues.",
            filter=asked,
        )

    @app.get("/search")
    def search() -> str:
        query = request.args.get("q", "").strip()
        chosen = request.args.get("inc", request.cookies.get(INCLUDE_COOKIE, ""))
        include = read_include(chosen)
        batches = {"k": _batches(), "kt": _batches("kt")}
        found = search_issues(shown_repos(), query, include, batches, pairs())
        many = len(query.split()) > 1
        start = "No issue contains all of" if many else "No issues contain"
        # The checkboxes leave out the matches that there are.
        end = " with these choices." if found.matches else "."
        return listing(
            "Search",
            "search",
            found.groups,
            template="search.html",
            empty=f"{start} “{query}”{end}" if query else "",
            query=query,
            boxes=[
                (name, text, found.counts[name], name in include)
                for name, (text, _) in INCLUDE.items()
                if query and (found.counts[name] or name in include)
            ],
            closed_count=found.counts.get("closed", 0),
            with_closed=".".join(dict.fromkeys([*include, "closed"])),
        )

    if agents:

        @app.get("/agents")
        def running() -> str:
            shown = _opened(stores)
            rows = [
                row
                for _, _, found in agent_groups()
                for _, started in found
                for row in started
            ]
            chosen = shown or next(iter(rows), None)
            return page(
                "agents.html",
                shown.issue.title if shown else "Agents",
                "running",
                chosen=chosen,
                view=view_of(chosen),
                newest_first=_newest_first(),
            )

    if stores.single:

        @app.get("/issues")
        def issues() -> str:
            return repo_list(stores.repos()[0])

    else:

        @app.get("/repos")
        def repos() -> str:
            return page("repos.html", "Repos", "repos")


def tabs_for(
    stores: Stores, agents: Agents | None = None
) -> tuple[tuple[str, str], ...]:
    """Return the endpoint and the name of each tab."""
    tabs = _TABS_SINGLE if stores.single else _TABS_MANY
    return (*tabs, ("running", "Agents")) if agents else tabs


def _newest_first() -> bool:
    return request.cookies.get(ORDER_COOKIE) == "newest"


def _two_rows() -> bool:
    return request.cookies.get(PAIRS_COOKIE) == "two"


def _closed_shown() -> bool:
    return request.cookies.get(CLOSED_COOKIE) == "show"


def _grouping() -> str:
    how = request.cookies.get(GROUPING_COOKIE, "")
    return how if how in GROUPINGS else DEFAULT_GROUPING


def _batches(key: str = "k") -> int:
    """Return how many batches of a long list the address asks for."""
    value = request.args.get(key, "")
    known = value.isascii() and value.isdigit()
    return max(1, min(int(value[:9]), _MAX_BATCHES)) if known else 1


def _opened(stores: Stores) -> ListRow | None:
    """Return the issue in the address of a list, ``?open=<ID>``.

    ``?open=<repo>/<ID>`` is for an ID that is in several repos. Without the name, the
    first repo with the ID is taken.
    """
    name, _, full_id = request.args.get("open", "").rpartition("/")
    if not full_id:
        return None
    for repo in [stores.get(name)] if name else stores.repos():
        if not repo:
            continue
        issue = repo.issues.get(full_id) or repo.deleted.get(full_id)
        if issue:
            return ListRow(repo, issue, repo.states()[full_id])
    return None


def _open_value(repos: Iterable[Repo], view: IssueView) -> str:
    """Return the value of ``open`` in an address, which :func:`_opened` reads."""
    full_id = view.issue.full_id
    found = [r for r in repos if full_id in r.issues or full_id in r.deleted]
    return f"{view.repo.name}/{full_id}" if len(found) > 1 else full_id


def _remember_states() -> Callable[[Repo], dict[str, str]]:
    """Return a function that asks each repo for its states once, for one request."""
    known: dict[str, dict[str, str]] = {}

    def states_of(repo: Repo) -> dict[str, str]:
        if repo.name not in known:
            known[repo.name] = repo.states()
        return known[repo.name]

    return states_of


def ago(moment: datetime) -> Markup:
    """Return how long ago a time was, with the full time as a tooltip."""
    moment = moment.astimezone()
    return Markup('<time title="{}">{}</time>').format(
        f"{moment:%Y-%m-%d %H:%M}", time_ago(moment)
    )


def lasted(moment: datetime) -> Markup:
    """Return how long something has lasted, with its start as a tooltip."""
    moment = moment.astimezone()
    seconds = (datetime.now(UTC) - moment).total_seconds()
    text = next((f"{int(seconds // n)}{u}" for n, u in UNITS if seconds >= n), "<1m")
    return Markup('<time title="{}">{}</time>').format(f"{moment:%Y-%m-%d %H:%M}", text)


def words(state: str) -> str:
    """Return a state as it is written in a page, for example "in progress"."""
    return state.replace("_", " ")


def _last_change(repo: Repo) -> float:
    return repo.changed.timestamp() if repo.changed else 0


def _no_repo(name: str) -> str:
    return f"There is no repo called {name} here."
