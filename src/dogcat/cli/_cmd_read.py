"""Read/display commands for dogcat CLI."""

from __future__ import annotations

import random
from datetime import timezone
from typing import TYPE_CHECKING, Any

import orjson
import typer

from dogcat.config import load_config
from dogcat.constants import MAX_PREVIEW_CHILDREN, parse_labels

from ._completions import (
    complete_dates,
    complete_issue_ids,
    complete_labels,
    complete_namespaces,
    complete_owners,
    complete_priorities,
    complete_statuses,
    complete_types,
)
from ._formatting import (
    DeferredView,
    format_event,
    format_issue_brief,
    format_issue_full,
    format_issue_table,
    format_issue_tree,
    format_proposal_brief,
    get_event_legend,
    get_legend,
)
from ._helpers import (
    NamespaceFilters,
    _make_alias,
    get_storage,
    load_open_inbox_proposals,
    load_remote_inbox_proposals,
    resolve_limit,
    with_ns_shim,
)
from ._json_state import echo_error, is_json, set_json
from ._list_options import (
    AgentOnlyOpt,
    AllNamespacesOpt,
    DogcatsDirOpt,
    ExcludeTypeFilterOpt,
    HasCommentsOpt,
    IssueTypeFilterOpt,
    JsonOpt,
    ManualFilterOpt,
    NamespaceFilterOpt,
    NoParentOpt,
    OwnerFilterOpt,
    ParentFilterOpt,
    PriorityFilterOpt,
    WithoutCommentsOpt,
)

if TYPE_CHECKING:
    from dogcat.config import DogcatConfig
    from dogcat.event_log import EventRecord
    from dogcat.models import Issue
    from dogcat.storage import JSONLStorage


def _collect_descendants(storage: JSONLStorage, parent_id: str) -> set[str]:
    """Collect all descendant issue IDs of a parent.

    Iterative, and each id is expanded once, so a parent cycle in the store ends the
    walk instead of recursing until Python raises RecursionError. In a cycle every issue
    is both ancestor and descendant of the others; an ancestor never counts as a
    descendant here, so two deferred issues in the same cycle do not hide each other.

    Args:
        storage: The storage instance
        parent_id: The parent issue ID

    Returns:
        Set of all descendant issue full_ids
    """
    descendants: set[str] = set()
    stack = [parent_id]
    while stack:
        try:
            children = storage.get_children(stack.pop())
        except ValueError:
            continue
        for child in children:
            if child.full_id not in descendants:
                descendants.add(child.full_id)
                stack.append(child.full_id)
    if descendants:
        node = storage.get(parent_id)
        seen: set[str] = set()
        while node is not None and node.full_id not in seen:
            seen.add(node.full_id)
            node = storage.get(node.parent) if node.parent else None
        descendants -= seen
    return descendants


def _collapse_deferred_subtrees(
    issues: list[Issue],
    storage: JSONLStorage,
) -> DeferredView:
    """Collapse children of deferred parents and annotate blocked externals.

    Args:
        issues: The list of issues to process
        storage: The storage instance

    Returns:
        A :class:`DeferredView` bundling:
        - filtered: issues with children of deferred parents removed
        - hidden_counts: deferred parent full_id -> count of hidden descendants
        - deferred_blocker_map: issue full_id -> list of deferred blocker IDs
        - preview_children: deferred parent full_id -> list of preview child issues
    """
    from dogcat.models import Status

    visible_ids = {i.full_id for i in issues}

    # Find deferred parents in the visible set
    deferred_parents = {i.full_id for i in issues if i.status == Status.DEFERRED}

    # Collect all descendants of deferred parents
    all_deferred_descendants: set[str] = set()
    # Map: descendant_id -> deferred ancestor id(s)
    descendant_to_deferred: dict[str, set[str]] = {}
    hidden_counts: dict[str, int] = {}

    for dp_id in deferred_parents:
        descendants = _collect_descendants(storage, dp_id)
        visible_descendants = descendants & visible_ids
        if visible_descendants:
            hidden_counts[dp_id] = len(visible_descendants)
            all_deferred_descendants |= visible_descendants
            for desc_id in descendants:
                descendant_to_deferred.setdefault(desc_id, set()).add(dp_id)

    # Build preview child issues for each deferred parent
    preview_children: dict[str, list[Issue]] = {}
    for dp_id in deferred_parents:
        if dp_id not in hidden_counts:
            continue
        try:
            children = storage.get_children(dp_id)
        except ValueError:
            continue
        # Filter to only visible (non-closed/tombstone) direct children
        visible_children = [c for c in children if c.full_id in visible_ids]
        # Sort by priority (highest first = lowest number)
        visible_children.sort(key=lambda i: (i.priority, i.id))
        preview_children[dp_id] = visible_children[:MAX_PREVIEW_CHILDREN]

    # Build deferred blocker map for non-child issues that depend on
    # a deferred issue or a child-of-deferred issue
    deferred_or_descendant_ids = deferred_parents | all_deferred_descendants
    deferred_blocker_map: dict[str, list[str]] = {}

    for issue in issues:
        if issue.full_id in deferred_or_descendant_ids:
            continue
        try:
            deps = storage.get_dependencies(issue.full_id)
        except ValueError:
            continue
        deferred_blockers: list[str] = []
        for dep in deps:
            dep_id = dep.depends_on_id
            if dep_id in deferred_parents:
                deferred_blockers.append(dep_id)
            elif dep_id in descendant_to_deferred:
                # Attribute to the deferred ancestor
                deferred_blockers.extend(descendant_to_deferred[dep_id])
        if deferred_blockers:
            # Deduplicate while preserving order
            seen: set[str] = set()
            unique: list[str] = []
            for b in deferred_blockers:
                if b not in seen:
                    seen.add(b)
                    unique.append(b)
            deferred_blocker_map[issue.full_id] = unique

    # Filter out descendants of deferred parents
    filtered = [i for i in issues if i.full_id not in all_deferred_descendants]

    return DeferredView(
        filtered=filtered,
        hidden_counts=hidden_counts,
        deferred_blocker_map=deferred_blocker_map,
        preview_children=preview_children,
    )


def _is_closed_excluded_by_default(
    *,
    status: str | None,
    closed: bool,
    all_issues: bool,
    closed_after: str | None,
    closed_before: str | None,
) -> bool:
    return (
        not status
        and not closed
        and not all_issues
        and not (closed_after or closed_before)
    )


def _apply_default_visibility(
    issues: list[Issue],
    *,
    status: str | None,
    closed: bool,
    all_issues: bool,
    closed_after: str | None,
    closed_before: str | None,
    include_snoozed: bool,
) -> list[Issue]:
    """Hide closed/tombstoned and snoozed issues unless the user opted in."""
    from dogcat.issue_queries import exclude_closed_and_tombstoned, exclude_snoozed

    if _is_closed_excluded_by_default(
        status=status,
        closed=closed,
        all_issues=all_issues,
        closed_after=closed_after,
        closed_before=closed_before,
    ):
        issues = exclude_closed_and_tombstoned(issues)

    if not include_snoozed and not all_issues:
        issues = exclude_snoozed(issues)
    return issues


def _apply_closed_date_filter(
    issues: list[Issue],
    *,
    closed_after: str | None,
    closed_before: str | None,
) -> list[Issue]:
    """Keep only issues whose closed_at falls inside the [after, before] window.

    Raises typer.Exit(1) via echo_error on a malformed ISO8601 input.
    """
    if not (closed_after or closed_before):
        return issues
    from datetime import datetime as dt

    try:
        after_dt = None
        before_dt = None
        if closed_after:
            after_dt = dt.fromisoformat(closed_after)
            if after_dt.tzinfo is None:
                after_dt = after_dt.replace(tzinfo=timezone.utc)
        if closed_before:
            before_dt = dt.fromisoformat(closed_before)
            if before_dt.tzinfo is None:
                before_dt = before_dt.replace(tzinfo=timezone.utc)
    except ValueError as e:
        echo_error(f"parsing date: {e}")
        raise typer.Exit(1)

    filtered_issues: list[Issue] = []
    for issue in issues:
        if not issue.closed_at:
            continue
        if after_dt is not None and issue.closed_at < after_dt:
            continue
        if before_dt is not None and issue.closed_at > before_dt:
            continue
        filtered_issues.append(issue)
    return filtered_issues


def _reinclude_tree_parents(
    issues: list[Issue],
    storage: JSONLStorage,
) -> list[Issue]:
    """Re-include closed (non-tombstone) parents so the tree stays connected.

    Each pass scans only the parents the previous pass appended: every
    earlier issue's parent is already either visible or in ``checked``, so
    rescanning the whole list per depth level finds nothing new.
    """
    visible_ids = {i.full_id for i in issues}
    checked: set[str] = set()
    frontier: list[Issue] = issues
    while True:
        missing_parent_ids = {
            i.parent
            for i in frontier
            if i.parent and i.parent not in visible_ids and i.parent not in checked
        }
        if not missing_parent_ids:
            break
        appended: list[Issue] = []
        for parent_id in missing_parent_ids:
            checked.add(parent_id)
            parent_issue = storage.get(parent_id)
            if parent_issue and not parent_issue.is_tombstone():
                issues.append(parent_issue)
                visible_ids.add(parent_issue.full_id)
                appended.append(parent_issue)
        frontier = appended
    return issues


def _filter_issues_for_list(
    storage: JSONLStorage,
    *,
    status: str | None,
    priority: int | None,
    issue_type: str | None,
    exclude_types: list[str] | None,
    label: str | None,
    owner: str | None,
    parent: str | None,
    parent_arg: str | None,
    no_parent: bool,
    closed: bool,
    open_issues: bool,
    all_issues: bool,
    closed_after: str | None,
    closed_before: str | None,
    namespace: str | None,
    all_namespaces: bool,
    agent_only: bool,
    manual: bool,
    has_comments: bool,
    without_comments: bool,
    include_snoozed: bool,
    ns_filters: NamespaceFilters | None = None,
) -> list[Issue]:
    """Apply the same filter pipeline `dcat list` uses, sorted by priority then id.

    Shared by `list` and `random` so both commands draw from the same candidate set.
    Pass ``ns_filters`` when the command also filters something else (the inbox) by
    namespace, so the resolution runs once.
    """
    from ._helpers import apply_common_filters

    filters: dict[str, Any] = {}
    if status:
        filters["status"] = status
    elif closed:
        filters["status"] = "closed"
    if priority is not None:
        filters["priority"] = priority
    if issue_type:
        filters["type"] = issue_type
    if label:
        filters["label"] = parse_labels(label)
    if owner:
        filters["owner"] = owner

    issues = storage.list(filters or None)

    parent_filter = parent or parent_arg
    if parent_filter:
        resolved_parent = storage.resolve_id(parent_filter)
        if resolved_parent is None:
            echo_error(f"Issue {parent_filter} not found")
            raise typer.Exit(1)
        child_ids = {c.full_id for c in storage.get_children(resolved_parent)}
        issues = [
            i for i in issues if i.full_id == resolved_parent or i.full_id in child_ids
        ]

    if no_parent:
        issues = [i for i in issues if i.parent is None]

    if ns_filters is None:
        ns_filters = NamespaceFilters(
            str(storage.dogcats_dir), namespace, all_namespaces=all_namespaces
        )
    ns_filter = ns_filters.for_issues()
    if ns_filter is not None:
        issues = [i for i in issues if ns_filter(i.namespace)]

    issues = _apply_default_visibility(
        issues,
        status=status,
        closed=closed,
        all_issues=all_issues,
        closed_after=closed_after,
        closed_before=closed_before,
        include_snoozed=include_snoozed,
    )

    if open_issues:
        issues = [i for i in issues if i.status.value in ("open", "in_progress")]

    issues = apply_common_filters(
        issues,
        exclude_types=exclude_types,
        agent_only=agent_only,
        manual_only=manual,
        has_comments=has_comments,
        without_comments=without_comments,
    )

    issues = _apply_closed_date_filter(
        issues, closed_after=closed_after, closed_before=closed_before
    )

    return sorted(issues, key=lambda i: (i.priority, i.id))


_SHOW_SEPARATOR_WIDTH = 72


def _issue_separator(issue_id: str) -> str:
    """Build the section header rule used between issues in `dcat show`."""
    label = f"  {issue_id}  "
    fill = max(_SHOW_SEPARATOR_WIDTH - len(label), 8)
    left = fill // 2
    right = fill - left
    return ("─" * left) + label + ("─" * right)


class _BlockedMapCache:
    """The blocked-issue map for one command invocation, built on first use.

    :func:`dogcat.deps.get_blocked_issues` materializes every issue in the
    store plus a full dependency map, so calling it per rendered issue makes
    `show-all` O(store x issues). Lazy rather than eager because only issues
    with children need the map, and most rendered issues have none.
    """

    def __init__(self, storage: JSONLStorage) -> None:
        self._storage = storage
        self._map: dict[str, list[str]] | None = None

    def get(self) -> dict[str, list[str]]:
        """Return {issue full_id: blocking issue ids}."""
        if self._map is None:
            from dogcat.deps import get_blocked_issues

            self._map = {
                bi.issue_id: bi.blocking_ids for bi in get_blocked_issues(self._storage)
            }
        return self._map


def _render_issue_show(
    issue: Issue,
    storage: JSONLStorage,
    blocked_map: _BlockedMapCache | None = None,
) -> str:
    """Render an issue exactly like `dcat show` does (text mode).

    Shared so `random` displays its pick the same way. Pass ``blocked_map``
    when rendering several issues so the blocked-issue map is built once for
    the whole command.
    """
    parent_title = None
    if issue.parent:
        parent_issue = storage.get(issue.parent)
        if parent_issue:
            parent_title = parent_issue.title
    output_lines = format_issue_full(issue, parent_title=parent_title).split("\n")

    deps = storage.get_dependencies(issue.full_id)
    if deps:
        output_lines.append("\nDependencies:")
        for dep in deps:
            dep_issue = storage.get(dep.depends_on_id)
            if dep_issue:
                output_lines.append(f"  → {format_issue_brief(dep_issue)}")
            else:
                output_lines.append(f"  → {dep.depends_on_id}")

    dependents = storage.get_dependents(issue.full_id)
    if dependents:
        output_lines.append("\nBlocks:")
        for dep in dependents:
            dep_issue = storage.get(dep.issue_id)
            if dep_issue:
                output_lines.append(f"  ← {format_issue_brief(dep_issue)}")
            else:
                output_lines.append(f"  ← {dep.issue_id}")

    links = storage.get_links(issue.full_id)
    incoming = storage.get_incoming_links(issue.full_id)
    if links or incoming:
        output_lines.append("\nLinks:")
        if links:
            for link in links:
                output_lines.append(f"  → {link.to_id} ({link.link_type})")
        if incoming:
            for link in incoming:
                output_lines.append(f"  ← {link.from_id} ({link.link_type})")

    children = storage.get_children(issue.full_id)
    if children:
        if blocked_map is None:
            blocked_map = _BlockedMapCache(storage)
        blocked_by_map = blocked_map.get()

        output_lines.append("\nChildren:")
        for child in children:
            output_lines.append(
                f"  ↳ {format_issue_brief(child, blocked_by_map=blocked_by_map)}",
            )

    if issue.metadata:
        output_lines.append("\nMetadata:")
        for key, value in issue.metadata.items():
            output_lines.append(f"  {key}: {value}")

    return "\n".join(output_lines)


def _read_events_by_issue(storage: JSONLStorage) -> dict[str, list[EventRecord]]:
    """Read the whole event log once, grouped by issue id, oldest-first.

    One pass for the command rather than one per rendered issue: every
    `EventLog.read` parses all of issues.jsonl, and event lines are half or
    more of a mature store.

    Unlimited on purpose: a single issue's history is short enough that
    truncating it would hide more than it saves.
    """
    from dogcat.event_log import EventLog

    events = EventLog(storage.dogcats_dir).read()
    events.reverse()  # read() returns newest-first
    grouped: dict[str, list[EventRecord]] = {}
    for event in events:
        grouped.setdefault(event.issue_id, []).append(event)
    return grouped


def _render_issue_history(issue: Issue, events: list[EventRecord]) -> str:
    """Render the History section appended by `dcat show --include-history`."""
    if not events:
        return "\nHistory:\n  No events recorded"
    lines = ["\nHistory:"]
    for event in events:
        if not event.title:
            event.title = issue.title
        lines.extend(f"  {line}" for line in format_event(event).split("\n"))
    return "\n".join(lines)


def _render_list_json(issues: list[Issue], final_limit: int | None) -> None:
    """Emit list results as a JSON array of issue dicts (respecting --limit)."""
    from dogcat.models import issue_to_dict

    if final_limit is not None:
        issues = issues[:final_limit]
    output = [issue_to_dict(issue) for issue in issues]
    typer.echo(orjson.dumps(output).decode())


def _render_list_text(
    issues: list[Issue],
    storage: JSONLStorage,
    *,
    expand: bool,
    tree: bool,
    table: bool,
    final_limit: int | None,
    config: DogcatConfig,
) -> None:
    """Emit the human-readable list output (brief/tree/table + legend).

    Handles deferred-subtree collapsing (unless ``expand``), blocked-status
    symbols, and the ``--limit`` slice (applied after collapsing so previews
    count against the limit the same way the pre-extraction code did).
    """
    from dogcat.deps import get_blocked_issues

    # Collapse children of deferred parents (unless --expand)
    if expand:
        deferred_view = DeferredView(filtered=issues)
    else:
        deferred_view = _collapse_deferred_subtrees(issues, storage)
        issues = deferred_view.filtered
    hidden_counts = deferred_view.hidden_counts
    deferred_blocker_map = deferred_view.deferred_blocker_map
    preview_children = deferred_view.preview_children

    if final_limit is not None:
        issues = issues[:final_limit]

    # Get blocked issue IDs to show correct status symbol
    blocked_issues = get_blocked_issues(storage)
    blocked_ids = {bi.issue_id for bi in blocked_issues}
    blocked_by_map = {bi.issue_id: bi.blocking_ids for bi in blocked_issues}

    total_hidden = sum(hidden_counts.values()) - sum(
        len(p) for p in preview_children.values()
    )
    legend_color = not config.disable_legend_colors

    if not issues:
        # "No issues found" could not tell an empty store from one where
        # the filters emptied the view — and three of those filters
        # (closed, snoozed, namespace) are on by default, so the user
        # never typed them. Asking the store distinguishes the two.
        # (dogcat-2kex)
        if not storage.is_empty():
            typer.echo(
                "No issues match these filters. Closed and snoozed issues "
                "are hidden by default — try --all --include-snoozed, or -A "
                "for other namespaces."
            )
        else:
            typer.echo('No issues yet. Create one with: dcat create "Title"')
        return

    typer.echo(f"Issues ({len(issues)}):")
    if tree:
        typer.echo(
            format_issue_tree(
                issues,
                blocked_ids=blocked_ids,
                blocked_by_map=blocked_by_map,
                deferred=deferred_view,
            ),
        )
    elif table:
        typer.echo(
            format_issue_table(
                issues,
                blocked_ids=blocked_ids,
                blocked_by_map=blocked_by_map,
                deferred=deferred_view,
            ),
        )
    else:
        for issue in issues:
            has_previews = issue.full_id in preview_children
            typer.echo(
                format_issue_brief(
                    issue,
                    blocked_ids=blocked_ids,
                    blocked_by_map=blocked_by_map,
                    hidden_descendant_count=(
                        None if has_previews else hidden_counts.get(issue.full_id)
                    ),
                    deferred_blockers=deferred_blocker_map.get(issue.full_id),
                ),
            )
            if has_previews:
                previews = preview_children[issue.full_id]
                for preview in previews:
                    typer.echo(
                        "  "
                        + format_issue_brief(
                            preview,
                            blocked_ids=blocked_ids,
                            blocked_by_map=blocked_by_map,
                        ),
                    )
                total = hidden_counts.get(issue.full_id, 0)
                remaining = total - len(previews)
                if remaining > 0:
                    msg = f"[...and {remaining} more hidden descendants]"
                    typer.echo("  " + typer.style(msg, fg="yellow"))
    typer.echo(get_legend(total_hidden, color=legend_color))


def register(app: typer.Typer) -> None:
    """Register read/display commands."""

    @app.command("list")
    def list_issues(
        parent_arg: str | None = typer.Argument(
            None,
            help="Parent issue ID (same as --parent)",
            autocompletion=complete_issue_ids,
        ),
        status: str | None = typer.Option(
            None,
            "--status",
            "-s",
            help="Filter by status",
            autocompletion=complete_statuses,
        ),
        priority: PriorityFilterOpt = None,
        issue_type: IssueTypeFilterOpt = None,
        exclude_type: ExcludeTypeFilterOpt = [],  # noqa: B006,
        label: str | None = typer.Option(
            None,
            "--label",
            "-l",
            help="Filter by label (comma or space separated)",
            autocompletion=complete_labels,
        ),
        owner: OwnerFilterOpt = None,
        parent: ParentFilterOpt = None,
        no_parent: NoParentOpt = False,
        closed: bool = typer.Option(False, "--closed", help="Show only closed issues"),
        open_issues: bool = typer.Option(
            False,
            "--open",
            help="Show only issues with status open or in_progress",
        ),
        all_issues: bool = typer.Option(
            False,
            "--all",
            help="Include closed, deleted and snoozed issues",
        ),
        closed_after: str | None = typer.Option(
            None,
            "--closed-after",
            help="Issues closed after date (ISO8601)",
            autocompletion=complete_dates,
        ),
        closed_before: str | None = typer.Option(
            None,
            "--closed-before",
            help="Issues closed before date (ISO8601)",
            autocompletion=complete_dates,
        ),
        limit: int | None = typer.Option(
            None, "--limit", help="Show at most N issues (default: all)"
        ),
        namespace: NamespaceFilterOpt = None,
        all_namespaces: AllNamespacesOpt = False,
        agent_only: AgentOnlyOpt = False,
        manual: ManualFilterOpt = False,
        has_comments: HasCommentsOpt = False,
        without_comments: WithoutCommentsOpt = False,
        tree: bool = typer.Option(
            False,
            "--tree",
            help="Display issues as a tree based on parent-child relationships",
        ),
        table: bool = typer.Option(
            False,
            "--table",
            help="Display issues in aligned columns",
        ),
        include_snoozed: bool = typer.Option(
            False,
            "--include-snoozed",
            help="Include snoozed issues in results",
        ),
        expand: bool = typer.Option(
            False,
            "--expand",
            help="Show descendants of deferred parents (hidden by default)",
        ),
        include_inbox: bool = typer.Option(
            False,
            "--include-inbox",
            help="Show pending inbox proposals alongside issues",
        ),
        json_output: JsonOpt = False,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """List issues with optional filters."""
        set_json(json_output)
        try:
            # --tree/--table check stays inline — apply_common_filters does not receive
            # the output format. The agent/manual + comments checks are in
            # apply_common_filters and run there.
            if tree and table:
                echo_error("--tree and --table are mutually exclusive")
                raise typer.Exit(1)
            if has_comments and without_comments:
                echo_error(
                    "--has-comments and --without-comments are mutually exclusive"
                )
                raise typer.Exit(1)

            storage = get_storage(dogcats_dir)
            actual_dogcats_dir = str(storage.dogcats_dir)
            ns_filters = NamespaceFilters(
                actual_dogcats_dir, namespace, all_namespaces=all_namespaces
            )

            issues = _filter_issues_for_list(
                storage,
                status=status,
                priority=priority,
                issue_type=issue_type,
                exclude_types=exclude_type,
                label=label,
                owner=owner,
                parent=parent,
                parent_arg=parent_arg,
                no_parent=no_parent,
                closed=closed,
                open_issues=open_issues,
                all_issues=all_issues,
                closed_after=closed_after,
                closed_before=closed_before,
                namespace=namespace,
                all_namespaces=all_namespaces,
                agent_only=agent_only,
                manual=manual,
                has_comments=has_comments,
                without_comments=without_comments,
                include_snoozed=include_snoozed,
                ns_filters=ns_filters,
            )

            # In tree mode, re-include closed parents of visible children
            # so the hierarchy is preserved (closed parents show with ✓ symbol).
            # Re-sorting belongs here and nowhere else: _filter_issues_for_list
            # already returns priority-then-id order, and re-inclusion is the
            # only step that appends to it.
            if tree and _is_closed_excluded_by_default(
                status=status,
                closed=closed,
                all_issues=all_issues,
                closed_after=closed_after,
                closed_before=closed_before,
            ):
                issues = _reinclude_tree_parents(issues, storage)
                issues.sort(key=lambda i: (i.priority, i.id))

            final_limit = resolve_limit(None, limit)

            if is_json():
                _render_list_json(issues, final_limit)
            else:
                config = load_config(actual_dogcats_dir)
                _render_list_text(
                    issues,
                    storage,
                    expand=expand,
                    tree=tree,
                    table=table,
                    final_limit=final_limit,
                    config=config,
                )
                # Append inbox proposals if requested
                if include_inbox:
                    _show_inbox_proposals(
                        actual_dogcats_dir,
                        namespace,
                        all_namespaces,
                        config=config,
                        ns_filters=ns_filters,
                    )

        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)

    def _show_inbox_proposals(
        dogcats_dir: str,
        namespace: str | None,
        all_namespaces: bool,
        *,
        config: DogcatConfig,
        ns_filters: NamespaceFilters,
    ) -> None:
        """Show open inbox proposals as a section in list output.

        Takes the config and namespace resolution the list command already
        paid for; both loaders would otherwise redo them.
        """
        proposals = load_open_inbox_proposals(
            dogcats_dir,
            namespace,
            all_namespaces=all_namespaces,
            ns_filters=ns_filters,
        )
        if proposals:
            typer.echo(f"\nInbox ({len(proposals)}):")
            for proposal in proposals:
                typer.echo(format_proposal_brief(proposal))

        # Remote inbox proposals
        remote_proposals, remote_path = load_remote_inbox_proposals(
            dogcats_dir,
            namespace,
            all_namespaces=all_namespaces,
            config=config,
            ns_filters=ns_filters,
        )
        if remote_proposals and remote_path:
            typer.echo(f"\nRemote Inbox ({len(remote_proposals)}) [{remote_path}]:")
            for proposal in remote_proposals:
                typer.echo(format_proposal_brief(proposal))

    @app.command()
    @with_ns_shim
    def show(
        issue_ids: list[str] = typer.Argument(  # noqa: B008
            ...,
            help="Issue ID(s) to show",
            autocompletion=complete_issue_ids,
        ),
        include_history: bool = typer.Option(
            False,
            "--include-history",
            help="Append the issue's full history",
        ),
        json_output: JsonOpt = False,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Show details of one or more issues.

        With multiple IDs, each issue's full block is rendered in argument
        order, with a separator line, labeled with the next ID, between them.
        Missing IDs are reported but do not abort the rest of the run.
        In JSON mode, each issue is emitted as one JSONL line.

        With --include-history, every event recorded for the issue is
        appended in chronological order, as `dcat history --issue <id>`
        shows it. In JSON mode the events are under a `history` key.
        """
        set_json(json_output)
        storage = get_storage(dogcats_dir)
        blocked_map = _BlockedMapCache(storage)
        events_by_issue = _read_events_by_issue(storage) if include_history else {}

        has_errors = False
        shown = 0
        for issue_id in issue_ids:
            try:
                issue = storage.get(issue_id)
            except Exception as e:
                echo_error(str(e))
                has_errors = True
                continue

            if issue is None:
                echo_error(f"Issue {issue_id} not found")
                has_errors = True
                continue

            if is_json():
                from dogcat.event_log import _serialize
                from dogcat.models import issue_to_dict

                payload = issue_to_dict(issue)
                if include_history:
                    payload["history"] = [
                        _serialize(e) for e in events_by_issue.get(issue.full_id, [])
                    ]
                typer.echo(orjson.dumps(payload).decode())
            else:
                if shown > 0:
                    typer.echo()
                    typer.echo(_issue_separator(issue.full_id))
                    typer.echo()
                typer.echo(_render_issue_show(issue, storage, blocked_map))
                if include_history:
                    typer.echo(
                        _render_issue_history(
                            issue, events_by_issue.get(issue.full_id, [])
                        )
                    )
            shown += 1

        if include_history and shown and not is_json():
            typer.echo(get_event_legend())

        if has_errors:
            raise typer.Exit(1)

    @app.command("show-all")
    def show_all(
        parent_arg: str | None = typer.Argument(
            None,
            help="Parent issue ID (same as --parent)",
            autocompletion=complete_issue_ids,
        ),
        status: str | None = typer.Option(
            None,
            "--status",
            "-s",
            help="Filter by status",
            autocompletion=complete_statuses,
        ),
        priority: PriorityFilterOpt = None,
        issue_type: IssueTypeFilterOpt = None,
        exclude_type: ExcludeTypeFilterOpt = [],  # noqa: B006,
        label: str | None = typer.Option(
            None,
            "--label",
            "-l",
            help="Filter by label (comma or space separated)",
            autocompletion=complete_labels,
        ),
        owner: OwnerFilterOpt = None,
        parent: ParentFilterOpt = None,
        no_parent: NoParentOpt = False,
        closed: bool = typer.Option(False, "--closed", help="Show only closed issues"),
        open_issues: bool = typer.Option(
            False,
            "--open",
            help="Show only issues with status open or in_progress",
        ),
        all_issues: bool = typer.Option(
            False,
            "--all",
            help="Include closed, deleted and snoozed issues",
        ),
        closed_after: str | None = typer.Option(
            None,
            "--closed-after",
            help="Issues closed after date (ISO8601)",
            autocompletion=complete_dates,
        ),
        closed_before: str | None = typer.Option(
            None,
            "--closed-before",
            help="Issues closed before date (ISO8601)",
            autocompletion=complete_dates,
        ),
        limit: int | None = typer.Option(
            None, "--limit", help="Show at most N issues (default: all)"
        ),
        namespace: NamespaceFilterOpt = None,
        all_namespaces: AllNamespacesOpt = False,
        agent_only: AgentOnlyOpt = False,
        manual: ManualFilterOpt = False,
        has_comments: HasCommentsOpt = False,
        without_comments: WithoutCommentsOpt = False,
        include_snoozed: bool = typer.Option(
            False,
            "--include-snoozed",
            help="Include snoozed issues in results",
        ),
        json_output: JsonOpt = False,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Render the full `show` block for every issue matching the list filters.

        Accepts the same filters as `dcat list`. Each issue is rendered with the
        same body and separator line `dcat show id1 id2` already uses; in JSON
        mode each issue is emitted as one JSONL line.
        """
        set_json(json_output)
        try:
            if has_comments and without_comments:
                echo_error(
                    "--has-comments and --without-comments are mutually exclusive"
                )
                raise typer.Exit(1)

            storage = get_storage(dogcats_dir)
            issues = _filter_issues_for_list(
                storage,
                status=status,
                priority=priority,
                issue_type=issue_type,
                exclude_types=exclude_type,
                label=label,
                owner=owner,
                parent=parent,
                parent_arg=parent_arg,
                no_parent=no_parent,
                closed=closed,
                open_issues=open_issues,
                all_issues=all_issues,
                closed_after=closed_after,
                closed_before=closed_before,
                namespace=namespace,
                all_namespaces=all_namespaces,
                agent_only=agent_only,
                manual=manual,
                has_comments=has_comments,
                without_comments=without_comments,
                include_snoozed=include_snoozed,
            )

            final_limit = resolve_limit(None, limit)
            if final_limit is not None:
                issues = issues[:final_limit]

            if is_json():
                from dogcat.models import issue_to_dict

                for issue in issues:
                    typer.echo(orjson.dumps(issue_to_dict(issue)).decode())
                return

            if not issues:
                typer.echo("No issues found")
                return

            blocked_map = _BlockedMapCache(storage)
            for index, issue in enumerate(issues):
                if index > 0:
                    typer.echo()
                    typer.echo(_issue_separator(issue.full_id))
                    typer.echo()
                typer.echo(_render_issue_show(issue, storage, blocked_map))

        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)

    @app.command("random")
    def random_issue(
        parent_arg: str | None = typer.Argument(
            None,
            help="Parent issue ID (same as --parent)",
            autocompletion=complete_issue_ids,
        ),
        status: str | None = typer.Option(
            None,
            "--status",
            "-s",
            help="Filter by status",
            autocompletion=complete_statuses,
        ),
        priority: int | None = typer.Option(
            None,
            "--priority",
            "-p",
            help="Filter by priority",
            autocompletion=complete_priorities,
        ),
        issue_type: str | None = typer.Option(
            None,
            "--type",
            "-t",
            help="Filter by type",
            autocompletion=complete_types,
        ),
        exclude_type: list[str] = typer.Option(  # noqa: B008
            [],
            "--exclude-type",
            help="Exclude issues of this type (repeatable)",
            autocompletion=complete_types,
        ),
        label: str | None = typer.Option(
            None,
            "--label",
            "-l",
            help="Filter by label (comma or space separated)",
            autocompletion=complete_labels,
        ),
        owner: str | None = typer.Option(
            None,
            "--owner",
            "-o",
            help="Filter by owner",
            autocompletion=complete_owners,
        ),
        parent: str | None = typer.Option(
            None,
            "--parent",
            help="Filter by parent issue ID",
            autocompletion=complete_issue_ids,
        ),
        no_parent: bool = typer.Option(
            False,
            "--no-parent",
            help="Pick only from top-level issues (no parent)",
        ),
        closed: bool = typer.Option(
            False, "--closed", help="Pick only from closed issues"
        ),
        open_issues: bool = typer.Option(
            False,
            "--open",
            help="Pick only from issues with status open or in_progress",
        ),
        all_issues: bool = typer.Option(
            False,
            "--all",
            help="Include closed, deleted and snoozed issues",
        ),
        closed_after: str | None = typer.Option(
            None,
            "--closed-after",
            help="Issues closed after date (ISO8601)",
            autocompletion=complete_dates,
        ),
        closed_before: str | None = typer.Option(
            None,
            "--closed-before",
            help="Issues closed before date (ISO8601)",
            autocompletion=complete_dates,
        ),
        namespace: str | None = typer.Option(
            None,
            "--namespace",
            help="Filter by namespace",
            autocompletion=complete_namespaces,
        ),
        all_namespaces: bool = typer.Option(
            False,
            "--all-namespaces",
            "--all-ns",
            "-A",
            help="Include issues from all namespaces",
        ),
        agent_only: bool = typer.Option(
            False,
            "--agent-only",
            help="Exclude manual issues",
        ),
        manual: bool = typer.Option(
            False,
            "--manual",
            help="Only consider issues marked as manual",
        ),
        has_comments: bool = typer.Option(
            False,
            "--has-comments",
            help="Only consider issues that have at least one comment",
        ),
        without_comments: bool = typer.Option(
            False,
            "--without-comments",
            help="Only consider issues that have no comments",
        ),
        include_snoozed: bool = typer.Option(
            False,
            "--include-snoozed",
            help="Include snoozed issues in the candidate set",
        ),
        json_output: JsonOpt = False,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Pick one random issue from the same candidate set as `dcat list`."""
        set_json(json_output)
        try:
            if has_comments and without_comments:
                echo_error(
                    "--has-comments and --without-comments are mutually exclusive"
                )
                raise typer.Exit(1)

            storage = get_storage(dogcats_dir)
            issues = _filter_issues_for_list(
                storage,
                status=status,
                priority=priority,
                issue_type=issue_type,
                exclude_types=exclude_type,
                label=label,
                owner=owner,
                parent=parent,
                parent_arg=parent_arg,
                no_parent=no_parent,
                closed=closed,
                open_issues=open_issues,
                all_issues=all_issues,
                closed_after=closed_after,
                closed_before=closed_before,
                namespace=namespace,
                all_namespaces=all_namespaces,
                agent_only=agent_only,
                manual=manual,
                has_comments=has_comments,
                without_comments=without_comments,
                include_snoozed=include_snoozed,
            )

            if not issues:
                if is_json():
                    typer.echo("null")
                else:
                    typer.echo("No issues found")
                raise typer.Exit(1)

            picked = random.choice(issues)  # noqa: S311  # picking an issue, not a key

            if is_json():
                from dogcat.models import issue_to_dict

                typer.echo(orjson.dumps(issue_to_dict(picked)).decode())
            else:
                typer.echo(_render_issue_show(picked, storage))

        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)

    @app.command()
    @with_ns_shim
    def edit(
        issue_id: str | None = typer.Argument(
            None,
            help="Issue ID (opens picker if omitted)",
            autocompletion=complete_issue_ids,
        ),
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Open an issue in the TUI editor."""
        try:
            storage = get_storage(dogcats_dir)

            if issue_id is None:
                from dogcat.tui.picker import pick_issue

                issue_id = pick_issue(storage)
                if issue_id is None:
                    typer.echo("No issue selected")
                    return

            issue = storage.get(issue_id)
            if issue is None:
                echo_error(f"Issue {issue_id} not found")
                raise typer.Exit(1)

            from dogcat.tui.editor import edit_issue

            updated = edit_issue(issue_id, storage)
            if updated is not None:
                typer.echo(f"✓ Updated {updated.full_id}: {updated.title}")
            else:
                typer.echo("Edit cancelled")

        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)

    @app.command(name="e", hidden=True)
    @with_ns_shim
    def edit_alias(
        issue_id: str | None = typer.Argument(
            None,
            help="Issue ID (opens picker if omitted)",
            autocompletion=complete_issue_ids,
        ),
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Open an issue in the TUI editor (alias for 'edit' command)."""
        edit(issue_id=issue_id, dogcats_dir=dogcats_dir)

    app.command(name="l", hidden=True)(
        _make_alias(
            list_issues,
            doc="Alias for list --tree.",
            exclude_params=frozenset({"tree", "table"}),
            param_defaults={"tree": True, "table": False},
        ),
    )

    app.command(name="lt", hidden=True)(
        _make_alias(
            list_issues,
            doc="Alias for list --table.",
            exclude_params=frozenset({"tree", "table"}),
            param_defaults={"tree": False, "table": True},
        ),
    )
