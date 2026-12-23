"""History command for dogcat CLI."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import meteorjson as orjson
import typer

from dogcat.config import extract_namespace, get_namespace_filter

from ._completions import complete_issue_ids
from ._formatting import format_event, get_event_legend
from ._helpers import find_dogcats_dir, get_storage
from ._json_state import echo_error, is_json, set_json
from ._list_options import (
    DogcatsDirOpt,
    JsonOpt,
)

if TYPE_CHECKING:
    from dogcat.storage import JSONLStorage


def register(app: typer.Typer) -> None:
    """Register history commands."""

    @app.command()
    def history(
        limit_arg: int | None = typer.Argument(None, help="Number of events to show"),
        all_namespaces: bool = typer.Option(
            False,
            "--all-namespaces",
            "--all-ns",
            "-A",
            help="Show events from all namespaces",
        ),
        issue: str | None = typer.Option(
            None,
            "--issue",
            "-i",
            help="Filter events for a specific issue",
            autocompletion=complete_issue_ids,
        ),
        limit: int | None = typer.Option(
            None,
            "--limit",
            help="Number of events to show",
        ),
        json_output: JsonOpt = False,
        verbose: bool = typer.Option(
            False,
            "--verbose",
            "-v",
            help="Show full content of long-form fields",
        ),
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Show the most recent issue events, oldest first."""
        set_json(json_output)
        try:
            from dogcat.event_log import EventLog, _serialize

            final_limit = limit_arg or limit or 20
            # The store is loaded only where one is needed — resolving a
            # partial --issue, or filling in a title the event omitted.
            # Reading the events goes straight to the event log, so a store whose events
            # all have titles is never parsed at all.
            store: JSONLStorage | None = None

            def get_store() -> JSONLStorage:
                nonlocal store
                if store is None:
                    store = get_storage(dogcats_dir)
                return store

            resolved_dir = (
                find_dogcats_dir() if dogcats_dir == ".dogcats" else dogcats_dir
            )
            dcats_path = Path(resolved_dir)
            if not dcats_path.is_dir():
                get_store()  # raises the canonical "run 'dcat init' first" error
            event_log = EventLog(dcats_path)

            # Resolve partial issue ID if provided
            resolved_issue = None
            if issue:
                resolved_issue = get_store().resolve_id(issue)
                if resolved_issue is None:
                    echo_error(f"Issue {issue} not found")
                    raise typer.Exit(1)

            events = event_log.read(issue_id=resolved_issue, limit=final_limit)

            # Apply namespace filter (skip if --all-namespaces)
            if not all_namespaces:
                ns_filter = get_namespace_filter(str(dcats_path))
                if ns_filter is not None:
                    events = [
                        e
                        for e in events
                        if ns_filter(extract_namespace(e.issue_id) or "")
                    ]

            events.reverse()  # Display oldest-first (chronological)

            # Fill in missing titles from storage
            for event in events:
                if not event.title:
                    issue_obj = get_store().get(event.issue_id)
                    if issue_obj:
                        event.title = issue_obj.title

            if is_json():
                output = [_serialize(e) for e in events]
                typer.echo(orjson.dumps(output).decode())
            elif not events:
                typer.echo("No history found")
            else:
                for event in events:
                    typer.echo(format_event(event, verbose=verbose))
                typer.echo(get_event_legend())

        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1) from e

    @app.command(name="h", hidden=True)
    def history_alias(
        limit_arg: int | None = typer.Argument(None, help="Number of events to show"),
        all_namespaces: bool = typer.Option(
            False,
            "--all-namespaces",
            "--all-ns",
            "-A",
            help="Show events from all namespaces",
        ),
        issue: str | None = typer.Option(
            None,
            "--issue",
            "-i",
            help="Filter events for a specific issue",
            autocompletion=complete_issue_ids,
        ),
        limit: int | None = typer.Option(
            None,
            "--limit",
            help="Number of events to show",
        ),
        json_output: JsonOpt = False,
        verbose: bool = typer.Option(
            False,
            "--verbose",
            "-v",
            help="Show full content of long-form fields",
        ),
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Alias for history."""
        history(
            limit_arg=limit_arg,
            all_namespaces=all_namespaces,
            issue=issue,
            limit=limit,
            json_output=json_output,
            verbose=verbose,
            dogcats_dir=dogcats_dir,
        )
