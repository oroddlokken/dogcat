"""Documentation commands for dogcat CLI."""

from __future__ import annotations

from pathlib import Path
from typing import IO, TYPE_CHECKING, Any

import typer

from dogcat.config import load_config
from dogcat.constants import (
    GITATTRIBUTES_ENTRY,
    GITATTRIBUTES_LEGACY_ENTRIES,
    GITATTRIBUTES_PROBE_PATHS,
    MERGE_DRIVER_ATTR,
    MERGE_DRIVER_CMD,
    MERGE_DRIVER_GIT_KEY,
    MERGE_DRIVER_GIT_NAME_KEY,
    MERGE_DRIVER_NAME,
)

from ._health import HealthCheck
from ._helpers import SortedGroup, find_dogcats_dir
from ._json_state import echo_error, is_json, set_json
from ._list_options import (
    JsonOpt,
)

if TYPE_CHECKING:
    from collections.abc import Callable


def _write_records(
    records: list[dict[str, Any]],
) -> Callable[[IO[bytes]], int]:
    """Return a write_fn for ``atomic_rewrite_jsonl`` that dumps ``records``."""
    import meteorjson as orjson

    def writer(f: IO[bytes]) -> int:
        for record in records:
            f.write(orjson.dumps(record))
            f.write(b"\n")
        return len(records)

    return writer


# Sub-app for 'dcat git' subcommands
git_app = typer.Typer(
    help="Install and check the JSONL merge driver; resolve conflicts.",
    no_args_is_help=True,
    cls=SortedGroup,
)

_GIT_GUIDE_TEXT = """\
╔════════════════════════════════════════════════════════════════════════════╗
║                       DOGCAT + GIT INTEGRATION GUIDE                       ║
╚════════════════════════════════════════════════════════════════════════════╝

── Committing .dogcats ─────────────────────────────────────────────────────

  The .dogcats/ directory contains your issue data. To share issues with
  your team, commit it to your git repository:

    $ git add .dogcats/
    $ git commit -m "Add issue tracking with dogcat"

  From then on, treat .dogcats/ like any other tracked directory — commit
  changes alongside the code they relate to.

── Merge Driver ───────────────────────────────────────────────────────────

  dcat includes a JSONL merge driver that auto-resolves most merge
  conflicts. Install it with:

    $ dcat git setup

  This configures git to use dogcat's merge driver for .dogcats/**/*.jsonl
  files. Without the driver, git's default text merge reports a conflict when two
  branches change the same area of the issue file, for example when both append records
  at its end.

── Merge Semantics & Concurrent Edits ─────────────────────────────────────

  For issues the merge driver keeps one whole record: the one with the
  higher status rank, or, when both statuses have the same rank, the one with the later
  updated_at (last-writer-wins, LWW). The rule for each record type:

  • Issues: the record with the higher status rank is kept (draft < active < closed <
    tombstone); between statuses of the same rank, last-writer-wins by updated_at. An
    older close or tombstone is never reverted by a newer concurrent edit that left the
    issue active. If only one branch changed the issue, its record is kept, and a
    reopen is kept over the close that it undid. The entire record is kept, except that
    the comments of both branches are merged: if branch A edits the title and branch B
    edits the priority (with a later timestamp), B's record is kept and A's title edit
    is lost.

  • Dependencies & Links: Three-way merge with add/remove semantics.

  • Events: the union of both sides' records, deduplicated by identity.

  To list the issues that both branches edited, after a merge:

    $ dcat doctor --post-merge

  This shows which fields were affected and their values on each branch,
  helping you identify unintended data loss. If the merge dropped an edit you want, set
  the field again with 'dcat update'.

── Resolving Merge Conflicts ───────────────────────────────────────────────

  Git runs the merge driver during a rebase as well as a merge. In a clone where the
  driver is not configured, either one can leave conflict markers in the JSONL. When
  that happens:

    $ dcat git rebase

  This auto-resolves JSONL conflicts using the same record-level logic
  as the merge driver, then stages the resolved files. Continue with:

    $ git rebase --continue

  One caveat, for issues, dependencies and links. Distinguishing a record that
  one branch removed from a record that the other branch added needs the common
  ancestor. The command reads it from index stage 1 while the rebase is conflicted, or
  from the ||||||| section if you run with merge.conflictStyle=diff3. Where neither
  exists it merges both sides as a union, which can restore a deleted dependency or an
  archived issue and can close an issue that one branch reopened. It prints a warning
  for each such file. Events are unaffected.

── Using .gitignore ────────────────────────────────────────────────────────

  To keep your issues out of git, add .dogcats/ to .gitignore:

    echo ".dogcats/" >> .gitignore

── Best Practices ──────────────────────────────────────────────────────────

  1. Commit issue changes with related code:
       $ git add src/fix.py .dogcats/
       $ git commit -m "Fix login timeout bug"

     When .dogcats/issues.jsonl also contains unrelated uncommitted issues, stage only
     the one this commit closes, and commit with no pathspec:
       $ git add src/fix.py
       $ dcat stage <id>
       $ git commit -m "Fix login timeout bug"

  2. Review .dogcats/ diffs in PRs.

── Quick Reference ─────────────────────────────────────────────────────────

  Install merge driver:   dcat git setup
  Check configuration:    dcat git check
  Commit issues:          git add .dogcats/ && git commit
  Commit one issue:       dcat stage <id> && git commit
  Ignore issues:          echo ".dogcats/" >> .gitignore
  Validate issue data:    dcat doctor
  Log issue history:      git log --oneline -- .dogcats/

── CI Validation ──────────────────────────────────────────────────────

  Add a CI step that runs this whenever .dogcats/ files change:

    dcat doctor          # exits 0 on success, 1 on errors

  It catches malformed lines and invalid references before
  merge. Make sure dogcat is installable in CI (e.g. via pyproject.toml
  or requirements.txt).

  The dogcat source repo contains a GitHub Actions workflow that does exactly this, at
  .github/workflows/validate-issues.yml. It is not part of the installed package — clone
  the repo to copy it, or write the step yourself from the command above.
"""


def _stage_records(
    jsonl_path: Path,
    repo_root: Path | None,
    stage: int,
) -> list[dict[str, Any]] | None:
    """Read one version of ``jsonl_path`` out of the index.

    While a merge or rebase is conflicted, git keeps the common ancestor of
    every conflicted path in stage 1 of the index, ours in stage 2 and theirs in stage
    3. The markers in the file cannot replace them. Under git's default
    ``merge.conflictStyle`` there is no ``|||||||`` section, and without a base a merge
    restores what one side deleted. And git applies a change that only one
    side made outside the markers, where it looks like a line of both sides.

    Returns None when there is no such stage to read: no conflicted operation in
    progress, an add/add conflict where the path has no common ancestor,
    a store outside the repository, or git unavailable.
    """
    if repo_root is None:
        return None

    import dogcat.git as git_helpers
    from dogcat.merge_driver import parse_jsonl_bytes

    try:
        relative = jsonl_path.resolve().relative_to(repo_root.resolve())
    except ValueError:
        return None
    ref = f":{stage}:{relative.as_posix()}"
    raw = git_helpers.show_file(ref, cwd=repo_root)
    if raw is None:
        return None
    return parse_jsonl_bytes(raw, ref)


def _conflict_sides(
    jsonl_path: Path,
    repo_root: Path | None,
    marked: tuple[list[dict[str, Any]], ...],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Return base, ours and theirs of a conflicted file.

    They come from the index. ``marked`` are the three that were read from the conflict
    markers, for a file that has no stages. A record in the file that is in no stage was
    written after the conflict, by a ``dcat`` command, and is added to ours.
    """
    import meteorjson as orjson

    base, ours, theirs = (_stage_records(jsonl_path, repo_root, n) for n in (1, 2, 3))
    if ours is None or theirs is None:
        marked_base, marked_ours, marked_theirs = marked
        return marked_base or base or [], marked_ours, marked_theirs

    def _key(record: dict[str, Any]) -> bytes:
        return orjson.dumps(record, option=orjson.OPT_SORT_KEYS)

    known = {_key(record) for side in (base or [], ours, theirs) for record in side}
    added = {_key(record): record for side in marked for record in side}
    new = [record for key, record in added.items() if key not in known]
    return base or [], [*ours, *new], theirs


def _needs_a_base(records: list[dict[str, Any]]) -> bool:
    """Report whether ``records`` contain a record type whose merge reads the base.

    Those are issues, dependencies and links: base tells a removed record from a new
    one, and a reopened issue from one that was never closed. The other record types
    resolve by union, so a missing base does not change their result.
    """
    from dogcat.models import classify_record

    return any(classify_record(r) in ("issue", "dependency", "link") for r in records)


def _install_gitattributes_entry(content: str) -> tuple[str, str]:
    """Return ``(new_content, action)`` for installing :data:`GITATTRIBUTES_ENTRY`.

    ``action`` is one of ``"present"``, ``"replaced"`` or ``"added"``.

    A line dcat itself wrote before the pattern was widened is rewritten in
    place, and a duplicate of the current entry is dropped, so an upgraded
    checkout ends with exactly one dogcat entry instead of accumulating one
    per upgrade. Every other line is kept unchanged, including a
    hand-written pattern equivalent to ours — in the worst case the file has a second,
    equivalent line, which is better than deleting a rule of the user's without saying
    so.

    The terminator of each kept line is not changed, so a CRLF file stays CRLF and a
    mixed-ending file keeps the same mix of endings. Rejoining on LF instead turned the
    one-line rewrite into a whole-file diff on a CRLF checkout; picking
    one dominant ending would do the same to the minority lines of a mixed file.
    ``content`` must therefore be passed in with its line endings unconverted — read the
    file with ``newline=""``, since ``read_text()`` converts CRLF to LF before this
    function receives it.
    """
    kept: list[str] = []
    endings: list[str] = []
    seen_entry = False
    changed = False
    for raw in content.splitlines(keepends=True):
        text = raw.rstrip("\r\n")
        ending = raw[len(text) :]
        if ending:
            endings.append(ending)
        normalized = " ".join(text.split())
        if normalized in GITATTRIBUTES_LEGACY_ENTRIES:
            normalized = GITATTRIBUTES_ENTRY
            text = GITATTRIBUTES_ENTRY
            changed = True
        if normalized == GITATTRIBUTES_ENTRY:
            if seen_entry:
                changed = True
                continue
            seen_entry = True
        kept.append(text + ending)

    if not seen_entry:
        # Only the appended line needs an ending chosen for it, so the file's most
        # common ending is used; a tie or an empty file uses LF.
        crlf = endings.count("\r\n")
        newline = "\r\n" if crlf > len(endings) - crlf else "\n"
        # A file already ending in a newline would get a blank line from an
        # unconditional separator; one not ending in a newline needs it.
        separator = "" if not content or content.endswith(("\n", "\r")) else newline
        return f"{content}{separator}{GITATTRIBUTES_ENTRY}{newline}", "added"
    if not changed:
        return content, "present"
    return "".join(kept), "replaced"


def _git_repo_root() -> Path | None:
    """Return the git repository root, or ``None`` if not inside a repo."""
    import dogcat.git as git_helpers

    return git_helpers.repo_root()


def _gitattributes_coverage(root: Path) -> str:
    """Classify how many probe paths .gitattributes assigns to the JSONL merge driver.

    Returns ``"full"`` (every probe path resolves to the driver),
    ``"partial"`` (some do, some don't — what a pre-widening
    ``.dogcats/*.jsonl`` entry produces, since a glob without ``**`` does not
    cross a directory separator) or ``"none"``.

    Asks ``git check-attr`` rather than reading the file, because the text looks the
    same either way: the narrow entry still contains ``merge=dcat-jsonl``, so a
    substring test reports it as configured while the archive files merge with git's
    default text driver. Going through git also accepts a pattern the user
    wrote by hand that has the same effect as :data:`GITATTRIBUTES_ENTRY`.

    Falls back to that substring test only when git cannot answer at all
    (no git binary, or not in a repository), where it can distinguish
    ``"none"`` from ``"full"`` and nothing finer.
    """
    import dogcat.git as git_helpers

    values = git_helpers.check_attr("merge", list(GITATTRIBUTES_PROBE_PATHS), cwd=root)
    if values is not None:
        covered = sum(
            values.get(path) == MERGE_DRIVER_ATTR for path in GITATTRIBUTES_PROBE_PATHS
        )
        if covered == len(GITATTRIBUTES_PROBE_PATHS):
            return "full"
        return "partial" if covered else "none"

    gitattrs = root / ".gitattributes"
    if gitattrs.exists() and f"merge={MERGE_DRIVER_ATTR}" in gitattrs.read_text():
        return "full"
    return "none"


def _run_git_checks() -> tuple[bool, dict[str, HealthCheck]]:
    """Run the git checks and return (all_passed, checks).

    Shared logic used by both ``dcat git check`` and ``dcat prime --opinionated``.
    Returns typed :class:`HealthCheck` rows so every renderer reads them by
    attribute (pyright-checked) instead of untyped string keys.
    """
    checks: dict[str, HealthCheck] = {}
    all_passed = True

    repo_root = _git_repo_root()
    in_git_repo = repo_root is not None
    checks["git_repo"] = HealthCheck(
        description="Inside a git repository",
        fail_description="Not in a git repository",
        passed=in_git_repo,
        fix="Run 'git init' to initialize a git repository",
    )
    if not in_git_repo:
        all_passed = False

    # Resolve paths relative to repo root (fall back to CWD if not in a repo)
    root = repo_root or Path()

    lock_ignored = False
    gitignore = root / ".gitignore"
    if gitignore.exists():
        content = gitignore.read_text()
        lock_ignored = ".issues.lock" in content or ".dogcats/" in content
    checks["lock_ignored"] = HealthCheck(
        description=".gitignore ignores .issues.lock",
        fail_description=".gitignore does not include .issues.lock",
        passed=lock_ignored,
        fix="Add '.dogcats/.issues.lock' to .gitignore",
    )
    if not lock_ignored:
        all_passed = False

    dogcats_ignored = False
    if gitignore.exists():
        lines = gitignore.read_text().splitlines()
        dogcats_ignored = any(ln.strip() in (".dogcats/", ".dogcats") for ln in lines)
    checks["dogcats_ignored"] = HealthCheck(
        description=".dogcats/ is not in .gitignore",
        fail_description=".dogcats/ is in .gitignore (not shared with team)",
        passed=not dogcats_ignored,
        fix="Remove '.dogcats/' from .gitignore to share issues with team",
        optional=True,
    )

    import dogcat.git as git_helpers

    driver_value = git_helpers.get_config(MERGE_DRIVER_GIT_KEY) or ""
    driver_correct = driver_value == MERGE_DRIVER_CMD
    checks["merge_driver"] = HealthCheck(
        description="JSONL merge driver is configured",
        fail_description=(
            "JSONL merge driver is not configured"
            if not driver_value
            else f"JSONL merge driver has wrong command: {driver_value}"
        ),
        passed=driver_correct,
        fix="Run 'dcat git setup' to install the merge driver",
    )
    if not driver_correct:
        all_passed = False

    coverage = _gitattributes_coverage(root)
    if coverage == "partial":
        attrs_failure = (
            ".gitattributes merge driver pattern does not match .dogcats/archive/"
        )
        attrs_fix = (
            f"Run 'dcat git setup' to widen the entry to '{GITATTRIBUTES_ENTRY}'"
        )
    else:
        attrs_failure = ".gitattributes is missing JSONL merge driver entry"
        attrs_fix = (
            f"Run 'dcat git setup' or add '{GITATTRIBUTES_ENTRY}' to .gitattributes"
        )
    checks["gitattributes"] = HealthCheck(
        description=(
            ".gitattributes assigns the merge driver to every .dogcats JSONL file"
        ),
        fail_description=attrs_failure,
        passed=coverage == "full",
        fix=attrs_fix,
    )
    if coverage != "full":
        all_passed = False

    return all_passed, checks


def register(app: typer.Typer) -> None:
    """Register documentation commands."""
    app.add_typer(git_app, name="git")

    @git_app.command("guide")
    def git_guide() -> None:
        """Show guide for integrating dogcat with git."""
        typer.echo(_GIT_GUIDE_TEXT)

    @git_app.command("check")
    def git_check(
        json_output: JsonOpt = False,
    ) -> None:
        """Check git-related configuration for dogcat."""
        set_json(json_output)
        import meteorjson as orjson

        dogcats_dir = find_dogcats_dir()
        config = load_config(dogcats_dir)
        if config.git_tracking is False:
            if is_json():
                typer.echo(
                    orjson.dumps(
                        {"status": "skipped", "reason": "git_tracking is disabled"},
                    ).decode(),
                )
            else:
                typer.echo("Git checks are disabled (git_tracking = false).")
                typer.echo(
                    "To enable: dcat config set git_tracking true",
                )
            raise typer.Exit(0)

        all_passed, checks = _run_git_checks()

        # Output
        if is_json():
            output_data = {
                "status": "ok" if all_passed else "issues_found",
                "checks": {
                    name: {
                        "passed": check.passed,
                        "description": check.description,
                        "fix": check.fix if not check.passed else None,
                    }
                    for name, check in checks.items()
                },
            }
            typer.echo(orjson.dumps(output_data, option=orjson.OPT_INDENT_2).decode())
        else:
            typer.echo("\nGit Integration Check\n")
            for check in checks.values():
                is_optional = check.optional
                if check.passed:
                    line = typer.style(f"✓ {check.description}", fg="green")
                elif is_optional:
                    desc = check.fail_description or check.description
                    line = typer.style(f"○ {desc}", fg="yellow")
                else:
                    desc = check.fail_description or check.description
                    line = typer.style(f"✗ {desc}", fg="red")
                typer.echo(line)
                if not check.passed and not is_optional:
                    typer.echo(typer.style(f"  Fix: {check.fix}", fg="yellow"))
                typer.echo()
            if all_passed:
                typer.echo(typer.style("\n✓ All checks passed", fg="green"))
            else:
                typer.echo(
                    typer.style(
                        "\n✗ Some checks failed. See above for fixes.",
                        fg="red",
                    ),
                )

        raise typer.Exit(0 if all_passed else 1)

    @git_app.command("setup")
    def git_setup() -> None:
        """Install the JSONL merge driver for git."""
        # Check we're in a git repo and get repo root
        repo_root = _git_repo_root()
        if repo_root is None:
            echo_error("Not in a git repository")
            raise typer.Exit(1)

        # Configure the merge driver
        import dogcat.git as git_helpers

        if not git_helpers.set_config(MERGE_DRIVER_GIT_KEY, MERGE_DRIVER_CMD):
            echo_error("Failed to set git config for merge driver command")
            raise typer.Exit(1)
        if not git_helpers.set_config(MERGE_DRIVER_GIT_NAME_KEY, MERGE_DRIVER_NAME):
            echo_error("Failed to set git config for merge driver name")
            raise typer.Exit(1)

        # Ensure .gitattributes exists with the merge driver entry at repo root
        gitattrs = repo_root / ".gitattributes"
        entry = GITATTRIBUTES_ENTRY
        if gitattrs.exists():
            # newline="" on both sides: read_text() would convert CRLF to LF before the
            # text is passed to the helper, and write_text() would convert LF to
            # os.linesep on Windows, doubling the \r the helper just preserved.
            with gitattrs.open(newline="") as handle:
                updated, action = _install_gitattributes_entry(handle.read())
            if action == "present":
                typer.echo("✓ .gitattributes already configured")
            else:
                with gitattrs.open("w", newline="") as handle:
                    handle.write(updated)
                if action == "replaced":
                    typer.echo(
                        f"✓ Replaced the pre-widening entry with '{entry}' "
                        "in .gitattributes"
                    )
                else:
                    typer.echo(f"✓ Added '{entry}' to .gitattributes")
        else:
            gitattrs.write_text(f"# Dogcat JSONL merge driver\n{entry}\n")
            typer.echo(f"✓ Created .gitattributes with '{entry}'")

        typer.echo("✓ Merge driver configured in local git config")
        typer.echo(
            "\nDone! The merge driver auto-resolves most JSONL conflicts on "
            "merge. Git runs it during a rebase too. If a JSONL file still has "
            "conflict markers, run 'dcat git rebase'."
        )

    @git_app.command("rebase")
    def git_rebase() -> None:
        """Auto-resolve JSONL merge conflicts in .dogcats/ files.

        Scans .dogcats/**/*.jsonl files for git conflict markers, merges each
        one with the same record-level logic as the merge driver, writes the
        clean result, and stages it with git add.

        Use this after a git rebase or pull --rebase leaves conflicts in
        the JSONL files:

            git pull --rebase
            dcat git rebase
            git rebase --continue

        The merge is three-way only where the common ancestor is
        recoverable — from the ||||||| section git writes under
        merge.conflictStyle=diff3/zdiff3, or from index stage 1 while the
        conflicted operation is still in progress. With neither, it degrades
        to a union of the two sides, which restores a dependency or link one
        branch deleted. In that case the command prints a warning naming each affected
        file.

        Two branches that each move an issue under the other merge into a parent cycle.
        The command keeps both changes and, for each file, prints the cycle and the
        'dcat update' that breaks it. A cycle that was already on one side is not
        printed again; dcat doctor reports those.
        """
        from contextlib import ExitStack

        import dogcat.git as git_helpers
        from dogcat._jsonl_io import atomic_rewrite_jsonl
        from dogcat.constants import LOCK_FILENAME
        from dogcat.locking import advisory_file_lock
        from dogcat.merge_driver import (
            describe_parent_cycle,
            find_new_parent_cycles,
            merge_jsonl,
            parse_conflicted_jsonl,
        )

        dogcats_dir = Path(find_dogcats_dir())
        if not dogcats_dir.is_dir():
            echo_error("No .dogcats directory found")
            raise typer.Exit(1)

        repo_root = _git_repo_root()
        resolved: list[str] = []
        errors: list[str] = []
        unresolved: list[str] = []
        without_base: list[str] = []
        parent_cycles: list[tuple[str, list[str]]] = []

        # One lock around the whole scan, not one per file. Every resolve below replaces
        # its whole file, so a record another dcat process appends between two
        # iterations is lost, the same as one appended while a file is being resolved.
        # JSONLStorage takes this same lock path, so holding it here covers its writes.
        with ExitStack() as stack:
            try:
                stack.enter_context(advisory_file_lock(dogcats_dir / LOCK_FILENAME))
            except RuntimeError as exc:
                # Only the acquisition is caught. A RuntimeError from the scan
                # below is a real failure and belongs in the per-file errors.
                # The lock's own message names the path and the remediation,
                # so it is passed through rather than restated.
                echo_error(str(exc))
                raise typer.Exit(1) from exc

            # rglob, not glob: archive/*.jsonl is tracked, and in a clone where the
            # merge driver is not configured a merge or rebase can write conflict
            # markers into those files.
            for jsonl_path in sorted(dogcats_dir.rglob("*.jsonl")):
                try:
                    raw = jsonl_path.read_bytes()
                except FileNotFoundError:
                    # The snapshot rglob returned can name a file that no longer exists
                    # when we read it — in practice a compaction tempfile, never a file
                    # the user knows about. Print nothing and do not add it to `errors`:
                    # there is nothing to act on, and adding it would make the command
                    # exit 1 in the middle of a rebase.
                    continue
                except OSError as exc:
                    # Present but unreadable — permissions, I/O — is a real
                    # problem and stays an error.
                    errors.append(f"{jsonl_path.name}: {exc}")
                    continue

                try:
                    if b"<<<<<<<" not in raw:
                        continue

                    base, ours, theirs = parse_conflicted_jsonl(raw)
                    if not ours and not theirs:
                        # Markers are present but nothing parsed out of the
                        # sections. There is nothing to merge, so the file is skipped —
                        # but it is reported, because if the command exits 0 while a
                        # file still contains <<<<<<<, the user will run 'git rebase
                        # --continue' on broken content.
                        unresolved.append(jsonl_path.name)
                        continue

                    base, ours, theirs = _conflict_sides(
                        jsonl_path, repo_root, (base, ours, theirs)
                    )
                    if not base and (_needs_a_base(ours) or _needs_a_base(theirs)):
                        without_base.append(jsonl_path.name)

                    merged = merge_jsonl(base, ours, theirs)

                    atomic_rewrite_jsonl(
                        jsonl_path,
                        jsonl_path.parent,
                        _write_records(merged),
                    )

                    if not git_helpers.add_paths([str(jsonl_path)]):
                        msg = f"git add failed for {jsonl_path}"
                        raise RuntimeError(msg)
                    resolved.append(jsonl_path.name)
                    parent_cycles.extend(
                        (jsonl_path.name, cycle)
                        for cycle in find_new_parent_cycles(merged, ours, theirs)
                    )
                except Exception as exc:
                    errors.append(f"{jsonl_path.name}: {exc}")

        if not resolved and not errors and not unresolved:
            typer.echo("No JSONL conflicts found in .dogcats/")
            raise typer.Exit(0)

        for name in resolved:
            typer.echo(typer.style(f"✓ Resolved {name}", fg="green"))

        for name in without_base:
            typer.echo(
                typer.style(
                    f"! {name}: no common ancestor available, so both sides were "
                    "merged as a union — a dependency or link deleted on one "
                    "branch, or an issue archived there, may be back, and an "
                    "issue reopened on one branch may be closed. Check with "
                    "'dcat doctor --post-merge' and 'dcat list'.",
                    fg="yellow",
                ),
            )

        for name, cycle in parent_cycles:
            typer.echo(
                typer.style(
                    f"! {name}: the two sides merged into a "
                    f"{describe_parent_cycle(cycle)}",
                    fg="yellow",
                ),
            )

        for name in unresolved:
            typer.echo(
                typer.style(
                    f"✗ {name}: conflict markers present but no records could be "
                    "read from them — the file is still unresolved. Do not run "
                    "'git rebase --continue'; inspect it with "
                    "'dcat repair-jsonl --dry-run'.",
                    fg="red",
                ),
            )

        for err in errors:
            typer.echo(typer.style(f"✗ {err}", fg="red"))

        if errors or unresolved:
            raise typer.Exit(1)

    @git_app.command("merge-driver", hidden=True)
    def git_merge_driver(
        base: str = typer.Argument(..., help="Base version file path (%O)"),
        ours: str = typer.Argument(..., help="Ours version file path (%A)"),
        theirs: str = typer.Argument(..., help="Theirs version file path (%B)"),
    ) -> None:
        """JSONL merge driver that git runs when both sides changed the same file.

        Exit 0 on success (merged result written to ours file).

        Exit 1 on failure, which git treats as a conflict on this path: it
        leaves the ours file exactly as it found it and marks the path
        conflicted. No fallback merge runs, so the file contains ours-side records only
        and staging it discards every record from theirs.

        A parent cycle that the merge produced is a warning, not a failure: the merged
        file is written and the exit code is still 0.
        """
        import logging

        from dogcat._jsonl_io import atomic_rewrite_jsonl
        from dogcat.merge_driver import (
            _parse_jsonl,
            describe_parent_cycle,
            find_new_parent_cycles,
            merge_jsonl,
        )

        try:
            base_path = Path(base)
            ours_path = Path(ours)
            theirs_path = Path(theirs)

            base_records = _parse_jsonl(base_path)
            ours_records = _parse_jsonl(ours_path)
            theirs_records = _parse_jsonl(theirs_path)

            merged = merge_jsonl(base_records, ours_records, theirs_records)

            atomic_rewrite_jsonl(
                ours_path,
                ours_path.parent,
                _write_records(merged),
            )
        except Exception:
            logging.getLogger("dogcat.merge_driver").exception(
                "Merge driver failed. Git will mark this path conflicted, and the "
                "file will contain ours-side records only — staging it as-is discards "
                "every record from the other branch.",
            )
            raise typer.Exit(1)

        # After the write and outside the try: the merged file is already written, and a
        # failure in this warning must not be reported to git as a conflict.
        for cycle in find_new_parent_cycles(merged, ours_records, theirs_records):
            logging.getLogger("dogcat.merge_driver").warning(
                "The two sides merged into a %s", describe_parent_cycle(cycle)
            )

        raise typer.Exit(0)

    @app.command()
    def guide() -> None:
        """Show a guide to using dcat.

        Displays a walkthrough of dcat's core features and workflows,
        written for users rather than AI agents.
        """
        guide_text = """\
╔════════════════════════════════════════════════════════════════════════════╗
║                           DCAT USER GUIDE                                ║
╚════════════════════════════════════════════════════════════════════════════╝

  dcat is a git-friendly issue tracker that stores its data inside your repository.
  Issues are stored in a single .dogcats/issues.jsonl file — no server, no database, no
  setup beyond "dcat init".

── Getting Started ─────────────────────────────────────────────────────────

  Create a store in your repository (one-time):

    dcat init

  OR

  # Use a shared .dogcats directory from another repo:

    dcat init --use-existing-folder /home/me/project/.dogcats

  If you don't want to store issues in git:

    dcat init --no-git

  Create your first issue:

    dcat create "Fix login page styling"

  Create an issue in the TUI editor:

    dcat new

  You can set type and priority at creation time:

    dcat create "Crash on empty input" --type bug --priority 1

  For long text, give - as the value and pipe the text on stdin. It works
  for the description, notes, design, acceptance, comment text and reason:

    dcat create "Crash on empty input" --type bug -d - <<'EOF'
    The parser fails when the file has 0 bytes.

    Run `parse empty.txt` to reproduce it.
    EOF

  Only one option per command can be -. Set a second long text with its
  own command:

    dcat update <id> --acceptance - <<'EOF'
    An empty file prints an error and exits 1.
    EOF

  For quick creation, `dcat c` supports shorthands — single letters
  for type, digits for priority:

    dcat c b 1 "Crash on empty input"

  Available types: task (t), bug (b), feature (f), story (s),
                   chore (c), epic (e), question (q)
  Status shorthand: draft (d)

  Priority scale: 0 = Critical, 1 = High, 2 = Medium (default),
                  3 = Low, 4 = Minimal

── Viewing Issues ──────────────────────────────────────────────────────────

  List issues (closed, deleted and snoozed ones are hidden):

    dcat list

  Show as a tree or formatted table:

    dcat list --tree
    dcat list --table

  List children of a specific parent issue:

    dcat list <parent_id>
    dcat list --parent <parent_id>        # same, using explicit flag

  View a specific issue in detail (or several at once):

    dcat show <issue_id>
    dcat show <id1> <id2> <id3>           # in order, with a separator line between them
    dcat show <id1> <id2> --json          # one JSON object per line (JSONL)
    dcat show <id> --archived             # also find issues moved by dcat archive

  Render the full show block for every issue matching `dcat list` filters
  (description, dependencies, links, children, metadata) — same separator line,
  same JSONL output with --json:

    dcat show-all --type bug --priority 1
    dcat show-all --label cli --status in_progress
    dcat show-all --agent-only --json     # JSONL, one issue per line

  Search issues by keyword across all fields (title, description,
  notes, acceptance criteria, design, comments):

    dcat search "login"
    dcat search "API" --type bug          # filter by type
    dcat search "auth" --status open      # filter by status
    dcat search "API" -c                  # case-sensitive
    dcat search "API" --archived          # search archived issues too

  See recently closed issues:

    dcat recently-closed
    dcat recently-closed --since 2026-09-01   # everything closed on or after that day

  View issue history (who changed what, when):

    dcat history
    dcat history -i <id>           # filter by issue
    dcat history -v                # show full field content

  See uncommitted changes vs last git commit:

    dcat diff

── Working on Issues ───────────────────────────────────────────────────────

  Issues move through these statuses:

    open → in_progress → in_review → closed

  Other statuses: blocked, deferred

  Update an issue's status:

    dcat update <id> --status in_progress
    dcat update <id> --status in_review

  List issues by status:

    dcat in-progress                         # alias: dcat ip
    dcat in-review                           # alias: dcat ir

  Close an issue with a reason:

    dcat close <id> --reason "Fixed in commit abc123"

  Reopen a closed issue:

    dcat reopen <id>

  Delete an issue (no command restores it):

    dcat delete <id>

  To find issues that are ready to work on (no blockers):

    dcat ready

  Edit an issue in the TUI editor:

    dcat edit <id>

  Launch the full TUI dashboard:

    dcat tui

  Show and change the issues in a web page, until Ctrl+C:

    dcat web

  Show a recap of your last 12 months of issues, in this repo or in
  every repo up to 3 levels below the current folder:

    dcat wrapped
    dcat wrapped --everyone               # all people
    dcat wrapped --by ann --by bob        # two people combined
    dcat wrapped --hide-repos             # no repo names, for screenshots

── Dependencies & Hierarchy ────────────────────────────────────────────────

  Issues can have parent-child relationships for organization:

    dcat create "Child issue" --parent <parent_id>

  Parent-child is organizational — a child of an open parent is never
  blocked by it. One exception is a deferred parent: 'dcat ready' does not list its
  children, and 'dcat list' collapses them under the parent, previewing up to 3 and
  counting the rest, until you pass --expand.

  If a child genuinely needs its parent to finish first, add an
  explicit dependency:

    dcat dep <child_id> add --depends-on <parent_id>

  Remove a dependency:

    dcat update <id> --remove-depends-on <other_id>
    dcat update <id> --remove-blocks <other_id>

  View dependencies for an issue:

    dcat dep <id> list

  See every issue blocked by a dependency:

    dcat blocked

── Issue Links ─────────────────────────────────────────────────────────

  A link connects two issues without blocking either one, unlike a dependency. Common
  link types: relates_to, duplicates. The types blocks and depends_on are rejected; if
  one issue must wait for another, add a dependency instead:

    dcat update <id> --depends-on <other_id>

  Add a link between two issues:

    dcat link <id> add --related <other_id>
    dcat link <id> add --related <other_id> --type duplicates

  Remove a link:

    dcat link <id> remove --related <other_id>

  List all links for an issue:

    dcat link <id> list
    dcat link <id> list --json

── Namespaces ──────────────────────────────────────────────────────────────

  Namespaces let multiple projects share a single .dogcats directory.
  Each project gets its own namespace (auto-detected from directory name
  during dcat init).

  List all namespaces:

    dcat namespaces

  Filter by namespace:

    dcat list --namespace myproject

  Show issues from all namespaces:

    dcat list --all-namespaces
    dcat list -A                          # same, short option

── Filtering & Advanced Usage ──────────────────────────────────────────────

  Filter by type, priority, label, or status:

    dcat list --type bug
    dcat list --priority 0
    dcat list --label "backend"
    dcat list --status in_review

  Show descendants of deferred parents (hidden by default):

    dcat list --expand

  List all labels used across issues:

    dcat labels

  Add labels to an issue:

    dcat label <id> add -l "backend"

  Add a comment to an issue:

    dcat comment <id> add -t "Needs more investigation"

  List comments:

    dcat comment <id> list

  Delete a comment:

    dcat comment <id> delete -c <comment_id>

  Date-based queries for closed issues:

    dcat list --closed --closed-after 2025-01-01

  JSON output for scripting (available on all commands):

    dcat list --json
    dcat --json list              # global flag form

── Manual Issues ────────────────────────────────────────────────────────────

  `--manual` flags issues that need a person for at least one step that an agent cannot
  do by itself — deploys, credentials, hardware access, subjective sign-off, GUI
  keystrokes.

    dcat create "Deploy v2.1 to production" --manual
    dcat update <id> --manual       # mark existing issue as manual
    dcat update <id> --no-manual    # remove the manual flag

  `--agent-only` excludes these from list/ready. The Manual checkbox
  in the TUI editor (dcat edit) toggles the same flag.

── Snooze ──────────────────────────────────────────────────────────────────

  Temporarily hide an issue from list/ready without changing its status.

    dcat snooze <id> 7d              # hide for 7 days
    dcat snooze <id> 2w              # hide for 2 weeks
    dcat snooze <id> 1m              # hide for ~1 month (30 days)
    dcat unsnooze <id>               # reveal early

  The issue reappears automatically when the snooze expires.

  See what's currently snoozed:

    dcat snoozed

  Include snoozed issues in list/ready:

    dcat list --include-snoozed

  You can also snooze via update:

    dcat update <id> --snooze-until 7d
    dcat update <id> --unsnooze

── Questions ────────────────────────────────────────────────────────────────

  "question" is a special issue type for tracking decisions and
  open questions — not tasks to work on:

    dcat create "Which auth provider should we use?" --type question

  Close with an answer:

    dcat close <id> --reason "Going with Auth0"

── Git Integration ─────────────────────────────────────────────────────────

  dcat includes a JSONL merge driver that auto-resolves most merge
  conflicts when multiple branches modify issues.

  Install the merge driver:

    dcat git setup

  Check git configuration:

    dcat git check

  Read the full git integration guide:

    dcat git guide

── Configuration ───────────────────────────────────────────────────────────

  View and manage dogcat settings:

    dcat config list                      # show all settings
    dcat config get <key>                 # get a specific value
    dcat config set <key> <value>         # set a value
    dcat config keys                      # list available keys

── More Commands ───────────────────────────────────────────────────────────

  dcat graph       Show dependencies and parent-child relationships as text
  dcat graph <id>  Show subgraph reachable from an issue
  dcat info        Show valid types, statuses, and priorities
  dcat status      Show project overview and counts
  dcat history     Show issue history
  dcat diff        Show uncommitted issue changes
  dcat stage <id>  Stage one issue's records without the rest
  dcat doctor      Run health checks on your issue data
  dcat link        Manage links between issues
  dcat export      Export all issues (for backup or migration)
  dcat archive     Archive closed issues to reduce startup load
  dcat prune       Permanently remove deleted issues
  dcat stream      Stream issue changes in real-time (JSONL)
  dcat version     Show the dogcat version
  dcat demo        Generate demo issues for testing

── Getting Help ────────────────────────────────────────────────────────────

  dcat --help              List all commands
  dcat <command> --help    Help for a specific command
  dcat prime               Show the workflow guide for AI agents
  dcat prime --opinionated Show the opinionated guide (adds workflow rules)
"""
        typer.echo(guide_text)

    @app.command()
    def prime(
        opinionated: bool = typer.Option(
            False,
            "--opinionated",
            help="Add workflow rules for creating, updating and committing issues.",
        ),
        inbox: bool = typer.Option(  # noqa: ARG001
            False,
            "--inbox",
            help="Does nothing; accepted so that existing hooks do not fail.",
            hidden=True,
        ),
        tokens: bool = typer.Option(
            False,
            "--tokens",
            "-t",
            help="Print estimated token count of the prime output.",
            hidden=True,
        ),
        replay: bool = typer.Option(
            False,
            "--replay",
            help="Replay the flags from the last dcat prime invocation.",
            hidden=True,
        ),
    ) -> None:
        """Show dogcat workflow guide and best practices for AI agents.

        Git checks are included automatically when in a git repo.
        Disable with: dcat config set git_tracking false
        """
        dogcats_dir = find_dogcats_dir()
        if not Path(dogcats_dir).is_dir():
            from dogcat.global_config import load_global_config

            global_cfg = load_global_config()
            if global_cfg.default_storage is not None:
                typer.echo(
                    "No .dogcats/ found here, and the global default_storage at "
                    f"{global_cfg.default_storage} does not exist. "
                    "Either create the directory or update your global config "
                    "with `dcat config set --global default_storage <path>`."
                )
            else:
                typer.echo(
                    "No .dogcats/ found. Running in a project without"
                    " dogcat initialized, not printing the workflow guide."
                )
            return

        # --replay: load saved flags from previous invocation
        if replay:
            saved = _load_prime_flags(dogcats_dir)
            opinionated = saved.get("opinionated", opinionated)

        # Save current flags for --replay (used by PreCompact hook)
        if not replay:
            _save_prime_flags(dogcats_dir, opinionated=opinionated)

        # When the global default store is used, the store and namespace are invisible
        # from the filesystem; name them so agents know where issues go
        # and how to opt out.
        from dogcat.global_config import was_resolved_via_global

        global_mode_section = ""
        if was_resolved_via_global(dogcats_dir):
            from dogcat.config import get_namespace

            namespace = get_namespace(dogcats_dir)
            global_mode_section = f"""
## Active Store (global default store)

  No .dogcats/ or .dogcatrc found here; issues read from and write to
  the global default store (default_storage).
  Store: {Path(dogcats_dir).resolve()}
  Namespace: {namespace} (derived from the project root name)
  Lists default to this namespace plus any global visible_namespaces.
  To give this project its own store: dcat init
  To point it at an existing shared store: dcat init --use-existing-folder <path>
"""

        opinionated_rules = ""
        if opinionated:
            opinionated_rules = (
                "  BEFORE writing any code for a new bug,"
                " feature, or change:\n"
                "  ask the user if you should create an issue"
                " first. No exceptions\n"
                "  for 'small' tasks — the rule exists for"
                " traceability, not\n"
                "  because the task is complex.\n"
                "  When creating or updating issues, write them"
                " so a fresh agent\n"
                "  with no prior context can pick them up."
                " Include the why,\n"
                "  relevant file paths, error messages, and"
                " acceptance criteria —\n"
                "  don't assume shared knowledge.\n"
                "  When creating issues, set appropriate labels"
                " using `--labels`\n"
                "  based on the issue content (e.g. `cli`, `tui`,"
                " `api`, `docs`,\n"
                "  `testing`, `refactor`, `ux`, `performance`,"
                " etc.).\n"
                "  Do NOT batch-mark an entire backlog as"
                " `in_progress` upfront.\n"
                "  Mark each issue `in_progress` right when you"
                " start working on it.\n"
                "  When running multiple `dcat` commands, make"
                " separate parallel\n"
                "  tool calls instead of chaining with `&&`"
                " and `echo` separators.\n"
                "  For long text, pipe it on stdin and give `-` as the"
                " value:\n"
                "  `dcat comment <id> add -t - <<'EOF'`.\n"
                "  Only one option per command can be `-`. Set a second"
                " long text with\n"
                "  its own command: `dcat update <id> --acceptance - <<'EOF'`.\n"
                "  Before setting in_review: verify your work"
                " and cite actual output.\n"
            )

        # Opinionated only: plain prime has no budget left for it.
        opinionated_commit = (
            ""
            if not opinionated
            else """## Committing Issue Changes

`.dogcats/issues.jsonl` contains every issue's writes, including other
agents' work in progress. To commit your issue alone, stage it and commit
with no pathspec:

  $ git add src/fix.py
  $ dcat stage <id>
  $ git commit -m "Fix login timeout"

`git add .dogcats` stages the whole file, and `git commit -- <path>`
commits the working tree version instead of the staged one, so either one
commits other issues' records too. A dependency or link to an issue that is
neither committed nor staged is not staged, and the output names it; stage
that issue too, or commit the dependency or link later.

"""
        )

        guide = f"""
DOGCAT WORKFLOW GUIDE
{global_mode_section}
## Rules
  Run `dcat prime` after compaction, clear, or new session
{opinionated_rules}
## Quick Start

Allowed issue types, priorities, and statuses:
  Types: task, bug, feature, story, chore, epic, question
  Priorities: 0 (Critical), 1 (High), 2 (Medium, default), 3 (Low), 4 (Minimal)
  Statuses: draft, open, in_progress, in_review, blocked, deferred, closed

`dcat create` and `dcat update` both support --title, --description,
--priority, --acceptance, --notes, --labels, --parent, --manual,
--design, --external-ref, --depends-on, --blocks, --duplicate-of

1. Create: $ dcat create "Title" --type bug --priority 1 -d "Description"

2. List issues:
   $ dcat list                  - Issues not closed or snoozed
   $ dcat list <parent_id>     - Children of a parent
   $ dcat ready                - Ready to work (no blockers)
   $ dcat blocked              - Issues blocked by a dependency
   Use --namespace <ns> or --all-namespaces to filter.

3. Update: $ dcat update <id> --status in_progress

4. Close:  $ dcat close <id> --reason "Fixed"

## Commands

  dcat create <title>                        - Create a new issue
  dcat create <title> --depends-on <id>      - Create with dependency
  dcat create <title> --blocks <id>          - Create issue that blocks another
  dcat create <title> --branch main          - Commit the issue onto another branch
  dcat update <id> --depends-on <other_id>   - Add dependency
  dcat update <id> --blocks <other_id>       - Mark as blocking another
  dcat update <id> --remove-depends-on <id>  - Remove a dependency
  dcat update <id> --remove-blocks <id>      - Stop blocking another issue
  dcat show <id> [<id> ...]                  - View one or more issues
  dcat show <id> --include-history           - View an issue with its events
  dcat random                                - Show one random issue (same filters)
  dcat search <query>                        - Search issues (--type, --archived)
  dcat close <id>                            - Mark issue as closed
  dcat reopen <id>                           - Reopen a closed issue
  dcat delete <id>                           - Delete an issue (permanent)
  dcat pr                                    - Show in-progress/in-review issues
  dcat history                               - Show issue history
  dcat history -i <id>                       - History for a specific issue
  dcat diff                                  - Show uncommitted issue changes
  dcat stage <id>                            - Stage one issue to commit
  dcat label <id> add -l <label>             - Add a label
  dcat label <id> remove -l <label>          - Remove a label
  dcat link <id> add --related <other_id>    - Link two issues
  dcat link <id> remove --related <other_id> - Remove a link
  dcat graph [<id>]                           - Visualize dependency graph
  dcat comment <id> add -t "text"            - Add a comment
  dcat comment <id> list                     - List comments
  dcat comment <id> delete -c <comment_id>   - Delete a comment

{opinionated_commit}## Parent-Child vs Dependencies

Parent-child is **organizational** (grouping), not **blocking**.
Children appear in `dcat ready` even when parent is open.

- Can start independently? → parent-child only
- Must parent complete first? → add dependency:
    dcat update <child_id> --depends-on <parent_id>

## Breaking Down Large Issues

For large work, create an epic with child issues:

  $ dcat create "Redesign auth system" --type epic
  $ dcat create "Add OAuth provider" --type task --parent <epic_id>
  $ dcat create "Migrate sessions" --type task --parent <epic_id>
  $ dcat update <task_id> --depends-on <other_task_id>  # if ordering matters

Prefer multiple small, focused issues over one large issue.
If unsure about scope, ask the user before creating the breakdown.

## Agent Integration

`--agent-only` filters in list/ready exclude issues marked `--manual`:
  dcat ready --agent-only
  dcat list --agent-only

Mark `--manual` when a step needs a person —
credentials, deploys, hardware, visual confirmation, GUI keystrokes:
  dcat update <id> --manual

`--manual` does not mean "agent skips". The filter exists so
autonomous-batch runs (no human present to consult) skip these issues.
When you are in session with a user, drive manual issues like any
other: do the analysis, frame the hypothesis, hand the user one
concrete action at a time, take their result, iterate. The human is
your hands for steps you can't reach; the rest is still your job.

## Comment-Based Filtering

List-style commands (list, ready, blocked, pr, snoozed, search, stale,
recently-closed, recently-added, etc.) accept --has-comments and
--without-comments to filter by comment presence. The two flags are
mutually exclusive and combine with other filters.

  dcat list --has-comments         # only issues with at least one comment
  dcat list --without-comments     # only issues with no comments
  dcat ready --agent-only --has-comments

## Status Workflow

  draft -> open -> in_progress -> in_review -> closed

## Questions

Questions (type: question) track questions needing answers, not tasks to work on.

## Labels

Free text, shown in list/show. Filter with --label.

## Snooze

Temporarily hide issues from list/ready without changing status:
  dcat snooze <id> 7d             - Snooze for 7 days
  dcat snooze <id> 2w             - Snooze for 2 weeks
  dcat snooze <id> 2026-04-01     - Snooze until a date
  dcat unsnooze <id>              - Remove snooze early
  dcat snoozed                    - List currently snoozed issues
  dcat list --include-snoozed     - Show snoozed issues in list

Snoozed issues keep their original status and reappear automatically
when the snooze period expires.

"""

        output_parts: list[str] = [guide]

        # Git checks — always run unless git_tracking is disabled
        config = load_config(dogcats_dir)
        git_tracking = config.git_tracking if config.git_tracking is not None else True

        if git_tracking is not False:
            import dogcat.git as git_helpers

            git_dir = git_helpers._run(["rev-parse", "--git-dir"])
            if git_dir is not None and git_dir.returncode == 0:
                all_passed, checks = _run_git_checks()
                output_parts.append("## Dogcat Health Check\n")
                for check in checks.values():
                    is_optional = check.optional
                    if check.passed:
                        output_parts.append(f"  ✓ {check.description}")
                    elif is_optional:
                        desc = check.fail_description or check.description
                        output_parts.append(f"  ○ {desc}")
                    else:
                        desc = check.fail_description or check.description
                        output_parts.append(f"  ✗ {desc}")
                        output_parts.append(
                            f"    Suggestion: {check.fix}",
                        )
                output_parts.append("")
                if not all_passed:
                    output_parts.append(
                        "You should inform the user about the problems"
                        " above and ask if you should fix them.\n"
                        "To disable git checks: dcat config set"
                        " git_tracking false\n",
                    )

        full_output = "\n".join(output_parts)
        typer.echo(full_output)

        if tokens:
            from dogcat.utils import estimate_tokens

            typer.echo(f"Estimated tokens: {estimate_tokens(guide)}")

    @app.command()
    def version() -> None:
        """Show the dogcat version."""
        from dogcat._version import version as v

        typer.echo(v)


def _prime_flags_path(dogcats_dir: str) -> Path:
    """Return the cache path for prime flags, keyed by project."""
    import hashlib
    import os

    # 12 hex chars (48 bits) of the path digest keeps per-project cache keys
    # collision-free on one machine while keeping the filename short. This is
    # a cache key, not a security token, so the full digest is unnecessary.
    project_key = hashlib.sha256(str(Path(dogcats_dir).resolve()).encode()).hexdigest()[
        :12
    ]
    xdg_cache = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    cache_dir = Path(xdg_cache) / "dogcat" / project_key
    return cache_dir / "prime-flags.json"


def _save_prime_flags(dogcats_dir: str, **flags: bool) -> None:
    """Save prime flags to ~/.cache/dogcat/<key>/prime-flags.json for --replay."""
    import meteorjson as orjson

    active = {k: v for k, v in flags.items() if v}
    flags_path = _prime_flags_path(dogcats_dir)
    flags_path.parent.mkdir(parents=True, exist_ok=True)
    flags_path.write_bytes(orjson.dumps(active))
    # Write origin marker so `dcat cache clean` can detect stale entries
    origin_file = flags_path.parent / ".origin"
    origin_file.write_text(str(Path(dogcats_dir).resolve()))


def _load_prime_flags(dogcats_dir: str) -> dict[str, bool]:
    """Load saved prime flags. Returns empty dict if no saved flags."""
    import meteorjson as orjson

    flags_path = _prime_flags_path(dogcats_dir)
    if not flags_path.exists():
        return {}
    try:
        return orjson.loads(flags_path.read_bytes())
    except (OSError, orjson.JSONDecodeError):
        return {}
