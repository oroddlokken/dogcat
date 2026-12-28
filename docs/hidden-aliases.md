# Hidden aliases

dcat accepts some commands, flags and config keys that `--help` and the guides do not show. This file
lists them and says why each one exists. Read it before removing something that looks unused, and
before renaming anything a script, a hook or another repository can contain.

A hidden name is one of three kinds:

- **Compatibility alias**: an old name that is accepted so that existing callers do not fail. Do not use
  it in new scripts or documentation.
- **Shortcut**: a short or alternative name for people who type commands. It is supported and is not
  going away.
- **Internal**: a name that dcat, git or tab completion uses. It is not an alias of anything.

## Why old names are kept

Old names are written in places that a dcat upgrade does not change: `AGENTS.md` and `CLAUDE.md` in
other repositories, Claude Code hooks, CI scripts and config files on each machine.

An unknown command or flag makes dcat exit with code 2. In a script, that is a failed step. In a Claude
Code hook it is worse: a SessionStart hook prints no guide, and a PreCompact hook that exits with
code 2 blocks compaction. A flag that has been removed can therefore stay as a hidden flag that does
nothing.

## Compatibility aliases

| old name | what to use | what the old name does | why it is kept |
|---|---|---|---|
| `dcat prime --inbox` | leave it out | Nothing. The guide is printed as usual, with no warning. | The inbox was removed. Hooks written before that contain the flag. |
| config key `issue_prefix` | `namespace` | Is read when `namespace` is not set. `dcat doctor` reports it and `dcat doctor --fix` renames it. | Config files from before the rename. |
| `metadata.no_agent` on an issue | `metadata.manual`, set with `--manual` | Marks the issue as manual. Setting or clearing the manual mark removes the old key. | Issue records from before the rename. |
| `get_issue_prefix`, `set_issue_prefix` and `extract_prefix` in `dogcat.config` | `get_namespace`, `set_namespace` and `extract_namespace` | The same functions. | Python code that imports them. |

Version 1.0 renames more names. [breaking-1.0.md](breaking-1.0.md) has the decision for each one. None
of those aliases exists yet: add a row here in the change that adds the alias.

## Shortcuts

| shortcut | full name |
|---|---|
| `dcat add` | `dcat create` |
| `dcat n` | `dcat new` |
| `dcat e` | `dcat edit` |
| `dcat remove` | `dcat delete` |
| `dcat l` | `dcat list --tree` |
| `dcat lt` | `dcat list --table` |
| `dcat o`, `b`, `d` | `dcat open`, `blocked`, `deferred` |
| `dcat ip`, `ir` | `dcat in-progress`, `in-review` |
| `dcat ra`, `rc` | `dcat recently-added`, `recently-closed` |
| `dcat h` | `dcat history` |
| `dcat t` | `dcat tui` |
| `dcat defer <id>` | `dcat update <id> --status deferred` |
| `dcat mark-manual <id>` | `dcat update <id> --manual` |
| `--no-epic` on every command that has `--exclude-type` | `--exclude-type epic` |
| `--body` on `create` and `update` | `--description`; the GitHub CLI uses `--body` |

## Internal names

| name | used by |
|---|---|
| `dcat git merge-driver` | git, through the merge driver that `dcat git setup` configures |
| `dcat prime --replay` | the PreCompact hook that `dcat doctor --fix` installs; repeats the flags of the last `dcat prime` |
| `dcat prime --tokens` | dcat's developers, to measure the length of the guide |
| `dcat web --reload` | dcat's developers, through `just web`; restarts the server when the code changes |
| `-A`, `--all-namespaces` and `--namespace` on commands that take an issue ID | tab completion; see [cli-conventions.md](cli-conventions.md) |

## Adding a compatibility alias

When you rename or remove a command, flag, config key or environment variable:

1. Keep the old name working, and set `hidden=True` on a command or flag. If the feature is gone, keep a
   flag that does nothing when installed hooks can contain it. Otherwise let the old name fail with an
   error that names the replacement.
2. From 1.0, print a warning with the new name on stderr, never on stdout: scripts parse stdout, and
   agents read it as the guide. The exit code stays the same as for the new name.
3. Change every use in the help, guide, prime, example-md, README.md and docs to the new name.
4. Add a test that calls the old name, and a row in the table above.
5. Write both names in the changelog entry.

## Removing one

An alias stays for at least one release after the rename. An alias marked permanent in
[breaking-1.0.md](breaking-1.0.md) is not removed, because users copy that name into their own files.
A name that installed hooks can contain is not removed either, for the reason above.
