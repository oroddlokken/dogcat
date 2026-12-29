"""Create commands for dogcat CLI."""

from __future__ import annotations

from typing import Any

import meteorjson as orjson
import typer

from dogcat.config import get_namespace
from dogcat.constants import (
    DEFAULT_PRIORITY,
    DEFAULT_TYPE,
    PRIORITY_VALUES_HELP,
    STATUS_VALUES_HELP,
    TYPE_VALUES_HELP,
    parse_labels,
    parse_status_value,
)
from dogcat.models import IssueType, Status

from ._branch import with_branch
from ._completions import (
    complete_issue_ids,
    complete_labels,
    complete_namespaces,
    complete_owners,
    complete_priorities,
    complete_statuses,
    complete_types,
)
from ._helpers import (
    _ARG_HELP,
    _ARG_HELP_SHORTHAND,
    _make_alias,
    _parse_args_for_create,
    _parse_priority_value,
    get_default_operator,
    get_storage,
    read_stdin_options,
)
from ._json_state import echo_error, is_json, set_json
from ._list_options import (
    ByOpt,
    DogcatsDirOpt,
    JsonOpt,
)


def _resolve_create_overrides(
    *,
    priority: int | None,
    shorthand_priority: int | None,
    issue_type: str | None,
    shorthand_type: str | None,
    status: str | None,
    shorthand_status: str | None,
) -> tuple[int, str, Status]:
    """Combine the (shorthand, --flag, default) precedence for the three options.

    Explicit ``--priority`` / ``--type`` / ``--status`` take precedence over their
    shorthand equivalents, which in turn take precedence over the package defaults.
    Returns ``(final_priority, final_type, initial_status)``. Raises ``ValueError`` for
    a ``--status`` outside the selectable set.
    """
    final_priority = (
        priority
        if priority is not None
        else (
            shorthand_priority if shorthand_priority is not None else DEFAULT_PRIORITY
        )
    )
    final_type = (
        issue_type
        if issue_type is not None
        else (shorthand_type if shorthand_type is not None else DEFAULT_TYPE)
    )
    if status:
        initial_status = Status(parse_status_value(status))
    elif shorthand_status:
        initial_status = Status(shorthand_status)
    else:
        initial_status = Status.OPEN
    return final_priority, final_type, initial_status


def _resolve_create_references(
    storage: Any,
    *,
    depends_on: str | None,
    blocks: str | None,
    duplicate_of: str | None,
    parent: str | None,
) -> tuple[str | None, str | None]:
    """Resolve all four reference flags. Echoes+exits on miss.

    Returns the resolved ``(duplicate_of, parent)`` strings (or ``None``
    when the original flag was not provided). ``depends_on`` and
    ``blocks`` are validated for existence but their resolved form isn't
    needed by the caller (``create_issue`` resolves again).
    """
    from ._helpers import require_resolved_id

    if depends_on:
        require_resolved_id(storage, depends_on)
    if blocks:
        require_resolved_id(storage, blocks)
    if duplicate_of:
        duplicate_of = require_resolved_id(
            storage, duplicate_of, label="Duplicate target"
        )
    if parent:
        parent = require_resolved_id(storage, parent, label="Parent issue")
    return duplicate_of, parent


_CREATE_DOC = """\
Create a new issue.

Use --type and --priority flags to set type and priority.

If the title starts with --, use -- to stop option parsing:
    dcat create -- "--flag is not a flag"

Examples:
    dcat create "Fix login bug"           # Default priority 2, type task
    dcat create --title "Fix login bug"   # Same, using --title flag
    dcat create "Fix login bug" -p 1      # Priority 1 (explicit flag)
    dcat create "Fix login bug" -p p1     # Priority 1 (pINT notation)
    dcat create "Add feature" -t feature  # Type feature (explicit flag)
    dcat create -- "--flag is not a flag"  # Title starting with dashes\
"""

_C_DOC = """\
Create a new issue (quick create).

Supports shorthand notation: use single characters (0-4 for priority,
b/f/e/s for bug/feature/epic/story, d for draft status) before or after the title.

Examples:
    dcat c "Fix login bug"           # Default priority 2, type task
    dcat c "Fix login bug" 1         # Priority 1
    dcat c 0 b "Critical bug"        # Priority 0, type bug
    dcat c d "Initial thoughts"      # Draft status
    dcat c e 0 d "Design v2"        # Epic, priority 0, draft status\
"""


def register(app: typer.Typer) -> None:
    """Register create and new commands."""

    @with_branch
    def _create_impl(
        arg1: str | None = typer.Argument(
            None,
            help=_ARG_HELP_SHORTHAND,
        ),
        arg2: str | None = typer.Argument(
            None,
            help=_ARG_HELP_SHORTHAND,
        ),
        arg3: str | None = typer.Argument(
            None,
            help=_ARG_HELP_SHORTHAND,
        ),
        arg4: str | None = typer.Argument(
            None,
            help=_ARG_HELP_SHORTHAND,
        ),
        title_opt: str | None = typer.Option(
            None,
            "--title",
            help="Issue title (alternative to positional argument)",
        ),
        description: str | None = typer.Option(
            None,
            "--description",
            "-d",
            help="Issue description (- reads stdin)",
        ),
        body: str | None = typer.Option(
            None,
            "--body",
            help="Issue description (alias for --description)",
            hidden=True,
        ),
        priority: int | None = typer.Option(
            None,
            "--priority",
            "-p",
            help=f"Priority ({PRIORITY_VALUES_HELP})",
            parser=_parse_priority_value,
            metavar="PRIORITY",
            autocompletion=complete_priorities,
        ),
        issue_type: str | None = typer.Option(
            None,
            "--type",
            "-t",
            help=f"Issue type ({TYPE_VALUES_HELP})",
            autocompletion=complete_types,
        ),
        status: str | None = typer.Option(
            None,
            "--status",
            "-s",
            help=f"Initial status ({STATUS_VALUES_HELP})",
            autocompletion=complete_statuses,
        ),
        owner: str | None = typer.Option(
            None,
            "--owner",
            "-o",
            help="Issue owner",
            autocompletion=complete_owners,
        ),
        labels: str | None = typer.Option(
            None,
            "--labels",
            "--label",
            "-l",
            help="Labels (comma or space separated)",
            autocompletion=complete_labels,
        ),
        acceptance: str | None = typer.Option(
            None,
            "--acceptance",
            "--acceptance-criteria",
            "-a",
            help="Acceptance criteria (- reads stdin)",
        ),
        notes: str | None = typer.Option(
            None,
            "--notes",
            "-n",
            help="Notes for the issue (- reads stdin)",
        ),
        depends_on: str | None = typer.Option(
            None,
            "--depends-on",
            help="Issue ID this depends on (this issue is blocked by the other)",
            autocompletion=complete_issue_ids,
        ),
        blocks: str | None = typer.Option(
            None,
            "--blocks",
            help="Issue ID this blocks (the other issue is blocked by this one)",
            autocompletion=complete_issue_ids,
        ),
        parent: str | None = typer.Option(
            None,
            "--parent",
            help="Parent issue ID (makes this a child issue)",
            autocompletion=complete_issue_ids,
        ),
        json_output: JsonOpt = False,
        created_by: ByOpt = None,
        design: str | None = typer.Option(
            None, "--design", help="Design notes (- reads stdin)"
        ),
        external_ref: str | None = typer.Option(
            None,
            "--external-ref",
            help="External reference URL or ID",
        ),
        duplicate_of: str | None = typer.Option(
            None,
            "--duplicate-of",
            help="Original issue ID if duplicate",
            autocompletion=complete_issue_ids,
        ),
        namespace_opt: str | None = typer.Option(
            None,
            "--namespace",
            help="Create issue in a specific namespace (overrides config default)",
            autocompletion=complete_namespaces,
        ),
        manual: bool = typer.Option(
            False,
            "--manual",
            help="Mark issue as manual (needs a person for at least one step)",
        ),
        allow_shorthands: bool = typer.Option(False, hidden=True),
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Create a new issue (implementation)."""
        set_json(json_output)
        try:
            # Merge --body into --description (hidden alias)
            if body is not None:
                if description is not None:
                    echo_error("Cannot use both --description and --body together")
                    raise typer.Exit(1)
                description = body

            # Parse arguments to extract title and shorthands
            title, shorthand_priority, shorthand_type, shorthand_status = (
                _parse_args_for_create(
                    [arg1, arg2, arg3, arg4],
                    allow_shorthands=allow_shorthands,
                )
            )

            # --title flag overrides positional title if no positional title given
            if not title and title_opt:
                title = title_opt
            elif title and title_opt:
                echo_error("Cannot use both positional title and --title flag")
                raise typer.Exit(1)

            # Validate that shorthands and explicit options aren't used together
            if shorthand_priority is not None and priority is not None:
                echo_error(
                    "Cannot use both priority shorthand (0-4) and "
                    "--priority flag together"
                )
                raise typer.Exit(1)
            if shorthand_type is not None and issue_type is not None:
                echo_error(
                    "Cannot use both type shorthand (b/f/e/s/q) and "
                    "--type flag together"
                )
                raise typer.Exit(1)
            if shorthand_status is not None and status is not None:
                echo_error(
                    "Cannot use both status shorthand (d) and --status flag together"
                )
                raise typer.Exit(1)

            if not title:
                echo_error("Title is required")
                raise typer.Exit(1)

            # Before the store is opened, so that an error writes nothing.
            description_name = "--description" if body is None else "--body"
            texts = read_stdin_options(
                {
                    description_name: description,
                    "--acceptance": acceptance,
                    "--notes": notes,
                    "--design": design,
                }
            )
            description = texts[description_name]
            acceptance = texts["--acceptance"]
            notes = texts["--notes"]
            design = texts["--design"]

            storage = get_storage(dogcats_dir)

            # Use explicit --namespace if provided, otherwise fall back to config. The
            # path is the store's: next to a .dogcatrc, a local .dogcats/ may contain
            # only config.local.toml.
            namespace = (
                namespace_opt
                if namespace_opt is not None
                else get_namespace(str(storage.dogcats_dir))
            )

            # Parse labels
            issue_labels = parse_labels(labels) if labels else []

            # Resolve priority / type / status from the (shorthand, --flag,
            # default) triple. Centralizes the same precedence rule across
            # the three options so future fields can follow the pattern.
            final_priority, final_type, initial_status = _resolve_create_overrides(
                priority=priority,
                shorthand_priority=shorthand_priority,
                issue_type=issue_type,
                shorthand_type=shorthand_type,
                status=status,
                shorthand_status=shorthand_status,
            )

            # Build metadata
            issue_metadata: dict[str, Any] = {}
            if manual:
                issue_metadata["manual"] = True

            # Set the default user for owner and created_by if not provided
            default_operator = get_default_operator()
            final_owner = owner if owner is not None else default_operator
            final_created_by = (
                created_by if created_by is not None else default_operator
            )

            # Validate dependency / parent / duplicate references exist
            # before creating the issue.
            duplicate_of, parent = _resolve_create_references(
                storage,
                depends_on=depends_on,
                blocks=blocks,
                duplicate_of=duplicate_of,
                parent=parent,
            )

            # Create the issue with `storage.create_issue`, which generates the ID,
            # builds the dataclass and writes the record in a single call.
            issue = storage.create_issue(
                title=title,
                namespace=namespace,
                description=description,
                status=initial_status,
                priority=final_priority,
                issue_type=IssueType(final_type),
                owner=final_owner,
                parent=parent,
                labels=issue_labels,
                external_ref=external_ref,
                design=design,
                acceptance=acceptance,
                notes=notes,
                duplicate_of=duplicate_of,
                created_by=final_created_by,
                metadata=issue_metadata,
                depends_on=[depends_on] if depends_on else [],
                blocks=[blocks] if blocks else [],
            )

            if issue.status is Status.IN_PROGRESS:
                from dogcat.agent_links import record_status

                record_status(storage, issue.full_id, issue.status.value)

            if is_json():
                from dogcat.models import issue_to_dict

                typer.echo(orjson.dumps(issue_to_dict(issue)).decode())
            else:
                typer.echo(
                    f"✓ Created {issue.full_id}: {title} "
                    f"[{final_type}, pri {final_priority}]",
                )

        except ValueError as e:
            echo_error(str(e))
            raise typer.Exit(1)
        except typer.Exit:
            raise  # Re-raise without duplicate error message
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)

    app.command(name="create")(
        _make_alias(
            _create_impl,
            doc=_CREATE_DOC,
            exclude_params=frozenset(
                {"arg2", "arg3", "arg4", "allow_shorthands"},
            ),
            param_defaults={
                "arg2": None,
                "arg3": None,
                "arg4": None,
                "allow_shorthands": False,
            },
            param_help={"arg1": _ARG_HELP},
        ),
    )

    app.command(name="c", hidden=False)(
        _make_alias(
            _create_impl,
            doc=_C_DOC,
            exclude_params=frozenset({"allow_shorthands"}),
            param_defaults={"allow_shorthands": True},
        ),
    )

    app.command(name="add", hidden=True)(
        _make_alias(
            _create_impl,
            doc="Create a new issue (alias for 'create' command).",
            exclude_params=frozenset(
                {"arg2", "arg3", "arg4", "allow_shorthands"},
            ),
            param_defaults={
                "arg2": None,
                "arg3": None,
                "arg4": None,
                "allow_shorthands": False,
            },
            param_help={"arg1": _ARG_HELP},
        ),
    )

    @app.command(name="new")
    def new_issue(
        arg1: str | None = typer.Argument(None, help=_ARG_HELP_SHORTHAND),
        arg2: str | None = typer.Argument(None, help=_ARG_HELP_SHORTHAND),
        arg3: str | None = typer.Argument(None, help=_ARG_HELP_SHORTHAND),
        arg4: str | None = typer.Argument(None, help=_ARG_HELP_SHORTHAND),
        dogcats_dir: DogcatsDirOpt = ".dogcats",
        json_output: JsonOpt = False,
    ) -> None:
        """Open the TUI editor to create a new issue.

        Supports shorthand notation: use single characters (0-4 for priority,
        b/f/e/s for bug/feature/epic/story, d for draft status) before or after
        the title.

        Examples:
            dcat new                           # Empty editor
            dcat new "Fix login bug"           # Pre-filled title
            dcat new "Fix login bug" 1         # Pre-filled title + priority 1
            dcat new b "Fix crash"             # Pre-filled type bug + title
            dcat new 0 b "Critical bug"        # Priority 0 + type bug + title
            dcat new d "Initial thoughts"      # Draft status + title
        """
        set_json(json_output)
        try:
            title = ""
            priority_sh: int | None = None
            type_sh: str | None = None
            status_sh: str | None = None

            if arg1 is not None:
                title, priority_sh, type_sh, status_sh = _parse_args_for_create(
                    [arg1, arg2, arg3, arg4],
                )

            storage = get_storage(dogcats_dir)
            namespace = get_namespace(str(storage.dogcats_dir))
            owner = get_default_operator()

            from dogcat.tui.editor import new_issue

            created = new_issue(
                storage,
                namespace,
                owner=owner,
                title=title,
                priority=priority_sh,
                issue_type=type_sh,
                status=status_sh,
            )
            if created is not None:
                if is_json():
                    from dogcat.models import issue_to_dict

                    typer.echo(orjson.dumps(issue_to_dict(created)).decode())
                else:
                    typer.echo(
                        f"✓ Created {created.full_id}: {created.title} "
                        f"[{created.issue_type.value}, pri {created.priority}]",
                    )
            else:
                typer.echo("Create cancelled")

        except ValueError as e:
            echo_error(str(e))
            raise typer.Exit(1)
        except typer.Exit:
            raise
        except Exception as e:
            echo_error(str(e))
            raise typer.Exit(1)

    app.command(name="n", hidden=True)(
        _make_alias(
            new_issue,
            doc="Open the TUI editor to create a new issue (alias for 'new').",
        ),
    )
