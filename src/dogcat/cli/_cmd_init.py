"""Initialization commands for dogcat CLI."""

from __future__ import annotations

from pathlib import Path

import meteorjson as orjson
import typer

from dogcat.agent_links import AGENT_LINKS_IGNORE
from dogcat.config import load_shared_config, save_config, set_namespace
from dogcat.constants import DEFAULT_NAMESPACE, DOGCATRC_FILENAME
from dogcat.namespace_slug import slug_from_dir

from ._helpers import get_storage
from ._json_state import echo_error, is_json, set_json
from ._list_options import (
    DogcatsDirOpt,
    JsonOpt,
)


def _warn_if_shadowing_global_store() -> None:
    """Warn when creating a store here would hide the global default store.

    A directory with no walk-up store resolves to the global ``default_storage``; its
    issues are stored there. A new local store takes precedence for every dcat command
    in this subtree, so ``dcat list`` suddenly shows an empty store while the issues
    stay in the shared store.
    """
    from dogcat.global_config import load_global_config

    from ._helpers import walkup_find_store

    cfg = load_global_config()
    if cfg.default_storage is None or not cfg.default_storage.is_dir():
        return
    if walkup_find_store() is not None:
        return
    typer.echo(
        f"Warning: this directory currently resolves to the global "
        f"default_storage at {cfg.default_storage}. The new local store "
        f"will take precedence here, and issues in the global default store will "
        f"no longer be visible from this directory. To keep using the "
        f"shared store instead, run: "
        f"dcat init --use-existing-folder {cfg.default_storage}",
        err=True,
    )


def _ensure_gitignore_entry(folder: Path, entry: str, *, quiet: bool = False) -> None:
    """Add an entry to the .gitignore in ``folder`` if not already present.

    Args:
        folder: The folder of the .gitignore.
        entry: The gitignore pattern to add.
        quiet: If True, suppress output messages.
    """
    gitignore = folder / ".gitignore"
    shown = ".gitignore" if folder.resolve() == Path.cwd() else str(gitignore)
    if gitignore.exists():
        content = gitignore.read_text()
        lines = content.splitlines()
        if any(ln.strip() == entry for ln in lines):
            if not quiet:
                typer.echo(f"✓ {entry} already in {shown}")
            return
        with gitignore.open("a") as f:
            if content and not content.endswith("\n"):
                f.write("\n")
            f.write(f"{entry}\n")
        if not quiet:
            typer.echo(f"✓ Added {entry} to {shown}")
    else:
        gitignore.write_text(f"{entry}\n")
        if not quiet:
            typer.echo(f"✓ Created {shown} with {entry}")


def register(app: typer.Typer) -> None:
    """Register init command."""

    @app.command()
    def init(
        namespace: str | None = typer.Option(
            None,
            "--namespace",
            "-n",
            help="Issue namespace (default: auto-detect from directory name)",
        ),
        dogcats_dir: DogcatsDirOpt = ".dogcats",
        external_dir: str | None = typer.Option(
            None,
            "--dir",
            help="External path for .dogcats directory (creates .dogcatrc)",
        ),
        use_existing: str | None = typer.Option(
            None,
            "--use-existing-folder",
            help="Use an existing .dogcats directory (writes its path to .dogcatrc)",
        ),
        no_git: bool = typer.Option(
            False,
            "--no-git",
            help=(
                "Add .dogcats/ to .gitignore and disable dcat's git checks"
                " (sets git_tracking=false)"
            ),
        ),
        json_output: JsonOpt = False,
    ) -> None:
        """Create a dogcat store in the current directory.

        If --namespace is not specified, the namespace is auto-detected from
        the directory name (e.g., folder 'myproject' -> namespace 'myproject').

        Use --dir to place the .dogcats directory at an external location.
        This creates a .dogcatrc file in the current directory pointing to the
        specified path.

        Use --use-existing-folder to use an existing .dogcats directory without
        reinitializing it. Only creates the .dogcatrc file.
        """
        set_json(json_output)
        if use_existing is not None and external_dir is not None:
            echo_error("--dir and --use-existing-folder are mutually exclusive")
            raise SystemExit(1)

        if use_existing is not None:
            existing_path = Path(use_existing)
            if not existing_path.is_dir():
                echo_error(f"directory does not exist: {existing_path}")
                raise SystemExit(1)
            issues_file = existing_path / "issues.jsonl"
            if not issues_file.exists():
                echo_error(
                    f"not a dogcat store (missing issues.jsonl): {existing_path}"
                )
                raise SystemExit(1)
            rc_path = Path.cwd() / DOGCATRC_FILENAME
            rc_path.write_text(f"{use_existing}\n")
            typer.echo(
                f"\n✓ Using existing dogcat store at {use_existing}"
                f" (path written to {rc_path})"
            )
            return

        # Both the default .dogcats and a --dir .dogcatrc are in cwd's resolution path;
        # check before anything is written, while the walk-up still reflects the
        # pre-init state.
        creates_store_here = (
            external_dir is not None or Path(dogcats_dir).resolve().parent == Path.cwd()
        )
        if creates_store_here:
            _warn_if_shadowing_global_store()

        if external_dir is not None:
            dogcats_dir = external_dir
            # Write .dogcatrc in current directory
            rc_path = Path.cwd() / DOGCATRC_FILENAME
            rc_path.write_text(f"{external_dir}\n")
            typer.echo(f"✓ Created {rc_path} -> {external_dir}")

        dogcats_path = Path(dogcats_dir)

        # Use storage with create_dir=True to initialize the directory
        get_storage(dogcats_dir, create_dir=True)

        # Create empty issues file if it doesn't exist
        issues_file = dogcats_path / "issues.jsonl"
        if not issues_file.exists():
            issues_file.touch()
            typer.echo(f"✓ Created {issues_file}")
        else:
            typer.echo(f"✓ {issues_file} already exists")

        # Determine and save the namespace
        if namespace is None:
            # Auto-detect from directory name using the canonical slug
            # resolver, so init and the config / global-config fallback
            # resolvers never derive two different namespaces from the same
            # directory (e.g. a non-ASCII name like "Ærøprosjekt"). The
            # inline isalnum()/strip sanitizer skipped NFKD transliteration
            # and accepted non-ASCII letters.
            project_dir = dogcats_path.resolve().parent
            namespace = slug_from_dir(project_dir.name) or DEFAULT_NAMESPACE

        # Strip trailing hyphens (the hyphen is added during ID generation)
        namespace = namespace.rstrip("-")

        # Save namespace to config
        set_namespace(dogcats_dir, namespace)
        typer.echo(f"✓ Set namespace: {namespace}")

        # With --dir, config.local.toml is in the .dogcats next to the .dogcatrc. A
        # store from --dogcats-dir can be in another repo, which has its own .gitignore.
        if external_dir is not None:
            ignore_folder, store_name = Path.cwd(), ".dogcats"
        else:
            store = dogcats_path.absolute()
            ignore_folder, store_name = store.parent, store.name

        # Always add config.local.toml to .gitignore (local config)
        _ensure_gitignore_entry(
            ignore_folder,
            f"{store_name}/config.local.toml",
            quiet=False,
        )

        # Always add lockfile to .gitignore (never committed)
        _ensure_gitignore_entry(
            ignore_folder,
            f"{store_name}/.issues.lock",
            quiet=False,
        )

        # The links between agent sessions and issues are for this machine only
        _ensure_gitignore_entry(
            ignore_folder,
            f"{store_name}/{AGENT_LINKS_IGNORE}",
            quiet=False,
        )

        if no_git:
            config = load_shared_config(dogcats_dir)
            config.git_tracking = False
            save_config(dogcats_dir, config)
            typer.echo("✓ Disabled git checks (git_tracking = false)")

            _ensure_gitignore_entry(ignore_folder, f"{store_name}/", quiet=False)

        if is_json():
            output = {
                "status": "initialized",
                "namespace": namespace,
                "path": str(dogcats_path.resolve()),
            }
            typer.echo(orjson.dumps(output).decode())
        else:
            typer.echo(f"\n✓ Dogcat store initialized in {dogcats_dir}")
            typer.echo(
                f"  Issue IDs will be: {namespace}-<hash> (e.g., {namespace}-a3f2)"
            )
