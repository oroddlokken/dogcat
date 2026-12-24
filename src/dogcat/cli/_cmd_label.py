"""Label and namespace commands for dogcat CLI."""

from __future__ import annotations

import meteorjson as orjson
import typer

from dogcat.config import get_namespace, load_config
from dogcat.models import Issue, UpdateRequest

from ._branch import with_branch
from ._completions import complete_issue_ids, complete_labels, complete_subcommands
from ._helpers import get_default_operator, get_storage, with_ns_shim
from ._json_state import echo_error, is_json, set_json
from ._list_options import (
    ByOpt,
    DogcatsDirOpt,
    JsonOpt,
)


def register(app: typer.Typer) -> None:
    """Register label and namespace commands."""

    @app.command()
    @with_ns_shim
    @with_branch
    def label(
        issue_id: str = typer.Argument(
            ...,
            help="Issue ID",
            autocompletion=complete_issue_ids,
        ),
        subcommand: str = typer.Argument(
            ...,
            help="add, remove, or list",
            autocompletion=complete_subcommands,
        ),
        label_name: str = typer.Option(
            None,
            "--label",
            "-l",
            help="Label to add/remove",
            autocompletion=complete_labels,
        ),
        json_output: JsonOpt = False,
        by: ByOpt = None,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Manage issue labels."""
        try:
            set_json(json_output)
            storage = get_storage(dogcats_dir)

            if subcommand == "add":
                if not label_name:
                    echo_error("--label required for add")
                    raise typer.Exit(1)

                issue = storage.get(issue_id)
                if issue is None:
                    echo_error(f"Issue {issue_id} not found")
                    raise typer.Exit(1)

                changed = False
                final_by = by if by is not None else get_default_operator()

                def _add(current: Issue) -> UpdateRequest | None:
                    nonlocal changed
                    if label_name in current.labels:
                        return None
                    changed = True
                    return UpdateRequest(
                        labels=[*current.labels, label_name],
                        updated_by=final_by,
                    )

                issue = storage.update_with(issue_id, _add)
                if changed:
                    typer.echo(f"✓ Added label '{label_name}' to {issue.full_id}")
                else:
                    typer.echo(f"Label '{label_name}' already on {issue.full_id}")

            elif subcommand == "remove":
                if not label_name:
                    echo_error("--label required for remove")
                    raise typer.Exit(1)

                issue = storage.get(issue_id)
                if issue is None:
                    echo_error(f"Issue {issue_id} not found")
                    raise typer.Exit(1)

                changed = False
                final_by = by if by is not None else get_default_operator()

                def _remove(current: Issue) -> UpdateRequest | None:
                    nonlocal changed
                    if label_name not in current.labels:
                        return None
                    changed = True
                    return UpdateRequest(
                        labels=[lbl for lbl in current.labels if lbl != label_name],
                        updated_by=final_by,
                    )

                issue = storage.update_with(issue_id, _remove)
                if changed:
                    typer.echo(f"✓ Removed label '{label_name}' from {issue.full_id}")
                else:
                    typer.echo(f"Label '{label_name}' not on {issue.full_id}")

            elif subcommand == "list":
                issue = storage.get(issue_id)
                if issue is None:
                    echo_error(f"Issue {issue_id} not found")
                    raise typer.Exit(1)

                if is_json():
                    typer.echo(orjson.dumps(issue.labels).decode())
                elif issue.labels:
                    for lbl in issue.labels:
                        typer.echo(f"  {lbl}")
                else:
                    typer.echo("No labels")
            else:
                echo_error(f"Unknown action: {subcommand}")
                raise typer.Exit(1)

        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)

    @app.command("labels")
    def labels_list(
        json_output: JsonOpt = False,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """List all labels used across issues with counts."""
        set_json(json_output)
        try:
            storage = get_storage(dogcats_dir)
            issues = storage.list()

            label_counts: dict[str, int] = {}
            for issue in issues:
                if issue.is_tombstone():
                    continue
                for lbl in issue.labels:
                    label_counts[lbl] = label_counts.get(lbl, 0) + 1

            if is_json():
                result = [
                    {"label": lbl, "count": count}
                    for lbl, count in sorted(label_counts.items())
                ]
                typer.echo(orjson.dumps(result).decode())
            elif label_counts:
                for lbl, count in sorted(label_counts.items()):
                    typer.echo(f"  {lbl} ({count})")
            else:
                typer.echo("No labels")

        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)

    @app.command("namespaces")
    def namespaces_list(
        json_output: JsonOpt = False,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """List all namespaces used across issues with counts."""
        set_json(json_output)
        try:
            from dogcat.storage import get_namespaces

            storage = get_storage(dogcats_dir)
            actual_dogcats_dir = str(storage.dogcats_dir)
            ns_counts = get_namespaces(storage, dogcats_dir=actual_dogcats_dir)

            # Determine annotations
            primary = get_namespace(actual_dogcats_dir)
            config = load_config(actual_dogcats_dir)
            visible = config.visible_namespaces
            hidden = config.hidden_namespaces

            # Mirror get_namespace_filter: when the global default store is used with
            # no local lists, global visible_namespaces (plus the derived
            # primary) drives visibility; without it only the derived
            # primary is visible.
            from dogcat.global_config import (
                load_global_config,
                was_resolved_via_global,
            )

            if (
                was_resolved_via_global(actual_dogcats_dir)
                and not visible
                and not hidden
            ):
                gcfg = load_global_config()
                visible = gcfg.visible_namespaces or [primary]

            def _annotation(ns: str) -> str:
                if ns == primary:
                    return "primary"
                if visible:
                    return "visible" if ns in visible else "hidden"
                if hidden:
                    return "hidden" if ns in hidden else "visible"
                return ""

            if is_json():
                result = [
                    {
                        "namespace": ns,
                        "issues": count,
                        "count": count,
                        "visibility": _annotation(ns) or "visible",
                    }
                    for ns, count in sorted(ns_counts.items())
                ]
                typer.echo(orjson.dumps(result).decode())
            elif ns_counts:
                for ns, count in sorted(ns_counts.items()):
                    ann = _annotation(ns)
                    suffix = f" ({ann})" if ann else ""
                    typer.echo(f"  {ns} ({count} issues){suffix}")
            else:
                typer.echo("No namespaces found")

        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)
