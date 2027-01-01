# Agent Instructions

Invoke dcat as `uv run dcat …` (or `./dcat.py …`). There is no bare `dcat` on PATH in this
checkout, so a bare invocation fails. Both forms run the working-tree source, which means this
repo dogfoods itself: every `dcat` command executes your uncommitted code against `.dogcats/`,
the project's real issue data. When this session edited storage, models, ids, locking or the CLI
under `src/dogcat/`, run the tests instead of a mutating `dcat` command. Without such an edit, a
rename or a status change needs no test run. Read-only commands (`list`, `show`, `prime`) stay safe.

## Store safety

`.dogcats/` is tracked in git — `issues.jsonl`, `config.toml` and `archive/*.jsonl`
are all committed, and only `config.local.toml`, `.agent_links*` and the lock file are ignored. Uncommitted issue
records exist in exactly one place, so a git command that discards working-tree changes destroys
them. Run `git status .dogcats/` before `git reset --hard`, `git checkout -- .`, `git clean`, or
`git stash`, and confirm with the user if it reports changes.

NEVER force-push `main`. The event log only grows, so a rewritten `main` drops records
collaborators have already merged and nothing recovers them once their clones re-sync.

Nothing in this repo enforces the rules below. There is no `.claude/` directory, no
`permissions.deny` list and no hooks, and that is a decision rather than an omission: the rules have
to apply to Codex and any other agent that reads this file, and a deny-list that only Claude Code
applies would look like protection that is not there. It would also block the maintainer from the
four rewrite commands on the rare occasion they are wanted. Treat every rule here as binding on you,
not on the harness (dogcat-1xgi).

Make every issue mutation through a `dcat` command. Editing the JSONL by any other route corrupts the event log, which the merge driver and compaction both read in order. The routes
that count as editing it directly: a Python or `jq` one-liner that appends a line, `sed -i`, opening
the file in an editor, hand-resolving a merge conflict inside it, restoring it with
`git checkout`/`git restore`/`git stash`, and pasting records out of `.dogcats/archive/` back into
`issues.jsonl`. For conflict markers run `uv run dcat git rebase`; for a damaged file run `uv run
dcat repair-jsonl --dry-run` first, because the next append removes malformed lines from the file,
with only a "Skipping malformed JSONL line" warning logged. `dcat git rebase` exits non-zero and
names any file it could not resolve. That file still contains `<<<<<<<`, so do not run `git rebase
--continue` until the conflict is resolved. A yellow line naming a file is one of two warnings. "no
common ancestor" means the file merged as a union and may have restored a dependency or link the
other branch deleted or an issue it archived, or closed an issue it reopened; check with `uv run
dcat doctor --post-merge` and `uv run dcat list`. "parent cycle" means two branches
each moved an issue under the other; the line names the `dcat update <id> --parent ""` that breaks
it, and which of the two links to clear is the user's call, so ask before running it. Test fixtures
under `tests/` may serialize records straight to a temp store — that precedent does not extend to
this repo's own `.dogcats/`.

Red flags — if you catch yourself thinking any of these, stop:

- "it's just JSONL, one appended line is harmless"
- "faster than finding the right dcat command"
- "`git checkout .dogcats/issues.jsonl` just undoes my mistake"
- "the conflict is trivial, I can see which side is right"

Four commands rewrite the store rather than appending to it. Run each only when the user asks for
it by name, and preview with `--dry-run` first: `dcat prune` (erases every tombstoned record and
prompts for nothing), `dcat repair-jsonl`, `dcat backfill-history`, `dcat archive`.

These commands block until a human quits them and will hang the session: `dcat tui`, `dcat new`,
`dcat edit`, `dcat stream`, `dcat web`, `just web`, `just web-compare` without `--check`. Verify that behavior with a test instead
(see `docs/testing.md`), or ask the user to run the command when a visual check is needed.

## Other repositories

This repository is public, and `dcat web` shows the maintainer's private ones. Write nothing that
identifies another repository in a tracked file, a dcat issue or a commit message: no repository name,
issue ID, issue title, label or path. Describe the case instead: "an issue filed in two repos", "a
row with 21 comments", "the shared project template". Do this before running `dcat create` or `dcat
update`: the event log keeps the first text, so a later edit does not remove it. Name another
repository only when the user asks for it in that text.

## Issue workflow

Run `uv run dcat prime --opinionated` at the start of each session and again after any compaction
or clear — it outputs the workflow guide, and re-running plain `dcat prime` drops the opinionated
rules. Then run `uv run dcat list --agent-only` for the backlog. Work on bugs before features, high
priority first.

Where `dcat prime` and this file disagree, follow this file. One live divergence, and it is
deliberate: `dcat prime --opinionated` and `dcat example-md` both prescribe an `in_review` step
before closing, because that is the right default for a project whose review happens outside a pull
request. It is not the rule here. A pull request is the review surface in this repo, so take a
PR-resolved issue straight to `closed` and leave `in_review` alone. Changing the shipped default to
match this repo would be the wrong fix — it would apply our workflow to every other project.

Set an issue to `in_progress` when you begin editing files for it, and move it out as soon as you
stop. Mark more than one issue `in_progress` only when a single change closes all of them;
otherwise finish the current issue first. `dcat list` is how the user sees what is live, so a stale
`in_progress` misreports the session. When two issues have the same priority, ask the user which to
take first.

Before writing code for any new bug, feature, or change — whether the user raised it or you found
it — ask whether to create an issue first. No exceptions for small tasks; the rule exists for
traceability. Set labels with `--labels`, reusing a label already in the store.

Wait for explicit user approval before closing or deleting any issue. This approval is required for
every way to set a terminal status, not the `dcat close` command alone: `dcat update --status
closed`, a status change from the TUI, and `dcat archive` over unapproved issues all need the same
confirmation, and a confirmation applies to the IDs named in it and nothing else. A merged PR
approves code, not a tracker write. `dcat close` is reversible with `dcat reopen`; `dcat delete`
writes an absorbing tombstone that no command undoes, so name the issue and say it cannot be undone
before running it.

When work is complete:

1. Ask the user to test
2. Ask if we can close it: "Can I close issue [id] '[title]'?"
3. Run `uv run dcat close` after the user confirms
4. Ask: "Should I add this to CHANGELOG.md?" — see Changelog below

When research or discussion produces findings relevant to an existing issue, ask these as
**separate questions in order**:

1. First ask: "Should I update issue [id] with these findings?"
2. Only after that, separately ask: "Should I start working on the implementation?"

Always ask these as separate questions — the user may want to update the issue without starting work.

Issue each `dcat` command as its own shell tool call, in parallel. Separate calls keep each
command's exit code and output attributable, which a single `&&` chain with `echo` separators loses
when a command in the middle fails.

## Data files

`.dogcats/issues.jsonl` contains `issue`, `dependency`, `link` and `event` records, loaded by
`JSONLStorage` in `src/dogcat/storage.py`. It also contains, unchanged, any record whose
`record_type` this dcat does not model — a record type written by a newer release.
`JSONLStorage._preserved` contains them and every rewrite writes them back, so a line you do not
recognise is data, not debris: do not delete it, and make any new code that rewrites the file write
them back too (dogcat-68ij). Stores in other repositories may still contain an `inbox.jsonl` with
`proposal` records from dcat 0.14 or older. dcat does not read that file, but `.gitattributes`
matches it, so git runs the merge driver on it.

The store is not permanently append-only. Once superseded records exceed `COMPACTION_RATIO` of the
compacted file size, `_append` rewrites the whole file with current state only. `_load` counts them,
so the writes of separate `dcat` commands add up. The rewrite runs on a default branch alone (the
`should_compact` branch in `JSONLStorage._append`), so the first write on `main` after a merge can
compact. A large all-lines-changed diff on `issues.jsonl` is then a compaction, not corruption —
leave it. Writes take an advisory lock, so concurrent `dcat` processes
are safe and concurrent hand-edits are not. A new `JSONLStorage` mutator needs `@_mutating` (or must
run inside `_mutation()`): that reloads under the lock when another process has written, and without
it a long-lived TUI process writes back fields that process changed (dogcat-8cg1).

## Version control

Work commits directly to `main`. Commit only when the user asks, and push only when the user asks —
a push to `main` runs CI, and a push of a `release/v*` branch starts the publish pipeline.
Stage an issue's tracker records alongside the code change it belongs to with
`uv run dcat stage <id>`, then run `git commit` with no pathspec. `git add .dogcats/` would also
commit every other issue's uncommitted writes, and `git commit -- <path>` bypasses the index that
`dcat stage` wrote.
`--branch <name>` on any mutating `dcat` command is a commit onto that branch, so pass it only when
the user names the target branch.

The JSONL merge driver is live in this checkout: `.gitattributes` maps `.dogcats/**/*.jsonl` to
`merge=dcat-jsonl`, and local git config binds that to `dcat git merge-driver`. It resolves `dcat`
from PATH rather than from `src/`, so editing `merge_driver.py` changes nothing about the next merge
unless dcat is installed from this source. When `dcat` is missing from PATH the driver exits
non-zero, git marks the path conflicted, and the file contains ours-side content only — staging it
discards the other branch's issues. Run `dcat git check` before any merge, rebase, or pull that
touches `.dogcats/`, and `dcat doctor --post-merge` after.

## Development

Run `just test-changed` during development for fast feedback and `just test-all` before committing.
Run `just lint` to check, `just fmt` to fix formatting, and `just lint-all` (adds ty and pyright) before
committing — CI runs the same recipe, so a lint failure there reproduces locally.

Only documents, issues or review logs changed: don't run the test suite or the linters. If documents
changed, run only the prose test, `uv run pytest -q tests/test_prose_verbs.py`. A small script or
recipe in a text commit gets its own lint and tests, not the full run.

Run `pnpm install --frozen-lockfile` once in a fresh clone: `just lint` and `just fmt` also check
JavaScript, and fail without `node_modules`. The browser tests are skipped without a browser; see
`docs/testing.md`.

Use uv for Python dependencies and pnpm for the node ones; pip and npm are not used here.

Write tests for new features and for changed functionality. `docs/testing.md` covers the isolation
fixtures, how to run a single test, where local commands diverge from CI, and the TUI test pattern.

Import shared display values from `src/dogcat/constants.py`. It is not the only registry, and the
split matters — see `docs/cli-conventions.md` before adding a status, config key, or CLI option.

## Where the rest is documented

Read the matching file before working in that area, and update it in the same change:

- `docs/cli-conventions.md` — adding or changing a command, an option or a shared constant
- `docs/hidden-aliases.md` — renaming a command, option or config key, or removing one that looks unused
- `docs/testing.md` — writing, running or debugging a test
- `docs/releasing.md` — preparing or publishing a release, or changing its workflows
- `docs/merge-coverage.md` — changing `src/dogcat/merge_driver.py` or its tests
- `docs/sharing-a-database.md` — changing how a store is found, or namespaces
- `docs/id-collisions.md` — changing `ID_LENGTH_THRESHOLDS`
- `docs/breaking-1.0.md` — preparing 1.0, or when a review flags a contract name: add it there
- `docs/web-ui.md` — changing `dcat web`
- `docs/comparing-designs.md` — choosing how something in `dcat web` looks or behaves
- `docs/write-hooks.md` — changing or using `pre_write_hook`

When a change makes a rule here wrong — a renamed `just` target, a moved path, a changed CLI flag —
fix this file in the same commit.

Two files contain workflow rules for *users'* agents: the template in
`src/dogcat/cli/_cmd_example_md.py` and the guide in `src/dogcat/cli/_cmd_docs.py`. Those are product
surface, not rules for you. When you change one, check the other, and the summary of the template in
`README.md`.

PyPI shows `README.md` too, so its images and links need full URLs. `just readme-screenshots` takes
its images again. Keep their file names: the PyPI page of an older release shows the image on `main`.

## Writing prose

Applies to README.md, AGENTS.md, docs/, comments, docstrings, help text, printed messages,
CHANGELOG entries under `[Unreleased]` and dcat issues. Agents in other repositories read dcat's
prime, guide, example-md and help text: apply this rule there first.

Test each verb whose subject is a system, a file or a number: picture the subject physically doing
it. If it cannot, write the verb that names what happens.

- Write is / are / has / contains, not "holds", "carries", "sits", "serves as", "represents".
- "lands" -> is written / is committed / is merged; "lives in" -> is in / is stored in;
  "surfaces" -> appears / is printed; "feeds" -> is passed to; "beats" -> is preferred over.
- "silently" / "quietly" -> say what is or is not logged, printed or returned.
- "load-bearing", "blast radius", "seam", "gated" -> name the reason or the files and issues
  affected.

Use the accepted term of the field first (git: staged, committed, merged, a merge driver resolves a
conflict; JSON Lines: a record, a line; issue trackers: an issue is blocked by a dependency, has a
status and a parent; concurrency: a process holds a lock, last-writer-wins), then a vendor's
documented term (Typer, Textual, meteorjson), and a word of our own only where neither exists. Use one
term for each thing and one verb for each action, repeated exactly.

`tests/test_prose_verbs.py` fails on the banned words in docs, comments, docstrings, printed strings
and the `[Unreleased]` changelog. Add a literal use to `[[allow]]` in `tests/prose_guard.toml` with
the reason, rather than rewording around the test. `tests/prose_guard.py` is a copy: do not edit it.

## Changelog

Add entries under `[Unreleased]` at the top of `CHANGELOG.md`, never under a released version
heading — release automation reads that section to decide what ships next. Section tags:
**Added**, **Changed**, **Deprecated**, **Removed**, **Fixed**, **Security**, and **Development**
(tooling, CI, dev workflow).
