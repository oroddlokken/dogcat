"""Reopen command for dogcat CLI."""

from __future__ import annotations

from typing import TYPE_CHECKING

import meteorjson as orjson
import typer

from ._branch import with_branch
from ._completions import complete_closed_issue_ids
from ._helpers import (
    apply_to_each_in_batch,
    get_default_operator,
    get_storage_or_exit,
    with_ns_shim,
)
from ._json_state import is_json, set_json
from ._list_options import (
    ByOpt,
    DogcatsDirOpt,
    JsonOpt,
)

if TYPE_CHECKING:
    from collections.abc import Callable


def register(app: typer.Typer) -> None:
    """Register reopen command."""

    @app.command()
    @with_ns_shim
    @with_branch
    def reopen(
        issue_ids: list[str] = typer.Argument(  # noqa: B008
            ...,
            help="Issue ID(s) to reopen",
            autocompletion=complete_closed_issue_ids,
        ),
        reason: str | None = typer.Option(
            None,
            "--reason",
            "-r",
            help="Reason for reopening",
        ),
        json_output: JsonOpt = False,
        reopened_by: ByOpt = None,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Reopen one or more closed issues."""
        set_json(json_output)
        storage = get_storage_or_exit(dogcats_dir)
        final_reopened_by = (
            reopened_by if reopened_by is not None else get_default_operator()
        )

        def _reopen(issue_id: str) -> Callable[[], None]:
            issue = storage.reopen(
                issue_id, reason=reason, reopened_by=final_reopened_by
            )

            def _report() -> None:
                from dogcat.agent_links import record_status

                record_status(storage, issue.full_id, issue.status.value)
                if is_json():
                    from dogcat.models import issue_to_dict

                    typer.echo(orjson.dumps(issue_to_dict(issue)).decode())
                else:
                    typer.echo(f"✓ Reopened {issue.full_id}: {issue.title}")

            return _report

        has_errors = apply_to_each_in_batch(
            storage, issue_ids, _reopen, verb="reopening"
        )
        if has_errors:
            raise typer.Exit(1)
