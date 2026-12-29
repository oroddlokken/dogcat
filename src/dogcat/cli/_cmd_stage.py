"""Stage command for dogcat CLI - stage one issue's records in the git index."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

import meteorjson as orjson
import typer

import dogcat.git as git_helpers

from ._completions import complete_issue_ids
from ._helpers import get_storage_or_exit, with_ns_shim
from ._json_state import echo_error, is_json, set_json
from ._list_options import DogcatsDirOpt, JsonOpt

if TYPE_CHECKING:
    from dogcat.stage import StagePlan

# In the git directory and not in .dogcats: the lock protects the index, which belongs
# to the checkout, and several repositories can share one store.
_STAGE_LOCK_FILENAME = "dcat-stage.lock"


def _stage_in_index(
    ids: list[str], store_path: Path, repo_path: str, git_root: Path
) -> tuple[StagePlan, str | None]:
    """Write the records of ``ids`` to the index, one ``dcat stage`` at a time.

    The lock covers the read of the index and the write. Without it, two processes that
    read the same version each write a blob without the other's records. The store is
    read under the lock too: a copy older than the index lacks lines that another
    process has staged, and ``plan_stage`` then treats the file as rewritten.

    Returns:
        The plan, and the reason when git refused the write.

    Raises:
        RuntimeError: The lock file cannot be opened, or the wait timed out.
    """
    from dogcat.locking import advisory_file_lock
    from dogcat.stage import plan_stage

    git_dir = git_helpers.git_dir(cwd=git_root)
    if git_dir is None:
        msg = f"git could not name the git directory of {git_root}"
        raise RuntimeError(msg)
    with advisory_file_lock(git_dir / _STAGE_LOCK_FILENAME):
        working = store_path.read_bytes() if store_path.exists() else b""
        base = git_helpers.show_file(f":{repo_path}", cwd=git_root) or b""
        plan = plan_stage(base, working, ids)
        if not plan.changed:
            return plan, None
        with tempfile.TemporaryDirectory() as tmp:
            blob_file = Path(tmp) / "issues.jsonl"
            blob_file.write_bytes(plan.blob)
            blob = git_helpers.hash_object(blob_file, cwd=git_root)
        if blob is None:
            return plan, "git hash-object could not write the blob"
        return plan, git_helpers.stage_blob(blob, repo_path, cwd=git_root)


def register(app: typer.Typer) -> None:
    """Register stage command."""

    @app.command("stage")
    @with_ns_shim
    def stage(
        issue_ids: list[str] = typer.Argument(  # noqa: B008
            ...,
            help="Issue ID(s) whose uncommitted records to stage",
            autocompletion=complete_issue_ids,
        ),
        json_output: JsonOpt = False,
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Stage issues' uncommitted records, leaving other issues' unstaged.

        Writes issues.jsonl into the git index as it stands there plus the
        named issues' new records: the issue record, its events, and its
        dependencies and links. Other issues' uncommitted writes stay in the
        working tree only. A dependency or link to an issue that is neither committed
        nor staged is not staged, and the output names it.

        The ID of an archived, pruned or moved issue stages its removal. The old and new
        ID of an issue that was moved to another namespace are staged together.

        Follow with a plain `git commit`. `git add .dogcats` stages the whole file, and
        `git commit -- <path>` commits the working tree version of the path instead of
        the staged one.
        """
        from dogcat.stage import removed_ids

        set_json(json_output)
        storage = get_storage_or_exit(dogcats_dir)

        store_path = storage.path.resolve()
        working = store_path.read_bytes() if store_path.exists() else b""
        resolved: list[str] = []
        for issue_id in issue_ids:
            try:
                full_id = storage.resolve_id(issue_id)
            except ValueError as e:
                echo_error(str(e))
                raise typer.Exit(1) from e
            if full_id is None:
                matches = {
                    removed
                    for removed in removed_ids(working)
                    if removed == issue_id or removed.endswith(f"-{issue_id}")
                }
                if len(matches) > 1:
                    names = ", ".join(sorted(matches))
                    echo_error(f"{issue_id} matches several removed issues: {names}")
                    raise typer.Exit(1)
                full_id = next(iter(matches), None)
            if full_id is None:
                echo_error(f"Issue {issue_id} not found")
                raise typer.Exit(1)
            if full_id not in resolved:
                resolved.append(full_id)

        git_root = git_helpers.repo_root(cwd=storage.dogcats_dir)
        if git_root is None:
            echo_error(f"{store_path} is not inside a git repository")
            raise typer.Exit(1)
        try:
            repo_path = store_path.relative_to(git_root.resolve()).as_posix()
        except ValueError as e:
            echo_error(f"{store_path} is outside the git working tree at {git_root}")
            raise typer.Exit(1) from e

        try:
            plan, refused = _stage_in_index(resolved, store_path, repo_path, git_root)
        except RuntimeError as e:
            echo_error(str(e))
            raise typer.Exit(1) from e
        if refused is not None:
            echo_error(f"git could not stage {repo_path}: {refused}")
            raise typer.Exit(1)
        # The other ID of a moved issue is staged too, so the output names it.
        resolved += [fid for fid in sorted(plan.staged) if fid not in resolved]

        if is_json():
            typer.echo(
                orjson.dumps(
                    {
                        "staged": {k: v for k, v in plan.staged.items() if v},
                        "unchanged": [k for k in resolved if not plan.staged[k]],
                        "held_back": [
                            {
                                "kind": h.kind,
                                "from_id": h.from_id,
                                "to_id": h.to_id,
                                "type": h.edge_type,
                                "missing_id": h.missing_id,
                            }
                            for h in plan.not_staged
                        ],
                        "unstaged_parents": plan.unstaged_parents,
                        "removed": plan.removed,
                        "rewritten": plan.rewritten,
                    }
                ).decode()
            )
            return

        not_staged_ids = {end for h in plan.not_staged for end in (h.from_id, h.to_id)}
        for full_id in resolved:
            count = plan.staged[full_id]
            if count and full_id in plan.removed:
                typer.echo(
                    f"✓ Staged the removal of {full_id} ({plan.removed[full_id]})"
                )
            elif count:
                noun = "record" if count == 1 else "records"
                typer.echo(f"✓ Staged {full_id} ({count} {noun})")
            elif full_id in not_staged_ids:
                typer.echo(f"{full_id}: nothing more to stage")
            else:
                typer.echo(f"{full_id}: no uncommitted records")
        for item in plan.not_staged:
            arrow = f"{item.from_id} → {item.to_id} ({item.edge_type})"
            typer.echo(
                f"⚠ Not staged: {item.kind} {arrow}: "
                f"{item.missing_id} is not committed or staged"
            )
        for child, parent in plan.unstaged_parents.items():
            typer.echo(
                f"⚠ {child}'s parent {parent} is not committed or staged; stage it too"
            )
        if "archived" in plan.removed.values():
            archive = (Path(repo_path).parent / "archive").as_posix()
            typer.echo(f"Stage the new file in {archive}/ too: it has the issue now")
        if plan.rewritten and plan.changed:
            typer.echo(
                f"{repo_path} was rewritten since it was staged; "
                f"staged the changes as appended records"
            )
