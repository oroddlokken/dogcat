"""Shared infrastructure for dogcat CLI commands."""

from __future__ import annotations

import functools
import getpass
import inspect
import sys
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, Protocol, get_type_hints

import typer
from typer.core import TyperGroup

from dogcat.config import parse_dogcatrc
from dogcat.constants import (
    ALL_SHORTHANDS,
    DOGCATRC_FILENAME,
    PRIORITY_NAMES,
    PRIORITY_SHORTHANDS,
    STATUS_SHORTHANDS,
    TYPE_SHORTHANDS,
)
from dogcat.models import Issue, IssueType, is_manual_issue
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from contextlib import AbstractContextManager

    from dogcat.archive_reader import StoreWithArchive


_type_keys = "/".join(sorted(TYPE_SHORTHANDS.keys()))
_status_keys = "/".join(sorted(STATUS_SHORTHANDS.keys()))
_ARG_HELP = "Issue title"
_ARG_HELP_SHORTHAND = (
    f"Title or shorthand (0-4 for priority,"
    f" {_type_keys} for type, {_status_keys} for status)"
)


def with_ns_shim(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorate a Typer command with hidden --namespace / --all-namespaces options.

    Why: Typer parses options at the level they appear on the command line, so
    without these params ``dcat close ISSUE --namespace ns`` errors out with
    "no such option". The shim does two things — the invocation parses, and
    ``_ns_filter_from_ctx`` (cli/_completions.py) can read the values off ``ctx.params``
    while generating completions for that command.

    It has no effect at runtime: ``wrapper`` pops both values and drops them, and the
    decorated command never receives a namespace. If you are chasing why ``--namespace``
    had no effect on a mutation command, this is why — there is no global namespace
    state anywhere for it to set.
    """
    # Canonical statement of the eval_str rule; _make_alias below points here.
    # eval_str resolves ``from __future__ import annotations`` strings against
    # the decorated function's own module. That matters because for options declared via
    # the Annotated aliases in cli/_list_options, the ``typer.Option`` metadata is in
    # the annotation. Left as strings, Typer resolves them against *this* module's
    # globals — which do not import those aliases — and, without raising an error,
    # generates a default ``--param-name`` option, turning --json into --json-output.
    sig = inspect.signature(func, eval_str=True)
    shim_params = [
        inspect.Parameter(
            "all_namespaces",
            inspect.Parameter.KEYWORD_ONLY,
            default=typer.Option(
                False,
                "--all-namespaces",
                "--all-ns",
                "-A",
                hidden=True,
            ),
            annotation="bool",
        ),
        inspect.Parameter(
            "namespace",
            inspect.Parameter.KEYWORD_ONLY,
            default=typer.Option(None, "--namespace", hidden=True),
            annotation="str | None",
        ),
    ]
    new_params = list(sig.parameters.values()) + shim_params

    @functools.wraps(func)
    def wrapper(**kwargs: Any) -> Any:
        kwargs.pop("all_namespaces", None)
        kwargs.pop("namespace", None)
        return func(**kwargs)

    wrapper.__signature__ = sig.replace(parameters=new_params)  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]
    wrapper.__annotations__ = {
        **get_type_hints(func, include_extras=True),
        "all_namespaces": bool,
        "namespace": "str | None",
    }
    return wrapper


def with_no_epic(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorate a Typer command with a hidden --no-epic option.

    ``--no-epic`` is an alias for ``--exclude-type epic``: ``wrapper`` adds the
    type to ``exclude_type``, so the decorated command needs that parameter and
    does not receive ``no_epic``.
    """
    # eval_str for the reason spelled out in with_ns_shim above.
    sig = inspect.signature(func, eval_str=True)
    no_epic_param = inspect.Parameter(
        "no_epic",
        inspect.Parameter.KEYWORD_ONLY,
        default=typer.Option(False, "--no-epic", hidden=True),
        annotation=bool,
    )

    @functools.wraps(func)
    def wrapper(**kwargs: Any) -> Any:
        if kwargs.pop("no_epic", False):
            kwargs["exclude_type"] = [
                *(kwargs.get("exclude_type") or []),
                IssueType.EPIC.value,
            ]
        return func(**kwargs)

    wrapper.__signature__ = sig.replace(  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]
        parameters=[*sig.parameters.values(), no_epic_param]
    )
    wrapper.__annotations__ = {
        **get_type_hints(func, include_extras=True),
        "no_epic": bool,
    }
    return wrapper


def _make_alias(
    source_fn: Callable[..., Any],
    *,
    doc: str,
    exclude_params: frozenset[str] = frozenset(),
    param_defaults: dict[str, Any] | None = None,
    param_help: dict[str, str] | None = None,
) -> Callable[..., Any]:
    """Create a CLI command alias by cloning a source function's signature.

    Typer infers CLI parameters from function signatures. This creates a thin
    wrapper that shares the source function's signature (minus any excluded
    params) so parameter declarations aren't duplicated across aliases.

    ``param_help`` overrides the help text on specific parameters (useful when
    the alias presents an argument differently, e.g. "Issue title" instead of
    the shorthand-aware help string).
    """
    import copy

    defaults = param_defaults or {}
    # eval_str for the reason spelled out in with_ns_shim above.
    sig = inspect.signature(source_fn, eval_str=True)
    new_params = [p for name, p in sig.parameters.items() if name not in exclude_params]

    if param_help:
        updated: list[inspect.Parameter] = []
        for p in new_params:
            if p.name in param_help:
                new_default = copy.copy(p.default)
                new_default.help = param_help[p.name]
                updated.append(p.replace(default=new_default))
            else:
                updated.append(p)
        new_params = updated

    def wrapper(**kwargs: Any) -> Any:
        kwargs.update(defaults)
        return source_fn(**kwargs)

    wrapper.__signature__ = sig.replace(parameters=new_params)  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]
    wrapper.__doc__ = doc
    wrapper.__module__ = source_fn.__module__
    # Same annotation problem as above, one layer out: the wrapper's code object is
    # defined in *this* module, so Typer resolving its string annotations would look
    # them up in ``_helpers``' globals. Resolve them here against the source function's
    # module and pass Typer concrete objects.
    resolved_hints = get_type_hints(source_fn, include_extras=True)
    wrapper.__annotations__ = {
        name: ann for name, ann in resolved_hints.items() if name not in exclude_params
    }
    return wrapper


def require_resolved_id(
    storage: JSONLStorage, raw_id: str, *, label: str = "Issue"
) -> str:
    """Resolve a partial id or echo+exit with a clear error.

    For CLI commands taking reference flags (``--depends-on``, ``--blocks``,
    ``--duplicate-of``, ``--parent``): resolves or exits 1 with a message,
    so the caller gets a full id and never a ``None`` to re-check. ``label``
    names the role (``"Parent issue"``, ``"Duplicate target"``) in that
    message.
    """
    from ._json_state import echo_error

    resolved = storage.resolve_id(raw_id)
    if resolved is None:
        # Closed and cross-namespace issues both resolve, so the only
        # causes left are a typo or an archived record — neither of which
        # the bare "not found" named.
        echo_error(
            f"{label} '{raw_id}' matched no issue. Run 'dcat list --all -A' "
            f"to see current IDs — archived issues are not searched."
        )
        raise typer.Exit(1)
    return resolved


def read_stdin_options(options: dict[str, str | None]) -> dict[str, str | None]:
    """Return ``options`` with the value ``-`` replaced by the text on stdin.

    ``options`` maps each option as the user typed it, such as ``--notes``, to its
    value. One final newline is removed from the text. Prints an error that names the
    option and exits 1 when two values are ``-``, or when stdin is a terminal, is
    empty, or is not UTF-8. Call it before the first write.
    """
    from ._json_state import echo_error

    names = [name for name, value in options.items() if value == "-"]
    if not names:
        return options
    if len(names) > 1:
        echo_error(
            f"Only one option can read stdin with -, got {', '.join(names)}. "
            f"Set each other option with its own command: "
            f"dcat update <id> {names[1]} -"
        )
        raise typer.Exit(1)

    name = names[0]
    if sys.stdin is None or sys.stdin.isatty():
        echo_error(f"{name} - reads stdin, but no text is piped to it")
        raise typer.Exit(1)
    # Bytes, because a text stream uses the locale's encoding.
    try:
        text = sys.stdin.buffer.read().decode("utf-8")
    except UnicodeDecodeError as e:
        echo_error(f"{name} - reads stdin, but the text is not valid UTF-8")
        raise typer.Exit(1) from e
    if not text.strip():
        echo_error(f"{name} - reads stdin, but stdin is empty")
        raise typer.Exit(1)
    if text.endswith("\n"):
        text = text[:-1].removesuffix("\r")
    return {**options, name: text}


def apply_to_each(
    ids: list[str],
    op: Callable[[str], None],
    *,
    verb: str,
) -> bool:
    """Apply ``op`` to each id, recording errors with a verb prefix.

    Returns True if any iteration raised. Each error is reported via
    :func:`echo_error` as ``"{verb} {id}: {exc}"``. The caller typically
    raises ``typer.Exit(1)`` when this returns True.
    """
    from ._json_state import echo_error

    has_errors = False
    for id_ in ids:
        try:
            op(id_)
        except Exception as e:
            echo_error(f"{verb} {id_}: {e}")
            has_errors = True
    return has_errors


class BatchingStore(Protocol):
    """A store whose writes can be deferred into one flush."""

    def batch(self) -> AbstractContextManager[None]: ...


def apply_to_each_in_batch(
    store: BatchingStore,
    ids: list[str],
    op: Callable[[str], Callable[[], None]],
    *,
    verb: str,
) -> bool:
    """Apply ``op`` to each id in one batch and report success after the flush.

    ``op`` mutates and returns a callable that prints its success output.
    Nothing is written to disk until the batch flushes, and the ``pre_write_hook`` only
    runs then, so printing inside ``op`` would claim writes that a rejection then
    discards. A rejection prints only the error and none of the collected success
    output. Per-id errors are reported as they happen, as in
    :func:`apply_to_each`. Returns True if any id or the flush failed.
    """
    from dogcat.write_hook import WriteHookRejectedError

    from ._json_state import echo_error

    reports: list[Callable[[], None]] = []

    def _collect(id_: str) -> None:
        reports.append(op(id_))

    try:
        with store.batch():
            has_errors = apply_to_each(ids, _collect, verb=verb)
    except WriteHookRejectedError as e:
        echo_error(str(e))
        return True
    for report in reports:
        report()
    return has_errors


class SortedGroup(TyperGroup):
    """Typer group that lists commands in alphabetical order."""

    # ctx is Any because typer 0.27 vendors its own click fork and exports no
    # public name for the vendored Context that TyperGroup.list_commands takes;
    # the public typer.Context is a subclass, which would narrow the override.
    # Verified against typer 0.27.1.
    def list_commands(self, ctx: Any) -> list[str]:
        """Return commands sorted alphabetically."""
        return sorted(super().list_commands(ctx))


@functools.lru_cache(maxsize=1)
def get_default_operator() -> str:
    """Get the default user (the name recorded on a change).

    Tries to get the git config user.email first, falls back to machine username.

    Returns:
        User email from git config, or machine username as fallback.
    """
    import dogcat.git as git_helpers

    email = git_helpers.user_email()
    if email:
        return email
    return getpass.getuser()


def my_identities() -> frozenset[str]:
    """Return every name that the current user's changes are recorded under.

    This is ``my_identities`` from the global config and the current
    :func:`get_default_operator`, so the config key is optional.
    """
    from dogcat.global_config import load_global_config

    return frozenset({*load_global_config().my_identities, get_default_operator()})


def is_gitignored(path: str) -> bool:
    """Check if a path is covered by .gitignore.

    Returns True if the path is gitignored, False otherwise (including
    when not in a git repo or git is not available).
    """
    import dogcat.git as git_helpers

    return git_helpers.is_path_ignored(path)


def walkup_find_store(start_dir: str | None = None) -> str | None:
    """Walk upward from start_dir looking for a .dogcatrc or .dogcats/.

    The walk is bounded by :func:`dogcat.config.get_rc_walkup_boundary` (git toplevel by
    default, or ``$HOME``) to prevent a planted ``/tmp/.dogcatrc`` from re-rooting
    commands without a message. Set ``DCAT_RC_WALKUP_UNRESTRICTED=1`` to fall back to
    legacy behavior.

    Unlike :func:`find_dogcats_dir` this applies no fallback: it returns
    None when the walk exhausts without finding a store, so callers can
    test "would this directory resolve locally?" without triggering the
    side effects of using the global default store (stderr notice, resolution marker).

    Args:
        start_dir: Directory to start searching from (default: current directory)

    Returns:
        Path to the store directory, or None if the walk found nothing.

    Raises:
        SystemExit: With code 1 (after printing to stderr) when a
            ``.dogcatrc`` encountered on the walk is malformed / unparseable
            or points at a nonexistent directory. Such a walk terminates the
            process rather than returning None, so the return type covers
            only the "walked cleanly" outcomes.
    """
    from dogcat.config import get_rc_walkup_boundary

    current = Path.cwd() if start_dir is None else Path(start_dir).resolve()
    boundary = get_rc_walkup_boundary(current)

    while True:
        # Check for .dogcatrc first
        rc_candidate = current / DOGCATRC_FILENAME
        if rc_candidate.is_file():
            return _store_from_rc(rc_candidate)

        # Fall back to .dogcats/ directory
        candidate = current / ".dogcats"
        if candidate.is_dir():
            return str(candidate)

        parent = current.parent
        if parent == current:
            # Reached filesystem root without finding a store.
            return None
        if boundary is not None and current == boundary:
            # Stop at the boundary; do not trust ancestors above it.
            return None
        current = parent


def _store_from_rc(rc_path: Path) -> str:
    """Return the store that the .dogcatrc at ``rc_path`` names.

    Raises:
        SystemExit: With code 1 (after printing to stderr) when the file is
            malformed, names a directory owned by another user, or names a
            directory that does not exist.
    """
    from dogcat.config import refuse_if_rc_target_cross_user

    try:
        target = parse_dogcatrc(rc_path)
        refuse_if_rc_target_cross_user(rc_path, target)
    except ValueError as e:
        typer.echo(f"Error: {e}", err=True)
        raise SystemExit(1) from e
    if not target.is_dir():
        typer.echo(
            f"Error: {DOGCATRC_FILENAME} points to nonexistent directory: {target}",
            err=True,
        )
        raise SystemExit(1)
    return str(target)


def find_dogcats_dir(start_dir: str | None = None) -> str:
    """Find .dogcats directory by searching upward from start_dir.

    Checks for .dogcatrc first (external directory reference), then falls back
    to searching for .dogcats/ directly. If the upward walk fails, checks the
    main git worktree root (via ``git rev-parse --git-common-dir``) so that
    linked worktrees transparently share the main tree's .dogcats directory,
    then the global default store.

    Args:
        start_dir: Directory to start searching from (default: current directory)

    Returns:
        Path to .dogcats directory, or ".dogcats" if not found

    Raises:
        SystemExit: Propagated from :func:`walkup_find_store` when a
            ``.dogcatrc`` on the walk is malformed or points at a
            nonexistent directory.
    """
    found = walkup_find_store(start_dir)
    if found is not None:
        return found
    return _fallback_to_global_or_default()


def _fallback_to_global_or_default() -> str:
    """Try git worktree, then global config default_storage, then ``.dogcats``.

    The global default store (``resolve_global_fallback``) applies only when
    the configured path exists, records that resolution went through it,
    and prints a one-time stderr notice. Otherwise returns the literal
    ``.dogcats`` (current behavior).
    """
    from dogcat.global_config import resolve_global_fallback

    worktree = _find_dogcats_via_worktree()
    if worktree is not None:
        return worktree

    return resolve_global_fallback() or ".dogcats"


def _find_dogcats_via_worktree() -> str | None:
    """Check the main git worktree root for a .dogcatrc or a .dogcats directory.

    In a linked worktree, ``git rev-parse --git-common-dir`` points back to
    the main worktree's ``.git`` directory.  We resolve the main worktree root
    from that and look for ``.dogcatrc``, then ``.dogcats``, there.

    Returns:
        Path to .dogcats directory, or None if not found or not in a git repo.

    Raises:
        SystemExit: From :func:`_store_from_rc`, when the main worktree's
            ``.dogcatrc`` is malformed or points at a nonexistent directory.
    """
    import dogcat.git as git_helpers

    common_git_dir = git_helpers.common_dir()
    if common_git_dir is None:
        return None

    # --git-common-dir returns the path to the shared .git directory.
    # The main worktree root is its parent.
    main_worktree_root = common_git_dir.resolve().parent
    # .dogcatrc first, as in walkup_find_store: next to a .dogcatrc, .dogcats/ may
    # contain only config.local.toml, and is then not the store.
    rc_candidate = main_worktree_root / DOGCATRC_FILENAME
    if rc_candidate.is_file():
        return _store_from_rc(rc_candidate)
    candidate = main_worktree_root / ".dogcats"
    if candidate.is_dir():
        return str(candidate)
    return None


def resolve_dogcats_dir(dogcats_dir: str) -> str:
    """Return ``dogcats_dir`` if it exists, otherwise walk up to find one.

    Thin wrapper around :func:`find_dogcats_dir` for callers that have a pre-resolved
    candidate dir and only need to walk up when it's missing.
    """
    if Path(dogcats_dir).is_dir():
        return dogcats_dir
    return find_dogcats_dir()


def get_storage(
    dogcats_dir: str = ".dogcats",
    create_dir: bool = False,
) -> JSONLStorage:
    """Get or create storage instance.

    If dogcats_dir doesn't exist in current directory, searches upward
    to find it (similar to how git finds .git).

    Args:
        dogcats_dir: Path to .dogcats directory.
        create_dir: If True, create the directory if it doesn't exist.

    Returns:
        JSONLStorage instance
    """
    from dogcat.branch_store import active_branch_storage

    # Under ``--branch`` every command reads and writes the target branch's
    # scratch copy instead (see cli/_branch.py).
    branch_storage = active_branch_storage()
    if branch_storage is not None:
        return branch_storage

    # Always resolve via find_dogcats_dir() to respect .dogcatrc priority
    # over a local .dogcats/ directory (which may only contain config.local.toml)
    if not create_dir and dogcats_dir == ".dogcats":
        dogcats_dir = find_dogcats_dir()
    return JSONLStorage(f"{dogcats_dir}/issues.jsonl", create_dir=create_dir)


def get_storage_or_exit(dogcats_dir: str = ".dogcats") -> JSONLStorage:
    """Return the storage, or print a one-line error and exit 1.

    For commands that open the store outside a ``try`` block, where a missing store
    would otherwise print a traceback.
    """
    from ._json_state import echo_error

    try:
        return get_storage(dogcats_dir)
    except (ValueError, OSError) as e:
        echo_error(str(e))
        raise typer.Exit(1) from e


def open_archive_or_exit(storage: JSONLStorage) -> StoreWithArchive:
    """Read the archive of ``storage``, or print a one-line error and exit 1."""
    from dogcat.archive_reader import StoreWithArchive

    from ._json_state import echo_error

    try:
        return StoreWithArchive(storage)
    except OSError as e:
        echo_error(f"Cannot read the archive: {e}")
        raise typer.Exit(1) from e


def archived_hint(storage: JSONLStorage) -> str:
    """Return a sentence that names --archived, if the store has archive files.

    Looks at the file names only, and opens no archive file.
    """
    from dogcat.archive_reader import archive_files

    if not archive_files(storage.dogcats_dir):
        return ""
    return ". Use --archived to look in the archive too"


def check_agent_manual_exclusive(*, agent_only: bool, manual_only: bool) -> None:
    """Reject --agent-only combined with --manual."""
    if agent_only and manual_only:
        msg = "--agent-only and --manual are mutually exclusive"
        raise typer.BadParameter(
            msg,
        )


def resolve_limit(
    limit_arg: int | None,
    limit_opt: int | None,
    default: int | None = None,
) -> int | None:
    """Coalesce positional ``LIMIT`` and ``--limit`` and reject negatives.

    ``limit_arg or limit_opt`` (the previous pattern) treats ``0`` as falsy, skipping
    truncation without an error, and passes ``-1`` on to ``issues[:-1]`` which drops the
    last item.
    """
    value = limit_arg if limit_arg is not None else limit_opt
    if value is None:
        return default
    if value < 0:
        msg = f"--limit must be >= 0 (got {value})"
        raise typer.BadParameter(msg)
    return value


def check_comments_exclusive(*, has_comments: bool, without_comments: bool) -> None:
    """Reject --has-comments combined with --without-comments."""
    if has_comments and without_comments:
        msg = "--has-comments and --without-comments are mutually exclusive"
        raise typer.BadParameter(
            msg,
        )


def _issue_type_names(issue: Issue) -> set[str]:
    """Return the type names a filter can use for ``issue``.

    A type written by a newer dcat is loaded as ``unknown``, and ``--json`` prints
    the original name. A filter accepts both.
    """
    from dogcat.models import enum_wire_value

    original = enum_wire_value(issue.issue_type, issue.unknown_values, "issue_type")
    return {issue.issue_type.value, str(original)}


def _check_type_filters(
    types: Iterable[str], issues: list[Issue], storage: JSONLStorage | None
) -> None:
    """Raise ValueError for a type that neither this dcat nor the store has.

    ``issues`` is checked too, since it can contain archived issues.
    """
    from dogcat.constants import TYPE_VALUES_HELP
    from dogcat.models import IssueType

    known = {member.value for member in IssueType}
    unrecognized = [value for value in types if value not in known]
    if not unrecognized:
        return
    candidates = [*issues, *(storage.list() if storage is not None else [])]
    used = {name for issue in candidates for name in _issue_type_names(issue)}
    for value in unrecognized:
        if value not in used:
            msg = f"Invalid type '{value}'. Valid values: {TYPE_VALUES_HELP}."
            raise ValueError(msg)


def apply_common_filters(
    issues: list[Issue],
    *,
    issue_type: str | None = None,
    exclude_types: Iterable[str] | None = None,
    priority: int | None = None,
    label: str | None = None,
    owner: str | None = None,
    parent: str | None = None,
    no_parent: bool = False,
    namespace: str | None = None,
    agent_only: bool = False,
    manual_only: bool = False,
    has_comments: bool = False,
    without_comments: bool = False,
    all_namespaces: bool = False,
    dogcats_dir: str | None = None,
    storage: JSONLStorage | None = None,
) -> list[Issue]:
    """Apply common filters to a list of issues.

    This is a shared helper to avoid duplicating filter logic across
    list commands (ready, blocked, in-progress, etc.), search, and export.

    Raises:
        ValueError: If ``issue_type`` or ``exclude_types`` has an invalid type.
            Pass ``storage`` so that a type used by any issue in it is accepted.
    """
    from dogcat.config import get_namespace_filter
    from dogcat.constants import parse_labels

    check_agent_manual_exclusive(agent_only=agent_only, manual_only=manual_only)
    check_comments_exclusive(
        has_comments=has_comments, without_comments=without_comments
    )

    excluded = set(exclude_types or ())
    _check_type_filters(
        [*([issue_type] if issue_type else []), *sorted(excluded)], issues, storage
    )
    if issue_type:
        issues = [i for i in issues if issue_type in _issue_type_names(i)]
    if excluded:
        issues = [i for i in issues if excluded.isdisjoint(_issue_type_names(i))]
    if priority is not None:
        issues = [i for i in issues if i.priority == priority]
    if label:
        labels_filter = set(parse_labels(label))
        issues = [i for i in issues if labels_filter.issubset(set(i.labels or []))]
    if owner:
        issues = [i for i in issues if i.owner == owner]
    if parent and storage:
        resolved_parent = storage.resolve_id(parent)
        if resolved_parent:
            child_ids = {c.full_id for c in storage.get_children(resolved_parent)}
            issues = [
                i
                for i in issues
                if i.full_id == resolved_parent or i.full_id in child_ids
            ]
    if no_parent:
        issues = [i for i in issues if i.parent is None]
    if agent_only:
        issues = [i for i in issues if not is_manual_issue(i.metadata)]
    if manual_only:
        issues = [i for i in issues if is_manual_issue(i.metadata)]
    if has_comments:
        issues = [i for i in issues if i.comments]
    if without_comments:
        issues = [i for i in issues if not i.comments]

    # Namespace filtering (skip if --all-namespaces)
    if not all_namespaces and dogcats_dir:
        ns_filter = get_namespace_filter(dogcats_dir, namespace)
        if ns_filter is not None:
            issues = [i for i in issues if ns_filter(i.namespace)]

    return issues


def parse_duration(value: str) -> datetime:
    """Parse a relative duration string into an absolute datetime.

    Accepted formats: Nd (days), Nw (weeks), Nm (months as 30d).
    Also accepts ISO8601 date strings directly.

    Returns:
        The snooze expiry as an absolute, timezone-aware datetime.

    Raises:
        ValueError: If the format is not recognized.
    """
    import re
    from datetime import timedelta

    stripped = value.strip()
    # Relative regex matches case-insensitively (7d / 7D both work),
    # but ISO parsing must use the original-case string because
    # ``datetime.fromisoformat`` only accepts uppercase ``Z``. Without
    # this, ``dcat snooze 2026-04-25T00:00:00Z`` was rejected.
    match = re.fullmatch(r"(\d+)([dwmDWM])", stripped)
    if match:
        amount = int(match.group(1))
        unit = match.group(2).lower()
        if unit == "d":
            days = amount
        elif unit == "w":
            days = amount * 7
        else:  # unit == "m"
            days = amount * 30
        # Cap snooze duration at ~100 years: a typo
        # like 999999999999d would otherwise OverflowError inside
        # timedelta, and a far-future snooze permanently orphans the
        # issue from list views.
        max_days = 365 * 100
        if days > max_days:
            msg = (
                f"Duration too far in the future ({amount}{unit} > "
                f"{max_days}d / 100y). Use a shorter span or "
                f"`dcat update <id> --status deferred` instead."
            )
            raise ValueError(msg)
        return datetime.now().astimezone() + timedelta(days=days)

    # Try ISO8601 date/datetime — accept trailing ``Z`` as +00:00.
    iso = stripped[:-1] + "+00:00" if stripped.endswith("Z") else stripped
    try:
        dt = datetime.fromisoformat(iso)
    except ValueError:
        pass
    else:
        if dt.tzinfo is None:
            # Use the local zoneinfo (DST-aware) rather than the fixed
            # offset of ``datetime.now()``: a snooze a few months out
            # would otherwise stamp the wrong offset across a DST
            # transition.
            try:
                from zoneinfo import ZoneInfo

                local_tz_name = (
                    datetime.now().astimezone().tzname()  # e.g. "CEST"
                )
                # tzname() values like "CEST" are unparseable by
                # ZoneInfo. Fall back to the system tz on error.
                local_tz = ZoneInfo(local_tz_name) if local_tz_name else None
            except (ImportError, Exception):
                local_tz = None
            if local_tz is None:
                local_tz = datetime.now().astimezone().tzinfo
            dt = dt.replace(tzinfo=local_tz)
        return dt

    msg = (
        f"Invalid duration '{value}'. "
        "Use relative (e.g. 7d, 2w, 1m) or ISO8601 date (e.g. 2026-04-01)."
    )
    raise ValueError(msg)


def parse_since(value: str) -> datetime:
    """Parse a ``--since`` date into local midnight, timezone-aware.

    Raises:
        typer.BadParameter: If ``value`` is not a ``YYYY-MM-DD`` date.
    """
    from datetime import date

    try:
        day = date.fromisoformat(value.strip())
    except ValueError:
        msg = f"--since expects YYYY-MM-DD (got '{value}')"
        raise typer.BadParameter(msg) from None
    return datetime(day.year, day.month, day.day).astimezone()


def is_since(timestamp: datetime | str, since: datetime) -> bool:
    """Return whether ``timestamp`` is at or after ``since``.

    Accepts the ISO string an :class:`EventRecord` has or the
    ``datetime`` on an :class:`Issue`. A naive value — records from before timestamps
    had an offset — is read as local time.
    """
    ts = datetime.fromisoformat(timestamp) if isinstance(timestamp, str) else timestamp
    if ts.tzinfo is None:
        ts = ts.astimezone()
    return ts >= since


def _parse_priority_value(value: str) -> int:
    """Parse a priority value that can be an int (0-4), pINT (p0-p4), or a name.

    Accepted names: critical (0), high (1), medium (2), low (3), minimal (4).

    Returns the priority as an integer.
    Raises ValueError if the format is invalid.
    """
    raw = value.strip().lower()
    if raw in PRIORITY_NAMES:
        return PRIORITY_NAMES[raw]
    raw = raw.removeprefix("p")
    try:
        priority = int(raw)
    except ValueError:
        names = ", ".join(PRIORITY_NAMES)
        msg = f"Invalid priority '{value}'. Use 0-4, p0-p4, or a name ({names})."
        raise ValueError(msg) from None
    if priority < 0 or priority > 4:
        msg = f"Invalid priority '{value}'. Must be 0-4."
        raise ValueError(msg)
    return priority


# (shorthand-kind, lookup-set, case-sensitive). Order matters for resolution
# precedence in `_classify_shorthand`: priority is checked first.
_SHORTHAND_KINDS: tuple[tuple[str, frozenset[str], bool], ...] = (
    ("priority", frozenset(PRIORITY_SHORTHANDS), True),
    ("type", frozenset(TYPE_SHORTHANDS), False),
    ("status", frozenset(STATUS_SHORTHANDS), False),
)


def _classify_shorthand(value: str) -> str | None:
    """Return the shorthand kind ("priority"/"type"/"status") or None.

    Single lookup over ``_SHORTHAND_KINDS``; callers compare the returned
    kind rather than asking one predicate per kind. Add a shorthand family to that tuple
    and every caller recognizes it.
    """
    if len(value) != 1:
        return None
    for kind, lookup, case_sensitive in _SHORTHAND_KINDS:
        key = value if case_sensitive else value.lower()
        if key in lookup:
            return kind
    return None


def _is_shorthand(value: str) -> bool:
    """Check if a string is any shorthand (priority, type, or status)."""
    return _classify_shorthand(value) is not None


def _is_invalid_single_char(value: str) -> bool:
    """Check if a value is a single char that's not a valid shorthand."""
    return len(value) == 1 and value.lower() not in ALL_SHORTHANDS


class ParsedCreateArgs(NamedTuple):
    """Positional create-args parsed into title + optional shorthands.

    A NamedTuple so existing ``title, priority, ... = _parse_args_for_create``
    unpacking still works while giving the fields names.
    """

    title: str
    priority: int | None
    issue_type: str | None
    status: str | None


def _parse_args_for_create(
    args: list[str | None],
    *,
    allow_shorthands: bool = True,
) -> ParsedCreateArgs:
    """Parse positional args for title, priority, type, and status.

    Args:
        args: Positional arguments from the CLI.
        allow_shorthands: If False, valid shorthands raise ValueError directing
            the user to ``dcat c``.

    Returns:
        A :class:`ParsedCreateArgs` (title, priority, issue_type, status).
    Raises: ValueError if arguments are ambiguous or invalid.
    """
    title_parts: list[str] = []
    priority_sh = None
    type_sh = None
    status_sh = None

    for arg in args:
        if arg is None:
            continue
        kind = _classify_shorthand(arg)
        if not allow_shorthands and kind is not None:
            msg = (
                "Shorthands are only available with 'dcat c'. "
                "Use --type/--priority/--status flags instead."
            )
            raise ValueError(msg)
        if kind == "priority" and priority_sh is None:
            priority_sh = int(arg)
        elif kind == "type" and type_sh is None:
            type_sh = TYPE_SHORTHANDS[arg.lower()]
        elif kind == "status" and status_sh is None:
            status_sh = STATUS_SHORTHANDS[arg.lower()]
        elif _is_invalid_single_char(arg):
            valid_types = ", ".join(sorted(TYPE_SHORTHANDS.keys()))
            valid_statuses = ", ".join(sorted(STATUS_SHORTHANDS.keys()))
            msg = (
                f"Invalid shorthand '{arg}'. "
                f"Valid priority: 0-4, valid type: {valid_types}, "
                f"valid status: {valid_statuses}"
            )
            raise ValueError(
                msg,
            )
        else:
            title_parts.append(arg)

    title = " ".join(title_parts) if title_parts else ""

    # Validate: title must not be a single-char shorthand (ambiguous)
    # e.g., "dcat c b 0 b" would make second "b" the title, which is confusing
    if title and len(title) == 1 and _is_shorthand(title):
        msg = (
            f"Ambiguous arguments: '{title}' looks like a shorthand "
            "but was used as title. Use a longer title or explicit "
            "--type/--priority/--status options."
        )
        raise ValueError(msg)

    return ParsedCreateArgs(title, priority_sh, type_sh, status_sh)
