# CLI conventions

Read this before adding or changing a command, an option, or a shared constant.

## Where constants are defined

`src/dogcat/constants.py` contains display metadata and layout literals: colors, symbols, the UI
option lists (`STATUS_OPTIONS`, `TYPE_OPTIONS`, `PRIORITY_OPTIONS`, `PRIORITY_NAMES`), shorthands,
filenames and limits. Import from there rather than retyping a literal. It is not the only registry,
and the split is deliberate:

- **Statuses, issue types, dependency and link types** — the canonical enums are `Status`,
  `IssueType`, `DependencyType` and `LinkType` in `src/dogcat/models.py`. `constants.STATUS_OPTIONS`
  is the user-facing subset and omits `tombstone` and `unknown`. Validate against the enum; render
  from the options list.
- **Config keys** — three registries exist and already disagree: `_KNOWN_CONFIG_KEYS`
  (`config.py`, runtime), `_KNOWN_KEYS` (`cli/_cmd_config.py`, CLI help and completion), and
  `GLOBAL_CONFIG_KEYS` (`global_config.py`, the keys the global file accepts). Add a key to the registries applicable to its supported scopes. `pre_write_hook` and `my_identities` are global-only:
  they belong in the CLI and global registries, not the runtime registry for a store's own config.
- **Labels** — no label constant exists. Labels are free-form and discovered from the store.
- **Paths** — `constants.py` defines the names, and `config.py` re-declares `DOGCATS_DIR_NAME` and
  adds `CONFIG_FILENAME` / `LOCAL_CONFIG_FILENAME` of its own.

## Adding a command

One file per command area, `src/dogcat/cli/_cmd_<area>.py`, containing a single `def register(app:
typer.Typer) -> None:` that declares the commands inside it. Add the module name to
`_COMMAND_MODULES` in `src/dogcat/cli/__init__.py` — registration is an explicit list, not
auto-discovery, so the commands in an unlisted module are never registered.

Import and registration failures are caught per module and logged with `_logger.warning`, so a
broken import removes that module's commands, with only the warning to say so, while the rest of
dcat keeps working. When a command you just added is missing from `dcat --help`, look for an
exception inside `register()` or at import time before suspecting Typer.

A command that takes an issue ID and uses `complete_issue_ids` needs the `@with_ns_shim` decorator
(`cli/_helpers.py`); it injects the hidden `-A` / `--namespace` options the completer reads out of
the Click context. Without it, completion ignores namespace visibility.

A command that mutates issues takes `@with_branch` (`cli/_branch.py`), placed below `@with_ns_shim`.
It adds `--branch <name>`: the body runs against a scratch copy of that branch's `issues.jsonl`,
which `get_storage` returns while the option is active, and the result is committed onto the branch
through git plumbing (`dogcat/branch_store.py`). That only works when the body gets its storage from
`get_storage(dogcats_dir)`; a command that builds a `JSONLStorage` itself would write to the current
checkout instead, without an error. Store-rewriting commands (`prune`, `archive`, `repair-jsonl`,
`backfill-history`, `rename-namespace`) deliberately lack the option.

Any command accepting `--json` calls `set_json(json_output)` from `_json_state`. `--json` also exists
as a global option before the subcommand (`dcat --json list`), and both paths write the same
module-level flag that `is_json()` and the formatters read.

When you rename or remove a command or option, follow [hidden-aliases.md](hidden-aliases.md): the old
name usually stays as a hidden alias, and that file lists all of them.

## Deferred imports

`import dogcat.cli` must not import `textual`, or the packages of the web UI (flask, waitress, jinja2, werkzeug,
markdown_it). Keep every import of
such a package inside the function that needs it; `src/dogcat/cli/_cmd_tui.py` shows the pattern.
`textual.app` alone costs about as much as the whole CLI import, so moving one import to module scope
roughly doubles the startup time of every `dcat` command. Ruff cannot catch this: `PLC0415` is disabled
globally, but `tests/test_import_hygiene.py` fails for these packages and for `rich`.

## Tab completions

Every CLI option whose values come from a fixed set — status, type, priority, owner, namespace,
labels, config keys, export formats, dep and link types — registers an `autocompletion=` callback via
Typer. Shared completers are in `src/dogcat/cli/_completions.py` and return `list[tuple[str, str]]`
(value, description) pairs. A completer used by exactly one command may stay in that command's module
(`_complete_by_values` in `_cmd_chart.py` is the current example); move it to `_completions.py` the
moment a second command needs it.

`--branch` completes local branch names through `complete_branches`.

Two options deliberately have no callback: `dcat init --namespace` names a namespace that does not
exist yet, and the hidden `--namespace` added by `with_ns_shim` is internal, not user input.

When a completer enumerates an enum, enumerate every value that the option accepts.
`complete_dep_types` and `complete_link_types` leave out `related` and `parent-child`, and `blocks`
and `depends_on`: `add_dependency` and `add_link` reject them for new records, and the enums keep them
so that existing records load (dogcat-2924, dogcat-5xir).

Verify with `uv run ./tabcomp.py "dcat <command> --option "` — the trailing space means "complete the
next argument". Nothing enforces this convention automatically: `tests/test_completions.py` unit-tests
individual completers but never asserts that a given option has one.
