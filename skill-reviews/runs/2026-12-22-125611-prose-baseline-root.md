---
skill: prose-baseline
mode: Review + apply
target: root
rev: 907b8ed
dirty: yes
reviewers: figurative-verbs, copula-dressing, term-drift, field-terms, names-and-keys, fixtures
skipped: none (files and functions that epic dogcat-11ue deletes were left out; copula-dressing and fixtures searched comments and tests by pattern)
contracts: keep
apply: all
guard test: installed
note: boxes follow applied.md; applied text can differ from the rewrite where an editor shortened it
assigned sizes: reviewers read extracted prose, about 170-260 KB per figurative-verbs agent, under 1 MB for the lenses over all surfaces
---

## Glossary

| concept | chosen term | rejected variants | sites | status |
|---|---|---|---|---|
| issues whose parent links, or whose dependencies, form a closed path | `parent cycle`, `dependency cycle` | parent loop, circular dependency | 103 | approved |
| an issue below another one | `child issue` for one level, `descendant` for every level | subtask, sub-task | 321 | approved |
| the store that `default_storage` names, and the file that sets it | `global default store`; `global config` for the file | global fallback, global store, user-global, machine-wide | 85 | approved |
| the `.dogcats` directory with the issue data | `store` | storage, database, dogcat repository, dogcat directory | 494 | approved |
| issues that `dcat list` shows, against the status `open` | `status open` for the status; "closed, deleted and snoozed ones are hidden" for the listing | all open issues, open/in-progress issues, active issues | 17 | approved |
| issues that `--all` adds | `closed, deleted and snoozed issues` | archived and deleted issues, closed and tombstone issues | 5 | approved |
| an issue that a dependency blocks | `blocked by a dependency`; `blocker` for the other issue; `blocked` in code font for the status | unfinished dependency, blocking dependency, blocked issues | 24 | approved |
| what `git_tracking` switches off | `git checks` | git tracking, git integration checks, git health checks | 28 | approved |
| the part of an issue id before the hyphen | `namespace` | issue prefix, prefix (in this sense) | 572 | approved |
| an issue removed with `dcat delete` | `deleted` in user text; `tombstone` for the status value | tombstoned (in user text), soft delete | 201 | approved |
| a JSONL line that does not parse as a record | `malformed line` | bad line, corrupt line, corrupt tail, unparseable line | 135 | approved |
| a write hook that stops a write | `reject` | refuse, abort | 35 | approved |
| what a write hook does, and the command | `validate`; `hook` | vet; validator, scanner, policy | 22 | approved |
| the recorded changes to an issue | `event` for one, `history` for what `dcat history` prints, `event log` for the records | change history, event history, timeline, audit log, audit trail | 57 | approved |
| the merge rule that the later write is kept | `last-writer-wins`, with (LWW) at first use on a page; then `LWW` | last-write-wins, last-line-wins | 55 | approved |
| the order of statuses in a merge | `status rank` | status finality, more final status | 44 | approved |
| the commit that both branches start from | `common ancestor`; `base` for its version of the file | merge base, ancestor | 58 | approved |
| an edit of one issue on both branches | `concurrent edit` | field-level conflict, field-level loss | 39 | approved |
| one entry in a JSONL file | `record`; `dependency or link` for those two | row, edge | 680 | approved |
| a dependency or link that `dcat stage` does not stage | `not staged` | held back, left out, left unstaged | 9 | approved |
| a fault that `dcat doctor` or `dcat git check` reports | `problem` | issue (in this sense) | 7 | approved |
| an issue marked `--manual` | `manual issue`, explained as "needs a person for at least one step" | not for agents, available for agents, HITL, human in the loop | 51 | approved |
| issues listed by `dcat recently-added` | `recently added` | recently created | 21 | approved |
| settings in `config.local.toml` | `local config`; "the repo's config.local.toml" next to a `.dogcatrc` | repo-local, machine-specific, per-checkout | 42 | approved |
| the person recorded on a change | `user` in maintainer text; `author` for a comment; "who made the change" in help | operator | 12 | approved |
| the two layouts of `dcat tui` | `split-pane mode`, `single-pane mode` | split mode, split panel, narrow mode | 46 | approved |
| the screen that `dcat new` and `dcat edit` open | `TUI editor` | Textual form, Textual editor, interactive TUI | 15 | approved |
| the lock taken for a write | `advisory lock` | file lock, store lock, storage lock, advisory file lock | 33 | approved |
| the line between two issues in `dcat show` | `separator line` | horizontal rule, rule | 5 | approved |
| an id typed without its namespace, or shortened | `partial id` | short id, short hash | 61 | approved |
| the type of a JSONL record | `record type` | record kind, unknown kind, known kinds | 92 | approved |
| the program that runs | `dcat`; `dogcat` for the project and the package | Dogcat, dogcat (before a verb) | 53 | approved |
| a relation between two issues that does not block | `link` | relation, general relationship | 19 | approved |
| the record that `--blocks` and `--depends-on` write | `dependency` | blocks relationship | 10 | approved |
| the extra rules of `dcat prime --opinionated` | `opinionated` | prescriptive, stricter, strict rules | 14 | approved |
| the text that `dcat prime` prints | `workflow guide` | instructions, guide for agents | 9 | approved |
| a second name for a command; a one-character value | `alias`; `shorthand` for the one-character values of `dcat c` | shortcut, shorthand (in the first sense) | 65 | approved |
| a label on an issue | `label` | tag, label/tag | 245 | approved |
| a piece of work in the guide | `issue` | task (in this sense) | 5 | approved |
| the reference to another tracker | `external reference`; `External ref` as the field label | external refs, Ext Ref | 26 | approved |
| the character shown for a status | `symbol` | glyph, emoji, icon | 75 | approved |
| the temporary store that `--branch` uses | `scratch copy` | scratch storage, scratch store, scratch file | 13 | approved |
| a list of what is accepted | `allowlist`, or name the effect | whitelist | 8 | approved |
| the file format of the store | `JSONL`; `JSON Lines` where the abbreviation is explained | NDJSON | 237 | approved |
| the set of possible ids | `ID space` | address space | 3 | approved |
| the setting that is used when two are set | `takes precedence over`; a later file `overrides` an earlier one | wins, beats | 28 | approved |
| the record that a merge keeps | `is kept` | wins, beats, winner | 45 | approved |

Kept names: `git_tracking` (src/dogcat/config.py:307), `default_storage` (src/dogcat/global_config.py:42), `issue_prefix` (src/dogcat/config.py:304), `held_back` (src/dogcat/cli/_cmd_stage.py:93), `bad_lines` and `sidecar` (src/dogcat/cli/_cmd_admin.py:753), `issues_found` (src/dogcat/cli/_cmd_doctor.py:689), `prefix` (src/dogcat/cli/_cmd_admin.py:503), `--open` and `--all` (src/dogcat/cli/_cmd_read.py:709), `--agent-only` (src/dogcat/cli/_list_options.py:92), `recently-added` (src/dogcat/cli/_cmd_workflow.py:972), `--use-existing-folder` (src/dogcat/cli/_cmd_init.py:97), `dcat git rebase` (src/dogcat/cli/_cmd_docs.py:538), `no_agent` (src/dogcat/models.py:24), `DEFAULT_PREFIX` and `get_issue_prefix` (src/dogcat/config.py:31, 905), docs/sharing-a-database.md (file name), vulture_whitelist.py (file name). The full list, with proposed names, is in future-1.0-names.md.

## Why each term was chosen

| chosen term | reason |
|---|---|
| `parent cycle`, `dependency cycle` | graph theory: a loop joins a vertex to itself. The code has `find_parent_cycles`, `detect_cycles`, `would_create_cycle`. |
| `child issue` for one level, `descendant` for every level | the printed count covers every level (`_collect_descendants`, src/dogcat/cli/_cmd_read.py:70); there is no subtask type. |
| `global default store`; `global config` for the file | README.md already uses it; the flag is `--global`. |
| `store` | most sites; the guide says "no database"; a repository is git's. `storage` stays for the `JSONLStorage` class and its instances in maintainer text. |
| `status open` for the status; "closed, deleted and snoozed ones are hidden" for the listing | code: `_apply_default_visibility`. `active` stays for the five statuses with one rank in a merge. |
| `closed, deleted and snoozed issues` | code: nothing reads `.dogcats/archive/`. |
| `blocked by a dependency`; `blocker` for the other issue; `blocked` in code font for the status | code: only blockers with status open, in_progress or blocked count (src/dogcat/deps.py:21). |
| `git checks` | code: two readers, both skip the checks. |
| `namespace` | config key, flag and JSONL field. Other string prefixes keep the word. |
| `deleted` in user text; `tombstone` for the status value | the command and the fields `deleted_at`, `deleted_by`. In maintainer text `tombstoned` may stay: it names the status. |
| `malformed line` | most sites, and the warning that dcat logs. `invalid JSON` stays as the reason a line is malformed. |
| `reject` | the error text is "pre_write_hook rejected the write". `refuse` stays for dcat declining a command. |
| `validate`; `hook` | README.md and docs/write-hooks.md; the key is `pre_write_hook`. |
| `event` for one, `history` for what `dcat history` prints, `event log` for the records | the command, `EventLog` and the record type `event`. |
| `last-writer-wins`, with (LWW) at first use on a page; then `LWW` | named by the rule. For replay of one file, write "the last record for an id is kept". |
| `status rank` | code tables `_ISSUE_STATUS_RANK`; README.md needs "rank" to say that five statuses share one. |
| `common ancestor`; `base` for its version of the file | most prose sites, and the printed warning; git's documentation uses it for merge drivers (%O). |
| `concurrent edit` | in git a conflict is a merge that stopped; this merge succeeded. |
| `record`; `dependency or link` for those two | JSON Lines and the field `record_type`. `edge` stays for `dcat graph` and graph algorithms; `row` for tables. |
| `not staged` | git's term. The JSON key `held_back` is kept. |
| `problem` | an issue is a tracker record. |
| `manual issue`, explained as "needs a person for at least one step" | the flag; the guide says that agents do not skip these issues. |
| `recently added` | the command name is kept in this run. |
| `local config`; "the repo's config.local.toml" next to a `.dogcatrc` | the file name and the flag `--local`. |
| `user` in maintainer text; `author` for a comment; "who made the change" in help | `--by` is also used where nobody writes a text. |
| `split-pane mode`, `single-pane mode` | `SPLIT_PANE_MIN_COLS`; a terminal with too few rows also gives one pane. "full-screen view" stays: it is the pushed screen. |
| `TUI editor` | module tui/editor.py. "Editor" alone could be read as $EDITOR. |
| `advisory lock` | accepted term, most sites, and the timeout message. |
| `separator line` | the code and two guide lines say separator; "rule" means a workflow rule in the same guides. |
| `partial id` | `resolve_partial_id` and the error "Ambiguous partial ID". |
| `record type` | the field is `record_type`. |
| `dcat`; `dogcat` for the project and the package | the user types dcat, and messages start with `dcat:`. |
| `link` | the command and the record type. "General relationship" stays as the description of `relates_to`. |
| `dependency` | both flags write the same record. |
| `opinionated` | the flag. |
| `workflow guide` | the heading of the output. |
| `alias`; `shorthand` for the one-character values of `dcat c` | `_make_alias` and `TYPE_SHORTHANDS`. |
| `label` | the command, flag and field. |
| `issue` | `task` is one of the issue types. |
| `external reference`; `External ref` as the field label | `dcat show` and the TUI already use the label. |
| `symbol` | `STATUS_SYMBOLS` and the config text. |
| `scratch copy` | docs/write-hooks.md. |
| `allowlist`, or name the effect | docs/releasing.md. `vulture_whitelist.py` is vulture's name. |
| `JSONL`; `JSON Lines` where the abbreviation is explained | most sites and the file suffix. |
| `ID space` | an address space is a range of addresses. |
| `takes precedence over`; a later file `overrides` an earlier one | heading "Config precedence". |
| `is kept` | one verb for one action. `last-writer-wins` is the accepted name of the rule. |

`sites` counts the lines of all variants, the chosen one included, in the prose of the reviewed surfaces. It is the reviewers' count, not the number of rows in findings.md.

## Findings

- [x] figurative-verbs-148 .github/workflows/ci.yml:47 (Low, figurative-verbs): "Catches a loosened sdist include-list on the pull request that causes it." -> "Fails on a loosened sdist include-list in the pull request that causes it."
- [x] figurative-verbs-149 .github/workflows/ci.yml:48 (Low, figurative-verbs): "publish.yml runs the same check, but only once the merge has landed." -> "publish.yml runs the same check, but only after the pull request is merged."
- [x] figurative-verbs-150 .github/workflows/publish.yml:124 (Low, figurative-verbs): "This job builds its own tarball, so this is the only check standing over the exact bytes PyPI receives." -> "This job builds its own tarball, so this is the only check of the exact files uploaded to PyPI."
- [x] figurative-verbs-106 AGENTS.md:21 (Low, figurative-verbs): "There is no `.claude/` directory, no `permissions.deny` list and no hooks, and that is a decision rather than an omission: the guardrails have to hold for Codex and any other agent that reads this file, and a deny-list that only Claude Code honours would read as protection that is not there." -> "There is no `.claude/` directory, no `permissions.deny` list and no hooks, and that is a decision rather than an omission: the rules have to apply to Codex and any other agent that reads this file, and a deny-list that only Claude Code applies would look like protection that is not there."
- [x] term-drift-12.1 AGENTS.md:29 (Low, term-drift): "route corrupts the audit log, which the merge driver and compaction both read in order. The routes" -> "route corrupts the event log, which the merge driver and compaction both read in order. The routes"
- [x] figurative-verbs-107 AGENTS.md:33 (Low, figurative-verbs): "For conflict markers run `uv run dcat git rebase`; for a damaged file run `uv run dcat repair-jsonl --dry-run` first, because the next append silently drops unparseable lines." -> "For conflict markers run `uv run dcat git rebase`; for a damaged file run `uv run dcat repair-jsonl --dry-run` first, because the next append removes malformed lines from the file, with only a "Skipping malformed JSONL line" warning logged."
- [x] figurative-verbs-108 AGENTS.md:35 (Low, figurative-verbs): "`dcat git rebase` exits non-zero and names any file it could not resolve — that file still holds `<<<<<<<`, so do not run `git rebase --continue` until it does." -> "`dcat git rebase` exits non-zero and names any file it could not resolve. That file still contains `<<<<<<<`, so do not run `git rebase --continue` until the conflict is resolved."
- [x] field-terms-105 AGENTS.md:39 (Low, field-terms): ""parent loop" means two branches each moved an issue under the other; the line names the `dcat update <id> --parent ""` that breaks it, and which of the two links to clear is the user's call, so ask before running it." -> ""parent cycle" means two branches each moved an issue under the other; the line names the `dcat update <id> --parent ""` that breaks it, and which of the two links to clear is the user's call, so ask before running it."
- [x] term-drift-34.1 AGENTS.md:63 (Low, term-drift): "or clear — it outputs the workflow guide, and re-running plain `dcat prime` drops the strict rules." -> "or clear — it outputs the workflow guide, and re-running plain `dcat prime` drops the opinionated rules."
- [x] figurative-verbs-109 AGENTS.md:67 (Low, figurative-verbs): "Where `dcat prime` and this file disagree, this file wins." -> "Where `dcat prime` and this file disagree, follow this file."
- [x] figurative-verbs-110 AGENTS.md:71 (Low, figurative-verbs): "Changing the shipped default to match this repo would be the wrong fix — it would push every other project into our workflow." -> "Changing the shipped default to match this repo would be the wrong fix — it would apply our workflow to every other project."
- [x] figurative-verbs-111 AGENTS.md:77 (Low, figurative-verbs): "When two issues carry the same priority, ask the user which to take first." -> "When two issues have the same priority, ask the user which to take first."
- [x] figurative-verbs-112 AGENTS.md:84 (Low, figurative-verbs): "The gate covers every route to a terminal status, not the `dcat close` command alone: `dcat update --status closed`, a status change from the TUI, and `dcat archive` over unapproved issues all need the same confirmation, and a confirmation covers the IDs named in it and nothing else." -> "This approval is required for every way to set a terminal status, not the `dcat close` command alone: `dcat update --status closed`, a status change from the TUI, and `dcat archive` over unapproved issues all need the same confirmation, and a confirmation applies to the IDs named in it and nothing else."
- [x] figurative-verbs-113 AGENTS.md:112 (Low, figurative-verbs): "`.dogcats/issues.jsonl` holds `issue`, `dependency`, `link` and `event` records, loaded by `JSONLStorage` in `src/dogcat/storage.py`." -> "`.dogcats/issues.jsonl` contains `issue`, `dependency`, `link` and `event` records, loaded by `JSONLStorage` in `src/dogcat/storage.py`."
- [x] figurative-verbs-114 AGENTS.md:113 (Low, figurative-verbs): "It also carries, untouched, any record whose `record_type` this dcat does not model — a kind written by a newer release." -> "It also contains, unchanged, any record whose `record_type` this dcat does not model — a record type written by a newer release."
- [x] figurative-verbs-115 AGENTS.md:114 (Low, figurative-verbs): "`JSONLStorage._preserved` holds them and every rewrite re-emits them, so a line you do not recognise is data, not debris: do not delete it, and add the same pass-through to any new code that rewrites the file (dogcat-68ij)." -> "`JSONLStorage._preserved` contains them and every rewrite writes them back, so a line you do not recognise is data, not debris: do not delete it, and make any new code that rewrites the file write them back too (dogcat-68ij)."
- [x] figurative-verbs-116 AGENTS.md:145 (Low, figurative-verbs): "When `dcat` is missing from PATH the driver exits non-zero, git marks the path conflicted, and the file holds ours-side content only — staging it discards the other branch's issues." -> "When `dcat` is missing from PATH the driver exits non-zero, git marks the path conflicted, and the file contains ours-side content only — staging it discards the other branch's issues."
- [x] figurative-verbs-118 AGENTS.md:167 (Low, figurative-verbs): "## Where the rest lives" -> "## Where the rest is documented"
- [x] figurative-verbs-119 AGENTS.md:171 (Low, figurative-verbs): "`docs/cli-conventions.md` — adding a command, tab completions, where constants actually live" -> "`docs/cli-conventions.md` — adding a command, tab completions, where constants are defined"
- [x] term-drift-5.1 AGENTS.md:176 (Low, term-drift): "- `docs/sharing-a-database.md` — storage resolution, namespaces, environment overrides" -> "- `docs/sharing-a-database.md` — store resolution, namespaces, environment overrides"
- [x] figurative-verbs-120 AGENTS.md:183 (Low, figurative-verbs): "Three files carry workflow doctrine for *users'* agents: the template in `src/dogcat/cli/_cmd_example_md.py`, the guide in `src/dogcat/cli/_cmd_docs.py`, and the copy in `README.md`." -> "Three files contain workflow rules for *users'* agents: the template in `src/dogcat/cli/_cmd_example_md.py`, the guide in `src/dogcat/cli/_cmd_docs.py`, and the copy in `README.md`."
- [x] field-terms-133 CHANGELOG.md:7 (Medium, field-terms): "**An optional `pre_write_hook` vets records before dcat writes them.**" -> "**An optional `pre_write_hook` validates records before dcat writes them.**"
- [x] field-terms-134 CHANGELOG.md:7 (Medium, field-terms): "Set it with `dcat config set --global pre_write_hook '<command>'` and each issue or proposal mutation, including its accompanying events, first runs that command with the pending JSONL on stdin; a non-zero exit, a failure to start or a 30-second timeout refuses the write and rolls the in-memory store back." -> "Set it with `dcat config set --global pre_write_hook '<command>'` and each issue or proposal mutation, including its accompanying events, first runs that command with the pending JSONL on stdin; a non-zero exit, a failure to start or a 30-second timeout rejects the write and rolls the in-memory store back."
- [x] field-terms-135 CHANGELOG.md:7 (Medium, field-terms, figurative-verbs): "A multi-id command such as `dcat close A B C` is vetted as one batch and prints its success lines only after the write lands, so a refusal shows the error alone." -> "A multi-id command such as `dcat close A B C` is validated as one batch and prints its success lines only after the records are written, so a rejection prints only the error."
- [x] term-drift-10.1 CHANGELOG.md:7 (Medium, term-drift): "`docs/write-hooks.md` covers the contract, a Gitleaks setup and what the hook does not cover, and `examples/hooks/require_acceptance.py` is a standalone policy that refuses `in_progress` issues without acceptance criteria." -> "`docs/write-hooks.md` describes the contract, a Gitleaks setup and what the hook does not check, and `examples/hooks/require_acceptance.py` is a standalone hook that rejects `in_progress` issues without acceptance criteria."
- [x] field-terms-94 CHANGELOG.md:8 (Medium, field-terms): "**`dcat git merge-driver` and `dcat git rebase` warn when a merge joins two parent changes into a parent loop.**" -> "**`dcat git merge-driver` and `dcat git rebase` warn when a merge combines two parent changes into a parent cycle.**"
- [x] field-terms-95 CHANGELOG.md:8 (Medium, field-terms): "The merge still keeps both changes and exits 0; it now names the loop with the `dcat update <id> --parent ""` that breaks it instead of leaving it for `dcat doctor` to find (closes dogcat-3v2f)." -> "The merge still keeps both changes and exits 0; it now prints the cycle and the `dcat update <id> --parent ""` that breaks it, instead of leaving it for `dcat doctor` to find (closes dogcat-3v2f)."
- [x] figurative-verbs-122 CHANGELOG.md:12 (Medium, figurative-verbs): "Before, dcat logged a warning and carried on with defaults." -> "Before, dcat logged a warning and continued with defaults."
- [x] figurative-verbs-123 CHANGELOG.md:12 (High, figurative-verbs): "Since the file may hold a `pre_write_hook`, a broken one could silently switch validation off, so writes now fail with `Invalid global config: cannot read <path>` until the file is fixed, also for users who never set a hook." -> "Since the file may contain a `pre_write_hook`, a file that cannot be parsed could switch validation off with only that warning logged, so writes now fail with `Invalid global config: cannot read <path>` until the file is fixed, also for users who never set a hook."
- [x] field-terms-96 CHANGELOG.md:16 (Medium, field-terms, figurative-verbs): "**`dcat update` refuses a parent that would put an issue on a parent loop, and every command that walks parents survives a loop already in the store.**" -> "**`dcat update` refuses a parent that would create a parent cycle, and every command that follows parent links finishes when the store already has a cycle.**"
- [x] field-terms-97 CHANGELOG.md:16 (Medium, field-terms): "One loop then made `dcat ready` spin forever, left the loop's issues out of `dcat list --tree`, the TUI tree and `dcat graph` while the list header still counted them, hid deferred issues on a loop from `dcat list` as their own or each other's hidden subtasks, and passed `dcat doctor`." -> "One cycle then made `dcat ready` run forever, left the issues in the cycle out of `dcat list --tree`, the TUI tree and `dcat graph` while the list header still counted them, hid deferred issues in a cycle from `dcat list` as their own or each other's hidden descendants, and was not reported by `dcat doctor`."
- [x] field-terms-98 CHANGELOG.md:16 (Medium, field-terms, figurative-verbs): "A loop can still arrive by a merge of two branches whose parent changes are each valid, or by a hand edit, so `ready` stops its ancestor walk when it comes back to an id, the descendant walk expands each id once and never counts an ancestor as a descendant, both tree views show an issue on a loop at the top level, `dcat graph` starts a walk from every issue no root reached, and `dcat doctor` names each loop under data integrity with the `dcat update <id> --parent ""` that breaks it (closes dogcat-3foy)." -> "A merge of two branches whose parent changes are each valid, or a hand edit, can still create a cycle, so `ready` stops its ancestor walk when it comes back to an id, the descendant walk expands each id once and never counts an ancestor as a descendant, both tree views show an issue in a cycle at the top level, `dcat graph` starts a walk from every issue no root reached, and `dcat doctor` lists each cycle under data integrity with the `dcat update <id> --parent ""` that breaks it (closes dogcat-3foy)."
- [x] field-terms-99 CHANGELOG.md:19 (Medium, field-terms): "A long-lived process kept the store it loaded at start, so editing an issue in `dcat tui` after `dcat close` ran elsewhere reopened it and dropped its close reason, an edit could revive a deleted issue or drop a comment added elsewhere, and the parent-loop and cycle checks ran on an old graph." -> "A long-lived process kept the store it loaded at start, so editing an issue in `dcat tui` after `dcat close` ran elsewhere reopened it and dropped its close reason, an edit could restore a deleted issue or drop a comment added elsewhere, and the parent-cycle and dependency-cycle checks ran on old data."
- [x] term-drift-27.1 CHANGELOG.md:19 (Medium, term-drift): "Every write now reloads under the store lock when the file changed on disk, the corrupt-line rewrite works from the file instead of memory, and a write that fails leaves memory matching the file (closes dogcat-8cg1)." -> "Every write now reloads under the advisory lock when the file changed on disk, the rewrite after a malformed line works from the file instead of memory, and a write that fails leaves memory matching the file (closes dogcat-8cg1)."
- [x] figurative-verbs-126 CHANGELOG.md:20 (Medium, figurative-verbs): "**A status, type or kind written by a newer dcat survives an older one.**" -> "**An older dcat no longer overwrites a status or type written by a newer one.**"
- [x] term-drift-12.2 CHANGELOG.md:20 (Medium, term-drift): "The original string is now kept and written back unchanged, also in event history and by the merge driver, while display, filters and `dcat ready` still treat it as unknown." -> "The original string is now kept and written back unchanged, also in the event log and by the merge driver, while display, filters and `dcat ready` still treat it as unknown."
- [x] figurative-verbs-127 CHANGELOG.md:21 (Medium, figurative-verbs): "In a store that already holds two comments with one id, `dcat comment delete -c` removes the older and warns that the other remains (closes dogcat-1nx3)." -> "In a store that already contains two comments with one id, `dcat comment delete -c` removes the older and warns that the other remains (closes dogcat-1nx3)."
- [x] term-drift-36.1 CHANGELOG.md:22 (Medium, term-drift): "Both are shortcuts for the `in-progress` and `in-review` list commands, so the documented form failed." -> "Both are aliases of the `in-progress` and `in-review` list commands, so the documented form failed."
- [x] term-drift-25.1 CHANGELOG.md:23 (Medium, term-drift): "Picking a parent in split mode crashed the app, and in narrow mode opened a second editor; the picker now only sets the field, and Enter and Down work in its search box." -> "Picking a parent in split-pane mode crashed the app, and in single-pane mode opened a second editor; the picker now only sets the field, and Enter and Down work in its search box."
- [x] figurative-verbs-128 CHANGELOG.md:24 (Medium, figurative-verbs): "**Refresh in `dcat tui` reaches the screen.**" -> "**Refresh in `dcat tui` now updates what is shown.**"
- [x] term-drift-25.2 CHANGELOG.md:25 (Medium, term-drift): "Moving the list cursor during a split-mode edit swapped the panel and lost the edit, `d` deleted the issue being edited, and ctrl+q quit the narrow-mode editor." -> "Moving the list cursor during an edit in split-pane mode swapped the panel and lost the edit, `d` deleted the issue being edited, and ctrl+q quit the editor in single-pane mode."
- [x] figurative-verbs-129 CHANGELOG.md:26 (Medium, figurative-verbs): "**The `dcat tui` list stays in step with its search, selection and the store.**" -> "**The `dcat tui` list now matches its search, selection and the store.**"
- [x] figurative-verbs-130 CHANGELOG.md:26 (Medium, figurative-verbs): "A save or delete showed every issue while the search box kept its query, refresh moved the highlight away from the issue shown, issues closed elsewhere stayed listed until `r`, a refresh during a `git checkout` emptied the store behind the list, and keys pressed during a refresh hit a half-loaded store." -> "A save or delete showed every issue while the search box kept its query, refresh moved the highlight away from the issue shown, issues closed elsewhere stayed listed until `r`, a refresh during a `git checkout` left the list with an empty store, and keys pressed during a refresh were handled with a half-loaded store."
- [x] term-drift-29.1 CHANGELOG.md:26 (Medium, term-drift): "Rebuilds now keep the active search and selection, saves re-read the store, a failed reload keeps the previous data, keys keep working during refresh, retyping a blocker by its short id no longer removes it, and a save that fails partway says what was written (closes dogcat-2ag1)." -> "Rebuilds now keep the active search and selection, saves re-read the store, a failed reload keeps the previous data, keys keep working during refresh, retyping a blocker by its partial id no longer removes it, and a save that fails partway says what was written (closes dogcat-2ag1)."
- [x] field-terms-136 CHANGELOG.md:34 (Medium, field-terms): "**Dependencies move to latest: orjson 3.13.0, typer 0.27.3, tomli 2.5.0, ruff 0.17.1, pyright 1.1.414, djlint 1.46, hypothesis 6.168, oxlint 1.88, oxfmt 0.73 and stylelint 17.16.**" -> "**Dependencies are upgraded to orjson 3.13.0, typer 0.27.3, tomli 2.5.0, ruff 0.17.1, pyright 1.1.414, djlint 1.46, hypothesis 6.168, oxlint 1.88, oxfmt 0.73 and stylelint 17.16.**"
- [x] field-terms-59 README.md:42 (High, field-terms): "Run `dcat init` to initialize the program." -> "Run `dcat init` to create a dogcat store in your repository."
- [x] field-terms-67 README.md:47 (Medium, field-terms): "### Sharing a dogcat database between multiple repos" -> "### Sharing a dogcat store between multiple repos"
- [x] term-drift-22.1 README.md:55 (Medium, term-drift): "3. **Machine-wide default:** Set a global default store that any new repo without its own `.dogcats/` or `.dogcatrc` will fall back to:" -> "3. **Global default store:** Set a store that dcat uses in every repo without its own `.dogcats/` or `.dogcatrc`:"
- [x] term-drift-11.1 README.md:63 (Medium, term-drift): "Use optional [write hooks](docs/write-hooks.md) to validate pending records with your own local policies before writes." -> "Use optional [write hooks](docs/write-hooks.md) to validate records with your own command before dcat writes them."
- [x] figurative-verbs-38 README.md:75 (Medium, figurative-verbs): "`dcat prime` mainly concerns itself on how to use the dcat CLI, not how your workflow should be." -> "`dcat prime` mainly describes how to use the dcat CLI, not how your workflow should be."
- [x] term-drift-34.2 README.md:76 (Medium, term-drift): "`dcat prime --opinionated` is a more opinionated version of the guide for agents, with stricter guidelines." -> "`dcat prime --opinionated` prints the opinionated workflow guide: it adds rules for creating, updating and committing issues."
- [x] term-drift-20.1 README.md:89 (Medium, term-drift): "| `dcat create "Turn off the lights" --manual` | Create a manual issue (not for agents) |" -> "| `dcat create "Turn off the lights" --manual` | Create a manual issue (needs a person for at least one step) |"
- [x] term-drift-1.1 README.md:91 (High, term-drift): "| `dcat list` | List all open issues |" -> "| `dcat list` | List issues (closed, deleted and snoozed ones are hidden) |"
- [x] field-terms-53.1 README.md:94 (Medium, field-terms): "| `dcat show $id1 $id2` | Show several issues, separated by a rule (NDJSON with `--json`) |" -> "| `dcat show $id1 $id2` | Show several issues, with a separator line between them (JSONL with `--json`) |"
- [x] term-drift-12.3 README.md:95 (Medium, term-drift): "| `dcat show $id --include-history` | Show an issue with its full event history appended |" -> "| `dcat show $id --include-history` | Show an issue with its full history appended |"
- [x] field-terms-79 README.md:100 (High, field-terms): "Show the full dependency graph as ASCII" -> "Show all dependencies and parent-child relationships as a text diagram"
- [x] term-drift-3.1 README.md:103 (Medium, term-drift): "| `dcat ready` | List issues not blocked by other issues |" -> "| `dcat ready` | List issues that are ready to work on (not blocked by a dependency) |"
- [x] term-drift-3.2 README.md:104 (High, term-drift): "| `dcat blocked` | List all blocked issues |" -> "| `dcat blocked` | List issues blocked by a dependency |"
- [x] field-terms-76 README.md:115 (Medium, field-terms): "Delete an issue (soft delete)" -> "Delete an issue (no command restores it)"
- [x] term-drift-26.1 README.md:119 (Medium, term-drift): "| `dcat new` | Interactive TUI for creating a new issue |" -> "| `dcat new` | Open the TUI editor to create a new issue |"
- [x] term-drift-26.2 README.md:120 (Medium, term-drift): "| `dcat edit [$id]` | Interactive TUI for editing an issue |" -> "| `dcat edit [$id]` | Open the TUI editor to edit an issue |"
- [x] term-drift-12.4 README.md:131 (Medium, term-drift): "| `dcat history` | Show change history timeline |" -> "| `dcat history` | Show issue history |"
- [x] field-terms-19 README.md:140 (Medium, field-terms): "### Git Workflows: Merges and Field-Level Conflicts" -> "### Git Workflows: Merges and Concurrent Edits"
- [x] field-terms-15 README.md:142 (Medium, field-terms): "The driver implements a state-based merge algebra:" -> "The driver merges the file record by record, with one rule for each record type:"
- [x] term-drift-31.1 README.md:142 (Medium, term-drift): "Dogcat uses a custom merge driver (`dcat git setup` installs it) to automatically resolve JSONL conflicts." -> "dcat has a custom merge driver (`dcat git setup` installs it) that resolves most JSONL conflicts automatically."
- [x] field-terms-9 README.md:144 (High, field-terms): "- **Issues**: LWW by status finality first, then `updated_at`." -> "- **Issues**: the record with the higher status rank is kept; between statuses of the same rank, last-writer-wins (LWW) by `updated_at`."
- [x] figurative-verbs-39 README.md:144 (Medium, figurative-verbs): "Status rank is `draft` < the active statuses (`open`, `in_progress`, `in_review`, `blocked`, `deferred`) < `closed` < `tombstone`; a more final status wins regardless of timestamp, so a branch that closes or deletes an issue is never silently reverted by a later edit that left it open elsewhere." -> "Status rank is `draft` < the active statuses (`open`, `in_progress`, `in_review`, `blocked`, `deferred`) < `closed` < `tombstone`; the record with the higher rank is kept regardless of timestamp, so a close or delete on one branch is never reverted by a later edit that left the issue open elsewhere."
- [x] figurative-verbs-40 README.md:144 (Medium, figurative-verbs): "Within one rank the later `updated_at` wins **entirely** — concurrent edits to different fields on the same issue may result in data loss." -> "Within one rank the **entire** record with the later `updated_at` is kept — concurrent edits to different fields on the same issue may result in data loss."
- [x] figurative-verbs-41 README.md:144 (Medium, figurative-verbs): "For example, if branch A edits the title and branch B edits the priority (with a later timestamp) and both leave the issue open, B's entire record wins and A's title edit is lost." -> "For example, if branch A edits the title and branch B edits the priority (with a later timestamp) and both leave the issue open, B's entire record is kept and A's title edit is lost."
- [x] field-terms-14 README.md:148 (Medium, field-terms, figurative-verbs): "Deletes on one side win over silent no-ops on the other." -> "A dependency or link deleted on one side stays deleted when the other side did not change it."
- [x] field-terms-13 README.md:150 (Medium, field-terms): "- **Events**: Append-only, deduplicated by identity." -> "- **Events**: The union of both sides' records, deduplicated by identity."
- [x] field-terms-20 README.md:152 (Medium, field-terms): "**Detecting field-level conflicts:** After a merge, run `dcat doctor --post-merge` to detect concurrent edits." -> "**Detecting concurrent edits:** After a merge, run `dcat doctor --post-merge` to list the issues that both branches edited."
- [x] field-terms-21 README.md:152 (High, field-terms): "If you detect unexpected conflicts, coordinate edits across branches or use `dcat update` to manually restore lost changes." -> "If the merge dropped an edit you want, set the field again with `dcat update`. To avoid this, coordinate edits across branches."
- [x] term-drift-26.3 README.md:173 (Medium, term-drift): "TUI for creating new issues (`dcat new`):" -> "TUI editor for a new issue (`dcat new`):"
- [x] term-drift-26.4 README.md:176 (Medium, term-drift): "TUI for editing issues, select the one you want to edit (`dcat edit`):" -> "Picker for the issue to open in the TUI editor (`dcat edit`):"
- [x] term-drift-26.5 README.md:179 (Medium, term-drift): "TUI for editing issues (`dcat edit $id`):" -> "TUI editor for one issue (`dcat edit $id`):"
- [x] fixtures-20 benchmark.py:184 (Low, fixtures): "`"PR ready for review: https://github.com/example/repo/pull/{pr_num}",`" -> "`"PR ready for review: https://example.com/repo/pull/{pr_num}",`"
- [x] fixtures-21 benchmark.py:197 (Low, fixtures): "`"https://github.com/example/repo/issues/{num}",`" -> "`"https://example.com/repo/issues/{num}",`"
- [x] fixtures-22 benchmark.py:198 (Low, fixtures): "`"https://github.com/example/repo/pull/{num}",`" -> "`"https://example.com/repo/pull/{num}",`"
- [x] fixtures-23 benchmark.py:200 (Low, fixtures): "`"https://linear.app/team/issue/TEAM-{num}",`" -> "`"https://example.com/team/issue/TEAM-{num}",`"
- [x] fixtures-24 benchmark.py:201 (Low, fixtures): "`"https://trello.com/c/{card_id}",`" -> "`"https://example.com/c/{card_id}",`"
- [x] term-drift-39.1 benchmark.py:204 (Low, term-drift): "None,  # Many issues have no external ref" -> "None,  # Many issues have no external reference"
- [x] figurative-verbs-151 benchmark.py:687 (Low, figurative-verbs): "Key order matches :func:`dogcat.event_log._serialize` (``record_type`` first) so the storage load fast path sees realistic bytes." -> "Key order matches :func:`dogcat.event_log._serialize` (``record_type`` first) so the storage load fast path parses realistic bytes."
- [x] figurative-verbs-152 benchmark.py:780 (Low, figurative-verbs): "Also generate raw event records (realistic stores carry roughly as many event lines as issue lines)" -> "Also generate raw event records (realistic stores contain roughly as many event lines as issue lines)"
- [x] figurative-verbs-153 benchmark.py:855 (Low, figurative-verbs): "Measures two phases per iteration: *startup* (the JSONLStorage constructor — what every dcat command pays; with lazy materialization this is raw parse + validation) and *list* (``storage.list()`` — full Issue materialization, what full-scan commands additionally pay)." -> "Measures two phases per iteration: *startup* (the JSONLStorage constructor, which every dcat command runs; with lazy materialization this is raw parse + validation) and *list* (``storage.list()`` — full Issue materialization, which full-scan commands also run)."
- [x] figurative-verbs-58 docs/cli-conventions.md:5 (Low, figurative-verbs): "## Where constants actually live" -> "## Where constants are defined"
- [x] figurative-verbs-59 docs/cli-conventions.md:7 (Low, figurative-verbs): "`src/dogcat/constants.py` holds display metadata and layout literals: colors, symbols, the UI option lists (`STATUS_OPTIONS`, `TYPE_OPTIONS`, `PRIORITY_OPTIONS`, `PRIORITY_NAMES`), shorthands, filenames and limits." -> "`src/dogcat/constants.py` contains display metadata and layout literals: colors, symbols, the UI option lists (`STATUS_OPTIONS`, `TYPE_OPTIONS`, `PRIORITY_OPTIONS`, `PRIORITY_NAMES`), shorthands, filenames and limits."
- [x] term-drift-23.1 docs/cli-conventions.md:19 (Low, term-drift): "it belongs in the CLI and global registries, not the repo-local runtime registry." -> "it belongs in the CLI and global registries, not the runtime registry for a store's own config."
- [x] figurative-verbs-60 docs/cli-conventions.md:21 (Low, figurative-verbs): "**Paths** — `constants.py` owns the names, and `config.py` re-declares `DOGCATS_DIR_NAME` and adds `CONFIG_FILENAME` / `LOCAL_CONFIG_FILENAME` of its own." -> "**Paths** — `constants.py` defines the names, and `config.py` re-declares `DOGCATS_DIR_NAME` and adds `CONFIG_FILENAME` / `LOCAL_CONFIG_FILENAME` of its own."
- [x] copula-dressing-2 docs/cli-conventions.md:26 (Low, copula-dressing): "One file per command area, `src/dogcat/cli/_cmd_<area>.py`, exposing a single `def register(app: typer.Typer) -> None:` that declares the commands inside it." -> "One file per command area, `src/dogcat/cli/_cmd_<area>.py`, containing a single `def register(app: typer.Typer) -> None:` that declares the commands inside it."
- [x] figurative-verbs-61 docs/cli-conventions.md:27 (Low, figurative-verbs): "Add the module name to `_COMMAND_MODULES` in `src/dogcat/cli/__init__.py` — registration is an explicit list, not auto-discovery, so an unlisted module does not exist to the CLI." -> "Add the module name to `_COMMAND_MODULES` in `src/dogcat/cli/__init__.py` — registration is an explicit list, not auto-discovery, so the commands in an unlisted module are never registered."
- [x] figurative-verbs-62 docs/cli-conventions.md:31 (Low, figurative-verbs): "Import and registration failures are caught per module and downgraded to a `_logger.warning`, so a broken import makes one command vanish silently while the rest of dcat keeps working." -> "Import and registration failures are caught per module and logged with `_logger.warning`, so a broken import removes that module's commands, with only the warning to say so, while the rest of dcat keeps working."
- [x] figurative-verbs-63 docs/cli-conventions.md:43 (Low, figurative-verbs): "That only works when the body gets its storage from `get_storage(dogcats_dir)`; a command that builds a `JSONLStorage` itself would silently write the current checkout instead." -> "That only works when the body gets its storage from `get_storage(dogcats_dir)`; a command that builds a `JSONLStorage` itself would write to the current checkout instead, without an error."
- [x] figurative-verbs-64 docs/cli-conventions.md:56 (Low, figurative-verbs): "Shared completers live in `src/dogcat/cli/_completions.py` and return `list[tuple[str, str]]` (value, description) pairs." -> "Shared completers are in `src/dogcat/cli/_completions.py` and return `list[tuple[str, str]]` (value, description) pairs."
- [x] field-terms-146 docs/cli-conventions.md:63 (Low, field-terms): "Two options deliberately have no callback: `dcat init --namespace` names a namespace that does not exist yet, and the hidden `--namespace` added by `with_ns_shim` is plumbing rather than user input." -> "Two options deliberately have no callback: `dcat init --namespace` names a namespace that does not exist yet, and the hidden `--namespace` added by `with_ns_shim` is internal, not user input."
- [x] copula-dressing-3 docs/cli-conventions.md:66 (Low, copula-dressing): "`complete_dep_types` and `complete_link_types` currently offer a subset of `DependencyType` and `LinkType`, so valid values do not tab-complete." -> "`complete_dep_types` and `complete_link_types` currently return a subset of `DependencyType` and `LinkType`, so valid values do not tab-complete."
- [x] field-terms-71 docs/id-collisions.md:7 (Low, field-terms): "## Address space" -> "## ID space"
- [x] field-terms-72 docs/id-collisions.md:9 (Low, field-terms): "IDs are base36 strings (alphabet `0-9a-z`), so the space for length L is `N = 36^L`:" -> "IDs are base36 strings (alphabet `0-9a-z`), so the ID space for length L is `N = 36^L`:"
- [x] field-terms-73 docs/id-collisions.md:11 (Low, field-terms): "| Length L | Address space N |" -> "| Length L | ID space N |"
- [x] field-terms-69 docs/id-collisions.md:25 (Low, field-terms, figurative-verbs): "Cumulative (birthday paradox) — the chance that *any* collision has been hit over the life of a database holding `k` IDs, i.e. that at least one `IDGenerator.generate_id` call has retried:" -> "Cumulative (birthday problem) — the chance that *any* collision has occurred over the life of a store with `k` IDs, i.e. that at least one `IDGenerator.generate_id` call has retried:"
- [x] figurative-verbs-83 docs/id-collisions.md:33 (Low, figurative-verbs): "## Why the thresholds sit where they do" -> "## Why the thresholds have these values"
- [x] figurative-verbs-84 docs/id-collisions.md:35 (Low, figurative-verbs): "Each band's upper bound was picked to hold `p_all` to a few percent:" -> "Each band's upper bound was picked to keep `p_all` to a few percent:"
- [x] field-terms-70 docs/id-collisions.md:48 (Low, field-terms): "`dcat doctor --check-id-distribution` reports live `p_step` and `p_all` for the current database." -> "`dcat doctor --check-id-distribution` reports `p_step` and `p_all` for the current store."
- [x] figurative-verbs-85 docs/merge-coverage.md:13 (Low, figurative-verbs): "A `gap` row must carry the id of an open issue." -> "A `gap` row must contain the id of an open issue."
- [x] field-terms-10 docs/merge-coverage.md:18 (Low, field-terms): "## Issues (LWW by status finality, then `updated_at`)" -> "## Issues (higher status rank, then last-writer-wins (LWW) by `updated_at`)"
- [x] figurative-verbs-86 docs/merge-coverage.md:25 (Low, figurative-verbs): "Monotonic within a status rank: later edit wins, never resurrected (cross-rank finality covered by the two rows below)" -> "Monotonic within a status rank: the later edit is kept, and an older version never replaces it (edits across ranks are covered by the two rows below)"
- [x] figurative-verbs-87 docs/merge-coverage.md:27 (Low, figurative-verbs): "Issue `closed` wins over a later `open` edit on the other side" -> "Issue `closed` is kept over a later `open` edit on the other side"
- [x] figurative-verbs-88 docs/merge-coverage.md:29 (Low, figurative-verbs): "Cross-timezone: absolute later timestamp wins" -> "Cross-timezone: the record with the absolute later timestamp is kept"
- [x] field-terms-28 docs/merge-coverage.md:50 (Low, field-terms, figurative-verbs): "Delete on either side wins over no-op on the other (deps)" -> "A deletion on either side is kept when the other side did not change the record (deps)"
- [x] field-terms-29 docs/merge-coverage.md:51 (Low, field-terms, figurative-verbs): "Delete on either side wins over no-op on the other (links)" -> "A deletion on either side is kept when the other side did not change the record (links)"
- [x] figurative-verbs-91 docs/merge-coverage.md:54 (Low, figurative-verbs): "Re-add wins over a stale delete on the other side" -> "A re-added record is kept over a stale delete on the other side"
- [x] field-terms-23 docs/merge-coverage.md:56 (Low, field-terms): "Both sides agreeing on identity collapse to one row" -> "Two records with the same identity on both sides are merged into one record"
- [x] field-terms-24 docs/merge-coverage.md:57 (Low, field-terms): "The collapsed row is picked by canonical content, so concurrent adds differing only in `created_at`/`created_by` resolve the same way in both merge directions" -> "The record that is kept is picked by canonical content, so concurrent adds differing only in `created_at`/`created_by` resolve the same way in both merge directions"
- [x] term-drift-30.1 docs/merge-coverage.md:60 (Low, term-drift): "Sorting and the content tie-break leave the deletion rule and the unknown-kind passthrough alone" -> "Sorting and the content tie-break leave the deletion rule and the unknown-record-type passthrough alone"
- [x] term-drift-30.2 docs/merge-coverage.md:71 (Low, term-drift): "## Unknown kinds (union, deduplicated by exact content)" -> "## Unknown record types (union, deduplicated by exact content)"
- [x] figurative-verbs-92 docs/merge-coverage.md:75 (Low, figurative-verbs): "A record whose `record_type` this dcat does not know survives the merge, from either side" -> "A record whose `record_type` this dcat does not recognise is kept by the merge, from either side"
- [x] field-terms-25 docs/merge-coverage.md:76 (Low, field-terms): "The same unknown record on both sides collapses to one row" -> "The same unknown record on both sides is written once"
- [x] term-drift-30.3 docs/merge-coverage.md:80 (Low, term-drift): "| Output position: after the events, so the known kinds keep compaction order | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_records_sort_last_after_events` | green |" -> "| Output position: after the events, so the known record types keep compaction order | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_records_sort_last_after_events` | green |"
- [x] term-drift-30.4 docs/merge-coverage.md:81 (Low, term-drift): "| The five known kinds merge identically whether or not an unknown record is present | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_records_do_not_perturb_known_kinds` | green |" -> "| The five known record types merge identically whether or not an unknown record is present | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_records_do_not_perturb_known_kinds` | green |"
- [x] figurative-verbs-93 docs/merge-coverage.md:84 (Low, figurative-verbs): "End-to-end through the *other* caller: `dcat git rebase` writes the merged list over the file too, so it has to carry the record as well" -> "End-to-end through the *other* caller: `dcat git rebase` writes the merged list over the file too, so that list has to contain the record as well"
- [x] figurative-verbs-94 docs/merge-coverage.md:88 (Low, figurative-verbs): "The command overwrites each conflicted file with `merge_jsonl`'s output, so the rows above only hold end-to-end if it feeds the merger the same inputs git would." -> "The command overwrites each conflicted file with `merge_jsonl`'s output, so the rows above are only true end-to-end if it passes the merger the same inputs git would."
- [x] field-terms-100 docs/merge-coverage.md:96 (Low, field-terms, figurative-verbs): "A resolve that joins two valid parent changes into a parent loop keeps both, exits 0, and names the loop per file with the `dcat update <id> --parent ""` that breaks it; a loop one side already held is not named" -> "A resolve that combines two valid parent changes into a parent cycle keeps both, exits 0, and prints the cycle for each file with the `dcat update <id> --parent ""` that breaks it; a cycle that was already on one side is not printed"
- [x] figurative-verbs-96 docs/merge-coverage.md:100 (Low, figurative-verbs): "Exit 0 never coexists with a file still holding conflict markers" -> "The command never exits 0 while a file still contains conflict markers"
- [x] field-terms-30 docs/merge-coverage.md:108 (Low, field-terms, figurative-verbs): "Deletes win against silence (issues)" -> "A deletion on one side is kept when the other side did not change the issue"
- [x] term-drift-14.1 docs/merge-coverage.md:109 (Low, term-drift): "Last-line-wins is bounded by base: concurrent dep/link adds and deletes resolve via the three-way comparison, not by timestamp" -> "The last line for a key is used only among records in the base: concurrent dep/link adds and deletes resolve via the three-way comparison, not by timestamp"
- [x] term-drift-30.5 docs/merge-coverage.md:110 (Low, term-drift): "Effectively a CRDT: every kind converges across argument order, so `merge(base, ours, theirs)` and `merge(base, theirs, ours)` agree" -> "Effectively a CRDT: every record type converges across argument order, so `merge(base, ours, theirs)` and `merge(base, theirs, ours)` agree"
- [x] figurative-verbs-98 docs/merge-coverage.md:119 (Low, figurative-verbs): "the detector surfaces the loss; the merge itself still drops the older writer" -> "the detector reports the loss; the merge itself still drops the older writer's record"
- [x] field-terms-101 docs/merge-coverage.md:122 (Low, field-terms): "A merge can close a parent loop: two branches that each make a valid parent change (A under B, B under A) merge into one, and the merger keeps both changes rather than picking a side" -> "A merge can create a parent cycle: two branches that each make a valid parent change (A under B, B under A) merge into one, and the merger keeps both changes rather than picking a side"
- [x] field-terms-102 docs/merge-coverage.md:123 (Low, field-terms, figurative-verbs): "`dcat git merge-driver` names each parent loop the merge produced with the update that breaks it, still writes the merge and exits 0, and says nothing when there is no loop or when one side already held it" -> "`dcat git merge-driver` logs each parent cycle the merge produced with the update that breaks it, still writes the merge and exits 0, and logs nothing when there is no cycle or when the cycle was already on one side"
- [x] field-terms-103 docs/merge-coverage.md:124 (Low, field-terms, figurative-verbs): "Only a loop neither side held counts as made by the merge (`find_new_parent_loops`): one a side carried in is left to `dcat doctor`, a side's last record for an id decides its parent, and the same issues looped the other way round are a different loop" -> "Only a cycle that was on neither side counts as made by the merge (`find_new_parent_loops`): one that was already on a side is left to `dcat doctor`, a side's last record for an id decides its parent, and a cycle through the same issues in the opposite direction is a different cycle"
- [x] field-terms-104 docs/merge-coverage.md:125 (Low, field-terms): "The loop check (`find_parent_loops`) reads issue records only, treats a non-string or missing parent as no parent, and adds no second unknown-kind warning, so it cannot fail or clutter a merge that succeeded" -> "The cycle check (`find_parent_loops`) reads issue records only, treats a non-string or missing parent as no parent, and adds no second unknown-record-type warning, so it cannot fail a merge that succeeded or repeat its warnings"
- [x] figurative-verbs-101 docs/merge-coverage.md:128 (Low, figurative-verbs): "A `.gitattributes` still carrying the pre-widening narrow pattern is reported by `dcat git check`, and `dcat git setup` replaces it rather than appending beside it" -> "A `.gitattributes` that still contains the pre-widening narrow pattern is reported by `dcat git check`, and `dcat git setup` replaces it rather than appending a second entry"
- [x] term-drift-30.6 docs/merge-coverage.md:177 (Low, term-drift): "3. **Unknown record kinds were erased, not preserved,** until dogcat-68ij." -> "3. **Unknown record types were erased, not preserved,** until dogcat-68ij."
- [x] term-drift-30.7 docs/merge-coverage.md:178 (Low, term-drift): "`merge_jsonl` assembled its result from the five known kinds only, and both" -> "`merge_jsonl` assembled its result from the five known record types only, and both"
- [x] term-drift-30.8 docs/merge-coverage.md:180 (Low, term-drift): "written by a newer dcat deleted every record of the new kind, with no" -> "written by a newer dcat deleted every record of the new record type, with no"
- [x] figurative-verbs-102 docs/merge-coverage.md:183 (Low, figurative-verbs): "`JSONLStorage._load` routed the same records to the issue parser, which raised on the missing `title`, so they landed in `_bad_lines`, set `_needs_compaction`, and the next `_append` rewrote the file without them." -> "`JSONLStorage._load` passed the same records to the issue parser, which raised on the missing `title`, so they were added to `_bad_lines`, `_needs_compaction` was set, and the next `_append` rewrote the file without them."
- [x] field-terms-26 docs/merge-coverage.md:191 (Low, field-terms, figurative-verbs): "On a default configuration the base arrived empty, `_merge_three_way` read every row as "added by one side", and a `dcat dep X remove --depends-on Y` on the rebased branch came back with no warning." -> "On a default configuration the base was empty, `_merge_three_way` treated every record as "added by one side", and a dependency removed with `dcat dep X remove --depends-on Y` on the rebased branch was restored with no warning."
- [x] term-drift-30.9 docs/merge-coverage.md:197 (Low, term-drift): "5. **Dependencies and links were the one kind that did not converge** until" -> "5. **Dependencies and links were the one record type that did not converge** until"
- [x] field-terms-27 docs/merge-coverage.md:199 (Low, field-terms): "Two defects: `_merge_three_way` iterated `set(base) | set(ours) | set(theirs)`, and Python randomizes string hashing per process, so the same merge laid the same rows out differently on every run — semantically identical stores whose merge commits differed byte-for-byte." -> "Two defects: `_merge_three_way` iterated `set(base) | set(ours) | set(theirs)`, and Python randomizes string hashing per process, so the same merge wrote the same records in a different order on every run — semantically identical stores whose merge commits differed byte-for-byte."
- [x] figurative-verbs-104 docs/merge-coverage.md:203 (Low, figurative-verbs): "And a key present on both sides resolved to `theirs`, so two branches that both ran `dcat dep A add --depends-on B` kept whichever counterparty's `created_at`/`created_by` the merge direction happened to favour — the same class of bug dogcat-1xgi fixed for issues via `_tie_break_key`, which deps and links never got." -> "And a key present on both sides resolved to `theirs`, so when two branches both ran `dcat dep A add --depends-on B`, the merge direction decided whose `created_at`/`created_by` was kept — the same class of bug dogcat-1xgi fixed for issues via `_tie_break_key`, which was never applied to deps and links."
- [x] figurative-verbs-105 docs/merge-coverage.md:208 (Low, figurative-verbs): "The new property tests compare the dep/link block as an ordered list, not as a set: a set comparison passes against the unsorted union and sees only half the bug." -> "The new property tests compare the dep/link block as an ordered list, not as a set: a set comparison passes against the unsorted union and detects only half the bug."
- [x] field-terms-137 docs/releasing.md:7 (Low, field-terms): "`just release-prep <version>` runs the lint and test suites, stamps `CHANGELOG.md`, resets an existing `release/v<version>` branch to `main`, force-pushes it with lease, pushes a `vX.Y.Z-rc.N` tag that fires `.github/workflows/release.yml`, and opens a pull request." -> "`just release-prep <version>` runs the lint and test suites, adds the version heading to `CHANGELOG.md`, resets an existing `release/v<version>` branch to `main` when `main` has new commits and then pushes it with `--force-with-lease`, pushes a `vX.Y.Z-rc.N` tag that triggers `.github/workflows/release.yml`, and opens a pull request."
- [x] field-terms-138 docs/releasing.md:9 (Low, field-terms): "An existing branch counts whether or not the clone has it — a remote-only branch is fetched, because branching off `main` instead forks a sibling commit no push can fast-forward." -> "A branch counts as existing even when it is only on the remote: the script fetches it, because creating it again from `main` would make it diverge from the remote branch, and the push would be rejected as non-fast-forward."
- [x] field-terms-139 docs/releasing.md:13 (Low, field-terms, figurative-verbs): "The tag goes out only after the branch push lands, and a rejected push deletes the local tag and stops." -> "The script pushes the tag only after the branch push succeeds; if the branch push is rejected, it deletes the local tag and stops."
- [x] field-terms-140 docs/releasing.md:14 (Low, field-terms): "Both are there because one `push --tags` published `v0.14.2-rc.2` on a commit no branch reached (dogcat-43d6)." -> "Both are there because one `push --tags` published `v0.14.2-rc.2` on a commit that was not reachable from any branch (dogcat-43d6)."
- [x] field-terms-141 docs/releasing.md:17 (Low, field-terms): "Merging that pull request fires `.github/workflows/publish.yml`: it tags `vX.Y.Z`, uploads the wheel and sdist to PyPI, creates the GitHub release, and pushes a formula commit to the `oroddlokken/homebrew-tap` repo." -> "Merging that pull request triggers `.github/workflows/publish.yml`: it tags `vX.Y.Z`, uploads the wheel and sdist to PyPI, creates the GitHub release, and pushes a formula commit to the `oroddlokken/homebrew-tap` repo."
- [x] field-terms-142 docs/releasing.md:26 (Low, field-terms, figurative-verbs): "`publish.yml` fires only for merged pull requests whose head branch starts with `release/v`; landing the same commits any other way skips publishing entirely." -> "The publish job in `publish.yml` runs only for merged pull requests whose head branch starts with `release/v`; when the same commits reach `main` any other way, nothing is published."
- [x] figurative-verbs-69 docs/releasing.md:26 (Low, figurative-verbs): "The branch name is load-bearing." -> "The branch name decides whether anything is published."
- [x] figurative-verbs-71 docs/releasing.md:30 (Low, figurative-verbs): "A step added to one has to be added to the other, or the failure surfaces only at release time, when the merge has already landed on `main` (dogcat-11yx)." -> "A step added to one has to be added to the other, or the failure appears only at release time, when the pull request is already merged to `main` (dogcat-11yx)."
- [x] figurative-verbs-72 docs/releasing.md:33 (Low, figurative-verbs): "## Refresh the editable install after the release tag lands" -> "## Refresh the editable install after the release tag is pushed"
- [x] figurative-verbs-73 docs/releasing.md:36 (Low, figurative-verbs): "Left stale, it keeps reporting the previous dev version after `publish.yml` tags `vX.Y.Z`, and every repo holding records written by the released dcat warns that the running tool is older." -> "Left stale, it keeps reporting the previous dev version after `publish.yml` tags `vX.Y.Z`, and in every repo containing records written by the released dcat it warns that the running tool is older."
- [x] field-terms-143 docs/releasing.md:38 (Low, field-terms): "`just release-prep` waits for the publish run, pulls the tag, and ends with `just uv-sync-reinstall`, which restamps the version." -> "`just release-prep` waits for the publish run, fetches the tag, pulls `main`, and ends with `just uv-sync-reinstall`, which reinstalls dogcat so that hatch-vcs computes the version again."
- [x] figurative-verbs-74 docs/releasing.md:42 (Low, figurative-verbs): "## `just check-sdist` guards what reaches PyPI" -> "## `just check-sdist` checks what is uploaded to PyPI"
- [x] figurative-verbs-75 docs/releasing.md:44 (Low, figurative-verbs): "`scripts/check-sdist` fails when the source distribution exceeds 1 MiB or holds a top-level entry outside its allowlist." -> "`scripts/check-sdist` fails when the source distribution exceeds 1 MiB or contains a top-level entry outside its allowlist."
- [x] figurative-verbs-76 docs/releasing.md:45 (Low, figurative-verbs): "`pyproject.toml`'s `[tool.hatch.build.targets.sdist]` include-list is what keeps the tarball to `src/`, `docs/` and four files; the script is the alarm for that section being loosened, which nothing else catches until the release is already published (dogcat-sin0)." -> "`pyproject.toml`'s `[tool.hatch.build.targets.sdist]` include-list is what limits the tarball to `src/`, `docs/` and four files; the script fails when that section is loosened, which nothing else detects until the release is already published (dogcat-sin0)."
- [x] figurative-verbs-77 docs/releasing.md:49 (Low, figurative-verbs): "The entry check earns its place beside the size one." -> "The entry check is needed as well as the size check."
- [x] figurative-verbs-78 docs/releasing.md:49 (Low, figurative-verbs): "hatchling reads the root `.gitignore` alone, so a directory a tool gitignores from inside itself stays invisible to `git status` and still ships — `.hypothesis/` rode along in 21 releases that way, and `.pytest_cache/` caches identically." -> "hatchling reads the root `.gitignore` alone, so a directory a tool gitignores from inside itself is not listed by `git status` and is still included in the sdist — `.hypothesis/` was included in 21 releases that way, and `.pytest_cache/` ignores itself in the same way."
- [x] field-terms-144 docs/releasing.md:56 (Low, field-terms, figurative-verbs): "`publish.yml` runs it **before** the tag push, because that push is the first irreversible step and a guard firing after it would strand `vX.Y.Z` on origin with no release behind it." -> "`publish.yml` runs it **before** the tag push, because that push is the first irreversible step, and a check that failed after it would leave the tag `vX.Y.Z` on origin with no release."
- [x] figurative-verbs-80 docs/releasing.md:58 (Low, figurative-verbs): "`publish-pypi` runs it once more against its own build, which is the only check standing over the exact bytes PyPI receives." -> "`publish-pypi` runs it once more against its own build, which is the only check of the exact files uploaded to PyPI."
- [x] figurative-verbs-81 docs/releasing.md:71 (Low, figurative-verbs): "The formula lives in a separate repo." -> "The formula is in a separate repo."
- [x] field-terms-68 docs/sharing-a-database.md:1 (Medium, field-terms): "# Sharing a dogcat database between multiple repos" -> "# Sharing a dogcat store between multiple repos"
- [x] term-drift-22.2 docs/sharing-a-database.md:3 (Medium, term-drift): "This guide covers the two shared-store setups: machine-wide via global config, or per-repo via `.dogcatrc`. The two can coexist. The third setup, a repo's own local `.dogcats/`, is the default and needs no configuration." -> "This guide covers the two shared-store setups: a global default store set in the global config, or a per-repo `.dogcatrc`. The two can coexist. The third setup, a repo's own local `.dogcats/`, is the default and needs no configuration."
- [x] term-drift-22.3 docs/sharing-a-database.md:7 (Medium, term-drift): "If you want every new repo on the machine to use the same shared store automatically, set the user-global config once:" -> "If you want every new repo on the machine to use the same shared store automatically, set the global default store once in the global config:"
- [x] figurative-verbs-43 docs/sharing-a-database.md:15 (Medium, figurative-verbs): "The config lives at `$XDG_CONFIG_HOME/dogcat/config.toml` (or `~/.config/dogcat/config.toml`)." -> "The config is stored in `$XDG_CONFIG_HOME/dogcat/config.toml` (or `~/.config/dogcat/config.toml`)."
- [x] term-drift-5.2 docs/sharing-a-database.md:17 (Medium, term-drift): "**Agents:** `--global` writes to the user's home directory, not the repo, and changes storage resolution for every repo on the machine that has no `.dogcats/` or `.dogcatrc`." -> "**Agents:** `--global` writes to the user's home directory, not the repo, and changes which store dcat uses in every repo on the machine that has no `.dogcats/` or `.dogcatrc`."
- [x] term-drift-22.4 docs/sharing-a-database.md:19 (Medium, term-drift): "The `.dogcatrc` / `config.local.toml` setup below is still supported. Use it when you want a specific repo to opt into a different namespace, or to share between just a few repos rather than machine-wide." -> "The `.dogcatrc` / `config.local.toml` setup below is still supported. Use it when you want a specific repo to opt into a different namespace, or to share between just a few repos rather than between all of them."
- [x] figurative-verbs-44 docs/sharing-a-database.md:24 (Medium, figurative-verbs): "# shared store lives here" -> "# contains the shared store"
- [x] field-terms-64 docs/sharing-a-database.md:54 (Medium, field-terms): "### 2. Link each repo" -> "### 2. Point each repo at the shared store"
- [x] field-terms-65 docs/sharing-a-database.md:56 (Medium, field-terms): "In each app repo, link to the shared store:" -> "In each app repo, write a `.dogcatrc` that points to the shared store:"
- [x] term-drift-23.2 docs/sharing-a-database.md:80 (Medium, term-drift): "The `--local` flag saves to a repo-local `config.local.toml` (inside `.dogcats/` next to your `.dogcatrc`), so each repo keeps its own defaults without affecting the others." -> "The `--local` flag saves to the local config, `config.local.toml` (inside `.dogcats/` next to your `.dogcatrc`), so each repo keeps its own defaults without affecting the others."
- [x] figurative-verbs-45 docs/sharing-a-database.md:107 (Medium, figurative-verbs): "Keep `config.local.toml` out of git: it holds per-checkout namespace and visibility choices, and committing it forces one developer's view onto everyone else." -> "Keep `config.local.toml` out of git: it contains this checkout's namespace and visibility choices, and committing it applies one developer's choices to everyone else's checkout."
- [x] field-terms-74 docs/sharing-a-database.md:111 (Medium, field-terms): "Every write goes through the CLI (see AGENTS.md, "Store safety") — a hand-concatenated `issues.jsonl` produces IDs and event ordering the merge driver cannot reconcile." -> "Make every write through the CLI (see AGENTS.md, "Store safety"): a hand-concatenated `issues.jsonl` can have duplicate IDs and events out of order, which the merge driver cannot resolve."
- [x] figurative-verbs-46 docs/sharing-a-database.md:111 (Medium, figurative-verbs): "Leave existing repos on their own `.dogcats/` store: a local store wins over the global fallback, so they keep working unchanged while the shared store grows from new repos." -> "Leave existing repos on their own `.dogcats/` store: a local store takes precedence over the global default store, so they keep working unchanged while new repos add issues to the shared store."
- [x] figurative-verbs-47 docs/sharing-a-database.md:131 (Medium, figurative-verbs): "dogcat resolves the storage directory in this order (first match wins):" -> "dcat looks for the store directory in this order and uses the first match:"
- [x] figurative-verbs-48 docs/sharing-a-database.md:133 (Medium, figurative-verbs): "The cwd is just the first level of that walk, not a separate step: a `.dogcatrc` in the current directory beats a `.dogcats/` in the same directory." -> "The cwd is just the first level of that walk, not a separate step: a `.dogcatrc` in the current directory takes precedence over a `.dogcats/` in the same directory."
- [x] figurative-verbs-49 docs/sharing-a-database.md:133 (Medium, figurative-verbs): "That ordering is deliberate — a repo wired to a shared store keeps a local `.dogcats/` holding only `config.local.toml`, so preferring the directory would silently strand it on an empty store." -> "That ordering is deliberate — a repo that uses a shared store has a local `.dogcats/` containing only `config.local.toml`, so preferring the directory would make dcat use an empty store without printing an error."
- [x] figurative-verbs-50 docs/sharing-a-database.md:135 (Medium, figurative-verbs): "**Global `default_storage`** from `$XDG_CONFIG_HOME/dogcat/config.toml` (default `~/.config/dogcat/config.toml`), tried only after both of the above come up empty." -> "**Global `default_storage`** from `$XDG_CONFIG_HOME/dogcat/config.toml` (default `~/.config/dogcat/config.toml`), tried only when neither of the above finds a store."
- [x] figurative-verbs-51 docs/sharing-a-database.md:137 (Medium, figurative-verbs): "Within the chosen storage directory, config is merged in this order (later wins):" -> "For the chosen store, config is merged in this order (a later file overrides an earlier one):"
- [x] term-drift-23.3 docs/sharing-a-database.md:141 (Medium, term-drift): "3. **Repo-local `config.local.toml`** in `.dogcats/` next to the repo's `.dogcatrc` (when using `.dogcatrc` setup)" -> "3. **The repo's `config.local.toml`** in `.dogcats/` next to the repo's `.dogcatrc` (when using `.dogcatrc` setup)"
- [x] term-drift-23.4 docs/sharing-a-database.md:143 (Medium, term-drift): "Repo-local settings (namespace, visible_namespaces) always take precedence." -> "Settings in the repo's `config.local.toml` (namespace, visible_namespaces) always take precedence."
- [x] figurative-verbs-52 docs/sharing-a-database.md:145 (Medium, figurative-verbs): "dcat prints a one-time notice on stderr whenever the global fallback is used, so writes to the shared store are never silent." -> "dcat prints a one-time notice on stderr whenever the global default store is used, so a command that writes to the shared store this way always names that store."
- [x] term-drift-22.5 docs/sharing-a-database.md:145 (Medium, term-drift): "When storage resolves via the global fallback (no local `.dogcats/`, no `.dogcatrc`), the namespace" -> "When dcat uses the global default store (no local `.dogcats/`, no `.dogcatrc`), the namespace"
- [x] term-drift-22.6 docs/sharing-a-database.md:145 (Medium, term-drift): "are *not* in fallback mode and use the normal config chain above." -> "do *not* count as using the global default store: they use the normal config chain above."
- [x] figurative-verbs-53 docs/sharing-a-database.md:155 (Medium, figurative-verbs): "Intended for shared CI, where the ownership check has no signal." -> "Intended for shared CI, where the ownership check does not tell you anything useful."
- [x] figurative-verbs-54 docs/sharing-a-database.md:156 (Medium, figurative-verbs): "Drop the `get_rc_walkup_boundary` limit and walk to the filesystem root, so any ancestor `.dogcatrc` — including a planted `/tmp/.dogcatrc` — can re-root the store." -> "Drop the `get_rc_walkup_boundary` limit and walk to the filesystem root, so any ancestor `.dogcatrc` — including a planted `/tmp/.dogcatrc` — can change which store dcat uses."
- [x] figurative-verbs-65 docs/testing.md:3 (Low, figurative-verbs): "`AGENTS.md` carries the day-to-day commands; this file carries what those commands do not tell you." -> "`AGENTS.md` contains the day-to-day commands; this file contains what those commands do not tell you."
- [x] term-drift-5.3 docs/testing.md:10 (Low, term-drift): "`XDG_CACHE_HOME` and `XDG_CONFIG_HOME`. Storage and config resolution walk *up* from the cwd, so a" -> "`XDG_CACHE_HOME` and `XDG_CONFIG_HOME`. The search for a store and its config walks *up* from the cwd, so a"
- [x] field-terms-145 docs/testing.md:20 (Low, field-terms): "No `just` recipe accepts a test selector." -> "No `just` recipe accepts a pytest node ID."
- [x] figurative-verbs-66 docs/testing.md:66 (Low, figurative-verbs): "`asyncio_mode = "strict"`, so every async test needs an explicit `@pytest.mark.asyncio` or it silently does not run." -> "`asyncio_mode = "strict"`, so every async test needs an explicit `@pytest.mark.asyncio` or pytest fails it with "async def functions are not natively supported"."
- [x] term-drift-5.4 docs/testing.md:73 (Low, term-drift): "Storage mutations run in a Textual thread worker, so a test that asserts on the result has to wait" -> "Writes to the store run in a Textual thread worker, so a test that asserts on the result has to wait"
- [x] figurative-verbs-67 docs/testing.md:75 (Low, figurative-verbs): "`pilot.pause()` alone returns before the write lands." -> "`pilot.pause()` alone returns before the write is finished."
- [x] term-drift-27.2 docs/testing.md:76 (Low, term-drift): "holds the store lock, since an unbounded wait hangs the suite instead of failing it." -> "holds the advisory lock, since an unbounded wait hangs the suite instead of failing it."
- [x] term-drift-11.2 docs/testing.md:90 (Low, term-drift): "Run `uv run pytest tests/test_write_hook_example.py` to test the standalone example policy. It uses stdin and does not require a configured hook or scanner. See [write hooks](write-hooks.md) for the payload contract." -> "Run `uv run pytest tests/test_write_hook_example.py` to test the standalone example hook. It uses stdin and does not require a configured hook or Gitleaks. See [write hooks](write-hooks.md) for the payload contract."
- [x] term-drift-31.2 docs/write-hooks.md:3 (Medium, term-drift): "On POSIX systems, dogcat can validate pending records with an optional" -> "On POSIX systems, dcat can validate pending records with an optional"
- [x] term-drift-11.3 docs/write-hooks.md:4 (Medium, term-drift): "`pre_write_hook`. It is off by default and accepts any trusted validator." -> "`pre_write_hook`. It is off by default and accepts any command you trust."
- [x] figurative-verbs-55 docs/write-hooks.md:36 (Medium, figurative-verbs): "It lives in `$XDG_CONFIG_HOME/dogcat/config.toml`, defaulting to `~/.config/dogcat/config.toml`; repository and local config cannot select it." -> "It is stored in `$XDG_CONFIG_HOME/dogcat/config.toml`, defaulting to `~/.config/dogcat/config.toml`; repository and local config cannot set it."
- [x] term-drift-22.7 docs/write-hooks.md:36 (Medium, term-drift): "The command is user-global and applies across stores. It lives in" -> "The command is set in the global config and applies to every store. It is stored in"
- [x] term-drift-11.4 docs/write-hooks.md:39 (Medium, term-drift): "It runs as a shell command, so configure only commands you trust. For another validator, see the [acceptance-criteria example](../examples/hooks/require_acceptance.py)." -> "It runs as a shell command, so configure only commands you trust. For another hook, see the [acceptance-criteria example](../examples/hooks/require_acceptance.py)."
- [x] term-drift-31.3 docs/write-hooks.md:44 (Medium, term-drift): "Dogcat sends each pending batch as unmodified JSONL on stdin. A batch can" -> "dcat sends each pending batch as unmodified JSONL on stdin. A batch can"
- [x] term-drift-11.5 docs/write-hooks.md:45 (Medium, term-drift): "contain multiple data and event records; events can include old values, so a scanner may reject removal of a secret. The hook cannot transform the write." -> "contain multiple data and event records; events can include old values, so a hook that scans for secrets may reject the removal of one. The hook cannot transform the write."
- [x] figurative-verbs-56 docs/write-hooks.md:49 (Medium, figurative-verbs): "The CLI, TUI and JSON error output carry that diagnostic, with ANSI escapes and control characters removed except for newlines and tabs." -> "The CLI, TUI and JSON error output contain that diagnostic, with ANSI escapes and control characters removed except for newlines and tabs."
- [x] figurative-verbs-57 docs/write-hooks.md:60 (Medium, figurative-verbs): "A hook that decides by path must not assume the target sits in the current repository." -> "A hook that decides by path must not assume the target is in the current repository."
- [x] term-drift-10.2 docs/write-hooks.md:64 (Medium, term-drift): "one batch. A rejection refuses all of them and prints no success lines." -> "one batch. A rejection applies to all of them, and dcat prints no success lines."
- [x] term-drift-27.3 docs/write-hooks.md:72 (Medium, term-drift): "both issues and inbox) run the hook while holding the store's file lock," -> "both issues and inbox) run the hook while holding the store's advisory lock,"
- [x] term-drift-11.6 docs/write-hooks.md:83 (Medium, term-drift): "other rejection, run the validator directly with synthetic JSONL and check its" -> "other rejection, run the hook command directly with synthetic JSONL and check its"
- [x] term-drift-10.3 examples/hooks/require_acceptance.py:12 (Low, term-drift): "dcat shows this hook's stderr to the user, so each refusal says which" -> "dcat shows this hook's stderr to the user, so each rejection says which"
- [x] figurative-verbs-134 justfile:25 (Low, figurative-verbs): "The `rc` loop below is what makes a failing branch fail the recipe — a bare `wait` returns the last job's status and silently swallowed the others." -> "The `rc` loop below is what makes a failing branch fail the recipe — a bare `wait` returned only the last job's status, so the recipe ignored failures in the others."
- [x] figurative-verbs-135 justfile:52 (Low, figurative-verbs): "--locked fails when pyproject.toml has drifted from uv.lock, so a stale lock surfaces here instead of at the next `uv sync`." -> "--locked fails when pyproject.toml no longer matches uv.lock, so a stale lock is reported here instead of at the next `uv sync`."
- [x] figurative-verbs-136 justfile:84 (Low, figurative-verbs): "run merge_driver perf budget tests (gated behind DCAT_RUN_PERF_TESTS)" -> "run merge_driver perf budget tests (skipped unless DCAT_RUN_PERF_TESTS=1)"
- [x] figurative-verbs-137 justfile:96 (Low, figurative-verbs): "Built into a temp dir rather than dist/, which holds artifacts from earlier builds that would make the tarball ambiguous." -> "Built into a temp dir rather than dist/, which contains artifacts from earlier builds that would make the tarball ambiguous."
- [x] figurative-verbs-138 pyproject.toml:146 (Low, figurative-verbs): "Too many return statements - CLI dispatch fans out" -> "Too many return statements - CLI dispatch returns from many branches"
- [x] figurative-verbs-139 pyproject.toml:156 (Low, figurative-verbs): "Deferred imports are how this CLI keeps startup cheap, and they are load-bearing: `import dogcat.cli` pulls in no textual, fastapi or uvicorn module, because each sits inside the function that needs it." -> "Deferred imports are how this CLI keeps startup fast, and removing them would slow every command: `import dogcat.cli` imports no textual, fastapi or uvicorn module, because each import is inside the function that needs it."
- [x] figurative-verbs-140 pyproject.toml:158 (Low, figurative-verbs): "`python -X importtime` puts textual.app alone at ~360ms against dogcat.cli's ~605ms, so hoisting these to module scope would roughly double what every `dcat` invocation pays." -> "`python -X importtime` measures textual.app alone at ~360ms against dogcat.cli's ~605ms, so moving these to module scope would roughly double the startup time of every `dcat` invocation."
- [x] figurative-verbs-141 pyproject.toml:170 (Low, figurative-verbs): "the suite drives real `git` with fixed argv to build repo fixtures; the src-side calls carry per-line noqa instead (see dogcat/git.py)." -> "the suite runs real `git` with fixed argv to build repo fixtures; the src-side calls have per-line noqa instead (see dogcat/git.py)."
- [x] figurative-verbs-142 scripts/check-sdist:4 (Low, figurative-verbs): "Fails when the source distribution carries anything but the package and its docs." -> "Fails when the source distribution contains anything but the package and its docs."
- [x] figurative-verbs-143 scripts/check-sdist:5 (Low, figurative-verbs): "pyproject.toml's [tool.hatch.build.targets.sdist] include-list is what keeps the tarball small; this is the alarm for that section being loosened, which nothing else would catch until the release was already on PyPI." -> "pyproject.toml's [tool.hatch.build.targets.sdist] include-list is what keeps the tarball small; this script fails when that section is loosened, which nothing else would detect until the release was already on PyPI."
- [x] figurative-verbs-144 scripts/check-sdist:9 (Low, figurative-verbs): "hatchling reads the root .gitignore alone, so a directory a tool gitignores from inside itself is invisible to git and still lands in the tarball — .hypothesis/ rode along in 21 releases that way, and .pytest_cache/ caches identically (dogcat-sin0)." -> "hatchling reads the root .gitignore alone, so a directory a tool gitignores from inside itself is not listed by git and is still included in the tarball — .hypothesis/ was included in 21 releases that way, and .pytest_cache/ ignores itself in the same way (dogcat-sin0)."
- [x] figurative-verbs-145 scripts/check-sdist:109 (Low, figurative-verbs): "$REQUIRED_MEMBER is missing — the tarball holds no package." -> "$REQUIRED_MEMBER is missing — the tarball contains no package."
- [x] figurative-verbs-146 scripts/release-prep:117 (Low, figurative-verbs): "If main has new commits the release branch doesn't include, hard-reset the branch to main so any fixes that landed since the previous RC are picked up." -> "If main has new commits the release branch doesn't include, hard-reset the branch to main so any fixes committed to main since the previous RC are included."
- [x] figurative-verbs-147 scripts/release-prep:146 (Low, figurative-verbs): "Sending both with `push --tags` publishes the tag even when the branch ref is rejected, which strands an RC tag on a commit no branch reaches and fires the RC release workflow against it." -> "Sending both with `push --tags` publishes the tag even when the branch ref is rejected, which leaves an RC tag on a commit that is not on any branch and starts the RC release workflow for it."
- [x] figurative-verbs-600 src/dogcat/_archive.py:6 (Low, figurative-verbs): "The lock-holding ``archive()`` orchestration and the in-memory state mutation in ``remove_archived`` stay on the storage class — they own the lock and the index bookkeeping." -> "The lock-holding ``archive()`` orchestration and the in-memory state mutation in ``remove_archived`` are in the storage class, which takes the lock and updates the indexes."
- [x] term-drift-27.4 src/dogcat/_archive.py:6 (Low, term-drift): "store or file lock. The lock-holding ``archive()`` orchestration and the" -> "store or advisory lock. The lock-holding ``archive()`` orchestration and the"
- [x] figurative-verbs-601 src/dogcat/_branch.py:3 (Low, figurative-verbs): "Storage avoids auto-compacting on feature branches, where a whole-file rewrite would land as an all-lines-changed diff and conflict with every other branch." -> "Storage avoids auto-compacting on feature branches, where a whole-file rewrite would produce an all-lines-changed diff and conflict with every other branch."
- [x] figurative-verbs-602 src/dogcat/_branch.py:5 (Low, figurative-verbs): "This module answers only the question that gates it: is the working tree on a default branch?" -> "This module answers only the question that check depends on: is the working tree on a default branch?"
- [x] figurative-verbs-603 src/dogcat/_branch.py:34 (Low, figurative-verbs): "If it points to a non-conventional name, log a one-line warning so the user notices before a noisy compaction lands on a feature branch." -> "If it points to a non-conventional name, log a one-line warning so the user notices before a noisy compaction is written on a feature branch."
- [x] figurative-verbs-604 src/dogcat/_branch.py:54 (Low, figurative-verbs): "Any other non-zero return — permission denied, lock contention, internal git error — returns ``False`` and logs the stderr so we don't silently lose the feature-branch protection on a transient problem." -> "Any other non-zero return — permission denied, lock contention, internal git error — returns ``False`` and logs the stderr so a transient problem neither removes the feature-branch protection nor goes unlogged."
- [x] figurative-verbs-605 src/dogcat/_branch.py:68 (Low, figurative-verbs): "Under non-English LC_ALL git emits localized strings and the substring check would fail, disabling auto-compaction silently." -> "Under non-English LC_ALL git emits localized strings and the substring check would fail, disabling auto-compaction with only the "git rev-parse failed" warning below."
- [x] figurative-verbs-606 src/dogcat/_branch.py:70 (Low, figurative-verbs): "Time-bound the call so a stalled HOME / credential helper / LFS smudge cannot wedge dcat indefinitely." -> "Time-bound the call so a stalled HOME / credential helper / LFS smudge cannot block dcat indefinitely."
- [x] figurative-verbs-607 src/dogcat/_compaction.py:15 (Low, figurative-verbs): "Minimum base size before ratio-based compaction kicks in." -> "Minimum base size before ratio-based compaction applies."
- [x] figurative-verbs-608 src/dogcat/_diff.py:4 (Low, figurative-verbs): "The same enum-normalization rule lives in three places (storage, inbox, validate); centralising it here means any new value-like type (or rule change) lands in one place." -> "The same enum-normalization rule is used in three places (storage, inbox, validate); centralising it here means any new value-like type (or rule change) is added in one place."
- [x] copula-dressing-7 src/dogcat/_events.py:6 (Low, copula-dressing): "That logic was duplicated verbatim in both classes; :class:`EventEmitterMixin` provides the one implementation." -> "That logic was duplicated verbatim in both classes; :class:`EventEmitterMixin` is the one implementation."
- [x] copula-dressing-8 src/dogcat/_events.py:7 (Low, copula-dressing): "Each store supplies ``_event_log`` (its ``EventLog`` / ``InboxEventLog``) and ``_append`` (its buffered writer)." -> "Each store defines ``_event_log`` (its ``EventLog`` / ``InboxEventLog``) and ``_append`` (its buffered writer)."
- [x] copula-dressing-9 src/dogcat/_events.py:43 (Low, copula-dressing, figurative-verbs): "The subclass provides ``_event_log`` and ``_append``; both are declared here (type-check only) so the mixin can be type-checked in isolation without owning those members at runtime." -> "The subclass defines ``_event_log`` and ``_append``; both are declared here (type-check only) so the mixin can be type-checked in isolation without defining those members at runtime."
- [x] figurative-verbs-610 src/dogcat/_events.py:82 (Low, figurative-verbs): "Single-lock, single-fsync equivalent of ``_append(records)`` followed by emitting the event — eliminates the write amplification a batched multi-id mutation (e.g. ``dcat close A B C``) would otherwise pay." -> "Single-lock, single-fsync equivalent of ``_append(records)`` followed by emitting the event — eliminates the write amplification a batched multi-id mutation (e.g. ``dcat close A B C``) would otherwise cause."
- [x] figurative-verbs-611 src/dogcat/_id_resolve.py:7 (Low, figurative-verbs): "1. exact match wins," -> "1. an exact match is returned,"
- [x] figurative-verbs-37 src/dogcat/_id_resolve.py:29 (Low, figurative-verbs): "An id copied out of a terminal pane or a sentence picks up whatever followed it." -> "An id copied out of a terminal pane or a sentence can include the characters that followed it."
- [x] term-drift-29.2 src/dogcat/_id_resolve.py:46 (Low, term-drift): "partial_id: Full or partial id (suffix or short hash). Trailing" -> "partial_id: Full or partial id (the hash or its last characters). Trailing"
- [x] figurative-verbs-612 src/dogcat/_indexes.py:24 (Low, figurative-verbs): "All five maps are owned together because they're rebuilt as a unit and storage code needs them in lockstep." -> "All five maps are kept in one class because they are rebuilt as a unit and storage code needs them to agree with each other."
- [x] figurative-verbs-613 src/dogcat/_indexes.py:53 (Low, figurative-verbs): "issues: ``(full_id, parent)`` pairs — only these two fields feed the indexes, and taking pairs instead of Issue objects lets the store's lazy map rebuild without materializing every record (see ``LazyIssueMap.iter_id_parent``)." -> "issues: ``(full_id, parent)`` pairs — the indexes are built from only these two fields, and taking pairs instead of Issue objects lets the store's lazy map rebuild without materializing every record (see ``LazyIssueMap.iter_id_parent``)."
- [x] term-drift-18.1 src/dogcat/_indexes.py:57 (Low, term-drift): "dependencies: Current dependency edges." -> "dependencies: Current dependencies."
- [x] term-drift-18.2 src/dogcat/_indexes.py:58 (Low, term-drift): "links: Current link edges." -> "links: Current links."
- [x] figurative-verbs-614 src/dogcat/_jsonl_io.py:42 (Low, figurative-verbs): "Capture the existing mode of ``target`` BEFORE we write, so the tempfile rename doesn't silently demote a 0644-shared file to 0600 (NamedTemporaryFile's default mode)." -> "Capture the existing mode of ``target`` BEFORE we write, so the tempfile rename does not, without a message, change a 0644-shared file to 0600 (NamedTemporaryFile's default mode)."
- [x] term-drift-9.1 src/dogcat/_jsonl_io.py:92 (Low, term-drift): "corrupt tail." -> "malformed last line."
- [x] figurative-verbs-615 src/dogcat/_jsonl_io.py:133 (Low, figurative-verbs): "Holding back the last element of each chunk keeps a separator that straddles a chunk boundary — ``\r`` then ``\n`` — from splitting into two lines." -> "Not yielding the last element of each chunk until the next chunk is read keeps a separator that straddles a chunk boundary — ``\r`` then ``\n`` — from splitting into two lines."
- [x] names-and-keys-88 src/dogcat/_jsonl_io.py:140 (Low, names-and-keys:internal): "`carry = b""`" -> "`partial_line = b""`"
- [x] names-and-keys-89 src/dogcat/_jsonl_io.py:152 (Low, names-and-keys:internal): "`def _replay_verdicts(`" -> "`def _copy_marked_lines(`"
- [x] names-and-keys-89.1 src/dogcat/_jsonl_io.py:154 (Low, names-and-keys:internal): "`verdicts: bytes,`" -> "`marks: bytes,`"
- [x] figurative-verbs-616 src/dogcat/_jsonl_io.py:160 (Low, figurative-verbs): "``strict=True`` on the zip means a source that changed between the classify pass and this one raises rather than silently writing a truncated file." -> "``strict=True`` on the zip means a source that changed between the classify pass and this one raises rather than writing a truncated file without an error."
- [x] figurative-verbs-617 src/dogcat/_jsonl_io.py:186 (Low, figurative-verbs): "Lines that fail to be classified (e.g. corrupt JSON whose classifier raises) are the caller's responsibility — they should classify such lines as "keep" so the source isn't quietly losing rows." -> "Lines that fail to be classified (e.g. a line that is not valid JSON whose classifier raises) are the caller's responsibility — they should classify such lines as "keep" so no line is dropped from the source without an error."
- [x] figurative-verbs-618 src/dogcat/_jsonl_io.py:192 (Low, figurative-verbs): "Callers already hold the store's file lock across the whole call, so the passes see one snapshot." -> "Callers already hold the store's advisory lock across the whole call, so the passes read one snapshot."
- [x] names-and-keys-90 src/dogcat/_jsonl_io.py:219 (Low, names-and-keys:internal): "`frozen = bytes(verdicts)`" -> "`marks_bytes = bytes(verdicts)`"
- [x] figurative-verbs-619 src/dogcat/_lazy_issues.py:16 (Low, figurative-verbs): "Raw records MUST be validated with :func:`dogcat.models_serde.precheck_issue_record` before insertion via :meth:`LazyIssueMap.set_raw` — materialization assumes ``dict_to_issue`` cannot raise, so malformed records are rejected at load time (where ``_load`` records them in ``_bad_lines``) rather than exploding at some arbitrary later access." -> "Raw records MUST be validated with :func:`dogcat.models_serde.precheck_issue_record` before insertion via :meth:`LazyIssueMap.set_raw` — materialization assumes ``dict_to_issue`` cannot raise, so malformed records are rejected at load time (where ``_load`` records them in ``_bad_lines``) rather than raising at some arbitrary later access."
- [x] term-drift-14.2 src/dogcat/_lazy_issues.py:61 (Low, term-drift): """"Store a validated raw record (last-write-wins during replay)."""" -> """"Store a validated raw record (during replay, the last record for an id is kept).""""
- [x] figurative-verbs-620 src/dogcat/_lazy_issues.py:67 (Low, figurative-verbs): "Index rebuilds only need these two fields, and they run after every mutation — reading them off the raw dicts keeps ``dcat show <id>`` from paying for 100k Issue constructions." -> "Index rebuilds only need these two fields, and they run after every mutation — reading them off the raw dicts means ``dcat show <id>`` does not construct 100k Issue objects."
- [x] figurative-verbs-621 src/dogcat/_lazy_issues.py:80 (Low, figurative-verbs): "Every Tab press runs in a fresh process, so completion pays the whole load." -> "Every Tab press runs in a fresh process, so completion loads the whole store every time."
- [x] figurative-verbs-622 src/dogcat/_persistence.py:3 (Low, figurative-verbs): "The *policy* for when to compact lives in :mod:`dogcat._compaction` (``should_compact``); the low-level atomic tempfile-rename primitives live in :mod:`dogcat._jsonl_io`." -> "The *policy* for when to compact is in :mod:`dogcat._compaction` (``should_compact``); the low-level atomic tempfile-rename primitives are in :mod:`dogcat._jsonl_io`."
- [x] figurative-verbs-623 src/dogcat/_persistence.py:5 (Low, figurative-verbs): "This module owns the piece in between: the domain-aware snapshot writer that serializes the current in-memory state (issues + dependencies + links) and preserves the append-only event records from the existing file." -> "This module contains the piece in between: the domain-aware snapshot writer that serializes the current in-memory state (issues + dependencies + links) and preserves the append-only event records from the existing file."
- [x] term-drift-27.5 src/dogcat/_persistence.py:11 (Low, term-drift): "tested without constructing a store or holding the file lock." -> "tested without constructing a store or holding the advisory lock."
- [x] term-drift-12.5 src/dogcat/_persistence.py:49 (Low, term-drift): "records from ``source`` so the audit log survives compaction, then the" -> "records from ``source`` so the event log is kept through compaction, then the"
- [x] term-drift-30.10 src/dogcat/_persistence.py:50 (Low, term-drift): "records of kinds this dcat does not model." -> "records of record types this dcat does not model."
- [x] figurative-verbs-624 src/dogcat/_persistence.py:53 (Low, figurative-verbs): "out: Open binary file handle to write the snapshot to (typically the tempfile handed in by :func:`dogcat._jsonl_io.atomic_rewrite_jsonl`)." -> "out: Open binary file handle to write the snapshot to (typically the tempfile passed in by :func:`dogcat._jsonl_io.atomic_rewrite_jsonl`)."
- [x] term-drift-18.3 src/dogcat/_persistence.py:56 (Low, term-drift): "dependencies: Current dependency edges." -> "dependencies: Current dependencies."
- [x] term-drift-18.4 src/dogcat/_persistence.py:57 (Low, term-drift): "links: Current link edges." -> "links: Current links."
- [x] term-drift-30.11 src/dogcat/_persistence.py:73 (Low, term-drift): "Not applied to ``preserved`` records — the id fields of a kind we" -> "Not applied to ``preserved`` records — the id fields of a record type we"
- [x] figurative-verbs-625 src/dogcat/_persistence.py:83 (Low, figurative-verbs): "Reuse the canonical record serializers so a new persisted dependency/link field only has to be added in one place — missing this copy would silently drop the field on every compaction rewrite." -> "Reuse the canonical record serializers so a new persisted dependency/link field only has to be added in one place — missing this copy would drop the field on every compaction rewrite without an error."
- [x] term-drift-9.2 src/dogcat/_persistence.py:126 (Low, term-drift): "way ``_load`` does: a corrupt last line that ``_load`` skipped (setting" -> "way ``_load`` does: a malformed last line that ``_load`` skipped (setting"
- [x] figurative-verbs-626 src/dogcat/_queries.py:3 (Low, figurative-verbs): "Holds the read paths with real branching — the ``list`` filter ladder, the child lookup, the dangling-dependency scan — as free functions, so they can be tested directly against plain dicts/lists rather than through a constructed store." -> "Contains the read paths with real branching — the ``list`` filter ladder, the child lookup, the dangling-dependency scan — as free functions, so they can be tested directly against plain dicts/lists rather than through a constructed store."
- [x] figurative-verbs-627 src/dogcat/_records.py:7 (Low, figurative-verbs): "Issue serialization already lives in :func:`dogcat.models.issue_to_dict` / :func:`dogcat.models.dict_to_issue`; this module covers the dependency and link record shapes (both directions) plus the archive-line classifier." -> "Issue serialization is already in :func:`dogcat.models.issue_to_dict` / :func:`dogcat.models.dict_to_issue`; this module covers the dependency and link record shapes (both directions) plus the archive-line classifier."
- [x] term-drift-30.12 src/dogcat/_records.py:121 (Low, term-drift): "``record_type`` is the classified kind (``"issue"``, ``"dependency"``," -> "``record_type`` is the classified record type (``"issue"``, ``"dependency"``,"
- [x] term-drift-30.13 src/dogcat/_records.py:122 (Low, term-drift): "``"link"``, ``"event"``, or ``"unknown"`` for a kind this dcat does not" -> "``"link"``, ``"event"``, or ``"unknown"`` for a record type this dcat does not"
- [x] term-drift-9.3 src/dogcat/_records.py:139 (Low, term-drift): "Unparseable JSON, or a parseable-but-malformed record missing an expected" -> "A line that is not valid JSON, or a record missing an expected"
- [x] term-drift-18.5 src/dogcat/_records.py:140 (Low, term-drift): "key (e.g. a link row without ``from_id``, or an issue without ``id``), is" -> "key (e.g. a link record without ``from_id``, or an issue without ``id``), is"
- [x] term-drift-18.6 src/dogcat/_records.py:141 (Low, term-drift): "kept in the source partition rather than raising — a single bad row must" -> "kept in the source partition rather than raising — a single malformed line must"
- [x] figurative-verbs-628 src/dogcat/_records.py:144 (Low, figurative-verbs): "It used to fall through to the issue branch, so one that happened to carry a ``namespace``/``id`` matching an archived issue was moved into the archive file as if it were that issue's record — a kind we cannot interpret is a kind we cannot confirm is finished with (dogcat-68ij)." -> "It used to fall through to the issue branch, so one that happened to have a ``namespace``/``id`` matching an archived issue was moved into the archive file as if it were that issue's record — a record type we cannot interpret is a record type we cannot confirm is finished with (dogcat-68ij)."
- [x] figurative-verbs-629 src/dogcat/_schema.py:3 (Low, figurative-verbs): "Every record written to ``issues.jsonl`` and ``inbox.jsonl`` carries a ``dcat_version`` field — the value of :data:`dogcat._version.version` at the moment the record was serialized." -> "Every record written to ``issues.jsonl`` and ``inbox.jsonl`` has a ``dcat_version`` field — the value of :data:`dogcat._version.version` at the moment the record was serialized."
- [x] figurative-verbs-630 src/dogcat/_schema.py:7 (Low, figurative-verbs): "Two facts drive everything here." -> "Everything here follows from two facts."
- [x] figurative-verbs-631 src/dogcat/_schema.py:7 (Low, figurative-verbs): "First, ``dcat_version`` is the **tool version that wrote the record**, not a separate schema number; each record keeps its own copy because the log is append-only, so old records carry the version current when they were appended even after a rewrite." -> "First, ``dcat_version`` is the **tool version that wrote the record**, not a separate schema number; each record has its own copy because the log is append-only, so old records have the version current when they were appended even after a rewrite."
- [x] figurative-verbs-632 src/dogcat/_schema.py:16 (Low, figurative-verbs): "Older records with a newer tool always work; migrations live in :mod:`dogcat.models`." -> "Older records with a newer tool always work; migrations are in :mod:`dogcat.models`."
- [x] figurative-verbs-633 src/dogcat/_schema.py:54 (Low, figurative-verbs): "Cached: :func:`find_newest_record_version` calls this once per loaded record, but a store rarely holds more than a handful of distinct ``dcat_version`` strings." -> "Cached: :func:`find_newest_record_version` calls this once per loaded record, but a store rarely contains more than a handful of distinct ``dcat_version`` strings."
- [x] term-drift-42.1 src/dogcat/branch_store.py:10 (Low, term-drift): "``cli/_helpers.py`` returns the scratch storage instead of resolving one, so" -> "``cli/_helpers.py`` returns the scratch copy instead of resolving one, so"
- [x] figurative-verbs-634 src/dogcat/branch_store.py:41 (Low, figurative-verbs): "Scratch storage holding another branch's issues." -> "Scratch copy of another branch's store."
- [x] figurative-verbs-635 src/dogcat/branch_store.py:43 (Low, figurative-verbs): "It never compacts: the default-branch check would see the *current* checkout, and a compaction here would commit a whole-file rewrite onto the target." -> "It never compacts: the default-branch check would read the *current* checkout, and a compaction here would commit a whole-file rewrite onto the target."
- [x] figurative-verbs-636 src/dogcat/branch_store.py:45 (Low, figurative-verbs): "And new ids are minted against ``reserved_ids`` too — the current branch's ids — so the issue can't collide when the branches later merge." -> "And new ids are generated against ``reserved_ids`` too — the current branch's ids — so the issue can't collide when the branches later merge."
- [x] term-drift-42.2 src/dogcat/branch_store.py:51 (Low, term-drift): """"Load the scratch file at ``path``; see the class docstring."""" -> """"Load the scratch copy at ``path``; see the class docstring.""""
- [x] term-drift-42.3 src/dogcat/branch_store.py:65 (Low, term-drift): """"What :func:`branch_store` yields: the scratch storage, then the commit."""" -> """"What :func:`branch_store` yields: the scratch copy, then the commit.""""
- [x] term-drift-42.4 src/dogcat/branch_store.py:74 (Low, term-drift): """"Return the scratch storage of the open :func:`branch_store`, if any."""" -> """"Return the scratch copy of the open :func:`branch_store`, if any.""""
- [x] names-and-keys-91 src/dogcat/branch_store.py:78 (Low, names-and-keys:internal): "`def _touched_ids(old: bytes, new: bytes) -> list[str]:`" -> "`def _appended_ids(old: bytes, new: bytes) -> list[str]:`"
- [x] term-drift-42.5 src/dogcat/branch_store.py:104 (Low, term-drift): """"Open a scratch store for ``branch`` and commit what the block writes." -> """"Open a scratch copy for ``branch`` and commit what the block writes."
- [x] figurative-verbs-637 src/dogcat/branch_store.py:107 (Low, figurative-verbs): "The commit happens on exit whenever the file changed, also when the block raises — a normal run keeps the writes that landed before an error, and this mirrors that." -> "The commit happens on exit whenever the file changed, also when the block raises — a normal run keeps the records that were written before an error, and this mirrors that."
- [x] figurative-verbs-638 src/dogcat/branch_store.py:112 (Low, figurative-verbs): "``get_storage`` returns its storage until exit, and its ``commit`` holds the new SHA after exit." -> "``get_storage`` returns its storage until exit, and its ``commit`` is the new SHA after exit."
- [x] field-terms-39 src/dogcat/branch_store.py:143 (Medium, field-terms, figurative-verbs): "The store at {store_dir} lives outside the repository at {root}, so no branch holds it" -> "The store at {store_dir} is outside the repository at {root}, so git does not track it on any branch"
- [x] figurative-verbs-639 src/dogcat/branch_store.py:175 (Low, figurative-verbs): "Config reads under --branch resolve here (cli/_branch.py), so they see the target branch's shared config and this checkout's local overrides, the same pair a checkout of the branch would." -> "Config reads under --branch resolve here (cli/_branch.py), so they read the target branch's shared config and this checkout's local overrides, the same pair a checkout of the branch would."
- [x] figurative-verbs-1 src/dogcat/cli/__init__.py:40 (Low, figurative-verbs): "Every later cwd-relative lookup — store walk-up, git toplevel, ``.dogcatrc`` — sees the new directory, so a test that invokes the CLI with ``-C`` moves its own cwd unless it restores it." -> "Every later cwd-relative lookup — store walk-up, git toplevel, ``.dogcatrc`` — uses the new directory, so a test that invokes the CLI with ``-C`` changes its own cwd unless it restores it."
- [x] figurative-verbs-501 src/dogcat/cli/__init__.py:70 (Low, figurative-verbs): "Register each ``_cmd_*`` module independently so a single broken transitive (rich/textual ABI mismatch, watchdog wheel for the wrong Python ABI, etc.) doesn't collapse the whole CLI — including the diagnostic commands like ``dcat doctor`` users would reach for to investigate." -> "Register each ``_cmd_*`` module independently so a single broken transitive (rich/textual ABI mismatch, watchdog wheel for the wrong Python ABI, etc.) does not prevent every other command from loading — including the diagnostic commands like ``dcat doctor`` users would reach for to investigate."
- [x] figurative-verbs-502 src/dogcat/cli/__init__.py:123 (Low, figurative-verbs): "No global -v exists (the root callback defines only --json and -C/--repo), and %s above already carries the exception." -> "No global -v exists (the root callback defines only --json and -C/--repo), and %s above already contains the exception."
- [x] figurative-verbs-503 src/dogcat/cli/_branch.py:3 (Low, figurative-verbs): "When given, the command body runs inside :func:`dogcat.branch_store.branch_store`, so ``get_storage`` hands it a scratch copy of the target branch's issues, and whatever it writes is committed onto that branch afterwards (dogcat-1fvb)." -> "When given, the command body runs inside :func:`dogcat.branch_store.branch_store`, so ``get_storage`` returns a scratch copy of the target branch's issues, and whatever it writes is committed onto that branch afterwards (dogcat-1fvb)."
- [x] figurative-verbs-504 src/dogcat/cli/_branch.py:49 (Low, figurative-verbs): "Typer fills a typer.Context parameter itself; it carries the invoked name (create / c / add) for the commit subject." -> "Typer fills a typer.Context parameter itself; it contains the invoked name (create / c / add) for the commit subject."
- [x] figurative-verbs-505 src/dogcat/cli/_branch.py:50 (Low, figurative-verbs): "click's own get_current_context can't see it: Typer runs on a vendored click." -> "click's own get_current_context does not return it: Typer runs on a vendored click."
- [x] figurative-verbs-506 src/dogcat/cli/_branch.py:75 (Low, figurative-verbs): "Config reads (namespace, for one) follow dogcats_dir, so point it at the scratch copy: the issue is minted as the target branch would mint it." -> "Config reads (namespace, for one) use dogcats_dir, so point it at the scratch copy: the issue gets the ID the target branch would generate."
- [x] term-drift-5.5 src/dogcat/cli/_cmd_admin.py:83 (Medium, term-drift): """"Remove tombstoned (deleted) issues and proposals from storage permanently." -> """"Permanently remove deleted issues and proposals from the store."
- [x] term-drift-5.6 src/dogcat/cli/_cmd_admin.py:86 (Medium, term-drift): "tombstone status from their storage files. Use --dry-run to preview" -> "status ``tombstone`` (deleted) from the store. Use --dry-run to preview"
- [x] term-drift-8.1 src/dogcat/cli/_cmd_admin.py:122 (Medium, term-drift): "typer.echo("No tombstoned issues or proposals to prune")" -> "typer.echo("No deleted issues or proposals to prune")"
- [x] term-drift-8.2 src/dogcat/cli/_cmd_admin.py:138 (Medium, term-drift): "f"Would remove {len(tombstones)} tombstoned issue(s):"" -> "f"Would remove {len(tombstones)} deleted issue(s):""
- [x] term-drift-8.3 src/dogcat/cli/_cmd_admin.py:169 (Medium, term-drift): "typer.echo(f"✓ Pruned {len(pruned_ids)} tombstoned issue(s)")" -> "typer.echo(f"✓ Pruned {len(pruned_ids)} deleted issue(s)")"
- [x] field-terms-53 src/dogcat/cli/_cmd_admin.py:188 (Medium, field-terms): "Watches for changes to issues and outputs events as JSONL lines." -> "Watches for changes to issues and prints each event as one JSONL line."
- [x] term-drift-12.6 src/dogcat/cli/_cmd_admin.py:542 (Medium, term-drift): """"Backfill event history from existing JSONL records." -> """"Backfill the event log from existing JSONL records."
- [x] term-drift-9.4 src/dogcat/cli/_cmd_admin.py:693 (Medium, term-drift): "help="Report bad lines without writing the .bad sidecar or compacting"," -> "help="Report malformed lines without writing the .bad sidecar or compacting","
- [x] term-drift-9.5 src/dogcat/cli/_cmd_admin.py:771 (Medium, term-drift): "f"{label} {len(issues_bad)} bad line(s) from {issues_path}"," -> "f"{label} {len(issues_bad)} malformed line(s) from {issues_path}","
- [x] figurative-verbs-507 src/dogcat/cli/_cmd_archive.py:28 (Low, figurative-verbs): "``stem`` carries a timestamp with second resolution, so two archive runs inside one second land on the same name." -> "``stem`` contains a timestamp with second resolution, so two archive runs inside one second get the same name."
- [x] figurative-verbs-508 src/dogcat/cli/_cmd_archive.py:29 (Low, figurative-verbs): "The writers below replace the destination rather than appending to it, so the second run would drop the first run's records from the archive after they had already left ``issues.jsonl`` — unrecoverable (dogcat-4vfu)." -> "The writers below replace the destination rather than appending to it, so the second run would drop the first run's records from the archive after they had already been removed from ``issues.jsonl`` — unrecoverable (dogcat-4vfu)."
- [x] term-drift-27.6 src/dogcat/cli/_cmd_archive.py:35 (Low, term-drift): "both claim one name; the storage lock does not cover this choice. That" -> "both claim one name; the advisory lock does not cover this choice. That"
- [x] term-drift-5.7 src/dogcat/cli/_cmd_archive.py:164 (Medium, term-drift): "Moves closed issues from the main storage file to an archive file" -> "Moves closed issues from issues.jsonl to an archive file"
- [x] term-drift-41.1 src/dogcat/cli/_cmd_chart.py:111 (Low, term-drift): "``symbols`` is the only nullable field. Only ``--by status`` has a glyph" -> "``symbols`` is the only nullable field. Only ``--by status`` has a symbol"
- [x] term-drift-37.1 src/dogcat/cli/_cmd_chart.py:160 (Medium, term-drift): "("label", "Group by label/tag")," -> "("label", "Group by label"),"
- [x] term-drift-2.1 src/dogcat/cli/_cmd_chart.py:182 (Medium, term-drift): "help="Include closed and tombstone issues"," -> "help="Include closed and deleted issues","
- [x] term-drift-20.2 src/dogcat/cli/_cmd_chart.py:228 (Medium, term-drift): "help="Only show issues available for agents"," -> "help="Exclude manual issues","
- [x] term-drift-37.2 src/dogcat/cli/_cmd_chart.py:244 (Medium, term-drift): "dcat chart --by label     # label/tag only" -> "dcat chart --by label     # label only"
- [x] term-drift-2.2 src/dogcat/cli/_cmd_chart.py:245 (Medium, term-drift): "dcat chart --all          # include closed issues" -> "dcat chart --all          # include closed and deleted issues"
- [x] term-drift-8.4 src/dogcat/cli/_cmd_close.py:121 (Medium, term-drift): """"Delete one or more issues (creates tombstone)." -> """"Delete one or more issues."
- [x] term-drift-8.5 src/dogcat/cli/_cmd_close.py:123 (Medium, term-drift): "This marks the issue(s) as deleted (tombstone status) rather than permanently removing them from the store. Issues will be hidden from normal lists" -> "This sets the status of the issue(s) to ``tombstone``. The records stay in the store until ``dcat prune``, and no command restores a deleted issue. Issues will be hidden from normal lists"
- [x] term-drift-8.6 src/dogcat/cli/_cmd_close.py:170 (Medium, term-drift): "This marks the issue as deleted (tombstone status) rather than permanently removing it from the store. The issue will be hidden from normal lists" -> "This sets the status of the issue to ``tombstone``. The record stays in the store until ``dcat prune``, and no command restores a deleted issue. The issue will be hidden from normal lists"
- [x] figurative-verbs-509 src/dogcat/cli/_cmd_comment.py:128 (Low, figurative-verbs): "Before dogcat-1nx3, ``comment add`` could reuse a deleted number, so older stores may hold two comments with one id." -> "Before dogcat-1nx3, ``comment add`` could reuse a deleted number, so older stores may contain two comments with one id."
- [x] figurative-verbs-510 src/dogcat/cli/_cmd_comment.py:130 (Low, figurative-verbs): "Remove the oldest and say so, rather than silently picking one or removing every comment that shares the id." -> "Remove the oldest and print a warning, rather than picking one without a message or removing every comment that shares the id."
- [x] field-terms-41 src/dogcat/cli/_cmd_config.py:64 (High, field-terms): "Enable git integration for issue tracking" -> "Run the git checks in 'dcat git check' and 'dcat prime'"
- [x] term-drift-22.8 src/dogcat/cli/_cmd_config.py:116 (Low, term-drift): "# No ``unset_value``: without this key there is no global fallback # store, and any path printed here would be one dcat never uses." -> "# No ``unset_value``: without this key there is no global default store, and any path printed here would be one dcat never uses."
- [x] term-drift-22.9 src/dogcat/cli/_cmd_config.py:119 (Medium, term-drift): ""description": "Path to .dogcats used as global fallback (global only)"," -> ""description": "Path to the .dogcats directory of the global default store (global only)","
- [x] term-drift-10.4 src/dogcat/cli/_cmd_config.py:127 (Medium, term-drift): ""non-zero exit aborts the write (global only)"" -> ""non-zero exit rejects the write (global only)""
- [x] figurative-verbs-511 src/dogcat/cli/_cmd_config.py:143 (Low, figurative-verbs): "Distinct from ``None``, which is a value a config key could legitimately hold and which ``--json`` emits for this case." -> "Distinct from ``None``, which is a value a config key could legitimately have and which ``--json`` emits for this case."
- [x] figurative-verbs-512 src/dogcat/cli/_cmd_config.py:183 (Low, figurative-verbs): "In plain text stdout carries the value and nothing else — the "unset" annotation goes to stderr, because ``NS=$(dcat config get namespace)`` must capture the namespace and not a sentence about it." -> "In plain text stdout contains the value and nothing else — the "unset" annotation goes to stderr, because ``NS=$(dcat config get namespace)`` must capture the namespace and not a sentence about it."
- [x] term-drift-23.5 src/dogcat/cli/_cmd_config.py:249 (Medium, term-drift): "help="Save to config.local.toml (gitignored, machine-specific)"," -> "help="Save to config.local.toml (local config, gitignored)","
- [x] term-drift-22.10 src/dogcat/cli/_cmd_config.py:254 (Medium, term-drift): "help="Save to ~/.config/dogcat/config.toml (user-global)"," -> "help="Save to ~/.config/dogcat/config.toml (global config)","
- [x] figurative-verbs-513 src/dogcat/cli/_cmd_config.py:271 (Low, figurative-verbs): "Only keys the runtime reads globally may be set globally; anything else would sit in the file looking configured while never taking effect." -> "Only keys the runtime reads globally may be set globally; anything else would be written to the file but never read."
- [x] term-drift-23.6 src/dogcat/cli/_cmd_config.py:296 (Medium, term-drift): "f"Note: '{key}' is a machine-specific setting. "" -> "f"Note: '{key}' is a local config setting. ""
- [x] term-drift-23.7 src/dogcat/cli/_cmd_config.py:312 (Medium, term-drift): ""Add it to avoid committing machine-specific settings."," -> ""Add it to avoid committing local config.","
- [x] figurative-verbs-514 src/dogcat/cli/_cmd_config.py:364 (Low, figurative-verbs): "load_config never opens the global file, so a global key would otherwise report "unset" while actively steering this repo — default_storage cannot live anywhere else." -> "load_config never opens the global file, so a global key would otherwise be reported as "unset" while it applies to this repo — default_storage can be set only there."
- [x] figurative-verbs-515 src/dogcat/cli/_cmd_config.py:366 (Low, figurative-verbs): "Repo config is checked first because it wins, matching `dcat config list`'s merge." -> "Repo config is checked first because it takes precedence, matching `dcat config list`'s merge."
- [x] figurative-verbs-516 src/dogcat/cli/_cmd_config.py:440 (Low, figurative-verbs): "Local/shared config wins over global; merge for effective view." -> "Local/shared config takes precedence over global; merge for effective view."
- [x] figurative-verbs-517 src/dogcat/cli/_cmd_create.py:60 (Low, figurative-verbs): "Explicit ``--priority`` / ``--type`` / ``--status`` win over their shorthand equivalents, which in turn win over the package defaults." -> "Explicit ``--priority`` / ``--type`` / ``--status`` take precedence over their shorthand equivalents, which in turn take precedence over the package defaults."
- [x] term-drift-18.7 src/dogcat/cli/_cmd_create.py:124 (Low, term-drift): """"Add the post-create ``depends_on`` / ``blocks`` dependency edges."""" -> """"Add the post-create ``depends_on`` / ``blocks`` dependencies.""""
- [x] term-drift-20.3 src/dogcat/cli/_cmd_create.py:303 (Medium, term-drift): "help="Mark issue as manual (not for agents)"," -> "help="Mark issue as manual (needs a person for at least one step)","
- [x] term-drift-24.1 src/dogcat/cli/_cmd_create.py:385 (Low, term-drift): "# Set default operator for owner and created_by if not provided" -> "# Set the default user for owner and created_by if not provided"
- [x] copula-dressing-4 src/dogcat/cli/_cmd_create.py:402 (Low, copula-dressing): "Create issue via the storage factory (encapsulates ID gen + dataclass build + persistence in a single call)." -> "Create the issue with `storage.create_issue`, which generates the ID, builds the dataclass and writes the record in a single call."
- [x] term-drift-26.6 src/dogcat/cli/_cmd_create.py:502 (Medium, term-drift): """"Open an interactive Textual form to create a new issue." -> """"Open the TUI editor to create a new issue."
- [x] term-drift-26.7 src/dogcat/cli/_cmd_create.py:509 (Medium, term-drift): "dcat new                           # Empty form" -> "dcat new                           # Empty editor"
- [x] term-drift-26.8 src/dogcat/cli/_cmd_create.py:568 (Medium, term-drift): "doc="Open a Textual form to create a new issue (alias for 'new')."," -> "doc="Open the TUI editor to create a new issue (alias for 'new').","
- [x] term-drift-39.2 src/dogcat/cli/_cmd_demo.py:72 (Medium, term-drift): "typer.echo("  - Labels, external refs (Jira-style), and comments")" -> "typer.echo("  - Labels, external references (Jira-style), and comments")"
- [x] field-terms-80 src/dogcat/cli/_cmd_dep.py:109 (Medium, field-terms): "Unknown subcommand: {subcommand}" -> "Unknown action: {subcommand}"
- [x] term-drift-32.1 src/dogcat/cli/_cmd_dep.py:153 (Medium, term-drift): """"Manage issue links (general relationships)."""" -> """"Manage links between issues. A link does not block either issue.""""
- [x] field-terms-81 src/dogcat/cli/_cmd_dep.py:217 (Medium, field-terms): "Unknown subcommand: {subcommand}" -> "Unknown action: {subcommand}"
- [x] figurative-verbs-518 src/dogcat/cli/_cmd_diff.py:167 (Low, figurative-verbs): "Shared by the issue and proposal paths, which differ only in their tracked-field set, the author field names (created_by/proposed_by, updated_by/closed_by), and whether records carry metadata." -> "Shared by the issue and proposal paths, which differ only in their tracked-field set, the author field names (created_by/proposed_by, updated_by/closed_by), and whether records have metadata."
- [x] field-terms-38 src/dogcat/cli/_cmd_diff.py:264 (Medium, field-terms): "Compare working tree against staged" -> "Compare working tree against the index"
- [x] term-drift-31.4 src/dogcat/cli/_cmd_docs.py:73 (Medium, term-drift): "Dogcat includes a JSONL merge driver that auto-resolves most merge" -> "dcat includes a JSONL merge driver that auto-resolves most merge"
- [x] field-terms-5 src/dogcat/cli/_cmd_docs.py:79 (High, field-terms): "Without the driver, git's default text merge will conflict whenever two branches both modify the issue file." -> "Without the driver, git's default text merge reports a conflict when two branches change the same area of the issue file, for example when both append records at its end."
- [x] field-terms-16 src/dogcat/cli/_cmd_docs.py:82 (Medium, field-terms): "── Merge Semantics & Field-Level Conflicts ────────────────────────────────" -> "── Merge Semantics & Concurrent Edits ─────────────────────────────────────"
- [x] field-terms-6 src/dogcat/cli/_cmd_docs.py:84 (High, field-terms): "The merge driver uses Last-Writer-Wins (LWW), resolved by status finality first and then the updated_at timestamp:" -> "For issues and proposals the merge driver keeps one whole record: the one with the higher status rank, or, when both statuses have the same rank, the one with the later updated_at (last-writer-wins, LWW). The rule for each record type:"
- [x] field-terms-7 src/dogcat/cli/_cmd_docs.py:87 (High, field-terms): "Issues: LWW by status finality (draft < active < closed < tombstone), then by updated_at." -> "Issues: the record with the higher status rank is kept (draft < active < closed < tombstone); between statuses of the same rank, last-writer-wins by updated_at."
- [x] figurative-verbs-8 src/dogcat/cli/_cmd_docs.py:88 (Medium, figurative-verbs): "A more final status wins first, so an older close or tombstone is never reverted by a newer concurrent edit that left the issue active." -> "The record with the higher status rank is kept, so an older close or tombstone is never reverted by a newer concurrent edit that left the issue active."
- [x] field-terms-8 src/dogcat/cli/_cmd_docs.py:90 (High, field-terms, figurative-verbs): "Within the same status, the entire record with the latest timestamp wins: if branch A edits the title and branch B edits the priority (with a later timestamp), B's entire record wins and A's title edit is lost." -> "Between statuses of the same rank, the entire record with the later updated_at is kept: if branch A edits the title and branch B edits the priority (with a later timestamp), B's entire record is kept and A's title edit is lost."
- [x] field-terms-12 src/dogcat/cli/_cmd_docs.py:100 (Medium, field-terms): "Events: Append-only log, deduplicated by identity." -> "Events: the union of both sides' records, deduplicated by identity."
- [x] field-terms-17 src/dogcat/cli/_cmd_docs.py:102 (High, field-terms): "To detect concurrent edits and field-level conflicts after a merge:" -> "To list the issues that both branches edited, after a merge:"
- [x] field-terms-18 src/dogcat/cli/_cmd_docs.py:107 (High, field-terms): "If you detect conflicts, you can manually restore lost changes with 'dcat update'." -> "If the merge dropped an edit you want, set the field again with 'dcat update'."
- [x] field-terms-1 src/dogcat/cli/_cmd_docs.py:112 (High, field-terms): "The merge driver runs on merge, not on rebase — a rebase can still leave conflict markers in the JSONL." -> "Git runs the merge driver during a rebase as well as a merge. In a clone where the driver is not configured, either one can leave conflict markers in the JSONL."
- [x] field-terms-22 src/dogcat/cli/_cmd_docs.py:122 (Medium, field-terms): "Telling a row one branch deleted from a row the other branch added needs the common ancestor." -> "Distinguishing a record that one branch deleted from a record that the other branch added needs the common ancestor."
- [x] field-terms-44 src/dogcat/cli/_cmd_docs.py:132 (Medium, field-terms): "If you want personal-only tracking, add it to .gitignore:" -> "To keep your issues out of git, add .dogcats/ to .gitignore:"
- [x] figurative-verbs-10 src/dogcat/cli/_cmd_docs.py:142 (Medium, figurative-verbs): "When .dogcats/issues.jsonl also holds unrelated uncommitted issues, stage only the one this commit closes, and commit with no pathspec:" -> "When .dogcats/issues.jsonl also contains unrelated uncommitted issues, stage only the one this commit closes, and commit with no pathspec:"
- [x] term-drift-9.6 src/dogcat/cli/_cmd_docs.py:166 (Medium, term-drift): "It catches broken JSON, invalid references and corrupt data before" -> "It catches malformed lines and invalid references before"
- [x] figurative-verbs-11 src/dogcat/cli/_cmd_docs.py:170 (Medium, figurative-verbs): "The dogcat source repo carries a GitHub Actions workflow that does exactly this, at .github/workflows/validate-issues.yml." -> "The dogcat source repo contains a GitHub Actions workflow that does exactly this, at .github/workflows/validate-issues.yml."
- [x] term-drift-16.1 src/dogcat/cli/_cmd_docs.py:181 (Low, term-drift): """"Read the merge base for ``jsonl_path`` out of index stage 1." -> """"Read the common ancestor of ``jsonl_path`` out of index stage 1."
- [x] term-drift-18.8 src/dogcat/cli/_cmd_docs.py:187 (Low, term-drift): "row one side deleted from a row the other side added, so it restores" -> "record one side deleted from a record the other side added, so it restores"
- [x] figurative-verbs-21 src/dogcat/cli/_cmd_docs.py:212 (Low, figurative-verbs): "Report whether ``records`` hold a kind whose merge consults the base." -> "Report whether ``records`` contain a record type whose merge reads the base."
- [x] figurative-verbs-22 src/dogcat/cli/_cmd_docs.py:214 (Low, figurative-verbs): "Dependencies and links are the only ones: the others resolve by union or by last-writer-wins, so a missing base costs them nothing." -> "Dependencies and links are the only ones: the others resolve by union or by last-writer-wins, so a missing base does not change their result."
- [x] figurative-verbs-23 src/dogcat/cli/_cmd_docs.py:230 (Low, figurative-verbs): "Every other line survives untouched, including a hand-written pattern equivalent to ours — the worst case there is a second visible line rather than a rule of the user's silently deleted." -> "Every other line is kept unchanged, including a hand-written pattern equivalent to ours — in the worst case the file has a second, equivalent line, which is better than deleting a rule of the user's without saying so."
- [x] figurative-verbs-24 src/dogcat/cli/_cmd_docs.py:234 (Low, figurative-verbs): "Each surviving line keeps its own terminator, so a CRLF file stays CRLF and a mixed-ending file is left as mixed as it arrived." -> "The terminator of each kept line is not changed, so a CRLF file stays CRLF and a mixed-ending file keeps the same mix of endings."
- [x] figurative-verbs-25 src/dogcat/cli/_cmd_docs.py:238 (Low, figurative-verbs): "``content`` must therefore reach here untranslated — read the file with ``newline=""``, since ``read_text()`` folds CRLF to LF before this function can see it." -> "``content`` must therefore be passed in with its line endings unconverted — read the file with ``newline=""``, since ``read_text()`` converts CRLF to LF before this function receives it."
- [x] figurative-verbs-26 src/dogcat/cli/_cmd_docs.py:264 (Low, figurative-verbs): "Only the appended line needs an ending invented, so the dominant one is the whole of the guess here; ties and an empty file go to LF." -> "Only the appended line needs an ending chosen for it, so the file's most common ending is used; a tie or an empty file uses LF."
- [x] figurative-verbs-27 src/dogcat/cli/_cmd_docs.py:285 (Low, figurative-verbs): "Classify how far .gitattributes carries the JSONL merge driver." -> "Classify how many of the probe paths .gitattributes assigns to the JSONL merge driver."
- [x] figurative-verbs-28 src/dogcat/cli/_cmd_docs.py:292 (Low, figurative-verbs): "Asks ``git check-attr`` rather than reading the file, because the text reads the same either way: the narrow entry still contains ``merge=dcat-jsonl``, so a substring test calls it configured while the archive files merge with git's default text driver (dogcat-3lnu)." -> "Asks ``git check-attr`` rather than reading the file, because the text looks the same either way: the narrow entry still contains ``merge=dcat-jsonl``, so a substring test reports it as configured while the archive files merge with git's default text driver (dogcat-3lnu)."
- [x] term-drift-4.1 src/dogcat/cli/_cmd_docs.py:321 (Low, term-drift): """"Run git integration checks and return (all_passed, checks)." -> """"Run the git checks and return (all_passed, checks)."
- [x] field-terms-46 src/dogcat/cli/_cmd_docs.py:350 (Medium, field-terms): ".gitignore covers .issues.lock" -> ".gitignore ignores .issues.lock"
- [x] field-terms-45 src/dogcat/cli/_cmd_docs.py:363 (High, field-terms): ".dogcats/ is shared with team via git" -> ".dogcats/ is not in .gitignore"
- [x] field-terms-48 src/dogcat/cli/_cmd_docs.py:389 (Medium, field-terms): ".gitattributes merge driver entry misses .dogcats/archive/" -> ".gitattributes merge driver pattern does not match .dogcats/archive/"
- [x] field-terms-47 src/dogcat/cli/_cmd_docs.py:399 (Medium, field-terms): ".gitattributes covers every .dogcats JSONL file" -> ".gitattributes assigns the merge driver to every .dogcats JSONL file"
- [x] field-terms-40 src/dogcat/cli/_cmd_docs.py:437 (High, field-terms): "Git tracking is disabled (git_tracking = false)." -> "Git checks are disabled (git_tracking = false)."
- [x] figurative-verbs-29 src/dogcat/cli/_cmd_docs.py:510 (Low, figurative-verbs): "newline="" on both sides: read_text() would fold CRLF to LF before the helper sees it, and write_text() would re-expand LF to os.linesep on Windows, doubling the \r it just preserved." -> "newline="" on both sides: read_text() would convert CRLF to LF before the text is passed to the helper, and write_text() would convert LF to os.linesep on Windows, doubling the \r the helper just preserved."
- [x] field-terms-2 src/dogcat/cli/_cmd_docs.py:534 (High, field-terms): "Rebases don't invoke it — run 'dcat git rebase' if one conflicts." -> "Git runs it during a rebase too. If a JSONL file still has conflict markers, run 'dcat git rebase'."
- [x] figurative-verbs-12 src/dogcat/cli/_cmd_docs.py:558 (Medium, figurative-verbs): "That case is named per file rather than resolved silently (dogcat-5cvm)." -> "In that case the command prints a warning naming each affected file (dogcat-5cvm)."
- [x] field-terms-88 src/dogcat/cli/_cmd_docs.py:561 (Medium, field-terms): "Two branches that each move an issue under the other merge into a parent loop." -> "Two branches that each move an issue under the other merge into a parent cycle."
- [x] field-terms-89 src/dogcat/cli/_cmd_docs.py:562 (Medium, field-terms): "The resolve keeps both changes and names the loop per file with the update that breaks it." -> "The command keeps both changes and, for each file, prints the cycle and the 'dcat update' that breaks it."
- [x] field-terms-90 src/dogcat/cli/_cmd_docs.py:563 (Medium, field-terms, figurative-verbs): "A loop one side already held is not named again; dcat doctor reports those (dogcat-3v2f)." -> "A cycle that was already on one side is not printed again; dcat doctor reports those (dogcat-3v2f)."
- [x] term-drift-13.907 src/dogcat/cli/_cmd_docs.py:589 (Low, term-drift): "`parent_loops: list[tuple[str, list[str]]] = []`" -> "`parent_cycles: list[tuple[str, list[str]]] = []`"
- [x] figurative-verbs-30 src/dogcat/cli/_cmd_docs.py:591 (Low, figurative-verbs): "Every resolve below replaces its file wholesale, so a concurrent dcat append landing between two iterations is lost exactly as surely as one landing mid-file." -> "Every resolve below replaces its whole file, so a record another dcat process appends between two iterations is lost, the same as one appended while a file is being resolved."
- [x] field-terms-3 src/dogcat/cli/_cmd_docs.py:607 (Low, field-terms, figurative-verbs): "rglob, not glob: archive/*.jsonl is tracked and now carries the merge driver, but a rebase never invokes the driver, so those files can still take conflict markers." -> "rglob, not glob: archive/*.jsonl is tracked, and in a clone where the merge driver is not configured a merge or rebase can write conflict markers into those files."
- [x] figurative-verbs-32 src/dogcat/cli/_cmd_docs.py:614 (Low, figurative-verbs): "The snapshot rglob returned can name a file that is gone by the time we reach it — realistically a compaction tempfile, never a file the user knows about." -> "The snapshot rglob returned can name a file that no longer exists when we read it — in practice a compaction tempfile, never a file the user knows about."
- [x] figurative-verbs-33 src/dogcat/cli/_cmd_docs.py:616 (Low, figurative-verbs): "Silent, and it must not reach `errors`: there is nothing to act on and exit 1 mid-rebase is not free (dogcat-3qw3)." -> "Print nothing and do not add it to `errors`: there is nothing to act on, and adding it would make the command exit 1 in the middle of a rebase (dogcat-3qw3)."
- [x] figurative-verbs-34 src/dogcat/cli/_cmd_docs.py:633 (Low, figurative-verbs): "Nothing to merge, so the skip stands — but it is reported, because exit 0 next to a file still holding <<<<<<< sends the user into 'git rebase --continue' on broken content." -> "There is nothing to merge, so the file is skipped — but it is reported, because if the command exits 0 while a file still contains <<<<<<<, the user will run 'git rebase --continue' on broken content."
- [x] field-terms-4 src/dogcat/cli/_cmd_docs.py:715 (High, field-terms): "JSONL merge driver invoked by git during merge conflicts." -> "JSONL merge driver that git runs when both sides of a merge changed the same JSONL file."
- [x] figurative-verbs-14 src/dogcat/cli/_cmd_docs.py:721 (Medium, figurative-verbs): "No fallback merge runs, so the file holds ours-side records only and staging it discards every record from theirs." -> "No fallback merge runs, so the file contains ours-side records only and staging it discards every record from theirs."
- [x] field-terms-91 src/dogcat/cli/_cmd_docs.py:724 (Medium, field-terms): "A parent loop the merge produced is a warning, not a failure: the merge is written as it resolved and still exits 0 (dogcat-3v2f)." -> "A parent cycle that the merge produced is a warning, not a failure: the merged file is written and the exit code is still 0 (dogcat-3v2f)."
- [x] figurative-verbs-15 src/dogcat/cli/_cmd_docs.py:755 (Medium, figurative-verbs): "Git will mark this path conflicted and leave it holding ours-side records only — staging it as-is discards every record from the other branch." -> "Git will mark this path conflicted, and the file will contain ours-side records only — staging it as-is discards every record from the other branch."
- [x] figurative-verbs-35 src/dogcat/cli/_cmd_docs.py:761 (Low, figurative-verbs): "After the write and outside the try: the merge has landed, and a warning must not turn it into a conflict." -> "After the write and outside the try: the merged file is already written, and a failure in this warning must not be reported to git as a conflict."
- [x] figurative-verbs-16 src/dogcat/cli/_cmd_docs.py:782 (Medium, figurative-verbs): "dcat is a git-friendly issue tracker that lives inside your repository." -> "dcat is a git-friendly issue tracker that stores its data inside your repository."
- [x] field-terms-58 src/dogcat/cli/_cmd_docs.py:788 (High, field-terms): "Initialize a repository (one-time):" -> "Create a store in your repository (one-time):"
- [x] field-terms-60 src/dogcat/cli/_cmd_docs.py:794 (Medium, field-terms): "# Initialize by using a shared .dogcats directory from another repo:" -> "# Use a shared .dogcats directory from another repo:"
- [x] term-drift-26.9 src/dogcat/cli/_cmd_docs.py:806 (Medium, term-drift): "Create an issue with a TUI:" -> "Create an issue in the TUI editor:"
- [x] term-drift-1.2 src/dogcat/cli/_cmd_docs.py:828 (High, term-drift): "List all open issues:" -> "List issues (closed, deleted and snoozed ones are hidden):"
- [x] term-drift-28.1 src/dogcat/cli/_cmd_docs.py:845 (Medium, term-drift): "dcat show <id1> <id2> <id3>           # rendered in order, separated by a rule" -> "dcat show <id1> <id2> <id3>           # rendered in order, with a separator line between them"
- [x] field-terms-53.2 src/dogcat/cli/_cmd_docs.py:846 (Medium, field-terms): "dcat show <id1> <id2> --json          # one JSON object per line (NDJSON)" -> "dcat show <id1> <id2> --json          # one JSON object per line (JSONL)"
- [x] term-drift-28.2 src/dogcat/cli/_cmd_docs.py:849 (Medium, term-drift): "(description, dependencies, links, children, metadata) — same separator," -> "(description, dependencies, links, children, metadata) — same separator line,"
- [x] field-terms-53.3 src/dogcat/cli/_cmd_docs.py:850 (Medium, field-terms): "same NDJSON behavior with --json:" -> "same JSONL output with --json:"
- [x] field-terms-53.4 src/dogcat/cli/_cmd_docs.py:854 (Medium, field-terms): "dcat show-all --agent-only --json     # NDJSON, one issue per line" -> "dcat show-all --agent-only --json     # JSONL, one issue per line"
- [x] term-drift-12.7 src/dogcat/cli/_cmd_docs.py:869 (Medium, term-drift): "View change history (who changed what, when):" -> "View issue history (who changed what, when):"
- [x] term-drift-36.2 src/dogcat/cli/_cmd_docs.py:894 (Medium, term-drift): "dcat in-progress                         # shortcut: dcat ip" -> "dcat in-progress                         # alias: dcat ip"
- [x] term-drift-36.3 src/dogcat/cli/_cmd_docs.py:895 (Medium, term-drift): "dcat in-review                           # shortcut: dcat ir" -> "dcat in-review                           # alias: dcat ir"
- [x] field-terms-75 src/dogcat/cli/_cmd_docs.py:905 (Medium, field-terms): "Delete an issue (soft delete — creates a tombstone):" -> "Delete an issue (no command restores it):"
- [x] term-drift-26.10 src/dogcat/cli/_cmd_docs.py:913 (Medium, term-drift): "Edit an issue with a TUI:" -> "Edit an issue in the TUI editor:"
- [x] term-drift-38.1 src/dogcat/cli/_cmd_docs.py:925 (Medium, term-drift): "dcat create "Child task" --parent <parent_id>" -> "dcat create "Child issue" --parent <parent_id>"
- [x] figurative-verbs-17 src/dogcat/cli/_cmd_docs.py:928 (Medium, figurative-verbs): "One exception is a deferred parent: its children drop out of 'dcat ready' entirely, and 'dcat list' collapses them under the parent, previewing up to 3 and counting the rest, until you pass --expand." -> "One exception is a deferred parent: 'dcat ready' does not list its children, and 'dcat list' collapses them under the parent, previewing up to 3 and counting the rest, until you pass --expand."
- [x] term-drift-3.3 src/dogcat/cli/_cmd_docs.py:947 (High, term-drift): "See all blocked issues across the project:" -> "See every issue blocked by a dependency:"
- [x] copula-dressing-1 src/dogcat/cli/_cmd_docs.py:953 (Medium, copula-dressing): "Links capture general relationships between issues (as opposed to dependencies, which imply blocking)." -> "A link connects two issues without blocking either one, unlike a dependency."
- [x] term-drift-36.4 src/dogcat/cli/_cmd_docs.py:988 (Medium, term-drift): "dcat list -A                          # shorthand" -> "dcat list -A                          # same, short option"
- [x] term-drift-7.1 src/dogcat/cli/_cmd_docs.py:999 (Medium, term-drift): "Show subtasks of deferred parents (hidden by default):" -> "Show descendants of deferred parents (hidden by default):"
- [x] term-drift-20.4 src/dogcat/cli/_cmd_docs.py:1034 (Medium, term-drift): "`--manual` flags issues that need a human in the loop for some step the agent can't drive headlessly — deploys, credentials," -> "`--manual` flags issues that need a person for at least one step that an agent cannot do by itself — deploys, credentials,"
- [x] term-drift-31.5 src/dogcat/cli/_cmd_docs.py:1082 (Medium, term-drift): "Dogcat includes a JSONL merge driver that auto-resolves most merge" -> "dcat includes a JSONL merge driver that auto-resolves most merge"
- [x] field-terms-78 src/dogcat/cli/_cmd_docs.py:1108 (High, field-terms): "dcat graph       Visualize the dependency graph as ASCII" -> "dcat graph       Show dependencies and parent-child relationships as text"
- [x] term-drift-12.8 src/dogcat/cli/_cmd_docs.py:1112 (Medium, term-drift): "dcat history     Show change history timeline" -> "dcat history     Show issue history"
- [x] term-drift-32.2 src/dogcat/cli/_cmd_docs.py:1116 (Medium, term-drift): "dcat link        Manage general issue relationships" -> "dcat link        Manage links between issues"
- [x] term-drift-34.3 src/dogcat/cli/_cmd_docs.py:1129 (Medium, term-drift): "dcat prime --opinionated Show a stricter, more prescriptive guide" -> "dcat prime --opinionated Show the opinionated guide (adds workflow rules)"
- [x] term-drift-34.4 src/dogcat/cli/_cmd_docs.py:1138 (Medium, term-drift): "help="Include stronger, prescriptive recommendations."," -> "help="Add workflow rules for creating, updating and committing issues.","
- [x] term-drift-4.2 src/dogcat/cli/_cmd_docs.py:1161 (Medium, term-drift): "Git health checks are included automatically when in a git repo." -> "Git checks are included automatically when in a git repo."
- [x] term-drift-35.1 src/dogcat/cli/_cmd_docs.py:1179 (Medium, term-drift): "" dogcat initialized, skipping instructions."" -> "" dogcat initialized, not printing the workflow guide.""
- [x] term-drift-22.11 src/dogcat/cli/_cmd_docs.py:1193 (Low, term-drift): "# In global-fallback mode the store and namespace are invisible" -> "# When the global default store is used, the store and namespace are invisible"
- [x] term-drift-5.8 src/dogcat/cli/_cmd_docs.py:1204 (Medium, term-drift): "## Active Storage (global fallback)" -> "## Active Store (global default store)"
- [x] term-drift-22.12 src/dogcat/cli/_cmd_docs.py:1207 (Medium, term-drift): "the user-global default_storage." -> "the global default store (default_storage)."
- [x] figurative-verbs-18 src/dogcat/cli/_cmd_docs.py:1256 (Medium, figurative-verbs): "`.dogcats/issues.jsonl` holds every issue's writes, including other agents' work in progress." -> "`.dogcats/issues.jsonl` contains every issue's writes, including other agents' work in progress."
- [x] field-terms-31 src/dogcat/cli/_cmd_docs.py:1264 (Medium, field-terms): "`git add .dogcats` re-stages the whole file, and `git commit -- <path>` bypasses the index, so either one undoes `dcat stage`." -> "`git add .dogcats` stages the whole file, and `git commit -- <path>` commits the working tree version of the path instead of the staged one, so with either one the commit includes other issues' records."
- [x] field-terms-33 src/dogcat/cli/_cmd_docs.py:1265 (Medium, field-terms, figurative-verbs): "An edge to an issue that is neither committed nor staged is held back and named; stage that issue too, or leave the edge for its own commit." -> "A dependency or link to an issue that is neither committed nor staged is not staged, and the output names it; stage that issue too, or commit the dependency or link later."
- [x] term-drift-1.3 src/dogcat/cli/_cmd_docs.py:1292 (High, term-drift): "$ dcat list                  - All open issues" -> "$ dcat list                  - Not closed, deleted or snoozed"
- [x] term-drift-3.4 src/dogcat/cli/_cmd_docs.py:1295 (High, term-drift): "$ dcat blocked              - Blocked by an unfinished dependency" -> "$ dcat blocked              - Issues blocked by a dependency"
- [x] term-drift-33.1 src/dogcat/cli/_cmd_docs.py:1311 (Medium, term-drift): "dcat update <id> --remove-blocks <id>      - Remove a blocks relationship" -> "dcat update <id> --remove-blocks <id>      - Stop blocking another issue"
- [x] term-drift-8.7 src/dogcat/cli/_cmd_docs.py:1318 (Medium, term-drift): "dcat delete <id>                           - Delete an issue (tombstone)" -> "dcat delete <id>                           - Delete an issue (permanent)"
- [x] term-drift-12.9 src/dogcat/cli/_cmd_docs.py:1320 (Medium, term-drift): "dcat history                               - Show change history timeline" -> "dcat history                               - Show issue history"
- [x] term-drift-38.2 src/dogcat/cli/_cmd_docs.py:1342 (Medium, term-drift): "## Breaking Down Large Tasks" -> "## Breaking Down Large Issues"
- [x] term-drift-38.3 src/dogcat/cli/_cmd_docs.py:1344 (Medium, term-drift): "For large/complex tasks, create an epic with child tasks:" -> "For large work, create an epic with child issues:"
- [x] term-drift-20.5 src/dogcat/cli/_cmd_docs.py:1360 (Medium, term-drift): "Mark `--manual` when a step requires a human in the loop —" -> "Mark `--manual` when a step needs a person —"
- [x] figurative-verbs-20 src/dogcat/cli/_cmd_docs.py:1364 (Medium, figurative-verbs): "The filter exists so autonomous-batch runs (no human present to consult) move past these." -> "The filter exists so autonomous-batch runs (no human present to consult) skip these issues."
- [x] term-drift-20.6 src/dogcat/cli/_cmd_docs.py:1364 (Medium, term-drift): "`--manual` means HITL, not "agent skips". The filter exists so" -> "`--manual` does not mean "agent skips". The filter exists so"
- [x] term-drift-37.3 src/dogcat/cli/_cmd_docs.py:1392 (Medium, term-drift): "Freeform tags shown in list/show, filter with --label." -> "Free text, shown in list/show. Filter with --label."
- [x] term-drift-4.3 src/dogcat/cli/_cmd_docs.py:1438 (Low, term-drift): "# Git health checks — always run unless git_tracking is disabled" -> "# Git checks — always run unless git_tracking is disabled"
- [x] term-drift-19.1 src/dogcat/cli/_cmd_docs.py:1464 (Medium, term-drift): ""You should inform the user about the issues"" -> ""You should inform the user about the problems""
- [x] term-drift-19.2 src/dogcat/cli/_cmd_doctor.py:48 (Medium, term-drift): "fix: bool = typer.Option(False, "--fix", help="Automatically fix issues")," -> "fix: bool = typer.Option(False, "--fix", help="Automatically fix problems"),"
- [x] term-drift-19.3 src/dogcat/cli/_cmd_doctor.py:71 (Medium, term-drift): "Exit code 0 = all OK, 1 = issues found." -> "Exit code 0 = all OK, 1 = problems found."
- [x] figurative-verbs-519 src/dogcat/cli/_cmd_doctor.py:93 (Low, figurative-verbs): "load_global_config degrades a malformed file to defaults; doctor is where the parse failure must become visible." -> "load_global_config returns defaults for a malformed file; doctor must report the parse failure."
- [x] field-terms-49 src/dogcat/cli/_cmd_doctor.py:177 (High, field-terms): "{dogcats_dir}/issues.jsonl is valid JSON" -> "{dogcats_dir}/issues.jsonl is valid JSONL"
- [x] field-terms-50 src/dogcat/cli/_cmd_doctor.py:179 (High, field-terms): "{dogcats_dir}/issues.jsonl is valid JSON ({issues_bad_count} malformed line(s))" -> "{dogcats_dir}/issues.jsonl is not valid JSONL ({issues_bad_count} malformed line(s))"
- [x] field-terms-51 src/dogcat/cli/_cmd_doctor.py:182 (High, field-terms): "{dogcats_dir}/issues.jsonl is valid JSON" -> "{dogcats_dir}/issues.jsonl is missing or cannot be read"
- [x] field-terms-52 src/dogcat/cli/_cmd_doctor.py:189 (High, field-terms): "Restore from backup or run 'dcat init' to reset" -> "Restore it from git or a backup, or run 'dcat init' to create an empty issues.jsonl"
- [x] figurative-verbs-520 src/dogcat/cli/_cmd_doctor.py:257 (Low, figurative-verbs): "_load_toml swallows TOMLDecodeError and returns {}, so without an explicit check the user gets "all defaults" with no signal that their config is broken." -> "_load_toml catches TOMLDecodeError, logs a warning and returns {}, so without an explicit check the doctor report itself would not list the parse failure."
- [x] term-drift-43.1 src/dogcat/cli/_cmd_doctor.py:342 (Medium, term-drift): "" (kept 'visible_namespaces' as whitelist)"," -> "" (kept 'visible_namespaces')","
- [x] term-drift-23.8 src/dogcat/cli/_cmd_doctor.py:373 (Medium, term-drift): "" to avoid committing machine-specific settings"" -> "" to avoid committing local config""
- [x] figurative-verbs-521 src/dogcat/cli/_cmd_doctor.py:447 (Low, figurative-verbs): "Covers both failure paths above: check_id_uniqueness() returning False, and the bare except that also lands here when get_storage() raises." -> "Covers both failure paths above: check_id_uniqueness() returning False, and the bare except that also sets ``issue_ids_unique`` to False when get_storage() raises."
- [x] figurative-verbs-7 src/dogcat/cli/_cmd_doctor.py:483 (Medium, figurative-verbs): "Each collision retries with a fresh nonce, so it costs a retry, not a duplicate ID." -> "After a collision dcat generates the ID again with a new nonce, so a collision causes a retry, not a duplicate ID."
- [x] figurative-verbs-522 src/dogcat/cli/_cmd_doctor.py:619 (Low, figurative-verbs): "Surface the skip reason loudly — the previous silent ``pass`` made --post-merge appear to succeed cleanly even when no detection ran at all." -> "Print the skip reason to stderr — the previous ``pass`` printed nothing and made --post-merge appear to succeed cleanly even when no detection ran at all."
- [x] field-terms-84 src/dogcat/cli/_cmd_doctor.py:662 (Medium, field-terms): "dcat command is available in PATH" -> "dcat command is on PATH"
- [x] field-terms-85 src/dogcat/cli/_cmd_doctor.py:668 (Medium, field-terms): "dcat command is available in PATH" -> "dcat command is on PATH"
- [x] field-terms-86 src/dogcat/cli/_cmd_doctor.py:670 (Medium, field-terms): "dcat is available as a shell function/alias, not as a binary in PATH" -> "dcat is defined as a shell function or alias, not found as a command on PATH"
- [x] term-drift-5.9 src/dogcat/cli/_cmd_doctor.py:793 (Low, term-drift): "database of that size; ``p_step`` is the per-generation collision" -> "store of that size; ``p_step`` is the per-generation collision"
- [x] term-drift-5.10 src/dogcat/cli/_cmd_doctor.py:816 (Low, term-drift): """"Compute per-namespace ID-collision statistics for the current database." -> """"Compute per-namespace ID-collision statistics for the current store."
- [x] figurative-verbs-523 src/dogcat/cli/_cmd_doctor.py:941 (Low, figurative-verbs): "Deep-copy the canonical record so caller mutations can't reach the constants module." -> "Deep-copy the canonical record so caller mutations cannot change the constants module."
- [x] field-terms-32 src/dogcat/cli/_cmd_example_md.py:36 (Medium, field-terms): "`git add .dogcats` and `git commit -- <path>` both undo it." -> "`git add .dogcats` and `git commit -- <path>` both commit the whole file, including other issues' records."
- [x] field-terms-106 src/dogcat/cli/_cmd_graph.py:153 (Low, field-terms): "Issues on a cycle (parent loop or blocking cycle) are never roots, and no walk from a root reaches them, so start a walk from each one left." -> "Issues in a cycle (parent cycle or dependency cycle) are never roots, and no walk from a root reaches them, so start a walk from each one left."
- [x] term-drift-20.7 src/dogcat/cli/_cmd_graph.py:216 (Medium, term-drift): "help="Only show issues available for agents"," -> "help="Exclude manual issues","
- [x] field-terms-77 src/dogcat/cli/_cmd_graph.py:221 (High, field-terms): "Show dependency graph as an ASCII diagram." -> "Show dependencies and parent-child relationships as a text diagram."
- [x] term-drift-12.10 src/dogcat/cli/_cmd_history.py:101 (Medium, term-drift): """"Show change history as a chronological timeline."""" -> """"Show the most recent issue events, oldest first.""""
- [x] figurative-verbs-524 src/dogcat/cli/_cmd_history.py:109 (Low, figurative-verbs): "Reading the timeline itself goes straight to the event log, so a store whose events all carry titles is never parsed at all." -> "Reading the events goes straight to the event log, so a store whose events all have titles is never parsed at all."
- [x] term-drift-22.13 src/dogcat/cli/_cmd_init.py:23 (Low, term-drift): """"Warn when creating a store here would shadow the global fallback." -> """"Warn when creating a store here would hide the global default store."
- [x] figurative-verbs-525 src/dogcat/cli/_cmd_init.py:25 (Low, figurative-verbs): "A directory with no walk-up store resolves to the global ``default_storage``; its issues live there." -> "A directory with no walk-up store resolves to the global ``default_storage``; its issues are stored there."
- [x] term-drift-5.11 src/dogcat/cli/_cmd_init.py:28 (Low, term-drift): "suddenly shows an empty database while the issues stay in the" -> "suddenly shows an empty store while the issues stay in the"
- [x] term-drift-22.14 src/dogcat/cli/_cmd_init.py:43 (Medium, term-drift): "f"will take precedence here, and issues in the global store will "" -> "f"will take precedence here, and issues in the global default store will ""
- [x] field-terms-61 src/dogcat/cli/_cmd_init.py:98 (Medium, field-terms): "Link to an existing .dogcats directory (creates .dogcatrc)" -> "Use an existing .dogcats directory (writes its path to .dogcatrc)"
- [x] field-terms-42 src/dogcat/cli/_cmd_init.py:104 (High, field-terms): "Disable git tracking (sets git_tracking=false, adds .dogcats/ to .gitignore)" -> "Add .dogcats/ to .gitignore and disable dcat's git checks (sets git_tracking=false)"
- [x] field-terms-56 src/dogcat/cli/_cmd_init.py:110 (High, field-terms): "Initialize a new Dogcat repository." -> "Create a dogcat store in the current directory."
- [x] field-terms-62 src/dogcat/cli/_cmd_init.py:119 (Medium, field-terms): "Use --use-existing-folder to link to an existing .dogcats directory without reinitializing it." -> "Use --use-existing-folder to use an existing .dogcats directory without reinitializing it."
- [x] term-drift-5.12 src/dogcat/cli/_cmd_init.py:135 (Medium, term-drift): "f"not a valid dogcat directory "" -> "f"not a dogcat store ""
- [x] field-terms-63 src/dogcat/cli/_cmd_init.py:142 (Medium, field-terms): "✓ Linked to existing dogcat store at {use_existing} (via {rc_path})" -> "✓ Using existing dogcat store at {use_existing} (path written to {rc_path})"
- [x] figurative-verbs-526 src/dogcat/cli/_cmd_init.py:146 (Low, figurative-verbs): "Both the default .dogcats and a --dir .dogcatrc land in cwd's resolution path; check before anything is written, while the walk-up still reflects the pre-init state." -> "Both the default .dogcats and a --dir .dogcatrc are in cwd's resolution path; check before anything is written, while the walk-up still reflects the pre-init state."
- [x] fixtures-25 src/dogcat/cli/_cmd_init.py:180 (Low, fixtures): "`# directory (e.g. a non-ASCII name like "Aeroprosjekt"). The`" -> "`# directory (e.g. a non-ASCII name like "Ærøprosjekt"). The`"
- [x] term-drift-23.9 src/dogcat/cli/_cmd_init.py:193 (Low, term-drift): "# Always add config.local.toml to .gitignore (machine-specific settings)" -> "# Always add config.local.toml to .gitignore (local config)"
- [x] field-terms-43 src/dogcat/cli/_cmd_init.py:209 (High, field-terms): "✓ Disabled git tracking (git_tracking = false)" -> "✓ Disabled git checks (git_tracking = false)"
- [x] field-terms-66 src/dogcat/cli/_cmd_init.py:223 (Low, field-terms): "Issues will be named: {namespace}-<hash> (e.g., {namespace}-a3f2)" -> "Issue IDs will be: {namespace}-<hash> (e.g., {namespace}-a3f2)"
- [x] field-terms-82 src/dogcat/cli/_cmd_label.py:114 (Medium, field-terms): "Unknown subcommand: {subcommand}" -> "Unknown action: {subcommand}"
- [x] term-drift-22.15 src/dogcat/cli/_cmd_label.py:179 (Low, term-drift): "# Mirror get_namespace_filter: in global-fallback mode with" -> "# Mirror get_namespace_filter: when the global default store is used with"
- [x] field-terms-107 src/dogcat/cli/_cmd_read.py:73 (Low, field-terms, figurative-verbs): "Iterative, and each id is expanded once, so a parent loop in the store ends the walk instead of recursing until the interpreter gives up." -> "Iterative, and each id is expanded once, so a parent cycle in the store ends the walk instead of recursing until Python raises RecursionError."
- [x] field-terms-108 src/dogcat/cli/_cmd_read.py:74 (Low, field-terms): "On a loop every issue is both ancestor and descendant of the others; an ancestor never counts as a descendant here, so two deferred issues on the same loop do not hide each other." -> "In a cycle every issue is both ancestor and descendant of the others; an ancestor never counts as a descendant here, so two deferred issues in the same cycle do not hide each other."
- [x] term-drift-7.2 src/dogcat/cli/_cmd_read.py:146 (Low, term-drift): "# Build preview subtasks for each deferred parent" -> "# Build preview child issues for each deferred parent"
- [x] figurative-verbs-528 src/dogcat/cli/_cmd_read.py:348 (Low, figurative-verbs): "Pass ``ns_filters`` when the command also filters something else (the inbox) by namespace, so the resolution is paid for once." -> "Pass ``ns_filters`` when the command also filters something else (the inbox) by namespace, so the resolution runs once."
- [x] term-drift-12.11 src/dogcat/cli/_cmd_read.py:532 (Low, term-drift): "Unlimited on purpose: a single issue's audit trail is short enough that" -> "Unlimited on purpose: a single issue's history is short enough that"
- [x] term-drift-7.3 src/dogcat/cli/_cmd_read.py:671 (Medium, term-drift): "msg = f"[...and {remaining} more hidden subtasks]"" -> "msg = f"[...and {remaining} more hidden descendants]""
- [x] term-drift-36.5 src/dogcat/cli/_cmd_read.py:683 (Medium, term-drift): "help="Parent issue ID (shorthand for --parent)"," -> "help="Parent issue ID (same as --parent)","
- [x] term-drift-1.4 src/dogcat/cli/_cmd_read.py:710 (Medium, term-drift): "help="Show only open/in-progress issues"," -> "help="Show only issues with status open or in_progress","
- [x] names-and-keys-8 src/dogcat/cli/_cmd_read.py:715 (High, names-and-keys:contract): "`help="Include archived and deleted issues",`" -> "`help="Include closed, deleted and snoozed issues",`"
- [x] term-drift-7.4 src/dogcat/cli/_cmd_read.py:756 (Medium, term-drift): "help="Show subtasks of deferred parents (hidden by default)"," -> "help="Show descendants of deferred parents (hidden by default)","
- [x] figurative-verbs-529 src/dogcat/cli/_cmd_read.py:769 (Low, figurative-verbs): "--tree/--table check stays inline — apply_common_filters doesn't know about output format." -> "--tree/--table check stays inline — apply_common_filters does not receive the output format."
- [x] figurative-verbs-530 src/dogcat/cli/_cmd_read.py:770 (Low, figurative-verbs): "The agent/manual + comments checks are owned by apply_common_filters and run there." -> "The agent/manual + comments checks are in apply_common_filters and run there."
- [x] term-drift-41.2 src/dogcat/cli/_cmd_read.py:814 (Low, term-drift): "# so the hierarchy is preserved (closed parents show with ✓ icon)." -> "# so the hierarchy is preserved (closed parents show with ✓ symbol)."
- [x] term-drift-12.12 src/dogcat/cli/_cmd_read.py:907 (Medium, term-drift): "help="Append the issue's full event history"," -> "help="Append the issue's full history","
- [x] term-drift-28.3 src/dogcat/cli/_cmd_read.py:915 (Medium, term-drift): "order, separated by a horizontal rule labeled with the next ID." -> "order, with a separator line, labeled with the next ID, between them."
- [x] field-terms-53.5 src/dogcat/cli/_cmd_read.py:917 (Medium, field-terms): "In JSON mode, each issue is emitted as one line of NDJSON." -> "In JSON mode, each issue is emitted as one JSONL line."
- [x] figurative-verbs-2 src/dogcat/cli/_cmd_read.py:921 (Medium, figurative-verbs): "In JSON mode the events land under a `history` key." -> "In JSON mode the events are under a `history` key."
- [x] term-drift-36.6 src/dogcat/cli/_cmd_read.py:977 (Medium, term-drift): "help="Parent issue ID (shorthand for --parent)"," -> "help="Parent issue ID (same as --parent)","
- [x] term-drift-1.5 src/dogcat/cli/_cmd_read.py:1004 (Medium, term-drift): "help="Show only open/in-progress issues"," -> "help="Show only issues with status open or in_progress","
- [x] names-and-keys-9 src/dogcat/cli/_cmd_read.py:1009 (High, names-and-keys:contract): "`help="Include archived and deleted issues",`" -> "`help="Include closed, deleted and snoozed issues",`"
- [x] figurative-verbs-3 src/dogcat/cli/_cmd_read.py:1042 (Medium, figurative-verbs): "Same filter surface as `dcat list`." -> "Accepts the same filters as `dcat list`."
- [x] term-drift-28.4 src/dogcat/cli/_cmd_read.py:1043 (Medium, term-drift): "same body and separator `dcat show id1 id2` already uses; in JSON" -> "same body and separator line `dcat show id1 id2` already uses; in JSON"
- [x] field-terms-53.6 src/dogcat/cli/_cmd_read.py:1044 (Medium, field-terms): "mode each issue is emitted as one line of NDJSON." -> "mode each issue is emitted as one JSONL line."
- [x] term-drift-36.7 src/dogcat/cli/_cmd_read.py:1113 (Medium, term-drift): "help="Parent issue ID (shorthand for --parent)"," -> "help="Parent issue ID (same as --parent)","
- [x] term-drift-1.6 src/dogcat/cli/_cmd_read.py:1174 (Medium, term-drift): "help="Pick only from open/in-progress issues"," -> "help="Pick only from issues with status open or in_progress","
- [x] names-and-keys-10 src/dogcat/cli/_cmd_read.py:1179 (High, names-and-keys:contract): "`help="Include archived and deleted issues",`" -> "`help="Include closed, deleted and snoozed issues",`"
- [x] term-drift-20.8 src/dogcat/cli/_cmd_read.py:1209 (Medium, term-drift): "help="Only consider issues available for agents"," -> "help="Exclude manual issues","
- [x] term-drift-26.11 src/dogcat/cli/_cmd_read.py:1301 (Medium, term-drift): """"Open an issue in the Textual editor for interactive editing."""" -> """"Open an issue in the TUI editor.""""
- [x] term-drift-26.12 src/dogcat/cli/_cmd_read.py:1342 (Medium, term-drift): """"Open an issue in the Textual editor (alias for 'edit' command)."""" -> """"Open an issue in the TUI editor (alias for 'edit' command).""""
- [x] term-drift-22.16 src/dogcat/cli/_cmd_rename_namespace.py:54 (Low, term-drift): "# In global-fallback mode the "current" namespace is derived" -> "# When the global default store is used, the "current" namespace is derived"
- [x] term-drift-22.17 src/dogcat/cli/_cmd_rename_namespace.py:62 (Medium, term-drift): ""rename-namespace is not supported when storage is " "resolved via the global default_storage fallback. "" -> ""rename-namespace is not supported when dcat uses the " "global default store (default_storage). ""
- [x] figurative-verbs-4 src/dogcat/cli/_cmd_rename_namespace.py:64 (Medium, figurative-verbs): "Run it from the repository that owns the store, or from a checkout with a .dogcatrc pointing at it." -> "Run it from the repository that contains the store, or from a checkout with a .dogcatrc pointing at it."
- [x] term-drift-20.9 src/dogcat/cli/_cmd_search.py:112 (Medium, term-drift): "help="Only show issues available for agents"," -> "help="Exclude manual issues","
- [x] field-terms-34 src/dogcat/cli/_cmd_stage.py:38 (Medium, field-terms, figurative-verbs): "An edge to an issue that is neither committed nor staged is held back and named in the output." -> "A dependency or link to an issue that is neither committed nor staged is not staged, and the output names it."
- [x] field-terms-36 src/dogcat/cli/_cmd_stage.py:41 (Medium, field-terms): "`git add .dogcats` re-stages the whole file, and `git commit -- <path>` bypasses the index." -> "`git add .dogcats` stages the whole file, and `git commit -- <path>` commits the working tree version of the path instead of the staged one."
- [x] field-terms-37 src/dogcat/cli/_cmd_stage.py:70 (Medium, field-terms): "{store_path} is outside the git worktree at {git_root}" -> "{store_path} is outside the git working tree at {git_root}"
- [x] names-and-keys-81 src/dogcat/cli/_cmd_stage.py:110 (Low, names-and-keys:internal): "`held_ids = {end for h in plan.held_back for end in (h.from_id, h.to_id)}`" -> "`not_staged_ids = {end for h in plan.held_back for end in (h.from_id, h.to_id)}`"
- [x] names-and-keys-82 src/dogcat/cli/_cmd_stage.py:120 (Low, names-and-keys:internal): "`for held in plan.held_back:`" -> "`for item in plan.held_back:`"
- [x] field-terms-35 src/dogcat/cli/_cmd_stage.py:123 (Medium, field-terms, figurative-verbs): "⚠ Held back {held.kind} {arrow}: {held.missing_id} is not committed or staged" -> "⚠ Not staged: {held.kind} {arrow}: {held.missing_id} is not committed or staged"
- [x] copula-dressing-5 src/dogcat/cli/_cmd_stale.py:36 (Low, copula-dressing): "timedelta representing the duration." -> "The duration as a timedelta."
- [x] term-drift-36.8 src/dogcat/cli/_cmd_stale.py:57 (Medium, term-drift): "help="Duration shorthand (e.g. 7d, 3h, 1d12h)"," -> "help="Duration without activity (e.g. 7d, 3h, 1d12h)","
- [x] term-drift-20.10 src/dogcat/cli/_cmd_stale.py:117 (Medium, term-drift): "help="Only show issues available for agents"," -> "help="Exclude manual issues","
- [x] term-drift-1.7 src/dogcat/cli/_cmd_stale.py:142 (Medium, term-drift): "Default threshold is 7 days. Only considers active issues (not closed or deleted)." -> "Default threshold is 7 days. Only considers issues that are not closed or deleted."
- [x] term-drift-36.9 src/dogcat/cli/_cmd_stale.py:149 (Medium, term-drift): "dcat stale 7d           # shorthand for --days 7" -> "dcat stale 7d           # same as --days 7"
- [x] term-drift-36.10 src/dogcat/cli/_cmd_stale.py:150 (Medium, term-drift): "dcat stale 3h           # shorthand for --hours 3" -> "dcat stale 3h           # same as --hours 3"
- [x] term-drift-1.8 src/dogcat/cli/_cmd_stale.py:180 (Low, term-drift): "# Only consider active issues" -> "# Only consider issues that are not closed or deleted"
- [x] figurative-verbs-531 src/dogcat/cli/_cmd_tui.py:29 (Low, figurative-verbs): "A missing or unreadable store used to surface as a raw ValueError traceback (dogcat-6912)." -> "A missing or unreadable store used to be printed as a raw ValueError traceback (dogcat-6912)."
- [x] figurative-verbs-532 src/dogcat/cli/_cmd_tui.py:30 (Low, figurative-verbs): "Resolve it before Textual takes the terminal, so the error prints like every other command's." -> "Resolve it before Textual starts, so the error prints like every other command's."
- [x] figurative-verbs-533 src/dogcat/cli/_cmd_update.py:58 (Low, figurative-verbs): "Return a copy of ``request`` with the manual flag folded into metadata." -> "Return a copy of ``request`` with the manual flag merged into metadata."
- [x] term-drift-33.2 src/dogcat/cli/_cmd_update.py:293 (Medium, term-drift): "help="Remove a blocks relationship from this issue to another"," -> "help="Remove the dependency another issue has on this one","
- [x] term-drift-20.11 src/dogcat/cli/_cmd_update.py:312 (Medium, term-drift): "help="Mark/unmark issue as manual (not for agents)"," -> "help="Mark/unmark issue as manual (needs a person for at least one step)","
- [x] term-drift-24.2 src/dogcat/cli/_cmd_update.py:401 (Low, term-drift): "# Set updated_by to default operator if not provided" -> "# Set updated_by to the default user if not provided"
- [x] term-drift-3.5 src/dogcat/cli/_cmd_workflow.py:100 (Medium, term-drift): """"Show issues ready to work (no blocking dependencies)."""" -> """"Show issues ready to work (not blocked by a dependency).""""
- [x] term-drift-3.6 src/dogcat/cli/_cmd_workflow.py:200 (High, term-drift): """"Show issues blocked by an unfinished dependency." -> """"Show issues blocked by a dependency that is open, in_progress or blocked."
- [x] field-terms-83 src/dogcat/cli/_cmd_workflow.py:202 (High, field-terms): "Not the same set as ``--status blocked``: this lists issues whose dependencies are unfinished, whatever their own status, while an issue set to the ``blocked`` status with no dependencies appears here only if it has one." -> "Not the same set as ``--status blocked``: this lists issues that a dependency blocks, whatever their own status. An issue whose status is ``blocked`` is listed only if a dependency also blocks it."
- [x] term-drift-1.9 src/dogcat/cli/_cmd_workflow.py:365 (Medium, term-drift): """"Show all open issues."""" -> """"Show issues with status open.""""
- [x] term-drift-20.12 src/dogcat/cli/_cmd_workflow.py:832 (Medium, term-drift): """"Mark an issue as manual (not for agents)."""" -> """"Mark an issue as manual (needs a person for at least one step).""""
- [x] term-drift-21.1 src/dogcat/cli/_cmd_workflow.py:987 (Medium, term-drift): """"Show recently created issues in chronological order (oldest first)." -> """"Show recently added issues in chronological order (oldest first)."
- [x] figurative-verbs-534 src/dogcat/cli/_formatting.py:30 (Low, figurative-verbs): "The deferred-subtree collapse result, bundled so it threads as one arg." -> "The deferred-subtree collapse result, bundled so it is passed as one arg."
- [x] figurative-verbs-535 src/dogcat/cli/_formatting.py:32 (Low, figurative-verbs): "Before this existed the four members travelled as a bare 4-tuple out of ``_collapse_deferred_subtrees`` and then as separate positional/keyword params through the tree/table/list renderers — and because ``deferred_blocker_map`` and ``preview_subtasks`` are both dicts keyed by full_id, a transposed argument produced no type error." -> "Before this existed the four members were returned as a bare 4-tuple by ``_collapse_deferred_subtrees`` and then passed as separate positional/keyword params to the tree/table/list renderers — and because ``deferred_blocker_map`` and ``preview_subtasks`` are both dicts keyed by full_id, a transposed argument produced no type error."
- [x] term-drift-7.903 src/dogcat/cli/_formatting.py:35 (Low, term-drift): "```deferred_blocker_map`` and ``preview_subtasks`` are both dicts keyed by`" -> "```deferred_blocker_map`` and ``preview_children`` are both dicts keyed by`"
- [x] term-drift-7.901 src/dogcat/cli/_formatting.py:132 (Low, term-drift): "`hidden_subtask_count: int | None = None,`" -> "`hidden_descendant_count: int | None = None,`"
- [x] term-drift-7.5 src/dogcat/cli/_formatting.py:141 (Low, term-drift): "hidden_subtask_count: Number of hidden subtasks (for deferred parents)" -> "hidden_subtask_count: Number of hidden descendants (for deferred parents)"
- [x] term-drift-41.3 src/dogcat/cli/_formatting.py:145 (Low, term-drift): "Formatted string with status emoji, priority, ID, title, and type" -> "Formatted string with status symbol, priority, ID, title, and type"
- [x] term-drift-41.4 src/dogcat/cli/_formatting.py:150 (Low, term-drift): "# Shared glyph rule (blocked override, exempting advanced statuses)." -> "# Shared symbol rule (blocked override, exempting advanced statuses)."
- [x] term-drift-7.6 src/dogcat/cli/_formatting.py:218 (Medium, term-drift): "f"[{hidden_subtask_count} hidden subtasks]"," -> "f"[{hidden_subtask_count} hidden descendants]","
- [x] term-drift-7.7 src/dogcat/cli/_formatting.py:360 (Low, term-drift): "deferred-blocker map, preview subtasks)" -> "deferred-blocker map, preview child issues)"
- [x] field-terms-109 src/dogcat/cli/_formatting.py:368 (Low, field-terms): "An issue on a parent loop is shown as a root and never as a child:" -> "An issue in a parent cycle is shown as a root and never as a child:"
- [x] term-drift-13.910 src/dogcat/cli/_formatting.py:371 (Low, term-drift): "`looped = parent_cycle_ids(issues)`" -> "`in_cycle = parent_cycle_ids(issues)`"
- [x] field-terms-110 src/dogcat/cli/_formatting.py:376 (Low, field-terms, figurative-verbs): "Determine root issues: those with no parent, OR whose parent is not in the filtered set (orphaned children), OR that sit on a parent loop." -> "Determine root issues: those with no parent, OR whose parent is not in the filtered set (orphaned children), OR that are in a parent cycle."
- [x] term-drift-7.8 src/dogcat/cli/_formatting.py:408 (Low, term-drift): """"Render preview subtask lines for a deferred parent."""" -> """"Render preview child issue lines for a deferred parent.""""
- [x] term-drift-7.9 src/dogcat/cli/_formatting.py:425 (Medium, term-drift): "f"[...and {remaining} more hidden subtasks]"," -> "f"[...and {remaining} more hidden descendants]","
- [x] term-drift-7.10 src/dogcat/cli/_formatting.py:442 (Low, term-drift): "# Add preview subtasks for deferred parents" -> "# Add preview child issues for deferred parents"
- [x] term-drift-7.11 src/dogcat/cli/_formatting.py:454 (Low, term-drift): "# Add preview subtasks for deferred parents" -> "# Add preview child issues for deferred parents"
- [x] term-drift-39.3 src/dogcat/cli/_formatting.py:462 (Low, term-drift): "# (header, kwargs-for-Table.add_column). Conditional columns (Ext Ref," -> "# (header, kwargs-for-Table.add_column). Conditional columns (External ref,"
- [x] term-drift-41.5 src/dogcat/cli/_formatting.py:465 (Low, term-drift): "("", {"width": 2, "no_wrap": True}),  # Status emoji" -> "("", {"width": 2, "no_wrap": True}),  # Status symbol"
- [x] term-drift-39.4 src/dogcat/cli/_formatting.py:490 (Medium, term-drift): "table.add_column("Ext Ref", no_wrap=True)" -> "table.add_column("External ref", no_wrap=True)"
- [x] term-drift-41.6 src/dogcat/cli/_formatting.py:499 (Low, term-drift): """"Pick the status emoji and color for an issue row."""" -> """"Pick the status symbol and color for an issue row.""""
- [x] term-drift-7.902 src/dogcat/cli/_formatting.py:507 (Low, term-drift): "`def _hidden_subtask_suffix(`" -> "`def _hidden_descendant_suffix(`"
- [x] term-drift-7.12 src/dogcat/cli/_formatting.py:516 (Medium, term-drift): "return f" [yellow]\\[{hidden_counts[issue.full_id]} hidden subtasks][/]"" -> "return f" [yellow]\\[{hidden_counts[issue.full_id]} hidden descendants][/]""
- [x] term-drift-7.13 src/dogcat/cli/_formatting.py:610 (Low, term-drift): """"Add a summary row counting hidden subtasks beyond the previews shown."""" -> """"Add a summary row counting hidden descendants beyond the previews shown.""""
- [x] term-drift-41.7 src/dogcat/cli/_formatting.py:611 (Low, term-drift): "num_cols_before_title = 5  # emoji, ID, Parent, Type, Pri" -> "num_cols_before_title = 5  # symbol, ID, Parent, Type, Pri"
- [x] term-drift-7.14 src/dogcat/cli/_formatting.py:614 (Medium, term-drift): "row.append(f"[yellow]\\[...and {remaining} more hidden subtasks][/]")" -> "row.append(f"[yellow]\\[...and {remaining} more hidden descendants][/]")"
- [x] term-drift-7.15 src/dogcat/cli/_formatting.py:632 (Low, term-drift): "deferred-blocker map, preview subtasks)" -> "deferred-blocker map, preview child issues)"
- [x] figurative-verbs-537 src/dogcat/cli/_helpers.py:48 (Low, figurative-verbs): "The shim buys two things — the invocation parses, and ``_ns_filter_from_ctx`` (cli/_completions.py) can read the values off ``ctx.params`` while generating completions for that command." -> "The shim does two things — the invocation parses, and ``_ns_filter_from_ctx`` (cli/_completions.py) can read the values off ``ctx.params`` while generating completions for that command."
- [x] figurative-verbs-538 src/dogcat/cli/_helpers.py:52 (Low, figurative-verbs): "It buys nothing at runtime: ``wrapper`` pops both values and drops them, and the decorated command never sees a namespace." -> "It has no effect at runtime: ``wrapper`` pops both values and drops them, and the decorated command never receives a namespace."
- [x] figurative-verbs-539 src/dogcat/cli/_helpers.py:59 (Low, figurative-verbs): "That matters because for options declared via the Annotated aliases in cli/_list_options, the ``typer.Option`` metadata lives in the annotation." -> "That matters because for options declared via the Annotated aliases in cli/_list_options, the ``typer.Option`` metadata is in the annotation."
- [x] figurative-verbs-540 src/dogcat/cli/_helpers.py:62 (Low, figurative-verbs): "Left as strings, Typer resolves them against *this* module's globals — which do not import those aliases — and silently regenerates a default ``--param-name`` option, turning --json into --json-output." -> "Left as strings, Typer resolves them against *this* module's globals — which do not import those aliases — and, without raising an error, generates a default ``--param-name`` option, turning --json into --json-output."
- [x] figurative-verbs-541 src/dogcat/cli/_helpers.py:146 (Low, figurative-verbs): "Same annotation problem as above, one layer out: the wrapper's code object lives in *this* module, so Typer resolving its string annotations would look them up in ``_helpers``' globals." -> "Same annotation problem as above, one layer out: the wrapper's code object is defined in *this* module, so Typer resolving its string annotations would look them up in ``_helpers``' globals."
- [x] figurative-verbs-542 src/dogcat/cli/_helpers.py:148 (Low, figurative-verbs): "Resolve them here against the source function's module and hand Typer concrete objects." -> "Resolve them here against the source function's module and pass Typer concrete objects."
- [x] figurative-verbs-543 src/dogcat/cli/_helpers.py:223 (Low, figurative-verbs): "Nothing reaches disk until the batch flushes, and the ``pre_write_hook`` only runs then, so printing inside ``op`` would claim writes that a rejection then discards." -> "Nothing is written to disk until the batch flushes, and the ``pre_write_hook`` only runs then, so printing inside ``op`` would claim writes that a rejection then discards."
- [x] figurative-verbs-544 src/dogcat/cli/_helpers.py:225 (Low, figurative-verbs): "A rejection prints only the error and none of the held success output." -> "A rejection prints only the error and none of the collected success output."
- [x] term-drift-24.3 src/dogcat/cli/_helpers.py:263 (Low, term-drift): """"Get the default operator (user identifier) for issue operations." -> """"Get the default user (the name recorded on a change)."
- [x] figurative-verbs-545 src/dogcat/cli/_helpers.py:292 (Low, figurative-verbs): "The walk is bounded by :func:`dogcat.config.get_rc_walkup_boundary` (git toplevel by default, or ``$HOME``) to prevent a planted ``/tmp/.dogcatrc`` from silently re-rooting commands." -> "The walk is bounded by :func:`dogcat.config.get_rc_walkup_boundary` (git toplevel by default, or ``$HOME``) to prevent a planted ``/tmp/.dogcatrc`` from re-rooting commands without a message."
- [x] term-drift-22.18 src/dogcat/cli/_helpers.py:300 (Low, term-drift): "global-fallback side effects (stderr notice, resolution marker)." -> "side effects of using the global default store (stderr notice, resolution marker)."
- [x] term-drift-22.19 src/dogcat/cli/_helpers.py:386 (Low, term-drift): "The global fallback (``resolve_global_fallback``) applies only when" -> "The global default store (``resolve_global_fallback``) applies only when"
- [x] figurative-verbs-546 src/dogcat/cli/_helpers.py:428 (Low, figurative-verbs): "Thin wrapper around :func:`find_dogcats_dir` for callers that have a pre-resolved candidate dir and only want to walk up when it's missing." -> "Thin wrapper around :func:`find_dogcats_dir` for callers that have a pre-resolved candidate dir and only need to walk up when it's missing."
- [x] term-drift-42.6 src/dogcat/cli/_helpers.py:455 (Low, term-drift): "# scratch store instead (see cli/_branch.py)." -> "# scratch copy instead (see cli/_branch.py)."
- [x] figurative-verbs-547 src/dogcat/cli/_helpers.py:483 (Low, figurative-verbs): "``limit_arg or limit_opt`` (the previous pattern) treats ``0`` as falsy, silently skipping truncation, and lets ``-1`` slip through to ``issues[:-1]`` which drops the last item." -> "``limit_arg or limit_opt`` (the previous pattern) treats ``0`` as falsy, skipping truncation without an error, and passes ``-1`` on to ``issues[:-1]`` which drops the last item."
- [x] term-drift-36.11 src/dogcat/cli/_helpers.py:527 (Low, term-drift): "shortcut commands (ready, blocked, in-progress, etc.), search, and export." -> "list commands (ready, blocked, in-progress, etc.), search, and export."
- [x] copula-dressing-6 src/dogcat/cli/_helpers.py:585 (Low, copula-dressing): "Absolute datetime (timezone-aware) representing the snooze expiry." -> "The snooze expiry as an absolute, timezone-aware datetime."
- [x] figurative-verbs-548 src/dogcat/cli/_helpers.py:676 (Low, figurative-verbs): "Accepts the ISO string an :class:`EventRecord` carries or the ``datetime`` on an :class:`Issue`." -> "Accepts the ISO string an :class:`EventRecord` has or the ``datetime`` on an :class:`Issue`."
- [x] figurative-verbs-549 src/dogcat/cli/_helpers.py:677 (Low, figurative-verbs): "A naive value — records from before timestamps carried an offset — is read as local time." -> "A naive value — records from before timestamps had an offset — is read as local time."
- [x] figurative-verbs-550 src/dogcat/cli/_helpers.py:723 (Low, figurative-verbs): "Add a shorthand family to that tuple and every caller picks it up." -> "Add a shorthand family to that tuple and every caller recognizes it."
- [x] figurative-verbs-551 src/dogcat/cli/_json_state.py:23 (Low, figurative-verbs): "The order of calls is callback → subcommand body, so a subcommand cannot downgrade the global flag back to off (the body's ``False`` would only run after a global ``True``, but the body sees ``json_output=False`` only when the user did not pass ``--json`` to the subcommand — which is fine)." -> "The order of calls is callback → subcommand body, so a subcommand cannot downgrade the global flag back to off (the body's ``False`` would only run after a global ``True``, but the body receives ``json_output=False`` only when the user did not pass ``--json`` to the subcommand — which is fine)."
- [x] figurative-verbs-552 src/dogcat/cli/_list_options.py:6 (Low, figurative-verbs): "Declaring each one here once — as a :data:`typing.Annotated` alias carrying the flag names, help text, and autocompletion callback — means adding or changing a shared filter is a single edit instead of one per command." -> "Declaring each one here once — as a :data:`typing.Annotated` alias containing the flag names, help text, and autocompletion callback — means adding or changing a shared filter is a single edit instead of one per command."
- [x] term-drift-20.13 src/dogcat/cli/_list_options.py:92 (Medium, term-drift): "typer.Option("--agent-only", help="Only show issues available for agents")," -> "typer.Option("--agent-only", help="Exclude manual issues"),"
- [x] figurative-verbs-553 src/dogcat/cli/_list_options.py:109 (Low, figurative-verbs): "Lifts the default limit of 10 so a date range is not silently cut short." -> "Lifts the default limit of 10 so a date range is not cut short without a message."
- [x] term-drift-24.4 src/dogcat/cli/_list_options.py:158 (Medium, term-drift): "help="Who to record as the author (default: auto-detected)"," -> "help="Who made the change (default: auto-detected)","
- [x] term-drift-16.2 src/dogcat/cli/_validate.py:45 (Low, term-drift): "``base`` is the field's value at the merge base; ``branch_1`` and" -> "``base`` is the field's value in the common ancestor; ``branch_1`` and"
- [x] term-drift-14.3 src/dogcat/cli/_validate.py:259 (Low, term-drift): "(last-write-wins by full id) and dependency records replay" -> "(the last record for a full id is used) and dependency records replay"
- [x] term-drift-14.4 src/dogcat/cli/_validate.py:269 (Low, term-drift): "# Resolve issue records last-write-wins, mirroring JSONLStorage._load" -> "# Keep the last record for each issue id, mirroring JSONLStorage._load"
- [x] field-terms-111 src/dogcat/cli/_validate.py:291 (Low, field-terms): "Parent loops: nothing in the store format prevents one (a merge, a hand edit, a store from before ``update`` refused them), and every walk up the parent chain must then stop on it, so report each loop." -> "Parent cycles: nothing in the store format prevents one (a merge, a hand edit, a store from before ``update`` refused them), and every walk up the parent chain must then stop on it, so report each cycle."
- [x] field-terms-87 src/dogcat/cli/_validate.py:301 (Medium, field-terms): "Parent loop:" -> "Parent cycle:"
- [x] term-drift-13.1 src/dogcat/cli/_validate.py:348 (Low, term-drift): "# Check for circular dependencies (DFS)" -> "# Check for dependency cycles (DFS)"
- [x] term-drift-13.2 src/dogcat/cli/_validate.py:445 (Low, term-drift): """"Detect circular dependencies using iterative DFS." -> """"Detect dependency cycles using iterative DFS."
- [x] figurative-verbs-554 src/dogcat/cli/_validate.py:447 (Low, figurative-verbs): "Iterative — recursive form blew Python's frame limit on a 1001-deep chain." -> "Iterative — a recursive version exceeded Python's frame limit on a 1001-deep chain."
- [x] term-drift-13.3 src/dogcat/cli/_validate.py:477 (Medium, term-drift): "message=f"Circular dependency detected: {' -> '.join(cycle)}"," -> "message=f"Dependency cycle detected: {' -> '.join(cycle)}","
- [x] figurative-verbs-555 src/dogcat/cli/_validate.py:539 (Low, figurative-verbs): "- Concurrent-edit warnings also carry ``issue_id`` and ``fields`` (a field-name → per-side diff mapping)." -> "- Concurrent-edit warnings also have ``issue_id`` and ``fields`` (a field-name → per-side diff mapping)."
- [x] figurative-verbs-556 src/dogcat/cli/_validate.py:541 (Low, figurative-verbs): "- The single ref-load-failure warning carries ``failed_refs`` (a list of ``{role, ref}``) instead of ``fields`` — emitted when the storage file could not be read at base/parent_1/parent_2, meaning detection was skipped rather than clean." -> "- The single ref-load-failure warning has ``failed_refs`` (a list of ``{role, ref}``) instead of ``fields`` — emitted when the store file could not be read at base/parent_1/parent_2, meaning detection was skipped rather than clean."
- [x] figurative-verbs-557 src/dogcat/cli/_validate.py:566 (Low, figurative-verbs): "Returning [] in that case used to look like ``no concurrent edits`` while actually meaning ``we have no idea`` — surface the integrity gap as a warning instead." -> "Returning [] in that case used to look like ``no concurrent edits`` while actually meaning ``we have no idea`` — return a warning that names the unread refs instead."
- [x] figurative-verbs-640 src/dogcat/config.py:29 (Low, figurative-verbs): "Canonical value lives in constants as DEFAULT_NAMESPACE; this module-level name is kept as a back-compat alias." -> "Canonical value is in constants as DEFAULT_NAMESPACE; this module-level name is kept as a back-compat alias."
- [x] term-drift-23.10 src/dogcat/config.py:36 (Low, term-drift): "# Directory name for repo-local config (next to .dogcatrc)" -> "# Directory name for the repo's local config (next to .dogcatrc)"
- [x] figurative-verbs-641 src/dogcat/config.py:42 (Low, figurative-verbs): "One `dcat list` reaches get_rc_walkup_boundary and load_config 4-5 times each, and a Tab press pays the same again; the boundary forks git and each load re-parses 2-3 TOML files (dogcat-2s9r)." -> "One `dcat list` calls get_rc_walkup_boundary and load_config 4-5 times each, and a Tab press calls them as often again; the boundary forks git and each load re-parses 2-3 TOML files (dogcat-2s9r)."
- [x] figurative-verbs-642 src/dogcat/config.py:44 (Low, figurative-verbs): "The memos below are keyed on a stat signature rather than on the path alone, so a config edit made by another process is picked up by the next read — that matters for `dcat tui` and `dcat web`, which live long enough to outlast an edit." -> "The memos below are keyed on a stat signature rather than on the path alone, so a config edit made by another process is returned by the next read — that matters for `dcat tui` and `dcat web`, which are still running after an edit."
- [x] figurative-verbs-643 src/dogcat/config.py:49 (Low, figurative-verbs): "One entry per path, so a long-running process holds a bounded number of them." -> "One entry per path, so a long-running process has a bounded number of them."
- [x] figurative-verbs-644 src/dogcat/config.py:99 (Low, figurative-verbs): "``OSError`` from ``read_text`` is wrapped here so callers don't need to catch both exception types — the rc file being unreadable should surface as a clear "cannot read .dogcatrc" message, not a raw PermissionError traceback." -> "``OSError`` from ``read_text`` is wrapped here so callers don't need to catch both exception types — the rc file being unreadable should produce a clear "cannot read .dogcatrc" message, not a raw PermissionError traceback."
- [x] figurative-verbs-645 src/dogcat/config.py:111 (Low, figurative-verbs): "``\x00`` (NUL) is rejected explicitly because it can't appear in a valid path and would silently confuse the resolver." -> "``\x00`` (NUL) is rejected explicitly because it can't appear in a valid path: ``target.resolve()`` below would raise a ``ValueError`` that does not name this file."
- [x] figurative-verbs-646 src/dogcat/config.py:138 (Low, figurative-verbs): "On a multi-tenant or shared host, an attacker who can write ``/tmp/.dogcatrc`` (or a sibling ancestor) could silently re-root every dcat command running in that subtree." -> "On a multi-tenant or shared host, an attacker who can write ``/tmp/.dogcatrc`` (or a sibling ancestor) could, without a message, re-root every dcat command running in that subtree."
- [x] figurative-verbs-647 src/dogcat/config.py:198 (Low, figurative-verbs): "Raises ``ValueError`` when the rc file's owner uid and the target's owner uid differ (a cross-user re-root, e.g. a ``.dogcatrc`` planted by another account silently redirecting reads and writes)." -> "Raises ``ValueError`` when the rc file's owner uid and the target's owner uid differ (a cross-user re-root, e.g. a ``.dogcatrc`` planted by another account redirecting reads and writes without a message)."
- [x] figurative-verbs-648 src/dogcat/config.py:203 (Low, figurative-verbs): "A same-user target outside the rc's own directory is allowed silently: it is the documented shared-store setup (see docs/sharing-a-database.md)." -> "A same-user target outside the rc's own directory is allowed without a message: it is the documented shared-store setup (see docs/sharing-a-database.md)."
- [x] figurative-verbs-649 src/dogcat/config.py:260 (Low, figurative-verbs): "A scalar string here would silently iterate per-character ("frontend" → {'f','r','o','n', 't','e','d'}), which the rename-namespace path turns into a hard crash and the visibility filter into a stealthy bug." -> "A scalar string here would, without an error, iterate per-character ("frontend" → {'f','r','o','n', 't','e','d'}), which makes the rename-namespace path crash and makes the visibility filter match the wrong namespaces with no error."
- [x] figurative-verbs-650 src/dogcat/config.py:271 (Low, figurative-verbs): "A string here ("false" / "no" / "0") would be truthy under ``bool(...)`` and silently flip a security-sensitive toggle." -> "A string here ("false" / "no" / "0") would be truthy under ``bool(...)`` and turn on a security-sensitive toggle without an error."
- [x] figurative-verbs-651 src/dogcat/config.py:390 (Low, figurative-verbs): "Coercing here keeps callers (which previously did ``list(config.get('pinned_namespaces', []))`` etc.) from silently iterating a wrongly-typed scalar." -> "Coercing here keeps callers (which previously did ``list(config.get('pinned_namespaces', []))`` etc.) from iterating a wrongly-typed scalar without an error."
- [x] figurative-verbs-652 src/dogcat/config.py:430 (Low, figurative-verbs): "Reject strings here so ``"false"`` / ``"no"`` / ``"0"`` cannot silently flip the toggle to True via ``bool(...)``." -> "Reject strings here so ``"false"`` / ``"no"`` / ``"0"`` cannot turn the toggle on via ``bool(...)`` without a warning."
- [x] figurative-verbs-653 src/dogcat/config.py:448 (Low, figurative-verbs): "Memoized on the file's (mtime_ns, size, inode), so repeated reads within one command parse once while an edit from another process still lands on the next call." -> "Memoized on the file's (mtime_ns, size, inode), so repeated reads within one command parse once while an edit from another process is still read by the next call."
- [x] figurative-verbs-654 src/dogcat/config.py:450 (Low, figurative-verbs): "The result is deep-copied out: callers merge into it and hand its lists to :class:`DogcatConfig`, and a mutation reaching the stored dict would poison every later read." -> "The result is deep-copied out: callers merge into it and pass its lists to :class:`DogcatConfig`, and a mutation of the stored dict would change the result of every later read."
- [x] figurative-verbs-655 src/dogcat/config.py:467 (Low, figurative-verbs): "Parse errors are surfaced as a logger warning so that a typo in config.toml doesn't silently degrade to "all defaults" — the user needs a signal that their settings aren't being honored." -> "Parse errors are logged as a warning so that a typo in config.toml does not produce "all defaults" without a message — the user needs a signal that their settings aren't being honored."
- [x] term-drift-23.11 src/dogcat/config.py:536 (Low, term-drift): """"Get the repo-local config.local.toml path when using .dogcatrc." -> """"Get the repo's config.local.toml path when using .dogcatrc."
- [x] term-drift-23.12 src/dogcat/config.py:543 (Low, term-drift): "Path to repo-local config.local.toml, or None if not in a .dogcatrc context." -> "Path to the repo's config.local.toml, or None if not in a .dogcatrc context."
- [x] term-drift-23.13 src/dogcat/config.py:555 (Low, term-drift): "When using .dogcatrc, a repo-local config.local.toml (in .dogcats/ next to" -> "When using .dogcatrc, the repo's config.local.toml (in .dogcats/ next to"
- [x] term-drift-23.14 src/dogcat/config.py:569 (Low, term-drift): "# Repo-local config takes highest precedence" -> "# The repo's local config takes highest precedence"
- [x] term-drift-23.15 src/dogcat/config.py:597 (Low, term-drift): "When using .dogcatrc, reads from the repo-local .dogcats/config.local.toml" -> "When using .dogcatrc, reads from the repo's .dogcats/config.local.toml"
- [x] figurative-verbs-656 src/dogcat/config.py:615 (Low, figurative-verbs): "Without this, a kill / power-loss / ENOSPC mid-write leaves a truncated config that ``_load_toml`` silently treats as ``{}`` — every configured setting (namespace, visible_namespaces, etc.) is lost without a signal." -> "Without this, a kill / power-loss / ENOSPC mid-write leaves a truncated config that ``_load_toml`` treats as ``{}``, logging only a parse warning — every configured setting (namespace, visible_namespaces, etc.) is lost."
- [x] term-drift-22.20 src/dogcat/config.py:620 (Low, term-drift): "Also used by :mod:`dogcat.global_config` for the user-global file." -> "Also used by :mod:`dogcat.global_config` for the global config file."
- [x] figurative-verbs-657 src/dogcat/config.py:642 (Low, figurative-verbs): "Drop the memo here rather than in save_config / save_local_config: this is the single choke point every config write passes through, and a rewrite landing inside one mtime tick would otherwise leave the caller reading its own pre-write value (dogcat-2s9r)." -> "Drop the memo here rather than in save_config / save_local_config: this is the one function every config write calls, and a rewrite made within one mtime tick would otherwise leave the caller reading its own pre-write value (dogcat-2s9r)."
- [x] term-drift-23.16 src/dogcat/config.py:656 (Low, term-drift): "When using .dogcatrc, saves to the repo-local .dogcats/config.local.toml" -> "When using .dogcatrc, saves to the repo's .dogcats/config.local.toml"
- [x] figurative-verbs-658 src/dogcat/config.py:691 (Low, figurative-verbs): "This one climbs to the filesystem root, applies no cross-user refusal, and swallows a malformed ``.dogcatrc`` instead of exiting." -> "This one walks up to the filesystem root, applies no cross-user refusal, and skips a malformed ``.dogcatrc`` without a message instead of exiting."
- [x] figurative-verbs-659 src/dogcat/config.py:693 (Low, figurative-verbs): "A planted ``/tmp/.dogcatrc`` can therefore steer resolution here where it could not there." -> "A planted ``/tmp/.dogcatrc`` can therefore change which store this walk resolves, which it cannot do in the other two."
- [x] figurative-verbs-660 src/dogcat/config.py:694 (Low, figurative-verbs): "Why the guards were left off is not recorded — treat the gap as unexplained rather than as a reviewed exemption, and prefer the hardened walk-ups when a caller can reach them." -> "Why the guards were left off is not recorded — treat the gap as unexplained rather than as a reviewed exemption, and prefer the hardened walk-ups when a caller can import them."
- [x] term-drift-6.1 src/dogcat/config.py:735 (Low, term-drift): """"Get the issue prefix from config or return default." -> """"Get the namespace from config or return the default."
- [x] term-drift-22.21 src/dogcat/config.py:738 (Low, term-drift): "1. When storage was resolved via the global fallback: slug of the" -> "1. When the global default store is used: slug of the"
- [x] term-drift-6.2 src/dogcat/config.py:742 (Low, term-drift): "2. Namespace from local/shared config.toml in the storage dir" -> "2. Namespace from local/shared config.toml in the store"
- [x] term-drift-6.3 src/dogcat/config.py:743 (Low, term-drift): "3. Auto-detect from existing issues (most common prefix)" -> "3. Auto-detect from existing issues (most common namespace)"
- [x] term-drift-6.4 src/dogcat/config.py:745 (Low, term-drift): "5. Default prefix ("dc")" -> "5. Default namespace ("dc")"
- [x] term-drift-6.5 src/dogcat/config.py:751 (Low, term-drift): "Issue prefix string" -> "The namespace"
- [x] figurative-verbs-661 src/dogcat/config.py:761 (Low, figurative-verbs): "When the store was reached via the global fallback, prefer the project-root-derived namespace over the shared store's primary prefix." -> "When the global default store is used, prefer the project-root-derived namespace over the shared store's primary namespace."
- [x] term-drift-6.6 src/dogcat/config.py:803 (Low, term-drift): """"Detect prefix from existing issues in storage." -> """"Detect the namespace from the issues in the store."
- [x] term-drift-6.7 src/dogcat/config.py:815 (Low, term-drift): "Most common prefix, or None if no issues exist" -> "Most common namespace, or None if no issues exist"
- [x] term-drift-6.8 src/dogcat/config.py:829 (Low, term-drift): """"Count id prefixes across issues.jsonl and return the most common."""" -> """"Count namespaces across issues.jsonl and return the most common.""""
- [x] term-drift-6.9 src/dogcat/config.py:855 (Low, term-drift): "# Return most common prefix" -> "# Return most common namespace"
- [x] term-drift-6.10 src/dogcat/config.py:863 (Low, term-drift): """"Detect prefix from directory name." -> """"Detect the namespace from the directory name."
- [x] term-drift-6.11 src/dogcat/config.py:869 (Low, term-drift): "Directory name as prefix, or None" -> "Directory name as namespace, or None"
- [x] term-drift-22.22 src/dogcat/config.py:878 (Low, term-drift): "# Same slug policy as the global-fallback namespace derivation, so" -> "# Same slug policy as the namespace derivation for the global default store, so"
- [x] term-drift-22.23 src/dogcat/config.py:935 (Low, term-drift): "# If we resolved via the global fallback, layer global" -> "# If the global default store is used, layer global"
- [x] term-drift-5.13 src/dogcat/config.py:947 (Low, term-drift): "# In .dogcatrc context (shared database), default to primary namespace" -> "# In .dogcatrc context (shared store), default to primary namespace"
- [x] term-drift-7.16 src/dogcat/constants.py:28 (Low, term-drift): "# Maximum number of preview subtasks shown under deferred parents in list view" -> "# Maximum number of preview child issues shown under deferred parents in list view"
- [x] term-drift-7.904 src/dogcat/constants.py:29 (Low, term-drift): "`MAX_PREVIEW_SUBTASKS = 3`" -> "`MAX_PREVIEW_CHILDREN = 3`"
- [x] figurative-verbs-662 src/dogcat/constants.py:155 (Low, figurative-verbs): "Narrower than ``Status(value)``: the enum also carries ``tombstone`` and ``unknown``, and neither may be reached from ``--status``." -> "Narrower than ``Status(value)``: the enum also has ``tombstone`` and ``unknown``, and neither may be set from ``--status``."
- [x] term-drift-22.24 src/dogcat/constants.py:188 (Low, term-drift): "# User-global config: $XDG_CONFIG_HOME/dogcat/config.toml" -> "# Global config: $XDG_CONFIG_HOME/dogcat/config.toml"
- [x] figurative-verbs-663 src/dogcat/constants.py:197 (Low, figurative-verbs): "The driver's name as it appears on the right of a .gitattributes entry and in `git check-attr merge` output — the same "dcat-jsonl" that sits in the middle of the two git config keys above." -> "The driver's name as it appears on the right of a .gitattributes entry and in `git check-attr merge` output — the same "dcat-jsonl" that is in the middle of the two git config keys above."
- [x] figurative-verbs-664 src/dogcat/constants.py:213 (Low, figurative-verbs): "Paths `dcat git check` hands to `git check-attr merge`." -> "Paths `dcat git check` passes to `git check-attr merge`."
- [x] figurative-verbs-665 src/dogcat/constants.py:214 (Low, figurative-verbs): "The archive probe is the whole point of the pair: it is what a narrow pre-widening entry misses, and asking git beats reading the file because it also accepts an equivalent pattern the user wrote by hand (dogcat-3lnu)." -> "The archive probe is the whole point of the pair: it is what a narrow pre-widening entry misses, and asking git is preferred over reading the file because it also accepts an equivalent pattern the user wrote by hand (dogcat-3lnu)."
- [x] term-drift-41.8 src/dogcat/constants.py:267 (Low, term-drift): "# Statuses where a dependency-blocked issue keeps its natural status glyph" -> "# Statuses where a dependency-blocked issue keeps its natural status symbol"
- [x] figurative-verbs-666 src/dogcat/constants.py:309 (Low, figurative-verbs): "The hardcoded fallback covers the conventional defaults; the `_is_default_branch` reader also unions in the user's ``init.defaultBranch`` git config, so projects on `develop`/`trunk`/etc. don't silently lose auto-compaction." -> "The hardcoded fallback covers the conventional defaults; the `_is_default_branch` reader also unions in the user's ``init.defaultBranch`` git config, so projects on `develop`/`trunk`/etc. do not lose auto-compaction without a message."
- [x] term-drift-43.2 src/dogcat/constants.py:339 (Low, term-drift): "Whitelist: ASCII letters, digits, underscore, hyphen, 1-64 chars. The" -> "Allowed: ASCII letters, digits, underscore, hyphen, 1-64 chars. The"
- [x] figurative-verbs-667 src/dogcat/constants.py:359 (Low, figurative-verbs): "The hook command and its surrounding settings.json shape live here so the doctor's install + upgrade paths and any future ``dcat hook ...`` command all read from one place." -> "The hook command and its surrounding settings.json shape are defined here so the doctor's install + upgrade paths and any future ``dcat hook ...`` command all read from one place."
- [x] term-drift-6.12 src/dogcat/demo.py:75 (Low, term-drift): "dogcats_dir: Path to .dogcats directory (used to derive issue prefix)" -> "dogcats_dir: Path to .dogcats directory (used to derive the namespace)"
- [x] figurative-verbs-131 src/dogcat/demo.py:367 (Medium, figurative-verbs): "- Production deployments gated by approval" -> "- Production deployments require approval"
- [x] term-drift-7.17 src/dogcat/demo.py:591 (Low, term-drift): "# Subtasks for story" -> "# Child issues for story"
- [x] field-terms-147 src/dogcat/demo.py:706 (Low, field-terms): "Connection grows unbounded after 24h of operation." -> "Memory used by the connection grows without limit after 24h of operation."
- [x] figurative-verbs-132 src/dogcat/demo.py:955 (Medium, figurative-verbs): "Platform modernization needs to land first." -> "Platform modernization needs to be finished first."
- [x] figurative-verbs-668 src/dogcat/deps.py:16 (Low, figurative-verbs): "A blocker holds up its dependents only while it is actively unfinished: open, in_progress, or blocked." -> "A blocker blocks its dependents only while its status is open, in_progress, or blocked."
- [x] figurative-verbs-669 src/dogcat/deps.py:17 (Low, figurative-verbs): "in_review, deferred, draft, closed and tombstone are intentionally excluded — a blocker in review or deferred must not stall dependents, a draft is not a committed blocker yet, and closed/tombstone are already done." -> "in_review, deferred, draft, closed and tombstone are intentionally excluded — a blocker in review or deferred must not block dependents, a draft is not a committed blocker yet, and closed/tombstone are already done."
- [x] term-drift-3.7 src/dogcat/deps.py:47 (Low, term-drift): """"Get issues ready to work (no blocking dependencies)." -> """"Get issues ready to work (not blocked by a dependency)."
- [x] field-terms-112 src/dogcat/deps.py:72 (Low, field-terms): "A parent loop (hand edit, merge, older store) would otherwise spin forever; stop when the walk comes back to an id it has passed." -> "A parent cycle (hand edit, merge, older store) would otherwise make this run forever; stop when the walk comes back to an id it has passed."
- [x] field-terms-113 src/dogcat/deps.py:96 (Low, field-terms): "On a parent loop every issue is both above and below the others, so none of them counts as under a deferred one: an open issue sharing a loop with a deferred issue stays ready." -> "In a parent cycle every issue is both ancestor and descendant of the others, so none of them counts as a descendant of a deferred one: an open issue in the same cycle as a deferred issue stays ready."
- [x] field-terms-114 src/dogcat/deps.py:99 (Low, field-terms, figurative-verbs): "An issue hanging off the loop is properly below it and is still held back." -> "An issue that is a descendant of the cycle but not in it is still left out of the ready list."
- [x] term-drift-13.908 src/dogcat/deps.py:101 (Low, term-drift): "`looped = parent_cycle_ids(issues_by_id.values())`" -> "`in_cycle = parent_cycle_ids(issues_by_id.values())`"
- [x] term-drift-3.8 src/dogcat/deps.py:128 (Low, term-drift): """"Get all blocked issues with their blockers." -> """"Get every issue blocked by a dependency, with its blockers."
- [x] term-drift-13.4 src/dogcat/deps.py:166 (Low, term-drift): """"Detect circular dependencies using iterative DFS." -> """"Detect dependency cycles using iterative DFS."
- [x] term-drift-13.5 src/dogcat/deps.py:253 (Low, term-drift): """"Check if adding a dependency would create a circular dependency." -> """"Check if adding a dependency would create a dependency cycle."
- [x] figurative-verbs-671 src/dogcat/deps.py:268 (Low, figurative-verbs): "Walking 10000+ deep chains used to blow Python's recursion limit." -> "Walking 10000+ deep chains used to exceed Python's recursion limit."
- [x] figurative-verbs-672 src/dogcat/event_log.py:65 (Low, figurative-verbs): "EventLog.read skips a line carrying neither without parsing it, which is how issue/dependency/link lines — most of a mature issues.jsonl — stay off the orjson path." -> "EventLog.read skips a line containing neither without parsing it, which is how issue/dependency/link lines — most of a mature issues.jsonl — are not parsed by orjson."
- [x] term-drift-9.7 src/dogcat/event_log.py:150 (Low, term-drift): "fsynced, or concatenate onto a corrupt tail as one unparseable line." -> "fsynced, or concatenate onto a malformed last line as one malformed line."
- [x] figurative-verbs-673 src/dogcat/event_log.py:168 (Low, figurative-verbs): "Used by callers that want to bundle the event record with another record into a single locked append, halving lock acquisitions and fsyncs for each mutation." -> "Used by callers that need to bundle the event record with another record into a single locked append, halving lock acquisitions and fsyncs for each mutation."
- [x] figurative-verbs-674 src/dogcat/event_log.py:216 (Low, figurative-verbs): "Both sides go through orjson, so the escaping matches byte for byte and a canonical line without the needle cannot carry this ID." -> "Both sides go through orjson, so the escaping matches byte for byte and a canonical line without the needle cannot contain this ID."
- [x] figurative-verbs-675 src/dogcat/event_log.py:218 (Low, figurative-verbs): "A hit is not proof — the same bytes can sit inside an escaped title or change value — so the parse pass re-checks issue_id." -> "A hit is not proof — the same bytes can be inside an escaped title or change value — so the parse pass re-checks issue_id."
- [x] term-drift-9.8 src/dogcat/event_log.py:242 (Low, term-drift): "# corrupt line must not crash ``dcat history`` /" -> "# malformed line must not crash ``dcat history`` /"
- [x] term-drift-27.7 src/dogcat/event_log.py:275 (Low, term-drift): """"Create an advisory file lock context manager."""" -> """"Create an advisory lock context manager.""""
- [x] figurative-verbs-676 src/dogcat/git.py:31 (Low, figurative-verbs): "Without a timeout, a stalled NFS ``$HOME``, a dead credential helper, or a broken LFS smudge wedges every dcat invocation indefinitely." -> "Without a timeout, a stalled NFS ``$HOME``, a hung credential helper, or a broken LFS smudge blocks every dcat invocation indefinitely."
- [x] copula-dressing-10 src/dogcat/git.py:67 (Low, copula-dressing): "argv is a fixed list (never a shell string), and resolving "git" off PATH is the point — dcat must use whichever git the user's environment provides, not one pinned at install time." -> "argv is a fixed list (never a shell string), and resolving "git" off PATH is the point — dcat must use the git that is first on the user's PATH, not one pinned at install time."
- [x] figurative-verbs-677 src/dogcat/git.py:181 (Low, figurative-verbs): "A path need not exist: ``git check-attr`` applies the .gitattributes rules to any name, which is what lets a caller probe a directory holding no files yet." -> "A path need not exist: ``git check-attr`` applies the .gitattributes rules to any name, which is what lets a caller probe a directory containing no files yet."
- [x] term-drift-16.3 src/dogcat/git.py:277 (Low, term-drift): """"Return the merge base SHA of two commits, or None on failure."""" -> """"Return the SHA of the common ancestor of two commits, or None on failure.""""
- [x] term-drift-22.25 src/dogcat/global_config.py:1 (Low, term-drift): """"User-global dogcat config at $XDG_CONFIG_HOME/dogcat/config.toml." -> """"Global dogcat config at $XDG_CONFIG_HOME/dogcat/config.toml."
- [x] copula-dressing-11 src/dogcat/global_config.py:3 (Low, copula-dressing): "When present, it provides a fallback `.dogcats` directory and an auto-namespace policy for repos that have no local .dogcats/, no walk-up .dogcatrc, and no other configuration." -> "When it sets `default_storage`, that path is the global default store for repos that have no local .dogcats/, no walk-up .dogcatrc, and no other configuration, and the namespace in those repos is derived from the project root name."
- [x] term-drift-31.6 src/dogcat/global_config.py:7 (Low, term-drift): "Without this file dogcat behaves exactly as before." -> "Without this file dcat behaves exactly as before."
- [x] term-drift-22.26 src/dogcat/global_config.py:40 (Low, term-drift): """"Parsed user-global config. All fields are optional."""" -> """"Parsed global config. All fields are optional.""""
- [x] term-drift-11.7 src/dogcat/global_config.py:44 (Low, term-drift): "# Shell command that vets records before they are written; see" -> "# Shell command that validates records before they are written; see"
- [x] term-drift-22.27 src/dogcat/global_config.py:50 (Low, term-drift): """"Return the path to the user-global config file." -> """"Return the path to the global config file."
- [x] figurative-verbs-678 src/dogcat/global_config.py:68 (Low, figurative-verbs): "Parse errors are logged rather than raised, matching :func:`dogcat.config._load_toml`; ``dcat doctor`` surfaces them via :func:`dogcat.config.check_toml_parseable`." -> "Parse errors are logged rather than raised, matching :func:`dogcat.config._load_toml`; ``dcat doctor`` reports them via :func:`dogcat.config.check_toml_parseable`."
- [x] figurative-verbs-679 src/dogcat/global_config.py:84 (Low, figurative-verbs): "Read the hook without silently disabling it on configuration errors." -> "Read the hook; raise ``ValueError`` on a configuration error instead of disabling the hook."
- [x] term-drift-22.28 src/dogcat/global_config.py:107 (Low, term-drift): """"Load the user-global config. Returns defaults if missing or malformed."""" -> """"Load the global config. Returns defaults if missing or malformed.""""
- [x] figurative-verbs-680 src/dogcat/global_config.py:156 (Low, figurative-verbs): "Namespace derivation and default filtering behave differently when the storage directory was reached via the global fallback (no local .dogcats, no .dogcatrc)." -> "Namespace derivation and default filtering behave differently when the global default store is used (no local .dogcats, no .dogcatrc)."
- [x] term-drift-22.29 src/dogcat/global_config.py:168 (Low, term-drift): """"Namespace slug for global-fallback mode." -> """"Namespace slug for the global default store."
- [x] figurative-verbs-681 src/dogcat/global_config.py:170 (Low, figurative-verbs): "Derived from the git worktree root name when cwd is inside a repo — running dcat from myrepo/src/ must yield 'myrepo', never 'src', or generic folder names (src, tests, lib) become magnet namespaces collecting issues across unrelated repos." -> "Derived from the git worktree root name when cwd is inside a repo — running dcat from myrepo/src/ must yield 'myrepo', never 'src', or generic folder names (src, tests, lib) become the namespace for issues from unrelated repos."
- [x] figurative-verbs-682 src/dogcat/global_config.py:186 (Low, figurative-verbs): "Records that resolution went through the global fallback (see :func:`was_resolved_via_global`) and prints a one-time stderr notice so issue writes never land in the shared store silently." -> "Records that the global default store is used (see :func:`was_resolved_via_global`) and prints a one-time stderr notice so issues are never written to the shared store without a message."
- [x] term-drift-22.30 src/dogcat/global_config.py:214 (Low, term-drift): """"Return True if ``dogcats_dir`` was resolved via the global fallback."""" -> """"Return True if ``dogcats_dir`` is the global default store found by the fallback lookup.""""
- [x] term-drift-22.31 src/dogcat/global_config.py:224 (Low, term-drift): """"Forget any recorded global-fallback resolution." -> """"Forget any recorded use of the global default store."
- [x] figurative-verbs-683 src/dogcat/global_config.py:226 (Low, figurative-verbs): "Lives here rather than in a conftest fixture because it resets this module's process-global ``_global_fallback_path``; called from tests/conftest.py between tests so resolution state never leaks across them." -> "It is here rather than in a conftest fixture because it resets this module's process-global ``_global_fallback_path``; called from tests/conftest.py between tests so one test's resolution state is never used in the next."
- [x] term-drift-5.14 src/dogcat/idgen.py:12 (Low, term-drift): "reports the live figures for a real database." -> "reports the live figures for a real store."
- [x] term-drift-5.15 src/dogcat/idgen.py:32 (Low, term-drift): "Progressive scaling prevents collision likelihood as the database grows:" -> "Progressive scaling prevents collision likelihood as the store grows:"
- [x] term-drift-5.16 src/dogcat/idgen.py:42 (Low, term-drift): "issue_count: Current number of issues in the database." -> "issue_count: Current number of issues in the store."
- [x] term-drift-5.17 src/dogcat/idgen.py:73 (Low, term-drift): "issue_count: Number of IDs already in the database." -> "issue_count: Number of IDs already in the store."
- [x] term-drift-5.18 src/dogcat/idgen.py:87 (Low, term-drift): "Approximates the chance that during the lifetime of a database with" -> "Approximates the chance that during the lifetime of a store with"
- [x] term-drift-5.19 src/dogcat/idgen.py:93 (Low, term-drift): "issue_count: Number of IDs already in the database." -> "issue_count: Number of IDs already in the store."
- [x] figurative-verbs-684 src/dogcat/idgen.py:197 (Low, figurative-verbs): "``n`` is one above the highest ``-cN`` suffix among the existing ids, not ``len(comments) + 1``: once an earlier comment is deleted the count drops and would reuse a number still held by a later comment (dogcat-1nx3)." -> "``n`` is one above the highest ``-cN`` suffix among the existing ids, not ``len(comments) + 1``: once an earlier comment is deleted the count drops and would reuse a number still used by a later comment (dogcat-1nx3)."
- [x] term-drift-5.20 src/dogcat/idgen.py:270 (Low, term-drift): "to proactively prevent collisions as the database grows." -> "to proactively prevent collisions as the store grows."
- [x] figurative-verbs-685 src/dogcat/idgen.py:283 (Low, figurative-verbs): "Not a pure function, despite hashing its inputs: every generator on this class registers the minted full id in ``self.existing_ids``, so two calls with the identical ``title`` and ``timestamp`` return *different* hashes." -> "Not a pure function, despite hashing its inputs: every generator on this class registers the generated full id in ``self.existing_ids``, so two calls with the identical ``title`` and ``timestamp`` return *different* hashes."
- [x] figurative-verbs-686 src/dogcat/issue_queries.py:5 (Low, figurative-verbs): "When one copy changed, the two surfaces could silently show different issue sets." -> "When one copy changed, the two surfaces could show different issue sets without an error."
- [x] names-and-keys-93 src/dogcat/issue_queries.py:25 (Low, names-and-keys:internal): "`def hide_terminal(issues: list[Issue]) -> list[Issue]:`" -> "`def exclude_closed_and_tombstoned(issues: list[Issue]) -> list[Issue]:`"
- [x] names-and-keys-94 src/dogcat/issue_queries.py:30 (Low, names-and-keys:internal): "`def hide_snoozed(`" -> "`def exclude_snoozed(`"
- [x] term-drift-13.6 src/dogcat/issue_queries.py:70 (Low, term-drift): """"Return every loop in a ``full_id -> parent full_id`` map." -> """"Return every cycle in a ``full_id -> parent full_id`` map."
- [x] term-drift-13.7 src/dogcat/issue_queries.py:74 (Low, term-drift): "one loop. Each loop is returned once, as the ids in the order the walk" -> "one cycle. Each cycle is returned once, as the ids in the order the walk"
- [x] term-drift-13.8 src/dogcat/issue_queries.py:75 (Low, term-drift): "met them. A parent missing from the map ends the walk; it is not a loop." -> "met them. A parent missing from the map ends the walk; it is not a cycle."
- [x] figurative-verbs-687 src/dogcat/issue_queries.py:77 (Low, figurative-verbs): "Nothing stops a loop from reaching the store: a merge of two branches whose parent changes are each valid, a hand edit of ``issues.jsonl``, or a store written before ``update`` refused them." -> "Nothing stops a cycle from being written to the store: a merge of two branches whose parent changes are each valid, a hand edit of ``issues.jsonl``, or a store written before ``update`` refused them."
- [x] field-terms-115 src/dogcat/issue_queries.py:104 (Low, field-terms, figurative-verbs): "Return the ids of issues that sit on a parent loop within ``issues``." -> "Return the ids of issues that are in a parent cycle within ``issues``."
- [x] field-terms-116 src/dogcat/issue_queries.py:118 (Low, field-terms): "An issue on a parent loop is rooted the same way: no walk from ``None`` would reach it otherwise, and following its parent link would never end." -> "An issue in a parent cycle is rooted the same way: no walk from ``None`` would reach it otherwise, and following its parent link would never end."
- [x] term-drift-13.909 src/dogcat/issue_queries.py:124 (Low, term-drift): "`looped = parent_cycle_ids(issues)`" -> "`in_cycle = parent_cycle_ids(issues)`"
- [x] term-drift-27.8 src/dogcat/locking.py:1 (Low, term-drift): """"Shared advisory file lock used across storage, inbox, and event log."""" -> """"Shared advisory lock used across storage, inbox, and event log.""""
- [x] figurative-verbs-689 src/dogcat/locking.py:16 (Low, figurative-verbs): "A stale dcat process holding the lock would otherwise block every future write forever; bounding the wait turns the silent hang into a clear error." -> "A stale dcat process holding the lock would otherwise block every future write forever; bounding the wait replaces a hang that prints nothing with a clear error."
- [x] figurative-verbs-690 src/dogcat/locking.py:31 (Low, figurative-verbs): "Without the isfinite guard, ``inf`` slipped past the ``> 0`` check and the stale-lock-holder remediation was silently disabled." -> "Without the isfinite guard, ``inf`` passed the ``> 0`` check and the wait for a stale lock holder never timed out."
- [x] field-terms-55 src/dogcat/locking.py:82 (High, field-terms): "Timed out after {timeout:.1f}s waiting for advisory lock at '{lock_path}'. Another dcat process may be holding it; investigate and remove the lock file if the holder is gone." -> "Timed out after {timeout:.1f}s waiting for the advisory lock at '{lock_path}'. Another process, usually dcat, holds it: wait for it to finish, or stop it. Do not remove the lock file."
- [x] term-drift-30.14 src/dogcat/merge_driver.py:12 (Low, term-drift): "The merger is a state-based three-way merge per record kind. It is" -> "The merger is a state-based three-way merge per record type. It is"
- [x] field-terms-11 src/dogcat/merge_driver.py:19 (Low, field-terms): "**Issues** (LWW by status finality, then ``updated_at``)" -> "**Issues** (higher status rank, then last-writer-wins (LWW) by ``updated_at``)"
- [x] figurative-verbs-691 src/dogcat/merge_driver.py:22 (Low, figurative-verbs): "A more final status wins over ``updated_at`` so a concurrent edit that left the issue active on one branch cannot silently revert a ``closed`` or ``tombstone`` from the other." -> "The record with the higher status rank is kept whatever its ``updated_at``, so a concurrent edit that left the issue active on one branch cannot revert a ``closed`` or ``tombstone`` from the other."
- [x] figurative-verbs-692 src/dogcat/merge_driver.py:27 (Low, figurative-verbs): "- *Deterministic and order-independent*: within a status rank the later ``updated_at`` wins." -> "- *Deterministic and order-independent*: within a status rank the record with the later ``updated_at`` is kept."
- [x] figurative-verbs-693 src/dogcat/merge_driver.py:28 (Low, figurative-verbs): "On an exact tie the winner is decided by a canonical serialization of the two records, not by which side was iterated first — so ``merge(base, ours, theirs)`` and ``merge(base, theirs, ours)`` agree." -> "On an exact tie the record to keep is decided by a canonical serialization of the two records, not by which side was iterated first — so ``merge(base, ours, theirs)`` and ``merge(base, theirs, ours)`` agree."
- [x] term-drift-15.1 src/dogcat/merge_driver.py:35 (Low, term-drift): "- *Monotonic within a rank*: among edits at the same finality a later" -> "- *Monotonic within a rank*: among edits at the same status rank a later"
- [x] figurative-verbs-694 src/dogcat/merge_driver.py:37 (Low, figurative-verbs): "Across ranks a more final status always wins, regardless of ``updated_at``." -> "Across ranks the record with the higher status rank is always kept, regardless of ``updated_at``."
- [x] figurative-verbs-695 src/dogcat/merge_driver.py:67 (Low, figurative-verbs): "- *A delete on either side wins over a no-op on the other side*." -> "- *A delete on either side is kept when the other side did not change the record*."
- [x] figurative-verbs-696 src/dogcat/merge_driver.py:67 (Low, figurative-verbs): "A re-add by the other side wins over a delete (because the re-add is observed as "present in that side, not in base")." -> "A re-add by the other side is kept over a delete (because the re-add is observed as "present in that side, not in base")."
- [x] copula-dressing-12 src/dogcat/merge_driver.py:69 (Low, copula-dressing): "This matches a 2P-Set-like semantic but without explicit tombstones — the base set acts as the boundary between "present, then removed" and "added by one side"." -> "This matches a 2P-Set-like semantic but without explicit tombstones — the base set is the boundary between "present, then removed" and "added by one side"."
- [x] term-drift-30.15 src/dogcat/merge_driver.py:85 (Low, term-drift): "**Unknown kinds** (union, deduplicated by exact content)" -> "**Unknown record types** (union, deduplicated by exact content)"
- [x] term-drift-30.16 src/dogcat/merge_driver.py:88 (Low, term-drift): "``_KNOWN_RECORD_TYPES`` — most plausibly a kind written by a newer dcat" -> "``_KNOWN_RECORD_TYPES`` — most plausibly a record type written by a newer dcat"
- [x] term-drift-30.17 src/dogcat/merge_driver.py:91 (Low, term-drift): "serialization, since an unknown kind has no identity fields this module" -> "serialization, since an unknown record type has no identity fields this module"
- [x] term-drift-30.18 src/dogcat/merge_driver.py:98 (Low, term-drift): "an edit of a kind it does not understand from a delete of it, and" -> "an edit of a record type it does not understand from a delete of it, and"
- [x] figurative-verbs-697 src/dogcat/merge_driver.py:102 (Low, figurative-verbs): "The tool that owns the kind has to reconcile them." -> "The tool that defines the record type has to reconcile them."
- [x] term-drift-30.19 src/dogcat/merge_driver.py:105 (Low, term-drift): "**Invariants that hold across all kinds**" -> "**Invariants that hold across all record types**"
- [x] figurative-verbs-698 src/dogcat/merge_driver.py:109 (Low, figurative-verbs): "- *Deletes win against silence*: a delete (issue tombstone, ``op=remove`` for deps/links, status finality bump for proposals) is preserved even if the other side made no observation." -> "- *A delete is kept when the other side did not change the record*: a delete (issue tombstone, ``op=remove`` for deps/links, status rank increase for proposals) is preserved even if the other side has no record of a change."
- [x] term-drift-14.5 src/dogcat/merge_driver.py:112 (Low, term-drift): "- *Last-line-wins is bounded by base*: for deps/links, "last write wins" only applies among records *both* sides observed; truly" -> "- *The order of lines matters only within base*: for deps/links, the last record for a key is used only among records *both* sides observed; truly"
- [x] figurative-verbs-699 src/dogcat/merge_driver.py:121 (Low, figurative-verbs): "Per-field merging is out of scope (it would need per-field timestamps or event-log-derived state); ``dcat doctor --post-merge`` surfaces the dropped edit so the loss is visible." -> "Per-field merging is out of scope (it would need per-field timestamps or event-log-derived state); ``dcat doctor --post-merge`` reports the dropped edit."
- [x] figurative-verbs-700 src/dogcat/merge_driver.py:126 (Low, figurative-verbs): "``dcat git merge-driver`` is handed a real base file by git." -> "``dcat git merge-driver`` receives a real base file from git."
- [x] figurative-verbs-701 src/dogcat/merge_driver.py:132 (Low, figurative-verbs): "That command reports the case per file rather than resolving it silently (dogcat-5cvm)." -> "That command reports the case per file rather than resolving it without a message (dogcat-5cvm)."
- [x] field-terms-117 src/dogcat/merge_driver.py:135 (Low, field-terms): "- *A merge can close a parent loop.*" -> "- *A merge can create a parent cycle.*"
- [x] field-terms-118 src/dogcat/merge_driver.py:142 (Low, field-terms): "Both callers name each loop the merge itself produced — one neither side held before it — together with the ``dcat update <id> --parent ""`` that breaks it (``find_new_parent_loops``)." -> "Both callers name each cycle the merge itself produced — one that was on neither side before it — together with the ``dcat update <id> --parent ""`` that breaks it (``find_new_parent_loops``)."
- [x] field-terms-119 src/dogcat/merge_driver.py:145 (Low, field-terms, figurative-verbs): "A loop one side already carried is not repeated at every merge: readers stop on a loop, and ``dcat doctor`` reports every one of them (dogcat-3v2f)." -> "A cycle that was already on one side is not reported at every merge: readers stop on a cycle, and ``dcat doctor`` reports every one of them (dogcat-3v2f)."
- [x] figurative-verbs-703 src/dogcat/merge_driver.py:161 (Low, figurative-verbs): "Here, two records for one id with equal ``updated_at`` resolve on canonical serialization; ``JSONLStorage._load`` resolves two lines for one issue id by file position, so the last line wins whatever it contains." -> "Here, two records for one id with equal ``updated_at`` resolve on canonical serialization; ``JSONLStorage._load`` resolves two lines for one issue id by file position, so the last line is kept whatever it contains."
- [x] figurative-verbs-704 src/dogcat/merge_driver.py:164 (Low, figurative-verbs): "A store holding such a pair would have ``dcat show`` and this merger name different winners." -> "With a store that contains such a pair, ``dcat show`` and this merger would each keep a different record."
- [x] figurative-verbs-705 src/dogcat/merge_driver.py:218 (Low, figurative-verbs): "``([], [], [])`` when ``raw`` carries no ``<<<<<<<`` marker at all — indistinguishable from a genuinely conflicted but empty file, and ``git_rebase`` relies on exactly that conflation in its ``if not ours and not theirs: continue`` guard." -> "``([], [], [])`` when ``raw`` contains no ``<<<<<<<`` marker at all — indistinguishable from a genuinely conflicted but empty file, and ``git_rebase`` relies on exactly that conflation in its ``if not ours and not theirs: continue`` guard."
- [x] figurative-verbs-706 src/dogcat/merge_driver.py:295 (Low, figurative-verbs): "Logs warnings for malformed lines and git conflict markers so that silent data loss during merges is visible in ``git merge`` output." -> "Logs warnings for malformed lines and git conflict markers so that a line lost during a merge is reported in the ``git merge`` output."
- [x] figurative-verbs-707 src/dogcat/merge_driver.py:329 (Low, figurative-verbs): "Returns an empty list for a path that does not exist — the merge driver is handed a base file that git leaves absent for an add/add conflict." -> "Returns an empty list for a path that does not exist — the merge driver receives the path of a base file that git leaves absent for an add/add conflict."
- [x] figurative-verbs-708 src/dogcat/merge_driver.py:350 (Low, figurative-verbs): "Returns ``_MIN_AWARE`` for unparseable / empty strings so older or legacy records always lose any tie-break against a parseable peer." -> "Returns ``_MIN_AWARE`` for unparseable / empty strings so older or legacy records are never kept in a tie-break against a parseable peer."
- [x] term-drift-15.2 src/dogcat/merge_driver.py:389 (Low, term-drift): "# Issue statuses ordered by finality. tombstone is final because a deletion" -> "# Issue statuses ordered by status rank. tombstone is final because a deletion"
- [x] figurative-verbs-709 src/dogcat/merge_driver.py:390 (Low, figurative-verbs): "closed is "final-ish" — branches can still reopen, but a concurrent edit that left the issue OPEN should not silently overwrite a CLOSED record from the other side." -> "closed is "final-ish" — branches can still reopen, but a concurrent edit that left the issue OPEN should not overwrite a CLOSED record from the other side."
- [x] term-drift-30.20 src/dogcat/merge_driver.py:450 (Low, term-drift): """"Split records into one list per :func:`classify_record` kind." -> """"Split records into one list per :func:`classify_record` record type."
- [x] figurative-verbs-710 src/dogcat/merge_driver.py:457 (Low, figurative-verbs): "A kind outside :data:`_MERGE_KINDS` gets a bucket nothing reads, so a record type added to ``_KNOWN_RECORD_TYPES`` without a merger here is dropped from the merged output exactly as it was before — a ``KeyError`` would turn that silent gap into a failed merge." -> "A record type outside :data:`_MERGE_KINDS` gets a bucket nothing reads, so a record type added to ``_KNOWN_RECORD_TYPES`` without a merger here is dropped from the merged output exactly as it was before — a ``KeyError`` would turn that unlogged gap into a failed merge."
- [x] term-drift-30.21 src/dogcat/merge_driver.py:477 (Low, term-drift): """"Replay add/remove records of one kind to get effective state." -> """"Replay add/remove records of one record type to get effective state."
- [x] term-drift-30.22 src/dogcat/merge_driver.py:480 (Low, term-drift): "is already of the caller's kind." -> "is already of the caller's record type."
- [x] copula-dressing-13 src/dogcat/merge_driver.py:499 (Low, copula-dressing): "``full_id`` cannot serve as the key: on an exact tie it is equal on both sides by construction." -> "``full_id`` cannot be the key: on an exact tie it is equal on both sides by construction."
- [x] figurative-verbs-711 src/dogcat/merge_driver.py:508 (Low, figurative-verbs): "That is sound only while every record stays alive for the whole call — the caller's three lists and the buckets built from them hold every one, so no id is freed and reused mid-merge." -> "That is sound only while every record stays alive for the whole call — the caller's three lists and the buckets built from them contain every one, so no id is freed and reused mid-merge."
- [x] figurative-verbs-712 src/dogcat/merge_driver.py:511 (Low, figurative-verbs): "Do not hold an instance past the call that made it." -> "Do not keep an instance past the call that made it."
- [x] term-drift-15.3 src/dogcat/merge_driver.py:533 (Low, term-drift): """"Merge issues by status finality, then ``updated_at``." -> """"Merge issues by status rank, then ``updated_at``."
- [x] term-drift-15.4 src/dogcat/merge_driver.py:535 (Low, term-drift): "Ranks come from :data:`_ISSUE_STATUS_RANK`; the module docstring has the finality argument. ``records`` is the ours bucket followed by the theirs" -> "Ranks come from :data:`_ISSUE_STATUS_RANK`; the module docstring explains the order. ``records`` is the ours bucket followed by the theirs"
- [x] figurative-verbs-713 src/dogcat/merge_driver.py:536 (Low, figurative-verbs): "``records`` is the ours bucket followed by the theirs bucket, so the winner of an exact tie is still decided by ``tie_break`` rather than by arrival order." -> "``records`` is the ours bucket followed by the theirs bucket, so the record kept on an exact tie is still decided by ``tie_break`` rather than by arrival order."
- [x] figurative-verbs-714 src/dogcat/merge_driver.py:540 (Low, figurative-verbs): "``held`` carries the rank and the parsed ``updated_at`` of the record currently winning each id, so a contended id parses each timestamp once instead of once per challenger." -> "``held`` contains the rank and the parsed ``updated_at`` of the record currently kept for each id, so a contended id parses each timestamp once instead of once per challenger."
- [x] names-and-keys-87 src/dogcat/merge_driver.py:545 (Low, names-and-keys:internal): "`held: dict[str, tuple[int, datetime]] = {}`" -> "`best_so_far: dict[str, tuple[int, datetime]] = {}`"
- [x] figurative-verbs-715 src/dogcat/merge_driver.py:548 (Low, figurative-verbs): "The 1 is the rank of "open" here: an unrecognised status — a Status.UNKNOWN sentinel from a newer dcat — merges as active, so it never overrides a close or tombstone and never loses to a draft." -> "The 1 is the rank of "open" here: an unrecognised status — a Status.UNKNOWN sentinel from a newer dcat — merges as active, so it never overrides a close or tombstone and is never replaced by a draft."
- [x] term-drift-30.23 src/dogcat/merge_driver.py:631 (Low, term-drift): """"Union records of unrecognised kinds, deduplicated by exact content." -> """"Union records of unrecognised record types, deduplicated by exact content."
- [x] copula-dressing-14 src/dogcat/merge_driver.py:638 (Low, copula-dressing): "Identity is the canonical serialization: an unknown kind exposes no identity fields this module can key on, so byte-equal records are one record and everything else is two." -> "Identity is the canonical serialization: an unknown record type has no identity fields this module can key on, so byte-equal records are one record and everything else is two."
- [x] figurative-verbs-716 src/dogcat/merge_driver.py:664 (Low, figurative-verbs): "Replays each side to its effective state, then for each key in the union: a deletion by one side wins over a no-op on the other; an add not in base is kept; an add by both sides collapses to the record that ranks higher under :func:`_tie_break_key`, so the surviving audit metadata does not depend on which side was labeled theirs." -> "Replays each side to its effective state, then for each key in the union: a deletion by one side is kept when the other side did not change the record; an add not in base is kept; an add by both sides collapses to the record that ranks higher under :func:`_tie_break_key`, so the surviving audit metadata does not depend on which side was labeled theirs."
- [x] term-drift-13.901 src/dogcat/merge_driver.py:698 (Low, term-drift): "`def find_parent_loops(records: Iterable[dict[str, Any]]) -> list[list[str]]:`" -> "`def find_parent_cycles_in_records(records: Iterable[dict[str, Any]]) -> list[list[str]]:`"
- [x] field-terms-120 src/dogcat/merge_driver.py:699 (Low, field-terms): "Return each parent loop among the issue records in ``records``." -> "Return each parent cycle among the issue records in ``records``."
- [x] figurative-verbs-717 src/dogcat/merge_driver.py:701 (Low, figurative-verbs): "A side is an append-only log that can hold several records for one id; the last one in the list decides its parent, as file position does when the store loads." -> "A side is an append-only log that can contain several records for one id; the last one in the list decides its parent, as file position does when the store loads."
- [x] field-terms-121 src/dogcat/merge_driver.py:709 (Low, field-terms): "Each loop comes back once, as full ids in walk order: every id's parent is the id after it, and the last one's parent is the first." -> "Each cycle is returned once, as full ids in walk order: every id's parent is the id after it, and the last one's parent is the first."
- [x] term-drift-30.24 src/dogcat/merge_driver.py:714 (Low, term-drift): "# Records that name another kind are skipped before classify_record," -> "# Records that name another record type are skipped before classify_record,"
- [x] term-drift-30.25 src/dogcat/merge_driver.py:715 (Low, term-drift): "# which would log its unknown-kind warning a second time for them." -> "# which would log its unknown-record-type warning a second time for them."
- [x] term-drift-13.904 src/dogcat/merge_driver.py:725 (Low, term-drift): "`def _loop_edges(cycle: list[str]) -> frozenset[tuple[str, str]]:`" -> "`def _cycle_links(cycle: list[str]) -> frozenset[tuple[str, str]]:`"
- [x] field-terms-122 src/dogcat/merge_driver.py:726 (Low, field-terms): "Identify a loop by its child -> parent links, whatever id it starts at." -> "Identify a cycle by its child -> parent links, whatever id it starts at."
- [x] term-drift-13.902 src/dogcat/merge_driver.py:730 (Low, term-drift): "`def find_new_parent_loops(`" -> "`def find_new_parent_cycles(`"
- [x] field-terms-123 src/dogcat/merge_driver.py:735 (Low, field-terms, figurative-verbs): "Return the parent loops in the merged result that neither side held." -> "Return the parent cycles in the merged result that were on neither side."
- [x] field-terms-124 src/dogcat/merge_driver.py:737 (Low, field-terms): "``merge_jsonl`` resolves issues one id at a time, so it can join two valid parent changes into a loop (see *A merge can close a parent loop* in the module docstring)." -> "``merge_jsonl`` resolves issues one id at a time, so it can combine two valid parent changes into a cycle (see *A merge can create a parent cycle* in the module docstring)."
- [x] field-terms-125 src/dogcat/merge_driver.py:739 (Low, field-terms): "Those are the loops the callers warn about." -> "Those are the cycles the callers warn about."
- [x] field-terms-126 src/dogcat/merge_driver.py:740 (Low, field-terms, figurative-verbs): "A loop that ours or theirs already carried was not made by this merge, and saying so at every merge until someone breaks it would be both wrong and noise; ``dcat doctor`` reports those." -> "A cycle that was already in ours or theirs was not made by this merge, and reporting it at every merge until someone breaks it would be wrong and repetitive; ``dcat doctor`` reports those."
- [x] field-terms-127 src/dogcat/merge_driver.py:744 (Low, field-terms, figurative-verbs): "The two sides are only read when the merged result holds a loop, so an ordinary merge pays for one pass over the merged issues and no more." -> "The two sides are only read when the merged result has a cycle, so an ordinary merge makes one pass over the merged issues and no more."
- [x] term-drift-13.905 src/dogcat/merge_driver.py:747 (Low, term-drift): "`loops = find_parent_loops(merged_records)`" -> "`cycles = find_parent_loops(merged_records)`"
- [x] term-drift-13.903 src/dogcat/merge_driver.py:758 (Low, term-drift): "`def describe_parent_loop(cycle: list[str]) -> str:`" -> "`def describe_parent_cycle(cycle: list[str]) -> str:`"
- [x] field-terms-128 src/dogcat/merge_driver.py:759 (Low, field-terms): "Render one loop from :func:`find_new_parent_loops` with the fix for it." -> "Render one cycle from :func:`find_new_parent_loops` with the fix for it."
- [x] field-terms-92 src/dogcat/merge_driver.py:765 (Medium, field-terms): "parent loop {' -> '.join([*cycle, cycle[0]])}. Break it with 'dcat update {cycle[0]} --parent \"\"'." -> "parent cycle {' -> '.join([*cycle, cycle[0]])}. Break it with 'dcat update {cycle[0]} --parent \"\"'."
- [x] term-drift-30.26 src/dogcat/merge_driver.py:777 (Low, term-drift): "Index of what each kind does; the module docstring is the merge algebra." -> "Index of what each record type does; the module docstring is the merge algebra."
- [x] figurative-verbs-721 src/dogcat/merge_driver.py:779 (Low, figurative-verbs): "- Issues: union by full_id, status finality then latest ``updated_at`` wins." -> "- Issues: union by full_id; the record with the higher status rank, then the later ``updated_at``, is kept."
- [x] term-drift-30.27 src/dogcat/merge_driver.py:785 (Low, term-drift): "- Unknown kinds: union of both sides, deduplicated by exact content" -> "- Unknown record types: union of both sides, deduplicated by exact content"
- [x] term-drift-30.28 src/dogcat/merge_driver.py:791 (Low, term-drift): "timestamp, then records of unrecognised kinds sorted by canonical" -> "timestamp, then records of unrecognised record types sorted by canonical"
- [x] term-drift-30.29 src/dogcat/merge_driver.py:796 (Low, term-drift): "A record the five known kinds do not cover — most plausibly a" -> "A record the five known record types do not cover — most plausibly a"
- [x] term-drift-30.30 src/dogcat/merge_driver.py:801 (Low, term-drift): "so the known kinds keep the byte-for-byte layout compaction" -> "so the known record types keep the byte-for-byte layout compaction"
- [x] term-drift-30.31 src/dogcat/merge_driver.py:828 (Low, term-drift): "# then unknown kinds. Events are sorted by absolute time so cross-timezone" -> "# then unknown record types. Events are sorted by absolute time so cross-timezone"
- [x] copula-dressing-15 src/dogcat/models.py:17 (Low, copula-dressing): "The dict permits other arbitrary keys for forward compatibility — TypedDict cannot enforce "extra keys allowed", so the field annotation stays ``dict[str, Any]`` and this TypedDict serves as a documented schema reference." -> "The dict permits other arbitrary keys for forward compatibility — TypedDict cannot enforce "extra keys allowed", so the field annotation stays ``dict[str, Any]`` and this TypedDict is the documented schema."
- [x] figurative-verbs-722 src/dogcat/models.py:122 (Low, figurative-verbs): "Forward-compatibility hook: a record from a newer dcat version may carry an enum value this reader does not recognize." -> "Forward-compatibility hook: a record from a newer dcat version may have an enum value this reader does not recognize."
- [x] figurative-verbs-723 src/dogcat/models.py:164 (Low, figurative-verbs): "An ``UNKNOWN`` member with a stored raw value writes that raw value back, so a status, type or kind this dcat does not know survives load and rewrite unchanged." -> "An ``UNKNOWN`` member with a stored raw value writes that raw value back, so a status, issue type, dependency type or link type this dcat does not recognize survives load and rewrite unchanged."
- [x] term-drift-32.3 src/dogcat/models.py:179 (Low, term-drift): "member (recommended for known relations) or a free-form string for custom," -> "member (recommended for known link types) or a free-form string for custom,"
- [x] term-drift-32.4 src/dogcat/models.py:180 (Low, term-drift): "user-defined relations. Use :func:`link_type_value` to convert either form" -> "user-defined link types. Use :func:`link_type_value` to convert either form"
- [x] figurative-verbs-724 src/dogcat/models.py:228 (Low, figurative-verbs): "The field itself holds the UNKNOWN sentinel; this keeps the original so a rewrite preserves it." -> "The field itself is the UNKNOWN sentinel; this keeps the original so a rewrite preserves it."
- [x] figurative-verbs-725 src/dogcat/models.py:235 (Low, figurative-verbs): "Same field set as the JSONL record but without the storage-only ``record_type`` / ``dcat_version`` envelope, so the export path and the store never drift on which fields a dependency carries." -> "Same field set as the JSONL record but without the storage-only ``record_type`` / ``dcat_version`` envelope, so the export path and the store never drift on which fields a dependency has."
- [x] term-drift-32.5 src/dogcat/models.py:250 (Low, term-drift): """"A general link/relation between issues."""" -> """"A link between two issues.""""
- [x] term-drift-32.6 src/dogcat/models.py:254 (Low, term-drift): "# Accept either the LinkType enum (preferred for built-in relations) or a" -> "# Accept either the LinkType enum (preferred for built-in link types) or a"
- [x] term-drift-32.7 src/dogcat/models.py:255 (Low, term-drift): "# plain string (custom user-defined relations). Serialization uses the" -> "# plain string (custom user-defined link types). Serialization uses the"
- [x] figurative-verbs-726 src/dogcat/models.py:311 (Low, figurative-verbs): "The field itself holds the UNKNOWN sentinel; this keeps the original so a rewrite preserves it." -> "The field itself is the UNKNOWN sentinel; this keeps the original so a rewrite preserves it."
- [x] term-drift-8.8 src/dogcat/models.py:320 (Low, term-drift): """"Check if the issue is a tombstone (soft deleted)."""" -> """"Check if the issue is a tombstone (deleted).""""
- [x] copula-dressing-16 src/dogcat/models.py:337 (Low, copula-dressing): "Get an emoji representation of the status." -> "Return the symbol for the status."
- [x] figurative-verbs-727 src/dogcat/models.py:497 (Low, figurative-verbs): "Mirrors :meth:`FilterSpec.from_dict`: lets callers that assemble a dynamic dict of changes (e.g. the TUI detail panel) route through the typed boundary so a mistyped field name fails loudly here instead of being silently ignored by :meth:`JSONLStorage.update`." -> "Mirrors :meth:`FilterSpec.from_dict`: lets callers that assemble a dynamic dict of changes (e.g. the TUI detail panel) route through the typed boundary so a mistyped field name raises here instead of being ignored without an error by :meth:`JSONLStorage.update`."
- [x] figurative-verbs-728 src/dogcat/models.py:531 (Low, figurative-verbs): "bool is an int subclass — exclude it explicitly so True/False can't slip through and persist (e.g. via storage.create() / validate_issue)." -> "bool is an int subclass — exclude it explicitly so True/False cannot be accepted and written (e.g. via storage.create() / validate_issue)."
- [x] figurative-verbs-729 src/dogcat/models.py:565 (Low, figurative-verbs): "Defense against terminal-escape injection via title/description/etc. Reaches the store through ``validate_issue`` / ``validate_proposal``, which run on the create and update paths only." -> "Defense against terminal-escape injection via title/description/etc. Called from ``validate_issue`` / ``validate_proposal``, which run on the create and update paths only."
- [x] figurative-verbs-730 src/dogcat/models.py:570 (Low, figurative-verbs): "So a stored record can still carry ``\\x1b[2J``; render every field through :func:`sanitize_for_terminal` rather than trusting this strip." -> "So a stored record can still contain ``\\x1b[2J``; render every field through :func:`sanitize_for_terminal` rather than trusting this strip."
- [x] figurative-verbs-731 src/dogcat/models.py:580 (Low, figurative-verbs): "Render-time escape: visualize control bytes that slipped through." -> "Render-time escape: visualize control bytes still in the text."
- [x] figurative-verbs-732 src/dogcat/models_serde.py:3 (Low, figurative-verbs): "Holds the issue / proposal dict<->object converters, the ``_migrate_*`` backward-compat helpers, and ``classify_record``." -> "Contains the issue / proposal dict<->object converters, the ``_migrate_*`` backward-compat helpers, and ``classify_record``."
- [x] figurative-verbs-733 src/dogcat/models_serde.py:159 (Low, figurative-verbs): "Issue fields that hold ``str | None``." -> "Issue fields that are ``str | None``."
- [x] figurative-verbs-734 src/dogcat/models_serde.py:215 (Low, figurative-verbs): "Raise ``TypeError`` when an issue field holds the wrong JSON type." -> "Raise ``TypeError`` when an issue field has the wrong JSON type."
- [x] figurative-verbs-735 src/dogcat/models_serde.py:224 (Low, figurative-verbs): "Values inside the right type — a priority outside 0-4, an enum string this dcat does not know — are a newer dcat's business and load as they are." -> "Values inside the right type — a priority outside 0-4, an enum string this dcat does not recognize — are a newer dcat's business and load as they are."
- [x] figurative-verbs-736 src/dogcat/models_serde.py:242 (Low, figurative-verbs): "TypeError: a field holds the wrong JSON type (see :func:`_check_field_types`)." -> "TypeError: a field has the wrong JSON type (see :func:`_check_field_types`)."
- [x] figurative-verbs-737 src/dogcat/models_serde.py:331 (Low, figurative-verbs): "``JSONLStorage._load`` runs this eagerly so malformed records are rejected at load time (landing in ``_bad_lines`` exactly as before), while the expensive construction is deferred to first access via :class:`~dogcat._lazy_issues.LazyIssueMap`." -> "``JSONLStorage._load`` runs this eagerly so malformed records are rejected at load time (recorded in ``_bad_lines`` exactly as before), while the expensive construction is deferred to first access via :class:`~dogcat._lazy_issues.LazyIssueMap`."
- [x] term-drift-9.9 src/dogcat/models_serde.py:338 (Low, term-drift): "the same corrupt records." -> "the same malformed records."
- [x] figurative-verbs-738 src/dogcat/models_serde.py:433 (Low, figurative-verbs): "Callers compare against specific strings, so unknown records are skipped rather than silently misclassified as ``"issue"`` and merged with the wrong semantics." -> "Callers compare against specific strings, so unknown records are skipped rather than misclassified without a warning as ``"issue"`` and merged with the wrong semantics."
- [x] field-terms-54 src/dogcat/models_serde.py:442 (High, field-terms): "Unknown record_type %r — skipping. Add it to _KNOWN_RECORD_TYPES in models_serde.py and update the merge driver / loaders if this is a new record kind." -> "Unknown record_type %r, probably written by a newer dcat. The record is kept unchanged. To support a new record type, add it to _KNOWN_RECORD_TYPES in models_serde.py and update the merge driver and loaders."
- [x] figurative-verbs-739 src/dogcat/stage.py:1 (Low, figurative-verbs): "Build an index blob of ``issues.jsonl`` that carries chosen issues only." -> "Build an index blob of ``issues.jsonl`` that contains chosen issues only."
- [x] figurative-verbs-740 src/dogcat/stage.py:13 (Low, figurative-verbs): "If the base already carries appended lines of its own (an earlier ``dcat stage``) and the working file has other issues' writes interleaved among them, the base's lines after the longest common prefix are re-emitted together with the new lines in working-file order." -> "If the base already contains appended lines of its own (an earlier ``dcat stage``) and the working file has other issues' writes interleaved among them, the base's lines after the longest common prefix are re-emitted together with the new lines in working-file order."
- [x] figurative-verbs-741 src/dogcat/stage.py:17 (Low, figurative-verbs): "That is the exception: those base lines move, so the index equals the working file once every interleaved issue is staged instead of holding the same records grouped by stage call (dogcat-3sf5)." -> "That is the exception: those base lines move, so the index equals the working file once every interleaved issue is staged instead of containing the same records grouped by stage call (dogcat-3sf5)."
- [x] term-drift-18.9 src/dogcat/stage.py:23 (Low, term-drift): "id gets its current issue record, ``add``/``remove`` records for edges" -> "id gets its current issue record, ``add``/``remove`` records for dependencies and links"
- [x] figurative-verbs-742 src/dogcat/stage.py:26 (Low, figurative-verbs): "An edge goes in only when both endpoints are in the base or in this run's staged set; otherwise the commit would hold a dependency on an id it does not contain, which ``dcat doctor --fix`` then deletes." -> "A dependency or link is staged only when both issues are in the base or in this run's staged set; otherwise the commit would include a dependency on an id it does not contain, which ``dcat doctor --fix`` then deletes."
- [x] figurative-verbs-743 src/dogcat/stage.py:28 (Low, figurative-verbs): "Those edges are reported as held back." -> "Those records are reported as not staged."
- [x] names-and-keys-83 src/dogcat/stage.py:57 (Low, names-and-keys:internal): "`class HeldEdge:`" -> "`class UnstagedRecord:`"
- [x] term-drift-18.10 src/dogcat/stage.py:72 (Low, term-drift): "# Records appended per staged id; an edge counts toward both endpoints." -> "# Records appended per staged id; a dependency or link counts toward both issues."
- [x] names-and-keys-84 src/dogcat/stage.py:74 (Low, names-and-keys:internal): "`held_back: list[HeldEdge] = field(default_factory=list[HeldEdge])`" -> "`not_staged: list[HeldEdge] = field(default_factory=list[HeldEdge])`"
- [x] figurative-verbs-744 src/dogcat/stage.py:76 (Low, figurative-verbs): "The parent reference lives inside the issue record, so it cannot be held back the way an edge record can." -> "The parent reference is inside the issue record, so it is staged with the issue, while a dependency or link record can be kept as not staged."
- [x] names-and-keys-85 src/dogcat/stage.py:145 (Low, names-and-keys:internal): "`self.held: dict[tuple[str, str, str, str], HeldEdge] = {}`" -> "`self.not_staged: dict[tuple[str, str, str, str], HeldEdge] = {}`"
- [x] figurative-verbs-745 src/dogcat/stage.py:154 (Low, figurative-verbs): "Add an edge record touching a staged id, or hold it back." -> "Add a dependency or link record that names a staged id, or record it as not staged."
- [x] names-and-keys-86 src/dogcat/stage.py:212 (Low, names-and-keys:internal): "`def touches(key: tuple[str, str, str]) -> bool:`" -> "`def names_staged_id(key: tuple[str, str, str]) -> bool:`"
- [x] figurative-verbs-746 src/dogcat/stage.py:256 (Low, figurative-verbs): "Every base line is in the working file (the caller checked), and every new line was copied from it, so the lines after ``prefix`` in the working file hold all of them; the ones to keep are selected by multiset so a duplicate line is emitted as many times as it is owed." -> "Every base line is in the working file (the caller checked), and every new line was copied from it, so the lines after ``prefix`` in the working file contain all of them; the ones to keep are selected by multiset so a duplicate line is emitted as many times as it occurs in the base tail and the new lines."
- [x] term-drift-41.9 src/dogcat/status_display.py:1 (Low, term-drift): """"Shared status-glyph resolution for issue renderers (CLI, TUI, web)." -> """"Shared status-symbol resolution for issue renderers (CLI, TUI, web)."
- [x] term-drift-41.10 src/dogcat/status_display.py:3 (Low, term-drift): "Which glyph and color an issue shows is a subtle rule: a dependency-blocked" -> "Which symbol and color an issue shows is a subtle rule: a dependency-blocked"
- [x] term-drift-41.11 src/dogcat/status_display.py:4 (Low, term-drift): "issue displays the blocked "■" glyph, UNLESS its status already says more" -> "issue displays the blocked "■" symbol, UNLESS its status already says more"
- [x] term-drift-41.12 src/dogcat/status_display.py:25 (Low, term-drift): """"Return True when the issue should render with the blocked glyph." -> """"Return True when the issue should render with the blocked symbol."
- [x] names-and-keys-96 src/dogcat/storage.py:184 (Low, names-and-keys:internal): "`_BRANCH_WARM_SLACK = 64`" -> "`_BRANCH_CHECK_MARGIN_LINES = 64`"
- [x] field-terms-129 src/dogcat/storage.py:194 (Low, field-terms): "The method's reads (resolve, existence and tombstone checks, cycle and parent-loop walks) and its append then all happen under the lock against current file state." -> "The method's reads (resolve, existence and tombstone checks, dependency-cycle and parent-cycle walks) and its append then all happen under the lock against current file state."
- [x] term-drift-14.6 src/dogcat/storage.py:210 (Low, term-drift): "Last-write-wins replay collapses such a pair into one entry, hiding a" -> "Replay, which keeps the last record for an id, collapses such a pair into one entry, hiding a"
- [x] figurative-verbs-747 src/dogcat/storage.py:254 (Low, figurative-verbs): "Held as raw dicts and re-emitted by every whole-file rewrite; nothing else reads them." -> "Kept as raw dicts and re-emitted by every whole-file rewrite; nothing else reads them."
- [x] term-drift-30.32 src/dogcat/storage.py:254 (Low, term-drift): "# model — a kind written by a newer release. Held as raw dicts and" -> "# model — a record type written by a newer release. Held as raw dicts and"
- [x] figurative-verbs-748 src/dogcat/storage.py:256 (Low, figurative-verbs): "They are NOT _bad_lines: those are unparseable input, and landing there is what used to delete these on the next write (dogcat-68ij)." -> "They are NOT _bad_lines: those are malformed lines, and being recorded there is what used to delete these on the next write (dogcat-68ij)."
- [x] field-terms-57 src/dogcat/storage.py:280 (High, field-terms): "Directory '{self.dogcats_dir}' does not exist. Run 'dcat init' first to initialize the repository." -> "Directory '{self.dogcats_dir}' does not exist. Run 'dcat init' first to create the store."
- [x] term-drift-9.10 src/dogcat/storage.py:288 (Low, term-drift): "self._needs_compaction = False  # Set when corrupt last line is skipped" -> "self._needs_compaction = False  # Set when malformed last line is skipped"
- [x] figurative-verbs-749 src/dogcat/storage.py:289 (Low, figurative-verbs): "Bad lines skipped during _load() — preserved (with line number and reason) so doctor can surface a count and ``dcat repair-jsonl`` can copy them to a sidecar file before compaction drops them." -> "Malformed lines skipped during _load() — preserved (with line number and reason) so doctor can report a count and ``dcat repair-jsonl`` can copy them to a sidecar file before compaction drops them."
- [x] figurative-verbs-750 src/dogcat/storage.py:297 (Low, figurative-verbs): "Fingerprint (see _current_stat) of the file as this instance last saw it: set by _load, and moved forward after each of our own writes made from up-to-date memory." -> "Fingerprint (see _current_stat) of the file as this instance last read it: set by _load, and moved forward after each of our own writes made from up-to-date memory."
- [x] figurative-verbs-751 src/dogcat/storage.py:325 (Low, figurative-verbs): "Dependency and link records may carry an ``"op"`` field (``"add"`` or ``"remove"``); the default is ``"add"`` for backwards compatibility with files written before append-only mode." -> "Dependency and link records may have an ``"op"`` field (``"add"`` or ``"remove"``); the default is ``"add"`` for backwards compatibility with files written before append-only mode."
- [x] term-drift-14.7 src/dogcat/storage.py:325 (Low, term-drift): "(last-write-wins by ID).  Dependency and link records may carry an" -> "(the last record for an ID is kept).  Dependency and link records may carry an"
- [x] figurative-verbs-752 src/dogcat/storage.py:331 (Low, figurative-verbs): "Skipped lines are recorded on ``self._bad_lines`` so doctor can surface the count and ``dcat repair-jsonl`` can preserve them in a ``.bad`` sidecar before compaction drops them." -> "Skipped lines are recorded on ``self._bad_lines`` so doctor can report the count and ``dcat repair-jsonl`` can preserve them in a ``.bad`` sidecar before compaction drops them."
- [x] figurative-verbs-753 src/dogcat/storage.py:335 (Low, figurative-verbs): "A record carrying a ``record_type`` this dcat does not model goes to ``self._preserved`` instead — it is well-formed JSON we simply cannot interpret, so it is neither parsed nor treated as damage." -> "A record with a ``record_type`` this dcat does not model goes to ``self._preserved`` instead — it is well-formed JSON we simply cannot interpret, so it is neither parsed nor treated as damage."
- [x] figurative-verbs-754 src/dogcat/storage.py:346 (Low, figurative-verbs): "Every piece of state is built in locals and swapped in at the end, so a read that fails (file briefly gone during a git checkout) or a reader on another thread never sees an emptied or half-built store (dogcat-2ag1)." -> "Every piece of state is built in locals and swapped in at the end, so a read that fails (file briefly gone during a git checkout) or a reader on another thread never reads an emptied or half-built store (dogcat-2ag1)."
- [x] term-drift-5.21 src/dogcat/storage.py:373 (Medium, term-drift): "msg = f"Failed to read storage file: {e}"" -> "msg = f"Failed to read store file: {e}""
- [x] figurative-verbs-755 src/dogcat/storage.py:387 (Low, figurative-verbs): "Fast path: event records are read lazily by EventLog and only skipped here, yet they make up half or more of a mature store's lines — don't pay orjson for them." -> "Fast path: event records are read lazily by EventLog and only skipped here, yet they make up half or more of a mature store's lines — do not parse them with orjson."
- [x] figurative-verbs-756 src/dogcat/storage.py:389 (Low, figurative-verbs): "The endswith guard keeps a truncated event line (crash mid-append) on the slow path so it still lands in _bad_lines / _needs_compaction." -> "The endswith guard keeps a truncated event line (crash mid-append) on the slow path so it is still recorded in _bad_lines and sets _needs_compaction."
- [x] figurative-verbs-757 src/dogcat/storage.py:392 (Low, figurative-verbs): "Trade-offs: event lines written with a different key order fall through to the (correct) slow path, and skipped events are excluded from the newer-version check below — acceptable, since every dcat mutation that appends an event also appends an issue/dependency/link record carrying the same dcat_version." -> "Trade-offs: event lines written with a different key order fall through to the (correct) slow path, and skipped events are excluded from the newer-version check below — acceptable, since every dcat mutation that appends an event also appends an issue/dependency/link record with the same dcat_version."
- [x] term-drift-30.33 src/dogcat/storage.py:425 (Low, term-drift): "# An explicit record_type outside the known set: a kind a" -> "# An explicit record_type outside the known set: a record type a"
- [x] figurative-verbs-758 src/dogcat/storage.py:426 (Low, figurative-verbs): "Held verbatim and re-emitted by every rewrite." -> "Kept verbatim and re-emitted by every rewrite."
- [x] figurative-verbs-759 src/dogcat/storage.py:427 (Low, figurative-verbs): "Parsing it as an issue is what used to erase it — it fails on the missing title, lands in _bad_lines, and the next _append compacts it away (dogcat-68ij)." -> "Parsing it as an issue is what used to erase it — it fails on the missing title, is recorded in _bad_lines, and the next _append compacts it away (dogcat-68ij)."
- [x] term-drift-14.8 src/dogcat/storage.py:439 (Low, term-drift): "# Default: treat as an issue record (last-write-wins)." -> "# Default: treat as an issue record (the last record for an id is kept)."
- [x] figurative-verbs-760 src/dogcat/storage.py:490 (Low, figurative-verbs): "The actual computation lives in :func:`dogcat._indexes.rebuild_indexes`; this method is just a thin adapter that copies the resulting maps onto ``self`` so existing attribute-style access keeps working." -> "The actual computation is in :func:`dogcat._indexes.rebuild_indexes`; this method is just a thin adapter that copies the resulting maps onto ``self`` so existing attribute-style access keeps working."
- [x] term-drift-27.9 src/dogcat/storage.py:504 (Low, term-drift): """"Acquire an advisory file lock for exclusive writes."""" -> """"Acquire an advisory lock for exclusive writes.""""
- [x] term-drift-27.10 src/dogcat/storage.py:509 (Low, term-drift): """"Hold the store lock; a nested call reuses the outer acquisition."""" -> """"Hold the advisory lock; a nested call reuses the outer acquisition.""""
- [x] figurative-verbs-761 src/dogcat/storage.py:547 (Low, figurative-verbs): "So the outermost mutation reloads under the lock when the file's fingerprint has moved, and every check and record that follows sees current data." -> "So the outermost mutation reloads under the lock when the file's fingerprint has moved, and every check and record that follows uses current data."
- [x] figurative-verbs-762 src/dogcat/storage.py:551 (Low, figurative-verbs): "If the mutation raises, memory may hold a half-applied change that never reached disk, so it is reloaded rather than left to leak into reads and the next write." -> "If the mutation raises, memory may contain a half-applied change that was never written to disk, so it is reloaded rather than left to appear in reads and the next write."
- [x] term-drift-27.11 src/dogcat/storage.py:609 (Low, term-drift): """"Body of :meth:`_save` that assumes the file lock is already held." -> """"Body of :meth:`_save` that assumes the advisory lock is already held."
- [x] figurative-verbs-763 src/dogcat/storage.py:637 (Low, figurative-verbs): "The file now holds exactly what memory holds: bad lines are gone and nothing external is pending." -> "The file now contains exactly what is in memory: malformed lines are gone and nothing external is pending."
- [x] names-and-keys-95 src/dogcat/storage.py:642 (Low, names-and-keys:internal): "`def _vet_payload(self, payload: bytes) -> None:`" -> "`def _run_pre_write_hook(self, payload: bytes) -> None:`"
- [x] term-drift-9.11 src/dogcat/storage.py:645 (Low, term-drift): "Runs ahead of the corrupt-tail compaction in :meth:`_append`, which" -> "Runs ahead of the compaction that drops a malformed last line in :meth:`_append`, which"
- [x] term-drift-10.5 src/dogcat/storage.py:646 (Low, term-drift): "would otherwise write the refused records to disk from memory. On" -> "would otherwise write the rejected records to disk from memory. On"
- [x] term-drift-10.6 src/dogcat/storage.py:649 (Low, term-drift): "otherwise show the refused change and flush it with its next write." -> "otherwise show the rejected change and flush it with its next write."
- [x] term-drift-9.12 src/dogcat/storage.py:670 (Low, term-drift): "avoid concatenating with the corrupt trailing content." -> "avoid concatenating with the malformed last line."
- [x] figurative-verbs-764 src/dogcat/storage.py:672 (Low, figurative-verbs): "When :meth:`batch` is active the records are buffered and written when the batch context exits, so a multi-id ``dcat close`` only pays one lock + one fsync + one compaction check." -> "When :meth:`batch` is active the records are buffered and written when the batch context exits, so a multi-id ``dcat close`` only needs one lock + one fsync + one compaction check."
- [x] figurative-verbs-765 src/dogcat/storage.py:683 (Low, figurative-verbs): "Pre-serialize so the hook sees exactly the bytes that get written, and the file write is a single operation." -> "Pre-serialize so the hook receives exactly the bytes that get written, and the file write is a single operation."
- [x] figurative-verbs-766 src/dogcat/storage.py:690 (Low, figurative-verbs): "Outside a mutation the counts below are the exact ones the locked check sees, so the memo is warm by then (dogcat-681d)." -> "Outside a mutation the counts below are the exact ones the locked check uses, so the memo is warm by then (dogcat-681d)."
- [x] figurative-verbs-767 src/dogcat/storage.py:708 (Low, figurative-verbs): "A load that skipped a malformed line set _needs_compaction; the rewrite drops that line so it does not sit between valid records." -> "A load that skipped a malformed line set _needs_compaction; the rewrite drops that line so it is not left between valid records."
- [x] figurative-verbs-768 src/dogcat/storage.py:714 (Low, figurative-verbs): "Otherwise two processes can both see counts that look stale-and-eligible and rewrite the file twice." -> "Otherwise two processes can both read counts that look stale-and-eligible and rewrite the file twice."
- [x] term-drift-27.12 src/dogcat/storage.py:728 (Low, term-drift): "instead of acquiring the file lock and writing to disk. On exit the" -> "instead of acquiring the advisory lock and writing to disk. On exit the"
- [x] figurative-verbs-769 src/dogcat/storage.py:736 (Low, figurative-verbs): "Callers that want all-or-nothing semantics must roll back the in-memory state themselves before re-raising." -> "Callers that need all-or-nothing semantics must roll back the in-memory state themselves before re-raising."
- [x] figurative-verbs-770 src/dogcat/storage.py:743 (Low, figurative-verbs): "The whole batch runs as one mutation: the lock is held from the first read to the flush, so every buffered record is computed from current state and nothing lands in between." -> "The whole batch runs as one mutation: the lock is held from the first read to the flush, so every buffered record is computed from current state and nothing is written in between."
- [x] figurative-verbs-771 src/dogcat/storage.py:759 (Low, figurative-verbs): "Each ``dcat`` invocation forks ``git rev-parse`` per compaction check, so a 26-id ``dcat close`` paid for 26 forks." -> "Each ``dcat`` invocation forks ``git rev-parse`` per compaction check, so a 26-id ``dcat close`` ran 26 forks."
- [x] figurative-verbs-772 src/dogcat/storage.py:762 (Low, figurative-verbs): "The detection itself lives in :mod:`dogcat._branch`." -> "The detection itself is in :mod:`dogcat._branch`."
- [x] copula-dressing-17 src/dogcat/storage.py:771 (Low, copula-dressing): "_build_event_record / _append_with_event are provided by EventEmitterMixin (dogcat._events), shared with InboxStorage." -> "_build_event_record / _append_with_event are defined in EventEmitterMixin (dogcat._events), shared with InboxStorage."
- [x] figurative-verbs-773 src/dogcat/storage.py:811 (Low, figurative-verbs): "Build creation event alongside the issue record so we pay one lock + one fsync instead of two." -> "Build creation event alongside the issue record so this takes one lock + one fsync instead of two."
- [x] figurative-verbs-774 src/dogcat/storage.py:852 (Low, figurative-verbs): "Owns the whole construction step — namespace lookup, IDGenerator, ``generate_issue_id``, building the Issue, ``create`` — so a caller never mints an id itself." -> "Does the whole construction step — namespace lookup, IDGenerator, ``generate_issue_id``, building the Issue, ``create`` — so a caller never generates an id itself."
- [x] term-drift-13.906 src/dogcat/storage.py:907 (Low, term-drift): "`def _refuse_parent_loop(self, issue_id: str, parent_id: str) -> None:`" -> "`def _refuse_parent_cycle(self, issue_id: str, parent_id: str) -> None:`"
- [x] field-terms-130 src/dogcat/storage.py:908 (Low, field-terms): "Raise if making ``parent_id`` the parent of ``issue_id`` closes a loop." -> "Raise if making ``parent_id`` the parent of ``issue_id`` creates a cycle."
- [x] field-terms-131 src/dogcat/storage.py:912 (Low, field-terms): "A loop already further up the chain (from a merge or a hand edit) ends the walk rather than hanging it; ``dcat doctor`` reports that one." -> "A cycle already further up the chain (from a merge or a hand edit) ends the walk rather than hanging it; ``dcat doctor`` reports that one."
- [x] field-terms-132 src/dogcat/storage.py:917 (Low, field-terms): "ValueError: If the new parent link would create a parent loop." -> "ValueError: If the new parent link would create a parent cycle."
- [x] field-terms-93 src/dogcat/storage.py:927 (Medium, field-terms): "Cannot set parent of {issue_id} to {parent_id}: {parent_id} is a descendant of {issue_id}, so this would create a parent loop" -> "Cannot set parent of {issue_id} to {parent_id}: {parent_id} is a descendant of {issue_id}, so this would create a parent cycle"
- [x] copula-dressing-18 src/dogcat/storage.py:944 (Low, copula-dressing): "Caller is responsible for re-keying the issue map and rebuilding indexes." -> "The caller must re-key the issue map and rebuild the indexes."
- [x] term-drift-29.3 src/dogcat/storage.py:1006 (Low, term-drift): "- Short hash: "hup" -> matches if unique" -> "- End of the hash: "hup" -> matches if unique"
- [x] figurative-verbs-775 src/dogcat/storage.py:1026 (Low, figurative-verbs): "This is the *live* object held in ``LazyIssueMap``, not a copy — mutating a field on it changes in-memory store state with nothing written to disk, so the next reader sees the edit and a fresh process does not." -> "This is the *live* object stored in ``LazyIssueMap``, not a copy — mutating a field on it changes in-memory store state with nothing written to disk, so the next read in this process returns the edit and a fresh process does not."
- [x] figurative-verbs-776 src/dogcat/storage.py:1038 (Low, figurative-verbs): "Report whether the store holds no issue records." -> "Report whether the store contains no issue records."
- [x] figurative-verbs-777 src/dogcat/storage.py:1154 (Low, figurative-verbs): "A plain-dict ``updates`` is not validated for field names here: keys outside ``UPDATABLE_FIELDS`` are silently skipped, so a mistyped field name is dropped rather than raising." -> "A plain-dict ``updates`` is not validated for field names here: keys outside ``UPDATABLE_FIELDS`` are skipped without an error, so a mistyped field name is dropped rather than raising."
- [x] term-drift-8.9 src/dogcat/storage.py:1181 (Medium, term-drift): "f"Issue {issue.full_id} is tombstoned; "" -> "f"Issue {issue.full_id} is deleted; ""
- [x] term-drift-8.10 src/dogcat/storage.py:1183 (Medium, term-drift): "f"Tombstoned issues are immutable."" -> "f"The status of a deleted issue cannot be changed.""
- [x] figurative-verbs-778 src/dogcat/storage.py:1296 (Low, figurative-verbs): "Acquire the lock first, then reload to capture any concurrent appends (a long-lived web/TUI process can hold a stale view that predates a competing CLI mutation)." -> "Acquire the lock first, then reload to capture any concurrent appends (a long-lived web/TUI process can have a stale view that predates a competing CLI mutation)."
- [x] term-drift-24.5 src/dogcat/storage.py:1491 (Low, term-drift): "closed_by: Optional operator who closed the issue" -> "closed_by: Optional user who closed the issue"
- [x] figurative-verbs-779 src/dogcat/storage.py:1498 (Low, figurative-verbs): "A tombstone is terminal — :meth:`reopen` gates on ``Status.CLOSED``, so there is no route back from it." -> "A tombstone is terminal — :meth:`reopen` accepts only ``Status.CLOSED``, so there is no route back from it."
- [x] figurative-verbs-780 src/dogcat/storage.py:1506 (Low, figurative-verbs): "Without this guard, a ``dcat delete`` followed by ``dcat close`` flips status back to CLOSED but leaves ``deleted_at`` set — see reopen(), which has always gated on Status.CLOSED." -> "Without this guard, a ``dcat delete`` followed by ``dcat close`` flips status back to CLOSED but leaves ``deleted_at`` set — see reopen(), which has always accepted only Status.CLOSED."
- [x] term-drift-8.11 src/dogcat/storage.py:1512 (Medium, term-drift): "f"Issue {issue.full_id} is deleted (tombstoned) and cannot be "" -> "f"Issue {issue.full_id} is deleted and cannot be ""
- [x] term-drift-8.12 src/dogcat/storage.py:1513 (Medium, term-drift): "f"closed. A tombstone is permanent; no command restores it."" -> "f"closed. No command restores a deleted issue.""
- [x] figurative-verbs-781 src/dogcat/storage.py:1519 (Low, figurative-verbs): "The raw string for a status this dcat does not know (dogcat-60zr)." -> "The raw string for a status this dcat does not recognize (dogcat-60zr)."
- [x] term-drift-24.6 src/dogcat/storage.py:1558 (Low, term-drift): "reopened_by: Optional operator who reopened the issue" -> "reopened_by: Optional user who reopened the issue"
- [x] figurative-verbs-782 src/dogcat/storage.py:1573 (Low, figurative-verbs): "The raw string for a status this dcat does not know (dogcat-60zr)." -> "The raw string for a status this dcat does not recognize (dogcat-60zr)."
- [x] term-drift-8.13 src/dogcat/storage.py:1604 (Low, term-drift): """"Soft delete an issue (create tombstone)." -> """"Delete an issue: set its status to ``tombstone``."
- [x] term-drift-24.7 src/dogcat/storage.py:1609 (Low, term-drift): "deleted_by: Optional operator who deleted the issue" -> "deleted_by: Optional user who deleted the issue"
- [x] figurative-verbs-783 src/dogcat/storage.py:1620 (Low, figurative-verbs): "Idempotent delete: a second delete on a tombstone is a no-op so the original deleted_at / deleted_reason / deleted_by are not silently overwritten (forensic record loss)." -> "Idempotent delete: a second delete on a tombstone is a no-op so the original deleted_at / deleted_reason / deleted_by are not overwritten without an error (forensic record loss)."
- [x] figurative-verbs-784 src/dogcat/storage.py:1626 (Low, figurative-verbs): "The raw string for a status this dcat does not know (dogcat-60zr)." -> "The raw string for a status this dcat does not recognize (dogcat-60zr)."
- [x] figurative-verbs-785 src/dogcat/storage.py:1665 (Low, figurative-verbs): "The delete event ships in the same locked append to halve the write amplification (was issue+deps+links append, then a separate event append)." -> "The delete event is written in the same locked append to halve the write amplification (was issue+deps+links append, then a separate event append)."
- [x] term-drift-13.9 src/dogcat/storage.py:1702 (Low, term-drift): "would create a circular dependency" -> "would create a dependency cycle"
- [x] term-drift-13.10 src/dogcat/storage.py:1723 (Low, term-drift): "# Check for circular dependency" -> "# Check for dependency cycle"
- [x] term-drift-13.11 src/dogcat/storage.py:1729 (Medium, term-drift): "f"{resolved_depends_on_id} would create a circular dependency"" -> "f"{resolved_depends_on_id} would create a dependency cycle""
- [x] figurative-verbs-786 src/dogcat/storage.py:1980 (Low, figurative-verbs): "The decision logic lives in :func:`dogcat._archive.partition_archivable`; this store satisfies its :class:`~dogcat._archive.ArchiveQueries` graph protocol, so it just forwards ``self``." -> "The decision logic is in :func:`dogcat._archive.partition_archivable`; this store satisfies its :class:`~dogcat._archive.ArchiveQueries` graph protocol, so it just forwards ``self``."
- [x] figurative-verbs-787 src/dogcat/storage.py:1989 (Low, figurative-verbs): "Holds the storage file lock across the entire read+partition+rewrite so a concurrent ``dcat new`` cannot append between the read and the atomic replace (which would silently overwrite the new record)." -> "Holds the advisory lock across the entire read+partition+rewrite so a concurrent ``dcat new`` cannot append between the read and the atomic replace (which would overwrite the new record without an error)."
- [x] figurative-verbs-788 src/dogcat/storage.py:1991 (Low, figurative-verbs): "Updates the in-memory state via :meth:`remove_archived` after the rewrite lands." -> "Updates the in-memory state via :meth:`remove_archived` after the rewrite is written."
- [x] term-drift-18.11 src/dogcat/storage.py:2055 (Low, term-drift): "# an edge to the archive only when BOTH endpoints are archived, so a" -> "# a dependency or link to the archive only when BOTH endpoints are archived, so a"
- [x] term-drift-18.12 src/dogcat/storage.py:2056 (Low, term-drift): "# half-archived edge is still in issues.jsonl and must stay in memory" -> "# record with one archived endpoint is still in issues.jsonl and must stay in memory"
- [x] term-drift-18.13 src/dogcat/storage.py:2058 (Low, term-drift): "# `and`, every edge that kept a live endpoint is dropped here and" -> "# `and`, every record that kept a live endpoint is dropped here and"
- [x] term-drift-14.9 src/dogcat/storage.py:2100 (Low, term-drift): "a single in-memory entry under last-write-wins replay, hiding the" -> "a single in-memory entry when replay keeps the last record for an id, hiding the"
- [x] term-drift-18.14 src/dogcat/storage.py:2141 (Low, term-drift): "# Key on the wire type, so two edges of different unknown types between" -> "# Key on the wire type, so two dependencies of different unknown types between"
- [x] figurative-verbs-789 src/dogcat/storage.py:2165 (Low, figurative-verbs): "Unmodelled records ride through untouched: ``_load`` put them on ``_preserved`` and ``_save_locked`` re-emits them." -> "Unmodelled records are kept unchanged: ``_load`` put them on ``_preserved`` and ``_save_locked`` re-emits them."
- [x] figurative-verbs-790 src/dogcat/storage.py:2230 (Low, figurative-verbs): "Namespace counts need two fields per record, so they read the raw dicts rather than paying dict_to_issue for the whole store — this runs per Tab press on the namespace completer (dogcat-4qif)." -> "Namespace counts need two fields per record, so they read the raw dicts rather than running dict_to_issue on the whole store — this runs per Tab press on the namespace completer (dogcat-4qif)."
- [x] figurative-verbs-791 src/dogcat/storage.py:2266 (Low, figurative-verbs): "A corrupt config.toml must not silently drop pinned namespaces from the counts — surface it." -> "A corrupt config.toml must not drop pinned namespaces from the counts without a message — log a warning."
- [x] figurative-verbs-792 src/dogcat/stream.py:43 (Low, figurative-verbs): "`dcat stream` runs for days in an agent-heavy setup and every event carries a full per-field changes dict, so an unbounded list retains the whole session's payloads for a reader that does not exist — the streaming path prints each event as it arrives (dogcat-44ry)." -> "`dcat stream` runs for days in an agent-heavy setup and every event contains a full per-field changes dict, so an unbounded list retains the whole session's payloads for a reader that does not exist — the streaming path prints each event as it arrives (dogcat-44ry)."
- [x] figurative-verbs-793 src/dogcat/stream.py:51 (Low, figurative-verbs): "Defined in event_log.py so non-streaming callers (storage, inbox) can use it without dragging in watchdog." -> "Defined in event_log.py so non-streaming callers (storage, inbox) can use it without importing watchdog."
- [x] names-and-keys-92 src/dogcat/stream.py:57 (Low, names-and-keys:internal): "`def _order_touched(`" -> "`def _order_changed(`"
- [x] names-and-keys-92.1 src/dogcat/stream.py:58 (Low, names-and-keys:internal): "`touched: dict[str, Any],`" -> "`changed_records: dict[str, Any],`"
- [x] figurative-verbs-794 src/dogcat/stream.py:66 (Low, figurative-verbs): "Consumers read `dcat stream` as a feed, so that order is part of the output contract even though the payloads carry the same fields either way." -> "Consumers read `dcat stream` as a feed, so that order is part of the output contract even though the payloads contain the same fields either way."
- [x] figurative-verbs-795 src/dogcat/stream.py:70 (Low, figurative-verbs): "`rank` holds each known id's position in that first-insertion order, which keeps this O(changed log changed) — reading the order back off `state` would put store-sized work back on every filesystem event." -> "`rank` contains each known id's position in that first-insertion order, which keeps this O(changed log changed) — reading the order back off `state` would make every filesystem event cost work proportional to the store."
- [x] copula-dressing-19 src/dogcat/stream.py:90 (Low, copula-dressing): "An event representing a change to an issue." -> "A change to an issue."
- [x] copula-dressing-20 src/dogcat/stream.py:177 (Low, copula-dressing): "List of events representing the changes" -> "List of events, one per change"
- [x] figurative-verbs-796 src/dogcat/stream.py:294 (Low, figurative-verbs): "`touched` holds just the issues the appended lines rewrote, so the diff below costs one comparison per changed record instead of one per record in the store (dogcat-3h90)." -> "`touched` contains just the issues the appended lines rewrote, so the diff below costs one comparison per changed record instead of one per record in the store (dogcat-3h90)."
- [x] term-drift-8.14 src/dogcat/tui/dashboard.py:91 (Medium, term-drift): ""Writes a tombstone. No command restores a deleted issue."," -> ""No command restores a deleted issue.","
- [x] figurative-verbs-558 src/dogcat/tui/dashboard.py:126 (Low, figurative-verbs): "The search Input swallows a bare r as text." -> "The search Input inserts a bare r as text."
- [x] term-drift-25.3 src/dogcat/tui/dashboard.py:218 (Low, term-drift): "# Replay split mode against the pane that now exists, in case a" -> "# Replay split-pane mode against the pane that now exists, in case a"
- [x] term-drift-25.4 src/dogcat/tui/dashboard.py:232 (Low, term-drift): """"React to split-mode changes."""" -> """"React to split-pane mode changes.""""
- [x] figurative-verbs-559 src/dogcat/tui/dashboard.py:385 (Low, figurative-verbs): "priority_sort_key: one record with a non-int priority used to raise TypeError here and take down startup and refresh (dogcat-6912)." -> "priority_sort_key: one record with a non-int priority used to raise TypeError here and make startup and refresh fail (dogcat-6912)."
- [x] figurative-verbs-560 src/dogcat/tui/dashboard.py:422 (Low, figurative-verbs): "The list is rebuilt from memory now and from disk once the reload worker lands, so an issue closed by another process while the editor was open drops out without r." -> "The list is rebuilt from memory now and from disk once the reload worker finishes, so an issue closed by another process while the editor was open drops out without r."
- [x] figurative-verbs-561 src/dogcat/tui/dashboard.py:448 (Low, figurative-verbs): "Enter in the search box hands focus to the filtered list." -> "Enter in the search box moves focus to the filtered list."
- [x] term-drift-25.5 src/dogcat/tui/dashboard.py:459 (Low, term-drift): "to the app too. Acting on them swapped the split panel out from under" -> "to the app too. Acting on them swapped the split-pane panel out from under"
- [x] figurative-verbs-562 src/dogcat/tui/dashboard.py:465 (Low, figurative-verbs): "Return the split-pane panel when it holds an open edit." -> "Return the split-pane panel when it has an open edit."
- [x] term-drift-25.6 src/dogcat/tui/dashboard.py:478 (Low, term-drift): """"In split mode, show the highlighted issue in the detail panel."""" -> """"In split-pane mode, show the highlighted issue in the detail panel.""""
- [x] term-drift-25.7 src/dogcat/tui/dashboard.py:527 (Low, term-drift): "# Narrow mode: push modal editor" -> "# Single-pane mode: push modal editor"
- [x] figurative-verbs-563 src/dogcat/tui/dashboard.py:539 (Low, figurative-verbs): "The write landed after the panel moved on (dogcat-28kk)." -> "The write was committed after the panel had loaded another issue or been removed (dogcat-28kk)."
- [x] figurative-verbs-564 src/dogcat/tui/dashboard.py:554 (Low, figurative-verbs): "Pick up writes from other processes the in-memory list missed." -> "Read writes from other processes that are not yet in the in-memory list."
- [x] figurative-verbs-565 src/dogcat/tui/dashboard.py:564 (Low, figurative-verbs): "Nothing highlighted (e.g. the search filtered the row away): remount the panel's own issue so it leaves edit mode instead of holding the dashboard in "editing" (dogcat-4r6t)." -> "Nothing highlighted (e.g. the search filtered the row away): remount the panel's own issue so it leaves edit mode instead of keeping the dashboard in "editing" (dogcat-4r6t)."
- [x] term-drift-25.8 src/dogcat/tui/dashboard.py:599 (Low, term-drift): """"Re-evaluate split mode against current terminal size." -> """"Re-evaluate split-pane mode against current terminal size."
- [x] term-drift-25.9 src/dogcat/tui/dashboard.py:603 (Low, term-drift): "the size so split mode collapses if the terminal is now too small." -> "the size so split-pane mode collapses if the terminal is now too small."
- [x] figurative-verbs-566 src/dogcat/tui/dashboard.py:611 (Low, figurative-verbs): "Check whether any detail panel holds an open edit." -> "Check whether any detail panel has an open edit."
- [x] figurative-verbs-567 src/dogcat/tui/dashboard.py:613 (Low, figurative-verbs): "The app's queries only see the default screen, so checking the split panel alone let ctrl+q quit over unsaved edits in the full-screen editor (dogcat-28kk)." -> "The app's queries only search the default screen, so checking the split-pane panel alone let ctrl+q quit over unsaved edits in the full-screen editor (dogcat-28kk)."
- [x] term-drift-25.10 src/dogcat/tui/dashboard.py:613 (Low, term-drift): "Covers the split-pane panel and the narrow-mode editor screen. The" -> "Covers the split-pane panel and the single-pane mode editor screen. The"
- [x] figurative-verbs-568 src/dogcat/tui/dashboard.py:637 (Low, figurative-verbs): "Gate actions on the pushed screen, open edits and focus." -> "Enable or disable actions by the pushed screen, open edits and focus."
- [x] figurative-verbs-569 src/dogcat/tui/dashboard.py:665 (Low, figurative-verbs): "It now clears the query and hands focus back to the list." -> "It now clears the query and moves focus back to the list."
- [x] figurative-verbs-570 src/dogcat/tui/dashboard.py:680 (Low, figurative-verbs): "Run a refresh without holding the app's message queue (r)." -> "Run a refresh without blocking the app's message queue (r)."
- [x] figurative-verbs-571 src/dogcat/tui/dashboard.py:682 (Low, figurative-verbs): "An action handler runs on the app's message loop, so awaiting the reload inside it stalled every key until the read finished, despite the comment claiming otherwise (dogcat-2ag1)." -> "An action handler runs on the app's message loop, so awaiting the reload inside it blocked every key until the read finished, despite the comment claiming otherwise (dogcat-2ag1)."
- [x] names-and-keys-99 src/dogcat/tui/dashboard.py:699 (Low, names-and-keys:internal): "`skeleton = Issue(`" -> "`blank_issue = Issue(`"
- [x] term-drift-25.11 src/dogcat/tui/dashboard.py:740 (Low, term-drift): "# Narrow mode: push modal editor" -> "# Single-pane mode: push modal editor"
- [x] figurative-verbs-572 src/dogcat/tui/dashboard.py:766 (Low, figurative-verbs): "Hand the deletion to a worker thread." -> "Pass the deletion to a worker thread."
- [x] term-drift-5.22 src/dogcat/tui/dashboard.py:773 (Medium, term-drift): "self.notify("Storage is busy; try again", severity="warning")" -> "self.notify("The store is busy; try again", severity="warning")"
- [x] figurative-verbs-573 src/dogcat/tui/dashboard.py:799 (Low, figurative-verbs): "Rebuilt from storage rather than from the pre-delete list, so a write that landed while the worker ran is reflected too." -> "Rebuilt from the store rather than from the pre-delete list, so a write committed while the worker ran is reflected too."
- [x] term-drift-5.23 src/dogcat/tui/dashboard.py:824 (Medium, term-drift): "self.notify("Storage is busy; try again", severity="warning")" -> "self.notify("The store is busy; try again", severity="warning")"
- [x] figurative-verbs-574 src/dogcat/tui/dashboard.py:838 (Low, figurative-verbs): "The quiet form runs after saves and editor closes, and falls back to the in-memory list when another storage worker is running." -> "The form that sends no notification (*announce* is False) runs after saves and editor closes, and falls back to the in-memory list when another storage worker is running."
- [x] figurative-verbs-575 src/dogcat/tui/dashboard.py:843 (Low, figurative-verbs): "A *keep_id* of None means "whatever is highlighted once the read finishes": keys keep flowing during the reload, so the selection taken before it may be stale by then." -> "A *keep_id* of None means "whatever is highlighted once the read finishes": keys are still handled during the reload, so the selection taken before it may be stale by then."
- [x] figurative-verbs-576 src/dogcat/tui/dashboard.py:851 (Low, figurative-verbs): "Bound keys reach it through action_start_refresh, which runs it as a worker, so the app keeps handling keys while the read runs; _storage_busy refuses a second refresh or a delete until it is done." -> "Bound keys call it through action_start_refresh, which runs it as a worker, so the app keeps handling keys while the read runs; _storage_busy refuses a second refresh or a delete until it is done."
- [x] term-drift-25.12 src/dogcat/tui/dashboard.py:897 (Low, term-drift): "In narrow mode the issue opens on a pushed screen, and a refresh used" -> "In single-pane mode the issue opens on a pushed screen, and a refresh used"
- [x] figurative-verbs-577 src/dogcat/tui/detail_panel.py:74 (Low, figurative-verbs): "Outcome of one storage write, carried back from the worker thread." -> "Outcome of one storage write, returned from the worker thread."
- [x] names-and-keys-97 src/dogcat/tui/detail_panel.py:98 (Low, names-and-keys:internal): "`landed = ", ".join(self.applied) if self.applied else "none"`" -> "`written = ", ".join(self.applied) if self.applied else "none"`"
- [x] figurative-verbs-578 src/dogcat/tui/detail_panel.py:110 (Low, figurative-verbs): "The search Input has no down binding, so this only fires there: once the list has focus its own cursor binding wins." -> "The search Input has no down binding, so this only fires there: once the list has focus its own cursor binding is used."
- [x] term-drift-25.13 src/dogcat/tui/detail_panel.py:199 (Low, term-drift): "# own handlers, which then swap the split panel or push a second editor" -> "# own handlers, which then swap the split-pane panel or push a second editor"
- [x] figurative-verbs-579 src/dogcat/tui/detail_panel.py:260 (Low, figurative-verbs): "``stale`` is True when the write landed after the panel moved on to another issue (or was removed): the host should refresh its list and report the save, but must not swap the panel back to the old issue (dogcat-28kk)." -> "``stale`` is True when the write was committed after the panel had loaded another issue (or was removed): the host should refresh its list and report the save, but must not swap the panel back to the old issue (dogcat-28kk)."
- [x] figurative-verbs-580 src/dogcat/tui/detail_panel.py:365 (Low, figurative-verbs): "A result carrying a stale token belongs to an issue the panel no longer shows, so applying it would put older state back on screen." -> "A result with a stale token belongs to an issue the panel no longer shows, so applying it would put older state back on screen."
- [x] figurative-verbs-581 src/dogcat/tui/detail_panel.py:670 (Low, figurative-verbs): "We used to also notify here, but the panel re-mounts on every selection change in split mode, so navigating past a broken-parent child would burst N toasts." -> "We used to also notify here, but the panel re-mounts on every selection change in split-pane mode, so navigating past a broken-parent child would show N toasts."
- [x] figurative-verbs-582 src/dogcat/tui/detail_panel.py:802 (Low, figurative-verbs): "A dispatched write cannot be recalled — the worker either holds the advisory lock or is queued for it — so save and cancel both wait for the outcome rather than racing a second write against it." -> "A dispatched write cannot be recalled — the worker either holds the advisory lock or is queued for it — so save and cancel both wait for the outcome rather than starting a second write at the same time."
- [x] figurative-verbs-583 src/dogcat/tui/detail_panel.py:828 (Low, figurative-verbs): "Widget reads have to happen on the event loop, so create-mode saves take this snapshot before handing the ids to the worker thread." -> "Widget reads have to happen on the event loop, so create-mode saves take this snapshot before passing the ids to the worker thread."
- [x] figurative-verbs-584 src/dogcat/tui/detail_panel.py:852 (Low, figurative-verbs): "If ``errors`` is non-empty, the caller should surface them and abort the save before touching storage." -> "If ``errors`` is non-empty, the caller should report them and abort the save before touching storage."
- [x] figurative-verbs-585 src/dogcat/tui/detail_panel.py:870 (Low, figurative-verbs): "Comparing the raw input against stored full ids read a retyped short id ("ab12" for "dc-ab12") as a removal plus an add, and the removal won (dogcat-2ag1)." -> "Comparing the raw input against stored full ids read a retyped partial id ("ab12" for "dc-ab12") as a removal plus an add, and the removal was applied (dogcat-2ag1)."
- [x] figurative-verbs-586 src/dogcat/tui/detail_panel.py:919 (Low, figurative-verbs): "Raises :class:`_PartialDepCommitError` naming what landed, so the caller can report it instead of "Save failed"." -> "Raises :class:`_PartialDepCommitError` naming the steps that were written, so the caller can report it instead of "Save failed"."
- [x] figurative-verbs-587 src/dogcat/tui/detail_panel.py:941 (Low, figurative-verbs): "Validate the form and hand the write to a worker thread." -> "Validate the form and pass the write to a worker thread."
- [x] figurative-verbs-588 src/dogcat/tui/detail_panel.py:1070 (Low, figurative-verbs): "Enum/typed fields keep their isinstance guards (a Select can hold a non-str sentinel while the picker is blank)." -> "Enum/typed fields keep their isinstance guards (a Select can have a non-str sentinel as its value while the picker is blank)."
- [x] figurative-verbs-589 src/dogcat/tui/detail_panel.py:1168 (Low, figurative-verbs): "Run *commit* on the worker thread and hand its outcome back." -> "Run *commit* on the worker thread and return its outcome to the panel."
- [x] figurative-verbs-590 src/dogcat/tui/detail_panel.py:1170 (Low, figurative-verbs): "The blanket except is the backstop for anything the commit helpers do not name: without it a bug would strand ``_save_in_flight`` and lock the panel out of saving for the rest of the session." -> "The blanket except is the backstop for anything the commit helpers do not name: without it a bug would leave ``_save_in_flight`` set and prevent the panel from saving for the rest of the session."
- [x] figurative-verbs-591 src/dogcat/tui/detail_panel.py:1190 (Low, figurative-verbs): "The write is on disk either way: hand the outcome to the app so the list refreshes and the user hears of it." -> "The write is on disk either way: pass the outcome to the app so the list refreshes and the user is notified."
- [x] names-and-keys-98 src/dogcat/tui/detail_panel.py:1194 (Low, names-and-keys:internal): "`def _report_orphaned_outcome(self, result: _SaveResult) -> None:`" -> "`def _report_outcome_to_app(self, result: _SaveResult) -> None:`"
- [x] figurative-verbs-592 src/dogcat/tui/detail_panel.py:1195 (Low, figurative-verbs): "Route a save outcome to the app when the panel can no longer take it." -> "Route a save outcome to the app when the panel can no longer receive it."
- [x] figurative-verbs-593 src/dogcat/tui/detail_panel.py:1242 (Low, figurative-verbs): "That is reported as a warning naming what landed, with the saved issue, rather than as "Save failed" over changes that are on disk (dogcat-2ag1)." -> "That is reported as a warning naming what was written, with the saved issue, rather than as "Save failed" over changes that are on disk (dogcat-2ag1)."
- [x] figurative-verbs-594 src/dogcat/tui/detail_panel.py:1278 (Low, figurative-verbs): "The panel loaded another issue while the write was in flight." -> "The panel loaded another issue while the write was running."
- [x] figurative-verbs-595 src/dogcat/tui/editor.py:122 (Low, figurative-verbs): "Whether the screen holds an open edit (or an unsaved new issue)." -> "Whether the screen has an open edit (or an unsaved new issue)."
- [x] term-drift-26.13 src/dogcat/tui/editor.py:256 (Low, term-drift): """"Open the Textual editor for an issue." -> """"Open the TUI editor for an issue."
- [x] term-drift-26.14 src/dogcat/tui/editor.py:284 (Low, term-drift): """"Open the Textual editor to create a new issue." -> """"Open the TUI editor to create a new issue."
- [x] term-drift-6.13 src/dogcat/tui/editor.py:288 (Low, term-drift): "namespace: The issue namespace/prefix." -> "namespace: The issue namespace."
- [x] names-and-keys-100 src/dogcat/tui/editor.py:313 (Low, names-and-keys:internal): "`skeleton = Issue(**kwargs)`" -> "`blank_issue = Issue(**kwargs)`"
- [x] term-drift-41.13 src/dogcat/tui/shared.py:96 (Low, term-drift): "``emoji [priority] id: title [type] [labels] [manual]``" -> "``symbol [priority] id: title [type] [labels] [manual]``"
- [x] figurative-verbs-596 src/dogcat/tui/shared.py:100 (Low, figurative-verbs): "The model says int, but a malformed record can carry anything." -> "The model says int, but a malformed record can contain a value of any type."
- [x] figurative-verbs-597 src/dogcat/tui/shared.py:106 (Low, figurative-verbs): "A status this reader cannot model must not take the whole row down." -> "A status this reader cannot model must not stop the whole row from rendering."
- [x] term-drift-41.14 src/dogcat/tui/shared.py:106 (Low, term-drift): "# Shared glyph rule (blocked override, exempting advanced statuses). A" -> "# Shared symbol rule (blocked override, exempting advanced statuses). A"
- [x] figurative-verbs-598 src/dogcat/tui/shared.py:155 (Low, figurative-verbs): "A record written by a newer dcat can carry a status or type this reader does not model." -> "A record written by a newer dcat can have a status or type this reader does not model."
- [x] figurative-verbs-599 src/dogcat/tui/shared.py:183 (Low, figurative-verbs): "The raw value is appended as an extra, clearly marked option instead; saving without touching the field leaves it untouched because the diff sees no change (dogcat-6912)." -> "The raw value is appended as an extra, clearly marked option instead; saving without touching the field leaves it untouched because the diff finds no change (dogcat-6912)."
- [x] term-drift-11.8 src/dogcat/write_hook.py:1 (Low, term-drift): """"Optional user-global hook that vets records before dcat writes them." -> """"Optional hook, set in the global config, that validates records before dcat writes them."
- [x] figurative-verbs-797 src/dogcat/write_hook.py:6 (Low, figurative-verbs): "Exit 0 lets the write through; anything else aborts it and nothing reaches disk." -> "Exit 0 allows the write; anything else rejects it and nothing is written to disk."
- [x] figurative-verbs-798 src/dogcat/write_hook.py:7 (Low, figurative-verbs): "The hook's stderr reaches the user so it can say why it refused; its stdout is discarded." -> "The hook's stderr is printed in the error message so it can say why it rejected the write; its stdout is discarded."
- [x] figurative-verbs-799 src/dogcat/write_hook.py:17 (Low, figurative-verbs): "A command that cannot start, times out or crashes rejects the write, so configured validation cannot silently stop running." -> "A command that cannot start, times out or crashes rejects the write, so configured validation cannot stop running without an error."
- [x] figurative-verbs-800 src/dogcat/write_hook.py:38 (Low, figurative-verbs): "Bound a hung hook so it cannot wedge every write." -> "Bound a hung hook so it cannot block every write."
- [x] term-drift-10.7 src/dogcat/write_hook.py:57 (Low, term-drift): """"The ``pre_write_hook`` refused the write, or could not be run." -> """"The ``pre_write_hook`` rejected the write, or could not be run."
- [x] figurative-verbs-801 src/dogcat/write_hook.py:67 (Low, figurative-verbs): "Feed stdin and drain stderr, keeping one extra byte to detect truncation." -> "Write stdin and read stderr, keeping one extra byte to detect truncation."
- [x] figurative-verbs-154 tabcomp.py:56 (Low, figurative-verbs): "The prog_name seen by Typer is "dcat.py", so the complete env var becomes _DCAT.PY_COMPLETE (Typer only replaces hyphens, not dots)." -> "The prog_name passed to Typer is "dcat.py", so the complete env var becomes _DCAT.PY_COMPLETE (Typer only replaces hyphens, not dots)."
- [x] figurative-verbs-1001 tests/cli_test_helpers.py:6 (Low, figurative-verbs): "Asserting only on ``result.stdout`` / ``result.exit_code`` lets a regression where the banner prints but the write is skipped pass silently." -> "Asserting only on ``result.stdout`` / ``result.exit_code`` lets a regression where the banner prints but the write is skipped pass the test."
- [x] fixtures-1 tests/conftest.py:22 (Low, fixtures): "`"GIT_AUTHOR_EMAIL": "test@test.com",`" -> "`"GIT_AUTHOR_EMAIL": "test@example.com",`"
- [x] fixtures-2 tests/conftest.py:24 (Low, fixtures): "`"GIT_COMMITTER_EMAIL": "test@test.com",`" -> "`"GIT_COMMITTER_EMAIL": "test@example.com",`"
- [x] term-drift-23.17 tests/conftest.py:37 (Low, term-drift): "the repo-local config overlay — making tests WRITE to the real" -> "the repo's local config — making tests WRITE to the real"
- [x] figurative-verbs-1002 tests/conftest.py:67 (Low, figurative-verbs): "The memos live at module scope and outlive a test." -> "The memos are module-level variables and are not cleared when a test ends."
- [x] term-drift-32.8 tests/test_archivable_partition.py:118 (Low, term-drift): """"Archivable when all relations inside candidate set."""" -> """"Archivable when all dependencies and links are inside the candidate set.""""
- [x] term-drift-32.9 tests/test_archivable_partition.py:130 (Low, term-drift): """"Archivable when no relations."""" -> """"Archivable when it has no dependencies or links.""""
- [x] figurative-verbs-1003 tests/test_archivable_partition.py:140 (Low, figurative-verbs): "The seam extracted in dogcat-27nu: JSONLStorage.archivable_partition just forwards to dogcat._archive.partition_archivable(candidates, self), which reads the graph through the ArchiveQueries protocol." -> "partition_archivable was extracted in dogcat-27nu: JSONLStorage.archivable_partition only calls dogcat._archive.partition_archivable(candidates, self), which reads the graph through the ArchiveQueries protocol."
- [x] term-drift-12.13 tests/test_archive.py:137 (Low, term-drift): "# Read and verify content — archive preserves full event history," -> "# Read and verify content — archive preserves all event records,"
- [x] figurative-verbs-1004 tests/test_archive.py:157 (Low, figurative-verbs): "Before the fix that KeyError escaped under the lock and aborted the whole command." -> "Before the fix that KeyError was not caught inside the locked section and aborted the whole command."
- [x] term-drift-12.14 tests/test_archive.py:549 (Low, term-drift): """"Test that archive preserves the full append-only event history."""" -> """"Test that archive preserves every event record.""""
- [x] term-drift-12.15 tests/test_archive.py:608 (Low, term-drift): """"Open issues that stay in the main file keep their event history."""" -> """"Open issues that stay in the main file keep their event records.""""
- [x] term-drift-27.13 tests/test_archive.py:833 (Low, term-drift): """"Archive must hold the storage lock so concurrent appends are not lost."""" -> """"Archive must hold the advisory lock so concurrent appends are not lost.""""
- [x] figurative-verbs-1005 tests/test_archive.py:838 (Low, figurative-verbs): "Regression for the data-loss race described in dogcat-3ogg: archive used to read+rewrite without holding the file lock, so a concurrent ``dcat new`` append landing between the read and the atomic-replace was clobbered." -> "Regression for the data-loss race described in dogcat-3ogg: archive used to read+rewrite without holding the advisory lock, so a concurrent ``dcat new`` append written between the read and the atomic-replace was overwritten."
- [x] figurative-verbs-1006 tests/test_archive.py:903 (Low, figurative-verbs): "Archive's atomic-replace fired outside the storage lock — a concurrent append could be silently clobbered" -> "Archive's atomic-replace ran without the advisory lock held — a concurrent append could be overwritten with no error"
- [x] figurative-verbs-1007 tests/test_archive.py:912 (Low, figurative-verbs): "Format drift in the archive writer (re-ordering, missing event records, extra whitespace) would slip through." -> "Format drift in the archive writer (re-ordering, missing event records, extra whitespace) would not fail any other test."
- [x] figurative-verbs-1008 tests/test_archive.py:914 (Low, figurative-verbs): "Users will eventually want to inspect old archives, so the archive file's contract must be lockable." -> "Users will eventually want to inspect old archives, so the archive file's format must be covered by a test."
- [x] figurative-verbs-1009 tests/test_archive.py:964 (Low, figurative-verbs): "The archive contract preserves history alongside the issue records — a regression that wrote only issues (or only events) would surface here." -> "The archive contract preserves history alongside the issue records — a regression that wrote only issues (or only events) would fail this test."
- [x] figurative-verbs-1010 tests/test_archive.py:1037 (Low, figurative-verbs): "Surfaces any archive-induced JSONL corruption that the file's per-line parse would miss (e.g. duplicate IDs, dependency records pointing at archived issues)." -> "Detects any archive-induced JSONL corruption that the file's per-line parse would miss (e.g. duplicate IDs, dependency records pointing at archived issues)."
- [x] figurative-verbs-1011 tests/test_archive.py:1061 (Low, figurative-verbs): "A record_type this dcat does not model stays in the live store." -> "A record whose record_type this dcat does not model is kept in issues.jsonl."
- [x] figurative-verbs-1012 tests/test_archive.py:1063 (Low, figurative-verbs): "It used to fall through ``classify_archived_line``'s issue branch, so one carrying a namespace/id that matched an archived issue was moved into the archive file as if it belonged to that issue." -> "It used to fall through ``classify_archived_line``'s issue branch, so one with a namespace/id that matched an archived issue was moved into the archive file as if it belonged to that issue."
- [x] figurative-verbs-1013 tests/test_archive.py:1065 (Low, figurative-verbs): "Nothing was lost, but the record left the store a newer dcat would look for it in (dogcat-68ij)." -> "Nothing was lost, but the record was removed from the store a newer dcat would look for it in (dogcat-68ij)."
- [x] figurative-verbs-1014 tests/test_archive.py:1121 (Low, figurative-verbs): "Racing a real clock would make the test flaky in the direction that hides the bug, so the clock is removed instead." -> "With a real clock the two runs could fall in different seconds and the test would pass with the bug present, so the clock is pinned instead."
- [x] figurative-verbs-1015 tests/test_archive.py:1132 (Low, figurative-verbs): "The filename carried second resolution and the writer replaces the destination rather than appending, so the second run's rename dropped the first run's records — which had already left ``issues.jsonl``, so nothing could recover them." -> "The filename's timestamp had second resolution and the writer replaces the destination rather than appending, so the second run's rename dropped the first run's records — which had already been removed from ``issues.jsonl``, so nothing could recover them."
- [x] figurative-verbs-1016 tests/test_archive.py:1213 (Low, figurative-verbs): "A file already sitting on the chosen name keeps its bytes." -> "An existing file with the chosen name keeps its bytes."
- [x] figurative-verbs-1017 tests/test_backfill.py:89 (Low, figurative-verbs): "Read the JSONL directly and verify the events landed on disk." -> "Read the JSONL directly and verify the events were written to disk."
- [x] figurative-verbs-1018 tests/test_backfill.py:99 (Low, figurative-verbs): "The previous assertion only checked the ``Dry run`` substring — it would still pass if dry-run silently wrote events." -> "The previous assertion only checked the ``Dry run`` substring — it would still pass if dry-run wrote events."
- [x] figurative-verbs-1019 tests/test_backfill.py:100 (Low, figurative-verbs): "Count event records before vs after to lock down the contract." -> "Count event records before vs after to assert that none were written."
- [x] figurative-verbs-1020 tests/test_backfill.py:163 (Low, figurative-verbs): "Read the event log directly and assert at least one ``updated`` event landed." -> "Read the event log directly and assert at least one ``updated`` event was written."
- [x] figurative-verbs-1021 tests/test_backfill.py:192 (Low, figurative-verbs): "The whole point of detecting *updates*: an update event must land." -> "The whole point of detecting *updates*: an update event must be written."
- [x] fixtures-3 tests/test_branch_write.py:36 (Low, fixtures): "`monkeypatch.setenv(f"GIT_{key}_EMAIL", "test@test.com")`" -> "`monkeypatch.setenv(f"GIT_{key}_EMAIL", "test@example.com")`"
- [x] figurative-verbs-1022 tests/test_branch_write.py:64 (Low, figurative-verbs): "The issue lands on main as a child commit; feature-x is untouched." -> "The issue is committed to main as a child commit; feature-x is untouched."
- [x] names-and-keys-106 tests/test_branch_write.py:82 (Low, names-and-keys:internal): "`def test_event_record_lands_with_issue(self, repo: GitRepo) -> None:`" -> "`def test_event_record_is_committed_with_issue(self, repo: GitRepo) -> None:`"
- [x] figurative-verbs-1023 tests/test_branch_write.py:97 (Low, figurative-verbs): "The target branch's config.toml decides the new issue's namespace." -> "The new issue's namespace is read from the target branch's config.toml."
- [x] names-and-keys-106.1 tests/test_branch_write.py:190 (Low, names-and-keys:internal): "`def test_mutation_lands_on_target(`" -> "`def test_mutation_is_committed_on_target(`"
- [x] figurative-verbs-1024 tests/test_branch_write.py:197 (Low, figurative-verbs): "Each command's change lands on main and not in the working tree." -> "Each command's change is committed to main and not written to the working tree."
- [x] names-and-keys-106.2 tests/test_branch_write.py:208 (Low, names-and-keys:internal): "`def test_dep_and_link_land_on_target(self, repo: GitRepo, tmp_path: Path) -> None:`" -> "`def test_dep_and_link_are_committed_on_target(self, repo: GitRepo, tmp_path: Path) -> None:`"
- [x] figurative-verbs-1025 tests/test_branch_write.py:272 (Low, figurative-verbs): "A record type this dcat doesn't model survives the write." -> "A record type this dcat doesn't model is still in the file after the write."
- [x] figurative-verbs-1026 tests/test_branch_write.py:369 (Low, figurative-verbs): "Merging the target into the current branch carries the new issue across." -> "Merging the target into the current branch adds the new issue to the current branch's store."
- [x] figurative-verbs-1027 tests/test_check_sdist.py:3 (Low, figurative-verbs): "The script guards what reaches PyPI, so the cases here are the two ways a release goes wrong: a swept-in cache directory and a tarball that grew past its ceiling (dogcat-sin0)." -> "The script checks what is published to PyPI, so the cases here are the two ways a release goes wrong: a cache directory included in the tarball and a tarball larger than its ceiling (dogcat-sin0)."
- [x] figurative-verbs-1028 tests/test_check_sdist.py:41 (Low, figurative-verbs): "Write a gzipped tarball whose members sit under a single root dir." -> "Write a gzipped tarball whose members are all under a single root dir."
- [x] figurative-verbs-1029 tests/test_check_sdist.py:71 (Low, figurative-verbs): "The include-list's own entries clear every check." -> "The include-list's own entries pass every check."
- [x] figurative-verbs-1030 tests/test_check_sdist.py:79 (Low, figurative-verbs): "`$(...)` strips the trailing newline, so counting with a bare `printf '%s'` reported one entry fewer than the tarball held." -> "`$(...)` strips the trailing newline, so counting with a bare `printf '%s'` reported one entry fewer than the tarball contained."
- [x] figurative-verbs-1031 tests/test_check_sdist.py:88 (Low, figurative-verbs): "Tarballs carrying what the include-list exists to keep out." -> "Tarballs containing what the include-list exists to keep out."
- [x] figurative-verbs-1032 tests/test_check_sdist.py:111 (Low, figurative-verbs): "Size is the first gate, so it fails before the entry check runs." -> "Size is checked first, so an oversized tarball fails before the entry check runs."
- [x] figurative-verbs-1033 tests/test_check_sdist.py:118 (Low, figurative-verbs): "An sdist holding no src/ passes size and entries while being useless." -> "An sdist containing no src/ passes the size and entry checks while being useless."
- [x] figurative-verbs-1034 tests/test_check_sdist.py:168 (Low, figurative-verbs): "An empty dist/ points at the build command instead of passing." -> "With an empty dist/ the script fails and prints the build command instead of passing."
- [x] term-drift-41.15 tests/test_cli_coverage.py:22 (Low, term-drift): "from stdout, so a UX rename or glyph change in the human output" -> "from stdout, so a UX rename or symbol change in the human output"
- [x] figurative-verbs-1035 tests/test_cli_coverage.py:165 (Low, figurative-verbs): "Regression for dogcat-26a4: ``if limit:`` falsy-checks silently skipped truncation when ``--limit 0`` was passed, and ``-1`` slipped through to ``issues[:-1]`` which drops the last item." -> "Regression for dogcat-26a4: ``if limit:`` falsy-checks skipped truncation with no error when ``--limit 0`` was passed, and ``-1`` was used as ``issues[:-1]``, which drops the last item."
- [x] figurative-verbs-1036 tests/test_cli_coverage.py:185 (Low, figurative-verbs): "--limit -1 fails non-zero instead of silently dropping a row." -> "--limit -1 fails non-zero instead of dropping an issue and exiting 0."
- [x] term-drift-33.3 tests/test_cli_coverage.py:3003 (Low, term-drift): """"Test removing a blocks relationship with --remove-blocks."""" -> """"Test removing another issue's dependency on this one with --remove-blocks.""""
- [x] term-drift-33.4 tests/test_cli_coverage.py:3018 (Low, term-drift): "# Remove blocks relationship" -> "# Remove the dependency"
- [x] term-drift-33.5 tests/test_cli_coverage.py:3033 (Low, term-drift): "# Verify blocks relationship is gone" -> "# Verify the dependency is gone"
- [x] figurative-verbs-1037 tests/test_cli_coverage.py:3431 (Low, figurative-verbs): "The "(0)" in the header carries the empty state now." -> "The "(0)" in the header is now the only text that says the section is empty."
- [x] figurative-verbs-1038 tests/test_cli_coverage.py:4005 (Low, figurative-verbs): "A broken _cmd_* import must not collapse the whole CLI." -> "A broken _cmd_* import must not stop the other commands from being registered."
- [x] figurative-verbs-1039 tests/test_cli_coverage.py:4014 (Low, figurative-verbs): "A failing module is logged and skipped; other modules survive." -> "A failing module is logged and skipped; other modules stay registered."
- [x] figurative-verbs-1040 tests/test_cli_coverage.py:4026 (Low, figurative-verbs): "Should not raise — failure is logged and swallowed." -> "Should not raise — the failure is caught and logged as a warning."
- [x] figurative-verbs-1041 tests/test_cli_helpers.py:3 (Low, figurative-verbs): "``apply_to_each`` powers every multi-id CLI op (``dcat close A B C``, ``dcat reopen``, ``dcat inbox close/delete/reject``)." -> "``apply_to_each`` runs the per-id loop of every multi-id CLI op (``dcat close A B C``, ``dcat reopen``, ``dcat inbox close/delete/reject``)."
- [x] figurative-verbs-1042 tests/test_cli_helpers.py:36 (Low, figurative-verbs): "A leaked ``True`` from another test would change the error format (``{"error": ...}`` instead of ``Error: ...``) and make assertions on stderr brittle." -> "A ``True`` that another test set and did not reset would change the error format (``{"error": ...}`` instead of ``Error: ...``) and make assertions on stderr brittle."
- [x] names-and-keys-110 tests/test_cli_helpers.py:62 (Low, names-and-keys:internal): "`def test_empty_id_list_returns_false_silently(`" -> "`def test_empty_id_list_returns_false_and_prints_nothing(`"
- [x] figurative-verbs-1043 tests/test_cli_helpers.py:79 (Low, figurative-verbs): "Aborting on the first error would silently leave #4 and #5 untouched." -> "Aborting on the first error would leave #4 and #5 unprocessed and print nothing about them."
- [x] figurative-verbs-1044 tests/test_cli_helpers.py:117 (Low, figurative-verbs): "Single failure in a long list still flips the return." -> "A single failure in a long list still makes the return value True."
- [x] figurative-verbs-1045 tests/test_cli_helpers.py:225 (Low, figurative-verbs): "Regression: ``if priority:`` would have silently treated p=0 (Critical) as "no filter"." -> "Regression: ``if priority:`` would have treated p=0 (Critical) as "no filter" with no error."
- [x] figurative-verbs-1046 tests/test_cli_helpers.py:477 (Low, figurative-verbs): "Label propagates into the error message." -> "The label is included in the error message."
- [x] figurative-verbs-1047 tests/test_cli_helpers.py:482 (Low, figurative-verbs): "The decorator that lets per-command CLIs accept --namespace silently." -> "The decorator that lets per-command CLIs accept --namespace and drop its value without printing anything."
- [x] figurative-verbs-1048 tests/test_cmd_close.py:166 (Low, figurative-verbs): "Storage already rejects this — this test pins the contract at the CLI seam so a regression that bypassed the storage guard (for example, a CLI helper that called a different API) would be caught instead of silently overwriting the tombstone's forensics with closed_at/closed_by." -> "Storage already rejects this — this test asserts the same through the CLI command, so a regression that bypassed the storage check (for example, a CLI helper that called a different API) would fail here instead of overwriting the tombstone's deletion record with closed_at/closed_by and exiting 0."
- [x] figurative-verbs-1049 tests/test_cmd_close.py:208 (Low, figurative-verbs): "Documents the current contract: a second close on the same issue is rejected (rather than silently re-stamping closed_at)." -> "Closing an already-closed issue exits 0. Documents the current contract: storage.close returns a closed issue unchanged, so a second close does not set closed_at again. If a future change rejects a second close, flip this assertion. (dogcat-5o1m)"
- [x] figurative-verbs-1050 tests/test_cmd_close.py:231 (Low, figurative-verbs): "Either accepted (idempotent) or rejected — both lock down the current behaviour." -> "Either accepted (idempotent) or rejected — asserting either one tests the current behaviour."
- [x] figurative-verbs-1051 tests/test_cmd_close.py:232 (Low, figurative-verbs): "Today the CLI wraps storage.close which accepts a re-close; assert that here so a regression that rejects becomes visible." -> "Today the CLI wraps storage.close which accepts a re-close; assert that here so a regression that rejects fails this test."
- [x] figurative-verbs-1052 tests/test_cmd_comment.py:57 (Low, figurative-verbs): "git/gh/hg all use -m for messages, so callers reach for it by reflex; rejecting it silently lost comments before (dogcat-3qt2)." -> "git/gh/hg all use -m for messages, so callers type it by reflex; before the alias, `-m` exited 2 with "No such option" and callers that did not check the exit code lost the comment (dogcat-3qt2)."
- [x] figurative-verbs-1053 tests/test_cmd_comment.py:316 (Low, figurative-verbs): "Comments must survive close/reopen/archive/rename-namespace." -> "Comments must be kept through close/reopen/archive/rename-namespace."
- [x] figurative-verbs-1054 tests/test_cmd_comment.py:324 (Low, figurative-verbs): "Three comments added across status transitions all survive." -> "Three comments added across status transitions are all kept."
- [x] figurative-verbs-1055 tests/test_cmd_comment.py:490 (Low, figurative-verbs): "The surviving comment keeps its id; the new one takes c3." -> "The remaining comment keeps its id; the new one is numbered c3."
- [x] figurative-verbs-1056 tests/test_cmd_comment.py:495 (Low, figurative-verbs): "Deleting a middle comment still numbers past the highest survivor." -> "After a middle comment is deleted, the next one is still numbered above the highest remaining id."
- [x] figurative-verbs-1057 tests/test_cmd_config.py:619 (Low, figurative-verbs): "`dcat config get` reads `unset_value` / `unset_computed` and falls back to "no value" when neither is present — silently, so a key added without either would report nothing and look broken rather than fail." -> "`dcat config get` reads `unset_value` / `unset_computed` and reports "no value" when neither is present, without an error about the missing declaration, so a key added without either would report nothing and look broken rather than fail."
- [x] term-drift-22.32 tests/test_cmd_config.py:666 (Low, term-drift): """"`dcat config --global` writes to the user-global config file."""" -> """"`dcat config --global` writes to the global config file.""""
- [x] figurative-verbs-1058 tests/test_cmd_config.py:836 (Low, figurative-verbs): "Keys in the global file that the runtime never reads stay hidden." -> "Keys in the global file that the runtime never reads are not listed."
- [x] figurative-verbs-1059 tests/test_cmd_config.py:942 (Low, figurative-verbs): "A typo must not silently succeed." -> "A misspelled key must exit non-zero."
- [x] figurative-verbs-1060 tests/test_cmd_config.py:952 (Low, figurative-verbs): "The unknown-key error survives --json, which reshapes stderr." -> "The unknown-key error is still reported with --json, as a JSON object on stderr."
- [x] names-and-keys-108 tests/test_cmd_config.py:987 (Low, names-and-keys:internal): "`def test_unset_namespace_json_carries_the_resolved_namespace(`" -> "`def test_unset_namespace_json_contains_the_resolved_namespace(`"
- [x] figurative-verbs-1061 tests/test_cmd_config.py:990 (Low, figurative-verbs): "The same value reaches --json, under the shared shape." -> "The same value is printed with --json, under the shared shape."
- [x] figurative-verbs-1062 tests/test_cmd_config.py:1113 (Low, figurative-verbs): "`default_storage` lives only in the global file; read it there." -> "`default_storage` is stored only in the global file; read it there."
- [x] figurative-verbs-1063 tests/test_cmd_config.py:1115 (Low, figurative-verbs): "`load_config` never opens the global file, so `key not in config` was always true and a global value steering storage resolution for every repo on the machine reported "(unset)" — the opposite of the truth." -> "`load_config` never opens the global file, so `key not in config` was always true and `dcat config get` printed "(unset)" for a global value that is used to find the store in every repo on the machine — the opposite of the truth."
- [x] names-and-keys-104 tests/test_cmd_config.py:1146 (Low, names-and-keys:internal): "`def test_repo_value_wins_over_global_for_a_shared_key(`" -> "`def test_repo_value_takes_precedence_over_global_for_a_shared_key(`"
- [x] figurative-verbs-1064 tests/test_cmd_config.py:1149 (Low, figurative-verbs): "Repo config beats the global file, as `dcat config list` merges it." -> "Repo config takes precedence over the global file, as `dcat config list` merges it."
- [x] figurative-verbs-1065 tests/test_cmd_config.py:1187 (Low, figurative-verbs): "The known/unknown split holds on `--global` too." -> "`--global` also exits 0 for a known key and 1 for an unknown one."
- [x] figurative-verbs-1066 tests/test_cmd_create.py:72 (Low, figurative-verbs): "Persisted record must carry every flag — banner-only assertions would pass even if create() silently dropped flags." -> "The persisted record must contain every flag's value — banner-only assertions would pass even if create() dropped flags without an error."
- [x] term-drift-7.18 tests/test_cmd_create.py:799 (Low, term-drift): """"Test creating an issue with a parent (subtask)."""" -> """"Test creating an issue with a parent (child issue).""""
- [x] term-drift-7.19 tests/test_cmd_create.py:822 (Low, term-drift): "# Create subtask with parent" -> "# Create child issue with parent"
- [x] term-drift-7.20 tests/test_cmd_create.py:868 (Low, term-drift): "# Create subtask with partial (hash-only) parent ID" -> "# Create child issue with partial (hash-only) parent ID"
- [x] fixtures-6 tests/test_cmd_create.py:948 (Low, fixtures): "`"explicit@test.com",`" -> "`"explicit@example.com",`"
- [x] fixtures-7 tests/test_cmd_create.py:956 (Low, fixtures): "`assert data["owner"] == "explicit@test.com"`" -> "`assert data["owner"] == "explicit@example.com"`"
- [x] copula-dressing-21 tests/test_cmd_create.py:1360 (Low, copula-dressing): "Every value the help and completion offer still round-trips." -> "Every value in the help text and the completions still round-trips."
- [x] copula-dressing-23 tests/test_cmd_create.py:1385 (Low, copula-dressing): "Completion, help text and parser have to offer the same set." -> "Completions, help text and parser must have the same set of values."
- [x] copula-dressing-24 tests/test_cmd_doctor.py:45 (Low, copula-dressing): "Avoids substring-matching glyphs (✓/✗) on the human output — the structured output exposes per-check ``passed`` booleans and an overall ``status`` field." -> "Avoids substring-matching symbols (✓/✗) on the human output — the structured output contains per-check ``passed`` booleans and an overall ``status`` field."
- [x] term-drift-9.13 tests/test_cmd_doctor.py:137 (Low, term-drift): """"Test doctor command with corrupted JSONL file."""" -> """"Test doctor command with JSONL file that contains a malformed line.""""
- [x] figurative-verbs-1067 tests/test_cmd_doctor.py:251 (Low, figurative-verbs): "Regression for dogcat-5ctk: previously the parse error was swallowed and the doctor reported success while the user's settings were silently ignored." -> "Regression for dogcat-5ctk: previously the parse error was caught and not reported, and the doctor reported success while the user's settings were ignored."
- [x] figurative-verbs-1068 tests/test_cmd_doctor.py:306 (Low, figurative-verbs): "All populated fields surface in the legacy dict shape." -> "All populated fields are included in the legacy dict shape."
- [x] figurative-verbs-1069 tests/test_cmd_doctor.py:347 (Low, figurative-verbs): "Hand-write a dependency record pointing at a non-existent issue, the way a hand-edit or merge artifact would surface a dangling dep." -> "Hand-write a dependency record pointing at a non-existent issue, the way a hand-edit or a merge would create a dangling dep."
- [x] figurative-verbs-1070 tests/test_cmd_doctor.py:367 (Low, figurative-verbs): "Re-run doctor: the data_integrity check that surfaced the dangling dep must now pass." -> "Re-run doctor: the data_integrity check that reported the dangling dep must now pass."
- [x] term-drift-12.16 tests/test_cmd_doctor.py:376 (Low, term-drift): "append-only store. Hand-editing it corrupts the audit log that the" -> "append-only store. Hand-editing it corrupts the event log that the"
- [x] copula-dressing-25 tests/test_cmd_doctor.py:1109 (Low, copula-dressing): "With the flag, JSON output exposes the id_distribution rows." -> "With the flag, JSON output contains the id_distribution rows."
- [x] term-drift-5.24 tests/test_cmd_doctor.py:1142 (Low, term-drift): """"A tiny database is well below the 5% cumulative threshold."""" -> """"A tiny store is well below the 5% cumulative threshold.""""
- [x] figurative-verbs-1071 tests/test_cmd_doctor.py:1165 (Low, figurative-verbs): "``doctor --post-merge`` must surface a clear skip reason instead of silent pass." -> "``doctor --post-merge`` must report a clear skip reason instead of passing with no message."
- [x] figurative-verbs-1072 tests/test_cmd_doctor.py:1167 (Low, figurative-verbs): "Regression for dogcat-40t6: when not in a git repo, or when .dogcats is outside the repo root, the concurrent-edit detector silently no-op'd, so the user thought no concurrent edits were detected." -> "Regression for dogcat-40t6: when not in a git repo, or when .dogcats is outside the repo root, the concurrent-edit detector did not run and printed nothing, so the user thought no concurrent edits were detected."
- [x] figurative-verbs-1073 tests/test_cmd_doctor.py:1202 (Low, figurative-verbs): "When .dogcats is outside the repo root, surface a skip reason." -> "When .dogcats is outside the repo root, report a skip reason."
- [x] names-and-keys-115 tests/test_cmd_example_md.py:31 (Low, names-and-keys:internal): "`def test_in_review_precedes_the_closure_gate(self) -> None:`" -> "`def test_in_review_precedes_the_closing_approval(self) -> None:`"
- [x] term-drift-34.5 tests/test_cmd_example_md.py:53 (Low, term-drift): "stricter rule is not the right default to ship to every project that" -> "opinionated rule is not the right default to ship to every project that"
- [x] figurative-verbs-1074 tests/test_cmd_example_md.py:63 (Low, figurative-verbs): "The rule it qualifies must still be present, or the bound is orphaned." -> "The rule it qualifies must still be present, or the bound refers to nothing."
- [x] term-drift-13.930 tests/test_cmd_graph.py:234 (Low, term-drift): "`class TestGraphWithParentLoop:`" -> "`class TestGraphWithParentCycle:`"
- [x] term-drift-13.12 tests/test_cmd_graph.py:235 (Low, term-drift): """"dcat graph shows issues on a parent loop next to ordinary roots." -> """"dcat graph shows issues in a parent cycle next to ordinary roots."
- [x] term-drift-13.13 tests/test_cmd_graph.py:237 (Low, term-drift): "``update`` refuses loops, so the loop is written through the storage" -> "``update`` refuses cycles, so the cycle is written through the storage"
- [x] term-drift-13.931 tests/test_cmd_graph.py:241 (Low, term-drift): "`def test_loop_members_and_their_children_shown(self, tmp_path: Path) -> None:`" -> "`def test_cycle_members_and_their_children_shown(self, tmp_path: Path) -> None:`"
- [x] figurative-verbs-1075 tests/test_cmd_graph.py:242 (Low, figurative-verbs): "Loop issues, an issue hanging off the loop, and a plain tree all print." -> "Issues in the cycle, an issue whose parent is in the cycle, and a plain tree are all printed."
- [x] figurative-verbs-1076 tests/test_cmd_history.py:149 (Low, figurative-verbs): "Every event carries a title, so the timeline needs no store." -> "Every event has a title, so the history is printed without loading the store."
- [x] term-drift-22.33 tests/test_cmd_init.py:468 (Low, term-drift): """"init warns when a new local store shadows the global fallback." -> """"init warns when a new local store hides the global default store."
- [x] figurative-verbs-1077 tests/test_cmd_init.py:470 (Low, figurative-verbs): "Without the warning, `dcat init` in a directory that resolves to the global default_storage silently re-roots every command: `dcat list` shows an empty database while the issues stay in the shared store." -> "Without the warning, `dcat init` in a directory that resolves to the global default_storage makes every command there use the new local store, and nothing tells the user: `dcat list` shows an empty store while the issues stay in the shared store."
- [x] figurative-verbs-1078 tests/test_cmd_init.py:525 (Low, figurative-verbs): "Plain init with no global config stays quiet." -> "Plain init with no global config prints no warning."
- [x] figurative-verbs-1079 tests/test_cmd_init.py:539 (Low, figurative-verbs): "Re-running init where a local store already resolves stays quiet." -> "Re-running init where a local store already resolves prints no warning."
- [x] term-drift-38.4 tests/test_cmd_list.py:63 (Low, term-drift): "# An epic with a child task — exclude-type should hide the epic only." -> "# An epic with a child issue — exclude-type should hide the epic only."
- [x] term-drift-7.21 tests/test_cmd_list.py:642 (Low, term-drift): """"Test list --tree indents subtasks under their parents."""" -> """"Test list --tree indents child issues under their parents.""""
- [x] term-drift-7.22 tests/test_cmd_list.py:663 (Low, term-drift): "# Create subtask with parent" -> "# Create child issue with parent"
- [x] term-drift-7.23 tests/test_cmd_list.py:682 (Low, term-drift): "# Subtask should be indented (has leading spaces before it)" -> "# Child issue should be indented (has leading spaces before it)"
- [x] term-drift-7.24 tests/test_cmd_list.py:685 (Low, term-drift): "assert subtask_line.startswith("  "), "Subtask should be indented"" -> "assert subtask_line.startswith("  "), "Child issue should be indented""
- [x] term-drift-7.25 tests/test_cmd_list.py:1466 (Low, term-drift): """"Children of deferred parents are shown as preview subtasks."""" -> """"Children of deferred parents are shown as preview child issues.""""
- [x] term-drift-7.26 tests/test_cmd_list.py:1480 (Low, term-drift): "# Children should be visible as preview subtasks" -> "# Children should be visible as preview child issues"
- [x] term-drift-7.27 tests/test_cmd_list.py:1559 (Low, term-drift): "# No hidden subtasks annotation when expanded" -> "# No hidden descendants annotation when expanded"
- [x] term-drift-7.28 tests/test_cmd_list.py:1591 (Low, term-drift): """"Legend shows hidden count only for non-previewed subtasks."""" -> """"Legend shows hidden count only for descendants that are not previewed.""""
- [x] term-drift-36.12 tests/test_cmd_list.py:1758 (Low, term-drift): """"Test list with positional argument as shorthand for --parent."""" -> """"Test list with positional argument with the same effect as --parent.""""
- [x] term-drift-13.932 tests/test_cmd_list.py:2186 (Low, term-drift): "`class TestListWithParentLoop:`" -> "`class TestListWithParentCycle:`"
- [x] figurative-verbs-1080 tests/test_cmd_list.py:2187 (Low, figurative-verbs): "dcat list finishes when the store holds a parent loop." -> "dcat list finishes when the store contains a parent cycle."
- [x] term-drift-13.14 tests/test_cmd_list.py:2189 (Low, term-drift): "``update`` refuses loops, so the loop is written through the storage" -> "``update`` refuses cycles, so the cycle is written through the storage"
- [x] term-drift-13.933 tests/test_cmd_list.py:2193 (Low, term-drift): "`def _store_with_loop(self, tmp_path: Path) -> Path:`" -> "`def _store_with_cycle(self, tmp_path: Path) -> Path:`"
- [x] term-drift-13.934 tests/test_cmd_list.py:2217 (Low, term-drift): "`def test_list_finishes_and_shows_loop(`" -> "`def test_list_finishes_and_shows_cycle(`"
- [x] term-drift-13.15 tests/test_cmd_list.py:2220 (Low, term-drift): """"The deferred issue on the loop and the plain issue are listed."""" -> """"The deferred issue in the cycle and the plain issue are listed.""""
- [x] term-drift-13.935 tests/test_cmd_list.py:2233 (Low, term-drift): "`def test_ready_and_list_both_show_open_issue_on_loop_with_deferred(`" -> "`def test_ready_and_list_both_show_open_issue_in_cycle_with_deferred(`"
- [x] term-drift-13.16 tests/test_cmd_list.py:2236 (Low, term-drift): """"Issues on one loop are not under each other, in either command."""" -> """"Issues in one cycle are not under each other, in either command.""""
- [x] term-drift-13.936 tests/test_cmd_list.py:2248 (Low, term-drift): "`def test_ready_and_list_both_hide_issue_below_loop_with_deferred(`" -> "`def test_ready_and_list_both_hide_issue_below_cycle_with_deferred(`"
- [x] figurative-verbs-1081 tests/test_cmd_list.py:2251 (Low, figurative-verbs): "An issue hanging off the loop is under the deferred one in both." -> "An issue whose parent is in the cycle is under the deferred one in both."
- [x] term-drift-13.937 tests/test_cmd_list.py:2275 (Low, term-drift): "`def test_two_deferred_issues_on_one_loop_both_listed(self, tmp_path: Path) -> None:`" -> "`def test_two_deferred_issues_in_one_cycle_both_listed(self, tmp_path: Path) -> None:`"
- [x] term-drift-13.17 tests/test_cmd_list.py:2276 (Low, term-drift): """"Deferred issues on the same loop do not hide each other."""" -> """"Deferred issues in the same cycle do not hide each other.""""
- [x] term-drift-36.13 tests/test_cmd_misc.py:240 (Low, term-drift): "shortcuts whose positional argument is an integer limit." -> "aliases whose positional argument is an integer limit."
- [x] figurative-verbs-1082 tests/test_cmd_misc.py:340 (Low, figurative-verbs): "Regression: the list-view filter options are declared once via the shared Annotated aliases in cli/_list_options; the ``typer.Option`` metadata (flags, help, completion) lives in the annotation, so the alias cloner must resolve annotations (eval_str) or the ``-t`` short flag is lost and Typer regenerates a plain ``--issue-type``." -> "Regression: the list-view filter options are declared once via the shared Annotated aliases in cli/_list_options; the ``typer.Option`` metadata (flags, help, completion) is in the annotation, so the alias cloner must resolve annotations (eval_str) or the ``-t`` short flag is lost and Typer regenerates a plain ``--issue-type``."
- [x] copula-dressing-26 tests/test_cmd_misc.py:372 (Low, copula-dressing): "The workflow list commands expose the shared options' short flags." -> "The workflow list commands have the shared options' short flags."
- [x] figurative-verbs-1083 tests/test_cmd_prime.py:26 (Low, figurative-verbs): "Rich force-enables colour when it sees GITHUB_ACTIONS=true, so help output carries them in CI and nowhere else." -> "Rich force-enables colour when GITHUB_ACTIONS=true is set, so help output contains them in CI and nowhere else."
- [x] term-drift-22.34 tests/test_cmd_prime.py:93 (Low, term-drift): """"prime names the active store and namespace in global-fallback mode." -> """"prime names the active store and namespace when the global default store is used."
- [x] figurative-verbs-1084 tests/test_cmd_prime.py:95 (Low, figurative-verbs): "An agent primed in a directory with no visible store must learn where its issues actually go and how to opt out." -> "An agent primed in a directory where no local store is found must be told which store its issues are written to and how to opt out."
- [x] figurative-verbs-1085 tests/test_cmd_prime.py:196 (Low, figurative-verbs): "Defer an epic and its children vanish from both, which "children are NOT blocked by their parent" denies." -> "Defer an epic and its children are left out of both, which "children are NOT blocked by their parent" denies."
- [x] figurative-verbs-1086 tests/test_cmd_prime.py:221 (Low, figurative-verbs): "`dcat ready` drops them all; `dcat list` still previews up to MAX_PREVIEW_SUBTASKS (3) under the parent and counts the rest, which is why the caveat says "previewing up to 3" rather than claiming they vanish." -> "`dcat ready` drops them all; `dcat list` still previews up to MAX_PREVIEW_SUBTASKS (3) under the parent and counts the rest, which is why the caveat says "previewing up to 3" rather than claiming none are shown."
- [x] figurative-verbs-1087 tests/test_cmd_prime.py:291 (Low, figurative-verbs): "At the default width Typer clips the option column with an ellipsis, which silently hid `minimal` from the priority list." -> "At the default width Typer clips the option column with an ellipsis, which cut `minimal` from the priority list."
- [x] figurative-verbs-1088 tests/test_cmd_prime.py:298 (Low, figurative-verbs): "Both --status helps carry the full STATUS_OPTIONS set." -> "Both --status help texts contain the full STATUS_OPTIONS set."
- [x] figurative-verbs-1089 tests/test_cmd_prime.py:343 (Low, figurative-verbs): "`with_ns_shim` copied raw annotation strings, so Typer resolved the shared `_list_options` aliases against `_helpers`' globals — which do not import them — and silently regenerated a default option." -> "`with_ns_shim` copied raw annotation strings, so Typer resolved the shared `_list_options` aliases against `_helpers`' globals — which do not import them — and regenerated a default option without raising an error."
- [x] term-drift-36.14 tests/test_cmd_prime.py:356 (Low, term-drift): """"defer, close and the status shortcuts all use --json."""" -> """"defer, close and the status list commands all use --json.""""
- [x] copula-dressing-27 tests/test_cmd_prime.py:359 (Low, copula-dressing): "dcat {command} --help does not offer --json" -> "dcat {command} --help does not list --json"
- [x] figurative-verbs-1090 tests/test_cmd_prime.py:365 (Low, figurative-verbs): "The alias's help reaches the rendered page, not just the source." -> "The alias's help is in the rendered page, not just the source."
- [x] names-and-keys-116 tests/test_cmd_random.py:82 (Low, names-and-keys:internal): "`def test_random_honors_label_filter(self, tmp_path: Path) -> None:`" -> "`def test_random_applies_label_filter(self, tmp_path: Path) -> None:`"
- [x] names-and-keys-116.1 tests/test_cmd_random.py:108 (Low, names-and-keys:internal): "`def test_random_honors_closed_filter(self, tmp_path: Path) -> None:`" -> "`def test_random_applies_closed_filter(self, tmp_path: Path) -> None:`"
- [x] term-drift-9.14 tests/test_cmd_repair_jsonl.py:43 (Low, term-drift): """"Dry-run lists bad lines but does not modify any file."""" -> """"Dry-run lists malformed lines but does not modify any file.""""
- [x] term-drift-9.15 tests/test_cmd_repair_jsonl.py:60 (Low, term-drift): """"Repair moves bad lines to a sidecar and compacts the source file."""" -> """"Repair moves malformed lines to a sidecar and compacts the source file.""""
- [x] names-and-keys-109 tests/test_cmd_repair_jsonl.py:115 (Low, names-and-keys:internal): "`def test_doctor_surfaces_bad_line_count(self, tmp_path: Path) -> None:`" -> "`def test_doctor_prints_malformed_line_count(self, tmp_path: Path) -> None:`"
- [x] term-drift-30.34 tests/test_cmd_repair_jsonl.py:132 (Low, term-drift): """"A kind from a newer dcat is not damage, so repair leaves it alone." -> """"A record type from a newer dcat is not damage, so repair leaves it alone."
- [x] term-drift-9.16 tests/test_cmd_repair_jsonl.py:134 (Low, term-drift): "It used to count as a bad line: repair copied it to the ``.bad``" -> "It used to count as a malformed line: repair copied it to the ``.bad``"
- [x] figurative-verbs-1091 tests/test_cmd_search_helpers.py:11 (Low, figurative-verbs): "Lock down the snippet-extraction edges." -> "Test the edge cases of snippet extraction."
- [x] term-drift-41.16 tests/test_cmd_show.py:190 (Low, term-drift): "# Children should use rich formatting with status emoji and type" -> "# Children should use rich formatting with status symbol and type"
- [x] term-drift-41.17 tests/test_cmd_show.py:191 (Low, term-drift): "assert "●" in result.stdout  # open status emoji" -> "assert "●" in result.stdout  # open status symbol"
- [x] figurative-verbs-1092 tests/test_cmd_show.py:219 (Low, figurative-verbs): "Separator carries the ID of the next issue" -> "Separator contains the ID of the next issue"
- [x] figurative-verbs-1093 tests/test_cmd_show.py:690 (Low, figurative-verbs): "point at an ID the event log has never seen" -> "point at an ID that has no records in the event log"
- [x] figurative-verbs-1094 tests/test_cmd_show.py:879 (Low, figurative-verbs): "Grouping by issue must not leak one issue's events into another." -> "Grouping by issue must not list one issue's events under another."
- [x] term-drift-42.7 tests/test_cmd_stage.py:71 (Low, term-drift): """"Load the staged blob into a scratch store for assertions."""" -> """"Load the staged blob into a scratch copy for assertions.""""
- [x] names-and-keys-108.1 tests/test_cmd_stage.py:120 (Low, names-and-keys:internal): "`def test_blob_carries_events_comments_close_and_deps(`" -> "`def test_blob_contains_events_comments_close_and_deps(`"
- [x] figurative-verbs-1095 tests/test_cmd_stage.py:123 (Low, figurative-verbs): "Every record naming X reaches the index, and nothing of Y's does." -> "Every record naming X is staged, and none of Y's are."
- [x] figurative-verbs-1096 tests/test_cmd_stage.py:162 (Low, figurative-verbs): "The first stage appends X's lines; the second must not append Y's after them but restore the working file's order, or git keeps showing a diff that dcat diff cannot see (dogcat-3sf5)." -> "The first stage appends X's lines; the second must not append Y's after them but restore the working file's order, or git keeps showing a diff that dcat diff does not report (dogcat-3sf5)."
- [x] names-and-keys-108.2 tests/test_cmd_stage.py:186 (Low, names-and-keys:internal): "`def test_commit_carries_staged_issue_only(self, repo: Path) -> None:`" -> "`def test_commit_contains_staged_issue_only(self, repo: Path) -> None:`"
- [x] names-and-keys-107.1 tests/test_cmd_stage.py:198 (Low, names-and-keys:internal): "`class TestHeldBackEdges:`" -> "`class TestRecordsNotStaged:`"
- [x] term-drift-18.15 tests/test_cmd_stage.py:199 (Low, term-drift): """"An edge to an uncommitted, unstaged issue is left out."""" -> """"A dependency or link to an uncommitted, unstaged issue is not staged.""""
- [x] names-and-keys-107 tests/test_cmd_stage.py:201 (Low, names-and-keys:internal): "`def test_edge_to_uncommitted_issue_held_back(`" -> "`def test_dependency_on_uncommitted_issue_not_staged(`"
- [x] names-and-keys-107.2 tests/test_cmd_stage.py:226 (Low, names-and-keys:internal): "`def test_held_back_edge_named_in_text_output(self, repo: Path) -> None:`" -> "`def test_dependency_not_staged_is_named_in_text_output(self, repo: Path) -> None:`"
- [x] term-drift-18.16 tests/test_cmd_stage.py:227 (Low, term-drift): """"The human output names the held-back edge and the missing id."""" -> """"The human output names the dependency that is not staged and the missing id.""""
- [x] names-and-keys-107.3 tests/test_cmd_stage.py:237 (Low, names-and-keys:internal): "`def test_restage_with_only_held_edge_left(self, repo: Path) -> None:`" -> "`def test_restage_with_only_unstaged_dependency_left(self, repo: Path) -> None:`"
- [x] figurative-verbs-1097 tests/test_cmd_stage.py:238 (Low, figurative-verbs): "A second stage does not claim X is clean while its edge waits." -> "A second stage does not claim X is clean while its dependency is still not staged."
- [x] term-drift-18.17 tests/test_cmd_stage.py:252 (Low, term-drift): """"Passing both endpoints in one call stages the edge."""" -> """"Passing both endpoints in one call stages the dependency.""""
- [x] term-drift-18.18 tests/test_cmd_stage.py:294 (Low, term-drift): """"X's changes, including a removed edge, stage; Y's stay unstaged."""" -> """"X's changes, including a removed dependency, stage; Y's stay unstaged.""""
- [x] figurative-verbs-1098 tests/test_cmd_stage.py:342 (Low, figurative-verbs): "An id the store does not hold exits non-zero." -> "An id that is not in the store exits non-zero."
- [x] figurative-verbs-1099 tests/test_cmd_stage.py:361 (Low, figurative-verbs): "A store with no enclosing repository is refused, not silently skipped." -> "A store with no enclosing repository exits 1 with an error, instead of being skipped with no message."
- [x] figurative-verbs-1100 tests/test_cmd_stage.py:414 (Low, figurative-verbs): "Appended lines never fuse onto a base whose last line lacks a newline." -> "When the base's last line lacks a newline, one is added before the appended lines."
- [x] term-drift-30.35 tests/test_cmd_stage.py:450 (Low, term-drift): """"A record kind this dcat does not model is left in the working tree."""" -> """"A record type this dcat does not model is left in the working tree.""""
- [x] term-drift-36.15 tests/test_cmd_stale.py:249 (Low, term-drift): """"Test stale with positional duration shorthand."""" -> """"Test stale with a positional duration.""""
- [x] term-drift-7.29 tests/test_cmd_update.py:246 (Low, term-drift): """"Test updating an issue's parent to make it a subtask."""" -> """"Test updating an issue's parent to make it a child issue.""""
- [x] figurative-verbs-1101 tests/test_cmd_update.py:1165 (Low, figurative-verbs): "A sentinel status must not reach storage." -> "A sentinel status must not be written to storage."
- [x] copula-dressing-22 tests/test_cmd_update.py:1230 (Low, copula-dressing): "Every value the help and completion offer still round-trips." -> "Every value in the help text and the completions still round-trips."
- [x] term-drift-13.938 tests/test_cmd_update.py:1283 (Low, term-drift): "`class TestCLIUpdateParentLoop:`" -> "`class TestCLIUpdateParentCycle:`"
- [x] term-drift-13.18 tests/test_cmd_update.py:1284 (Low, term-drift): """"dcat update refuses a parent that would close a parent loop."""" -> """"dcat update refuses a parent that would close a parent cycle.""""
- [x] term-drift-13.939 tests/test_cmd_update.py:1302 (Low, term-drift): "`def test_loop_refused(self, tmp_path: Path, target: str) -> None:`" -> "`def test_cycle_refused(self, tmp_path: Path, target: str) -> None:`"
- [x] term-drift-3.9 tests/test_cmd_workflow.py:354 (Low, term-drift): "`get_blocked_issues` keys off unfinished dependencies and ignores" -> "`get_blocked_issues` tests the status of each dependency's target and ignores"
- [x] figurative-verbs-1102 tests/test_cmd_workflow.py:356 (Low, figurative-verbs): "So an issue set to the `blocked` status with no dependencies falls out of both lists, and the old header "Blocked (N):" invited the reader to compare two counts that never described the same set." -> "So an issue set to the `blocked` status with no dependencies is in neither list, and the old header "Blocked (N):" led the reader to compare two counts that never described the same set."
- [x] term-drift-36.16 tests/test_cmd_workflow.py:773 (Low, term-drift): """"Test ir and ip status listing shortcut commands."""" -> """"Test the ir and ip aliases of the status list commands.""""
- [x] term-drift-36.17 tests/test_cmd_workflow.py:968 (Low, term-drift): """"Test defer shortcut command."""" -> """"Test the defer command.""""
- [x] term-drift-36.18 tests/test_cmd_workflow.py:1132 (Low, term-drift): """"Test mark-manual shortcut command."""" -> """"Test the mark-manual command.""""
- [x] figurative-verbs-1103 tests/test_compaction_merge.py:163 (Low, figurative-verbs): "B's commit has the later ``updated_at`` so LWW must surface B's full record." -> "B's commit has the later ``updated_at`` so LWW must keep B's full record."
- [x] figurative-verbs-1104 tests/test_compaction_merge.py:221 (Low, figurative-verbs): "Compaction drops remove ops; merge must not resurrect them." -> "Compaction drops remove ops; the merge must not restore the removed records."
- [x] term-drift-29.4 tests/test_completions.py:226 (Low, term-drift): """"Should match by short ID and return short ID as completion value."""" -> """"Should match by the ID without its namespace and return that as completion value.""""
- [x] term-drift-29.5 tests/test_completions.py:233 (Low, term-drift): "# Returns short IDs (not full IDs) so zsh prefix filtering works" -> "# Returns IDs without the namespace (not full IDs) so zsh prefix filtering works"
- [x] term-drift-29.6 tests/test_completions.py:512 (Low, term-drift): """"Should match by short ID and return short ID as completion value."""" -> """"Should match by the ID without its namespace and return that as completion value.""""
- [x] figurative-verbs-1105 tests/test_completions.py:993 (Low, figurative-verbs): "No namespace key: the id carries it (legacy format)." -> "No namespace key: the id contains it (legacy format)."
- [x] figurative-verbs-1106 tests/test_config.py:139 (Low, figurative-verbs): "Regression for dogcat-4o1p: TOML scalar-where-list values used to silently iterate per-character downstream, breaking visibility filters and crashing rename-namespace." -> "Regression for dogcat-4o1p: TOML scalar-where-list values used to be accepted without a warning and iterated per character by later code, breaking visibility filters and crashing rename-namespace."
- [x] figurative-verbs-1107 tests/test_config.py:191 (Low, figurative-verbs): "Genuine ``true`` / ``false`` survive the validator." -> "Genuine ``true`` / ``false`` are kept by the validator."
- [x] figurative-verbs-1108 tests/test_config.py:204 (Low, figurative-verbs): "Regression for dogcat-1s7e: ``save_config`` used to truncate the file then write, so a kill / ENOSPC / power-loss mid-write left an empty TOML — which ``_load_toml`` silently accepted as ``{}``, dropping every previously-set value." -> "Regression for dogcat-1s7e: ``save_config`` used to truncate the file then write, so a kill / ENOSPC / power-loss mid-write left an empty TOML — which ``_load_toml`` parsed as ``{}`` without a warning, dropping every previously-set value."
- [x] figurative-verbs-1109 tests/test_config.py:252 (Low, figurative-verbs): "Regression for dogcat-5ctk: a typo in config.toml previously degraded to "all defaults" silently — the user had no signal that their settings weren't being honored." -> "Regression for dogcat-5ctk: a typo in config.toml previously made load_config return "all defaults" and log nothing — the user was not told that their settings were ignored."
- [x] figurative-verbs-1110 tests/test_config.py:254 (Low, figurative-verbs): "Now logs a warning at WARNING level so LOGLEVEL=WARNING surfaces it." -> "Now logs a warning at WARNING level so it is printed with LOGLEVEL=WARNING."
- [x] term-drift-6.14 tests/test_config.py:405 (Low, term-drift): """"Config prefix takes precedence over auto-detection."""" -> """"Config namespace takes precedence over auto-detection.""""
- [x] term-drift-22.35 tests/test_config.py:469 (Low, term-drift): """"Non-ASCII names use the same slug policy as the global fallback."""" -> """"Non-ASCII names use the same slug policy as the global default store.""""
- [x] term-drift-6.15 tests/test_config.py:579 (Low, term-drift): """"Config prefix takes precedence over issues detection."""" -> """"Config namespace takes precedence over issues detection.""""
- [x] term-drift-6.16 tests/test_config.py:594 (Low, term-drift): """"Issues prefix takes precedence over directory name."""" -> """"The namespace of existing issues takes precedence over directory name.""""
- [x] names-and-keys-104.1 tests/test_config.py:649 (Low, names-and-keys:internal): "`def test_namespace_wins_over_issue_prefix(self) -> None:`" -> "`def test_namespace_is_kept_over_issue_prefix(self) -> None:`"
- [x] term-drift-23.18 tests/test_config.py:846 (Low, term-drift): """"Tests for repo-local config.local.toml when using .dogcatrc."""" -> """"Tests for the repo's config.local.toml when using .dogcatrc.""""
- [x] term-drift-23.19 tests/test_config.py:851 (Low, term-drift): """"Repo-local config.local.toml overrides shared config."""" -> """"The repo's config.local.toml overrides shared config.""""
- [x] term-drift-23.20 tests/test_config.py:865 (Low, term-drift): "# Set up repo-local config" -> "# Set up the repo's local config"
- [x] term-drift-23.21 tests/test_config.py:880 (Low, term-drift): """"Without .dogcatrc, repo-local config is not loaded."""" -> """"Without .dogcatrc, the repo's local config is not loaded.""""
- [x] term-drift-23.22 tests/test_config.py:892 (Low, term-drift): """"save_local_config writes to repo-local dir when .dogcatrc exists."""" -> """"save_local_config writes to the repo's .dogcats when .dogcatrc exists.""""
- [x] term-drift-23.23 tests/test_config.py:906 (Low, term-drift): "# Should save to repo-local, not shared" -> "# Should save to the repo's local config, not the shared one"
- [x] term-drift-23.24 tests/test_config.py:915 (Low, term-drift): """"load_local_config reads from repo-local dir when .dogcatrc exists."""" -> """"load_local_config reads from the repo's .dogcats when .dogcatrc exists.""""
- [x] figurative-verbs-1111 tests/test_config.py:1327 (Low, figurative-verbs): "Known keys land on attributes; unknown keys land in extra." -> "Known keys are stored as attributes; unknown keys are stored in extra."
- [x] copula-dressing-28 tests/test_config.py:1398 (Low, copula-dressing): "keys()/items()/`**cfg` expose only the set values." -> "keys()/items()/`**cfg` contain only the set values."
- [x] figurative-verbs-1112 tests/test_config.py:1408 (Low, figurative-verbs): "Each test relies on the autouse ``_clear_config_caches`` fixture in conftest, so a memo never crosses a test boundary." -> "Each test relies on the autouse ``_clear_config_caches`` fixture in conftest, so a memo from one test is never read by the next."
- [x] figurative-verbs-1113 tests/test_config.py:1435 (Low, figurative-verbs): "A write followed by a read in the same process sees the new value." -> "A read that follows a write in the same process returns the new value."
- [x] figurative-verbs-1114 tests/test_config.py:1470 (Low, figurative-verbs): "An edit by another process lands on the next read (TUI/web case)." -> "An edit by another process is returned by the next read (TUI/web case)."
- [x] figurative-verbs-1115 tests/test_constants.py:11 (Low, figurative-verbs): "Lock down the namespace whitelist edges." -> "Test the edge cases of the accepted namespace characters."
- [x] term-drift-7.30 tests/test_demo.py:59 (Low, term-drift): """"Demo creates a deferred epic with subtasks."""" -> """"Demo creates a deferred epic with child issues.""""
- [x] figurative-verbs-1116 tests/test_deps.py:36 (Low, figurative-verbs): "Append raw dependency records and re-load so storage sees a cycle." -> "Append raw dependency records and re-load so storage contains a cycle."
- [x] figurative-verbs-1117 tests/test_deps.py:41 (Low, figurative-verbs): "The on-disk equivalent is to append dependency JSONL lines and reopen the storage; the same state arrives via the public load path." -> "The on-disk equivalent is to append dependency JSONL lines and reopen the storage; the same state is loaded via the public load path."
- [x] term-drift-13.940 tests/test_deps.py:176 (Low, term-drift): "`class TestReadyWorkWithParentLoops:`" -> "`class TestReadyWorkWithParentCycles:`"
- [x] figurative-verbs-1118 tests/test_deps.py:177 (Low, figurative-verbs): "get_ready_work returns when the store already holds a parent loop." -> "get_ready_work returns when the store already contains a parent cycle."
- [x] term-drift-13.19 tests/test_deps.py:179 (Low, term-drift): "``update`` refuses loops, so these are injected through ``create``," -> "``update`` refuses cycles, so these are injected through ``create``,"
- [x] term-drift-13.941 tests/test_deps.py:197 (Low, term-drift): "`def test_two_issue_loop_does_not_hang(`" -> "`def test_two_issue_cycle_does_not_hang(`"
- [x] term-drift-13.942 tests/test_deps.py:212 (Low, term-drift): "`def test_open_issue_on_loop_with_deferred_issue_is_ready(`" -> "`def test_open_issue_in_cycle_with_deferred_issue_is_ready(`"
- [x] term-drift-13.20 tests/test_deps.py:216 (Low, term-drift): """"Issues on one loop are not under each other, deferred or not."""" -> """"Issues in one cycle are not under each other, deferred or not.""""
- [x] names-and-keys-107.4 tests/test_deps.py:230 (Low, names-and-keys:internal): "`def test_issue_below_loop_with_deferred_issue_is_held_back(`" -> "`def test_issue_below_cycle_with_deferred_issue_is_not_ready(`"
- [x] figurative-verbs-1119 tests/test_deps.py:235 (Low, figurative-verbs): "An issue hanging off the loop is below the deferred one, whichever end." -> "An issue whose parent is in the cycle is below the deferred one, whichever end."
- [x] term-drift-13.21 tests/test_deps.py:357 (Low, term-drift): """"Test circular dependency prevention."""" -> """"Test that a dependency cycle is refused.""""
- [x] figurative-verbs-1120 tests/test_deps.py:519 (Low, figurative-verbs): "Reload from disk to pick up the dep records." -> "Reload from disk to load the dep records."
- [x] figurative-verbs-1121 tests/test_diff.py:4 (Low, figurative-verbs): "Regressions to the diff semantics could pass every end-to-end test while quietly corrupting the event log." -> "Regressions to the diff semantics could pass every end-to-end test while writing wrong events to the event log."
- [x] copula-dressing-29 tests/test_diff.py:70 (Low, copula-dressing): "Any object exposing ``.value`` is treated as enum-like." -> "Any object that has ``.value`` is treated as enum-like."
- [x] figurative-verbs-1122 tests/test_diff.py:92 (Low, figurative-verbs): "Untracked fields are not surfaced even when they differ." -> "Untracked fields are not included in the diff even when they differ."
- [x] term-drift-7.31 tests/test_dogcat_e2e.py:173 (Low, term-drift): "# Create sub-tasks" -> "# Create child issues"
- [x] term-drift-7.32 tests/test_dogcat_e2e.py:204 (Low, term-drift): "# Create dependencies: subtasks must be done before feature" -> "# Create dependencies: child issues must be done before feature"
- [x] term-drift-7.33 tests/test_dogcat_e2e.py:218 (Low, term-drift): "# Check ready work - should have both subtasks as ready" -> "# Check ready work - should have both child issues as ready"
- [x] term-drift-7.34 tests/test_dogcat_e2e.py:226 (Low, term-drift): "# Complete first subtask" -> "# Complete first child issue"
- [x] term-drift-7.35 tests/test_dogcat_e2e.py:232 (Low, term-drift): "# Second subtask should still be ready" -> "# Second child issue should still be ready"
- [x] figurative-verbs-1123 tests/test_dogcat_e2e.py:430 (Low, figurative-verbs): "Test that issues survive storage restart." -> "Test that issues are still in the store after the store is reopened."
- [x] figurative-verbs-1501 tests/test_e2e_lifecycle.py:16 (Low, figurative-verbs): "Using ``'src'`` (a bare relative path) silently fell back to the installed dogcat package or failed import when pytest ran from any other dir." -> "With ``'src'`` (a bare relative path), pytest run from any other dir imported the installed dogcat package without a message, or the import failed."
- [x] copula-dressing-30 tests/test_event_emission.py:20 (Low, copula-dressing): "Provide storage fixture." -> "Return a JSONLStorage in the temporary .dogcats directory."
- [x] copula-dressing-31 tests/test_event_emission.py:27 (Low, copula-dressing): "Provide event log fixture." -> "Return an EventLog in the temporary .dogcats directory."
- [x] figurative-verbs-1502 tests/test_event_emission.py:103 (Low, figurative-verbs): "A create() that raises must not pollute the audit log." -> "A create() that raises must not write an event to the event log."
- [x] term-drift-12.17 tests/test_event_emission.py:107 (Low, term-drift): "The audit log should reflect only successful operations. (dogcat-5j73)" -> "The event log should reflect only successful operations. (dogcat-5j73)"
- [x] figurative-verbs-1503 tests/test_event_emission.py:124 (Low, figurative-verbs): "failed create polluted the audit log: {[e.event_type for e in events]}" -> "failed create wrote an event to the event log: {[e.event_type for e in events]}"
- [x] copula-dressing-32 tests/test_event_log.py:26 (Low, copula-dressing): "Provide event log fixture." -> "Return an EventLog in the temporary .dogcats directory."
- [x] fixtures-8 tests/test_event_log.py:67 (Low, fixtures): "`by="agent@test.com",`" -> "`by="agent@example.com",`"
- [x] term-drift-9.17 tests/test_event_log.py:143 (Low, term-drift): "instead of concatenating onto the corrupt tail as one unparseable" -> "instead of concatenating onto the malformed last line as one malformed"
- [x] figurative-verbs-1504 tests/test_event_log.py:159 (Low, figurative-verbs): "The corrupt tail and the new record land on separate lines." -> "The malformed last line and the new record are on separate lines."
- [x] term-drift-9.18 tests/test_event_log.py:162 (Low, term-drift): "# read() tolerates the corrupt first line and yields the new event." -> "# read() tolerates the malformed first line and yields the new event."
- [x] figurative-verbs-1505 tests/test_event_log.py:243 (Low, figurative-verbs): "Prior to dogcat-3r0s the API silently accepted ``limit=-1`` and sliced off the last event (``events[:-1]``), an off-by-one bug observable to any caller passing through user input." -> "Prior to dogcat-3r0s the API accepted ``limit=-1`` without an error and sliced off the last event (``events[:-1]``), an off-by-one bug observable to any caller passing through user input."
- [x] figurative-verbs-1506 tests/test_event_log.py:299 (Low, figurative-verbs): "Regression for dogcat-4s8b: read() used to bubble JSONDecodeError out to ``dcat history`` etc." -> "Regression for dogcat-4s8b: read() used to let JSONDecodeError propagate to ``dcat history`` etc."
- [x] figurative-verbs-1507 tests/test_event_log.py:378 (Low, figurative-verbs): "With more events than the limit, the newest survive the cut." -> "With more events than the limit, the newest are returned."
- [x] figurative-verbs-1508 tests/test_formatting.py:19 (Low, figurative-verbs): "Render-time defense: control bytes never reach the terminal raw." -> "Render-time escape: control bytes are never printed to the terminal raw."
- [x] figurative-verbs-1509 tests/test_formatting.py:49 (Low, figurative-verbs): "ESC bytes in the description don't reach the full-format output." -> "ESC bytes in the description are not in the full-format output."
- [x] term-drift-39.5 tests/test_formatting.py:205 (Low, term-drift): """"External ref appears in brief output."""" -> """"External reference appears in brief output.""""
- [x] term-drift-39.6 tests/test_formatting.py:216 (Low, term-drift): """"No ext ref marker when external_ref is not set."""" -> """"No external reference marker when external_ref is not set.""""
- [x] term-drift-39.7 tests/test_formatting.py:223 (Low, term-drift): "# Should not contain any ext ref marker" -> "# Should not contain any external reference marker"
- [x] term-drift-39.8 tests/test_formatting.py:227 (Low, term-drift): """"External ref appears in full output."""" -> """"External reference appears in full output.""""
- [x] term-drift-39.9 tests/test_formatting.py:249 (Low, term-drift): """"Ext Ref column appears when any issue has external_ref."""" -> """"External ref column appears when any issue has external_ref.""""
- [x] term-drift-39.10 tests/test_formatting.py:266 (Low, term-drift): """"No Ext Ref column when no issues have external_ref."""" -> """"No External ref column when no issues have external_ref.""""
- [x] term-drift-7.36 tests/test_formatting.py:280 (Low, term-drift): """"Hidden subtask count renders in brief output."""" -> """"Hidden descendant count renders in brief output.""""
- [x] term-drift-7.37 tests/test_formatting.py:341 (Low, term-drift): """"Table renders hidden subtask count in title column."""" -> """"Table renders hidden descendant count in title column.""""
- [x] term-drift-7.38 tests/test_formatting.py:356 (Low, term-drift): """"Test preview subtasks under deferred parents in all formats."""" -> """"Test preview child issues under deferred parents in all formats.""""
- [x] term-drift-7.39 tests/test_formatting.py:381 (Low, term-drift): """"Preview subtasks are rendered indented below deferred parent in brief."""" -> """"Preview child issues are rendered indented below deferred parent in brief.""""
- [x] term-drift-7.40 tests/test_formatting.py:391 (Low, term-drift): """"Hidden subtask count on parent line is suppressed when previews exist."""" -> """"Hidden descendant count on parent line is suppressed when previews exist.""""
- [x] term-drift-7.41 tests/test_formatting.py:400 (Low, term-drift): """"Tree mode renders preview subtasks indented below deferred parent."""" -> """"Tree mode renders preview child issues indented below deferred parent.""""
- [x] term-drift-7.42 tests/test_formatting.py:415 (Low, term-drift): """"Tree shows summary line when more subtasks than previewed."""" -> """"Tree shows summary line when more descendants than are previewed.""""
- [x] term-drift-7.43 tests/test_formatting.py:430 (Low, term-drift): """"Tree shows no summary line when all subtasks fit in preview."""" -> """"Tree shows no summary line when all child issues fit in preview.""""
- [x] term-drift-7.44 tests/test_formatting.py:442 (Low, term-drift): """"Preview subtasks are sorted by priority (highest first)."""" -> """"Preview child issues are sorted by priority (highest first).""""
- [x] term-drift-7.45 tests/test_formatting.py:473 (Low, term-drift): """"Tree: no [N hidden subtasks] on parent line when previews exist."""" -> """"Tree: no [N hidden descendants] on parent line when previews exist.""""
- [x] term-drift-7.46 tests/test_formatting.py:482 (Low, term-drift): "# The parent line should NOT have "5 hidden subtasks"" -> "# The parent line should NOT have "5 hidden descendants""
- [x] term-drift-7.47 tests/test_formatting.py:489 (Low, term-drift): """"Table renders preview subtask rows below deferred parent."""" -> """"Table renders preview child issue rows below deferred parent.""""
- [x] term-drift-7.48 tests/test_formatting.py:504 (Low, term-drift): """"Table shows summary row when more subtasks than previewed."""" -> """"Table shows summary row when more descendants than are previewed.""""
- [x] term-drift-7.49 tests/test_formatting.py:517 (Low, term-drift): """"Table shows no summary row when all subtasks fit in preview."""" -> """"Table shows no summary row when all child issues fit in preview.""""
- [x] term-drift-7.50 tests/test_formatting.py:529 (Low, term-drift): """"Table: no [N hidden subtasks] in title when previews exist."""" -> """"Table: no [N hidden descendants] in title when previews exist.""""
- [x] figurative-verbs-1510 tests/test_formatting.py:606 (Low, figurative-verbs): "Test that a status saying more than "blocked" takes display precedence." -> "Test that a status more specific than "blocked" takes display precedence."
- [x] figurative-verbs-1511 tests/test_formatting.py:664 (Low, figurative-verbs): "Work that is underway is not blocked, and ``dcat pr`` never claimed it was — the glyph now matches there (dogcat-132j)." -> "Work that is underway is not blocked, and ``dcat pr`` never showed it as blocked — the symbol now matches there (dogcat-132j)."
- [x] term-drift-13.943 tests/test_formatting.py:814 (Low, term-drift): "`class TestFormatIssueTreeParentLoops:`" -> "`class TestFormatIssueTreeParentCycles:`"
- [x] term-drift-13.22 tests/test_formatting.py:815 (Low, term-drift): """"format_issue_tree shows issues on a parent loop instead of dropping them."""" -> """"format_issue_tree shows issues in a parent cycle instead of dropping them.""""
- [x] term-drift-13.944 tests/test_formatting.py:817 (Low, term-drift): "`def test_loop_members_shown_at_top_level(self) -> None:`" -> "`def test_cycle_members_shown_at_top_level(self) -> None:`"
- [x] term-drift-13.23 tests/test_formatting.py:818 (Low, term-drift): """"A self-parent and a two-issue loop all print, unindented."""" -> """"A self-parent and a two-issue cycle all print, unindented.""""
- [x] figurative-verbs-1512 tests/test_git.py:20 (Low, figurative-verbs): "Using the actual class (rather than a duck-typed look-alike) means this test fixture stays honest if ``dogcat.git`` ever inspects extra attributes (``args``, ``stdout`` type checks)." -> "Using the actual class (rather than a duck-typed look-alike) means this test fixture stays accurate if ``dogcat.git`` ever inspects extra attributes (``args``, ``stdout`` type checks)."
- [x] figurative-verbs-1513 tests/test_git.py:364 (Low, figurative-verbs): "Regression for dogcat-1uq7: a stalled NFS HOME / dead credential helper / broken LFS smudge would wedge dcat indefinitely." -> "Regression for dogcat-1uq7: a stalled NFS HOME / hung credential helper / broken LFS smudge would block dcat indefinitely."
- [x] figurative-verbs-1514 tests/test_git.py:413 (Low, figurative-verbs): "A refactor that drops the ``env=`` kwarg on the underlying ``_run`` would silently re-introduce the bug — this fixture pins it down." -> "A refactor that drops the ``env=`` kwarg on the underlying ``_run`` would re-introduce the bug without an error — this fixture makes such a change fail a test."
- [x] figurative-verbs-1515 tests/test_git.py:441 (Low, figurative-verbs): "A second helper through ``_run`` also sees the overlay." -> "A second helper through ``_run`` is also run with the overlay."
- [x] copula-dressing-33 tests/test_git_bisect.py:88 (Low, copula-dressing): "Rapid checkout operations maintain valid JSONL state." -> "The JSONL is valid after each of several rapid checkouts."
- [x] figurative-verbs-1516 tests/test_git_clones.py:163 (Low, figurative-verbs): "Either git flags a conflict (visible) or it auto-merges (silent)." -> "Either git reports a conflict or it auto-merges without reporting one."
- [x] figurative-verbs-1517 tests/test_git_clones.py:196 (Low, figurative-verbs): "- merge auto-merged silently (returncode 0, file may have logical inconsistency but no markers)" -> "- merge auto-merged without reporting a conflict (returncode 0, file may have logical inconsistency but no markers)"
- [x] figurative-verbs-1518 tests/test_git_clones.py:206 (Low, figurative-verbs): "`dcat git check` must surface the missing driver regardless of which branch of the failure mode the user landed in." -> "`dcat git check` must report the missing driver regardless of which of the two failures occurred."
- [x] figurative-verbs-1519 tests/test_git_commands.py:232 (Low, figurative-verbs): "A pre-widening .gitattributes must not pass green." -> "A pre-widening .gitattributes must not pass the check."
- [x] figurative-verbs-1520 tests/test_git_commands.py:234 (Low, figurative-verbs): "The narrow pattern still spells 'merge=dcat-jsonl', so the old substring test called it configured while every .dogcats/archive/*.jsonl merged with git's default text driver." -> "The narrow pattern still contains 'merge=dcat-jsonl', so the old substring test reported it as configured while every .dogcats/archive/*.jsonl merged with git's default text driver."
- [x] figurative-verbs-1521 tests/test_git_commands.py:341 (Low, figurative-verbs): "The written pattern must reach .dogcats/archive/*.jsonl." -> "The written pattern must match .dogcats/archive/*.jsonl."
- [x] figurative-verbs-1522 tests/test_git_commands.py:343 (Low, figurative-verbs): "A gitattributes glob without `**` does not cross a directory separator, so the old `.dogcats/*.jsonl` left the tracked archive files on git's default text merge, free to take conflict markers." -> "A gitattributes glob without `**` does not match across a directory separator, so with the old `.dogcats/*.jsonl` the tracked archive files were merged by git's default text merge, which can write conflict markers into them."
- [x] figurative-verbs-1523 tests/test_git_commands.py:383 (Low, figurative-verbs): "The closing line must not promise unconditional auto-resolution." -> "The closing line must not say that every conflict is auto-resolved."
- [x] figurative-verbs-1524 tests/test_git_commands.py:443 (Low, figurative-verbs): "The guard tested the NEW string for membership, so a file holding the old narrow line never matched and setup appended beside it, accumulating a stale line per upgrade." -> "The guard tested the NEW string for membership, so a file containing the old narrow line never matched and setup appended beside it, accumulating a stale line per upgrade."
- [x] figurative-verbs-1525 tests/test_git_commands.py:467 (Low, figurative-verbs): "A checkout already carrying both lines comes back with one." -> "A .gitattributes that already contains both lines contains one after setup."
- [x] figurative-verbs-1526 tests/test_git_commands.py:469 (Low, figurative-verbs): "This is the state the append bug left behind, so setup has to be the way out of it and not just refuse to make it worse." -> "This is the state the append bug left behind, so setup has to repair it and not just avoid adding another line."
- [x] figurative-verbs-1527 tests/test_git_commands.py:492 (Low, figurative-verbs): "Setup adds its entry beside a broader hand-written rule rather than replacing it — an extra visible line beats deleting a rule the user may be relying on for other paths." -> "Setup adds its entry beside a broader hand-written rule rather than replacing it — an extra visible line is better than deleting a rule the user may be relying on for other paths."
- [x] figurative-verbs-1528 tests/test_git_commands.py:532 (Low, figurative-verbs): "A CRLF .gitattributes comes back CRLF, one line changed." -> "A CRLF .gitattributes is still CRLF after setup, with one line changed."
- [x] figurative-verbs-1529 tests/test_git_commands.py:799 (Low, figurative-verbs): "Serialize one closed issue record the way an archive file holds it." -> "Serialize one closed issue record the way it is stored in an archive file."
- [x] figurative-verbs-1530 tests/test_git_commands.py:822 (Low, figurative-verbs): "The widened .gitattributes pattern and `dcat git rebase`'s switch to rglob both exist to bring tracked archive files under dogcat's merge driver." -> "The widened .gitattributes pattern and `dcat git rebase`'s switch to rglob both exist so that conflicts in tracked archive files are resolved by dogcat's merge logic."
- [x] names-and-keys-112 tests/test_git_commands.py:866 (Low, names-and-keys:internal): "`def test_rebase_reaches_an_archive_file(`" -> "`def test_rebase_resolves_an_archive_file(`"
- [x] term-drift-4.4 tests/test_git_commands.py:901 (Low, term-drift): """"Test git health checks in dcat prime."""" -> """"Test git checks in dcat prime.""""
- [x] figurative-verbs-1531 tests/test_git_commands.py:1000 (Low, figurative-verbs): "--opinionated flag injects prescriptive rules into Rules section." -> "--opinionated flag adds the opinionated rules to the Rules section."
- [x] copula-dressing-34 tests/test_git_force_push.py:46 (Low, copula-dressing): "Simulate a squash-rebase via soft reset (interactive rebase would require an editor, which the test env does not provide)." -> "Simulate a squash-rebase via soft reset (interactive rebase would require an editor, which the test env does not have)."
- [x] figurative-verbs-1532 tests/test_git_rebase.py:32 (Low, figurative-verbs): "``Result.output`` interleaves stdout and stderr, so the per-file report and ``echo_error``'s stderr both land in it." -> "``Result.output`` interleaves stdout and stderr, so it contains both the per-file report and ``echo_error``'s stderr."
- [x] term-drift-14.10 tests/test_git_rebase.py:145 (Low, term-drift): """"Both branches editing the same issue — last-write-wins resolution."""" -> """"Both branches editing the same issue — last-writer-wins resolution.""""
- [x] term-drift-14.11 tests/test_git_rebase.py:181 (Low, term-drift): "# Both versions should merge — last-write-wins picks one" -> "# Both versions should merge — last-writer-wins picks one"
- [x] figurative-verbs-1533 tests/test_git_rebase.py:295 (Low, figurative-verbs): "The resolve replaces the file via a tempfile rename, and a tempfile is created 0600 — so without carrying the original mode across, a store shared with the rest of the team comes back readable only by whoever rebased." -> "The resolve replaces the file via a tempfile rename, and a tempfile is created 0600 — so unless the original mode is copied to it, a store shared with the rest of the team is afterwards readable only by whoever rebased."
- [x] figurative-verbs-1534 tests/test_git_rebase.py:333 (Low, figurative-verbs): "All of it is about `dcat git rebase` not making a bad situation worse: it overwrites whole files, so it has to exclude concurrent writers, and it must never exit 0 next to a file that still holds markers (dogcat-1n4x)." -> "All of it is about `dcat git rebase` not making a bad situation worse: it overwrites whole files, so it has to exclude concurrent writers, and it must never exit 0 when a file still contains markers (dogcat-1n4x)."
- [x] term-drift-27.14 tests/test_git_rebase.py:346 (Low, term-drift): """"A concurrent holder of the store lock blocks the resolve." -> """"A concurrent holder of the advisory lock blocks the resolve."
- [x] figurative-verbs-1535 tests/test_git_rebase.py:348 (Low, figurative-verbs): "Without the lock, an append from another dcat process lands in a file this command is about to replace wholesale and is lost — the one case AGENTS.md promises concurrent dcat processes are safe from." -> "Without the lock, an append from another dcat process is written to a file this command is about to replace wholesale and is lost — the one case AGENTS.md promises concurrent dcat processes are safe from."
- [x] names-and-keys-110.1 tests/test_git_rebase.py:395 (Low, names-and-keys:internal): "`def test_vanished_file_is_skipped_silently(`" -> "`def test_vanished_file_is_skipped_and_prints_nothing(`"
- [x] figurative-verbs-1536 tests/test_git_rebase.py:445 (Low, figurative-verbs): "A permissions or I/O failure names a file that is still sitting there, possibly still holding conflict markers, so it has to stay loud." -> "A permissions or I/O failure names a file that still exists and possibly still contains conflict markers, so the command has to report it and exit 1."
- [x] figurative-verbs-1537 tests/test_git_rebase.py:481 (Low, figurative-verbs): "The skip itself is right — there is nothing to merge — but it used to print "No JSONL conflicts found" and exit 0 while the file still held <<<<<<<, sending the user into `git rebase --continue` on it." -> "The skip itself is right — there is nothing to merge — but it used to print "No JSONL conflicts found" and exit 0 while the file still contained <<<<<<<, so the user would run `git rebase --continue` on it."
- [x] figurative-verbs-1538 tests/test_git_rebase.py:505 (Low, figurative-verbs): "Git's default merge.conflictStyle writes no ||||||| section, so the markers alone never carry a base and the dep/link merge degrades to a union that restores deletions." -> "Git's default merge.conflictStyle writes no ||||||| section, so the markers alone never contain a base and the dep/link merge falls back to a union that restores deletions."
- [x] figurative-verbs-1539 tests/test_git_rebase.py:514 (Low, figurative-verbs): "A `dcat dep remove` on the rebased branch is not resurrected." -> "A dependency removed with `dcat dep remove` on the rebased branch is not restored."
- [x] figurative-verbs-1540 tests/test_git_rebase.py:517 (Low, figurative-verbs): "Nothing here sets merge.conflictStyle, so this is the default-config path that used to silently restore the dependency." -> "Nothing here sets merge.conflictStyle, so this is the default-config path that used to restore the dependency without a warning."
- [x] term-drift-13.945 tests/test_git_rebase.py:595 (Low, term-drift): "`def test_names_a_parent_loop_the_resolve_produced(`" -> "`def test_names_a_parent_cycle_the_resolve_produced(`"
- [x] term-drift-13.24 tests/test_git_rebase.py:599 (Low, term-drift): """"Two valid parent changes resolve into a loop, and the file is named." -> """"Two valid parent changes resolve into a cycle, and the file is named."
- [x] term-drift-13.25 tests/test_git_rebase.py:602 (Low, term-drift): "changes, exits 0, and prints the update that breaks the loop." -> "changes, exits 0, and prints the update that breaks the cycle."
- [x] names-and-keys-107.5 tests/test_git_rebase.py:645 (Low, names-and-keys:internal): "`def test_does_not_name_a_parent_loop_one_side_already_held(`" -> "`def test_does_not_name_a_parent_cycle_one_side_already_had(`"
- [x] figurative-verbs-1541 tests/test_git_rebase.py:649 (Low, figurative-verbs): "A loop HEAD carried in is not this resolve's doing, so it is not named." -> "A cycle that was already in HEAD was not created by this resolve, so it is not named."
- [x] figurative-verbs-1542 tests/test_git_rebase.py:691 (Low, figurative-verbs): "A record kind this dcat does not know is still in the file after." -> "A record type this dcat does not recognize is still in the file after."
- [x] copula-dressing-35 tests/test_git_workflows.py:147 (Low, copula-dressing): "Cherry-picked events maintain proper ordering in the JSONL." -> "Cherry-picked events are in order in the JSONL."
- [x] figurative-verbs-1543 tests/test_git_workflows.py:175 (Low, figurative-verbs): "Verify all three issues land, no conflict markers, JSONL loads cleanly." -> "Verify all three issues are present after the merges, no conflict markers, JSONL loads cleanly."
- [x] figurative-verbs-1544 tests/test_git_workflows.py:227 (Low, figurative-verbs): "Asserting the failure here so any future change in git behavior (or in the driver) is caught loudly rather than silently corrupting state." -> "Asserting the failure here so any future change in git behavior (or in the driver) fails this test rather than corrupting state without an error."
- [x] figurative-verbs-1545 tests/test_git_workflows.py:254 (Low, figurative-verbs): "octopus merge unexpectedly succeeded — if git or the driver now " "supports this, update the docs/test rather than letting silent " "behavior creep in" -> "octopus merge unexpectedly succeeded — if git or the driver now " "supports this, update the docs/test so the change in behavior " "is documented"
- [x] copula-dressing-36 tests/test_git_worktrees.py:3 (Low, copula-dressing): "Tests that multiple worktrees can safely share .dogcats directory and maintain append-only invariants across concurrent modifications." -> "Tests that multiple worktrees can safely share the .dogcats directory and that the store is still append-only after concurrent modifications."
- [x] figurative-verbs-1546 tests/test_git_worktrees.py:31 (Low, figurative-verbs): "Main worktree and a linked worktree on a new branch see the same seed state." -> "Main worktree and a linked worktree on a new branch have the same seed state."
- [x] figurative-verbs-1547 tests/test_git_worktrees.py:33 (Low, figurative-verbs): "Each worktree has its own working tree (so changes in one branch's tree don't appear in the other), but both inherit history through commit." -> "Each worktree has its own working tree (so changes in one branch's tree don't appear in the other), but both contain what was committed before the branch."
- [x] copula-dressing-37 tests/test_git_worktrees.py:70 (Low, copula-dressing): "Worktree with detached HEAD maintains valid dogcats state." -> "The .dogcats store is valid in a worktree with a detached HEAD."
- [x] figurative-verbs-1548 tests/test_git_worktrees.py:133 (Low, figurative-verbs): "Each would see their respective branch's state" -> "Each would contain its own branch's state"
- [x] figurative-verbs-1549 tests/test_global_config.py:241 (Low, figurative-verbs): "Read-only XDG dir surfaces PermissionError, not a cryptic traceback." -> "A read-only XDG dir raises PermissionError, not a cryptic traceback."
- [x] names-and-keys-104.2 tests/test_global_config_integration.py:41 (Low, names-and-keys:internal): "`def test_local_dogcats_wins_over_global(`" -> "`def test_local_dogcats_takes_precedence_over_global(`"
- [x] names-and-keys-104.3 tests/test_global_config_integration.py:58 (Low, names-and-keys:internal): "`def test_rc_wins_over_global(`" -> "`def test_rc_takes_precedence_over_global(`"
- [x] figurative-verbs-1550 tests/test_global_config_integration.py:101 (Low, figurative-verbs): "Falling back to the global store is announced on stderr, once." -> "Using the global default store prints one notice on stderr."
- [x] term-drift-22.36 tests/test_global_config_integration.py:158 (Low, term-drift): """"Namespace derivation when storage resolves via the global fallback."""" -> """"Namespace derivation when the global default store is used.""""
- [x] term-drift-22.37 tests/test_global_config_integration.py:165 (Low, term-drift): """"Resolved via global fallback → namespace is the cwd folder slug."""" -> """"Global default store used → namespace is the cwd folder slug.""""
- [x] names-and-keys-105 tests/test_global_config_integration.py:178 (Low, names-and-keys:internal): "`def test_cwd_slug_beats_shared_store_config_namespace(`" -> "`def test_cwd_slug_takes_precedence_over_shared_store_config_namespace(`"
- [x] figurative-verbs-1551 tests/test_global_config_integration.py:183 (Low, figurative-verbs): "Shared store's own namespace must not leak into cwd-derived mode." -> "The shared store's own namespace must not be used in cwd-derived mode."
- [x] figurative-verbs-1552 tests/test_global_config_integration.py:238 (Low, figurative-verbs): "dcat from myrepo/src/ must not mint a 'src' namespace — generic subdirectory names would become magnet namespaces collecting issues across unrelated repos." -> "dcat run from myrepo/src/ must not create a 'src' namespace — with generic subdirectory names, issues from unrelated repos would be stored under one shared namespace."
- [x] figurative-verbs-1553 tests/test_global_config_integration.py:285 (Low, figurative-verbs): "The fallback notice announces the repo-root namespace." -> "The notice about the global default store names the repo-root namespace."
- [x] names-and-keys-113 tests/test_global_config_integration.py:315 (Low, names-and-keys:internal): "`class TestGlobalFallbackDoesNotLeak:`" -> "`class TestGlobalDefaultStoreUsedOnlyWithoutLocalStore:`"
- [x] figurative-verbs-1554 tests/test_helpers.py:158 (Low, figurative-verbs): "Regression for dogcat-4107: a planted ``/tmp/.dogcatrc`` could silently re-root every dcat command running in a child workspace." -> "Regression for dogcat-4107: a planted ``/tmp/.dogcatrc`` could redirect every dcat command running in a child workspace to another store without a message."
- [x] figurative-verbs-1555 tests/test_helpers.py:205 (Low, figurative-verbs): "A same-user rc target outside its own directory is silent." -> "A same-user rc target outside its own directory prints no warning."
- [x] figurative-verbs-1556 tests/test_helpers.py:240 (Low, figurative-verbs): "This is the security boundary that stops a .dogcatrc planted by another user from silently re-rooting all reads/writes to a foreign store (dogcat-6b5l)." -> "This is the security boundary that stops a .dogcatrc planted by another user from redirecting all reads/writes to a foreign store without a message (dogcat-6b5l)."
- [x] figurative-verbs-1557 tests/test_id_resolve.py:20 (Low, figurative-verbs): "Build a LazyIssueMap holding unmaterialized records for ``full_ids``." -> "Build a LazyIssueMap containing unmaterialized records for ``full_ids``."
- [x] names-and-keys-104.4 tests/test_id_resolve.py:34 (Low, names-and-keys:internal): "`def test_exact_match_wins(self) -> None:`" -> "`def test_exact_match_is_returned(self) -> None:`"
- [x] term-drift-29.7 tests/test_id_resolve.py:68 (Low, term-drift): """"Short hash matches via endswith."""" -> """"A partial id matches via endswith.""""
- [x] figurative-verbs-1558 tests/test_id_resolve.py:94 (Low, figurative-verbs): "Ids copied out of a pane or a sentence carry trailing punctuation." -> "Ids copied out of a pane or a sentence have trailing punctuation."
- [x] figurative-verbs-1559 tests/test_id_resolve.py:98 (Low, figurative-verbs): "Exact match still wins once the punctuation is stripped." -> "An exact match is still returned once the punctuation is stripped."
- [x] term-drift-29.8 tests/test_id_resolve.py:104 (Low, term-drift): """"Short hash with trailing punctuation resolves by suffix."""" -> """"A partial id with trailing punctuation resolves by suffix.""""
- [x] figurative-verbs-1560 tests/test_id_resolve.py:124 (Low, figurative-verbs): "Hyphen separates namespace from hash, so it stays put." -> "Hyphen separates namespace from hash, so it is not stripped."
- [x] figurative-verbs-1561 tests/test_id_resolve.py:137 (Low, figurative-verbs): "Exact match still wins for multi-segment ids." -> "An exact match is still returned for multi-segment ids."
- [x] names-and-keys-101 tests/test_id_resolve.py:151 (Low, names-and-keys:internal): "`class _ExplodingIterMap(dict[str, str]):`" -> "`class _RaisingIterMap(dict[str, str]):`"
- [x] figurative-verbs-1562 tests/test_id_resolve.py:163 (Low, figurative-verbs): "Exact hit answers from __contains__ alone, so __iter__ never runs." -> "An exact hit is resolved with __contains__ alone, so __iter__ never runs."
- [x] figurative-verbs-1563 tests/test_id_resolve.py:168 (Low, figurative-verbs): "Stripping punctuation still lands on the no-scan path." -> "An exact id with trailing punctuation is still resolved without a scan."
- [x] figurative-verbs-1564 tests/test_id_resolve.py:188 (Low, figurative-verbs): "The suffix scan sees every element of a generator." -> "The suffix scan checks every element of a generator."
- [x] figurative-verbs-1565 tests/test_id_resolve.py:212 (Low, figurative-verbs): "The fast path answers without constructing a single Issue." -> "The fast path returns the id without constructing a single Issue."
- [x] term-drift-29.9 tests/test_id_resolve.py:218 (Low, term-drift): """"Short hash resolves by the fallback scan."""" -> """"A partial id resolves by the fallback scan.""""
- [x] figurative-verbs-1566 tests/test_idgen.py:127 (Low, figurative-verbs): "A hash is a 4-char string carrying no namespace prefix." -> "A hash is a 4-char string with no namespace prefix."
- [x] figurative-verbs-1567 tests/test_idgen.py:214 (Low, figurative-verbs): "A dependency ID carries the 'dep-' prefix." -> "A dependency ID has the 'dep-' prefix."
- [x] term-drift-5.25 tests/test_idgen.py:264 (Low, term-drift): "# Small database: 4 chars" -> "# Small store: 4 chars"
- [x] term-drift-5.26 tests/test_idgen.py:268 (Low, term-drift): "# Medium database: 5 chars" -> "# Medium store: 5 chars"
- [x] term-drift-5.27 tests/test_idgen.py:272 (Low, term-drift): "# Large database: 6 chars" -> "# Large store: 6 chars"
- [x] term-drift-5.28 tests/test_idgen.py:280 (Low, term-drift): "# Small database: 4 chars" -> "# Small store: 4 chars"
- [x] term-drift-5.29 tests/test_idgen.py:286 (Low, term-drift): "# Medium database: 5 chars" -> "# Medium store: 5 chars"
- [x] figurative-verbs-1568 tests/test_import_hygiene.py:3 (Low, figurative-verbs): "`cli/__init__.py` imports every `_cmd_*` module eagerly, so a module-scope import in any one command module is paid by every `dcat` invocation." -> "`cli/__init__.py` imports every `_cmd_*` module eagerly, so a module-scope import in any one command module adds to the startup time of every `dcat` invocation."
- [x] figurative-verbs-1569 tests/test_import_hygiene.py:29 (Low, figurative-verbs): "dogcat.cli pulled in rich modules: {result.stdout.strip()}" -> "dogcat.cli imported rich modules: {result.stdout.strip()}"
- [x] fixtures-14 tests/test_integration.py:290 (Low, fixtures): "`external_ref="https://github.com/project/issues/123",`" -> "`external_ref="https://example.com/project/issues/123",`"
- [x] fixtures-15 tests/test_integration.py:291 (Low, fixtures): "`design="https://figma.com/design",`" -> "`design="https://example.com/design",`"
- [x] fixtures-16 tests/test_integration.py:308 (Low, fixtures): "`assert retrieved.external_ref == "https://github.com/project/issues/123"`" -> "`assert retrieved.external_ref == "https://example.com/project/issues/123"`"
- [x] fixtures-17 tests/test_integration.py:309 (Low, fixtures): "`assert retrieved.design == "https://figma.com/design"`" -> "`assert retrieved.design == "https://example.com/design"`"
- [x] names-and-keys-109.2 tests/test_issue_queries.py:59 (Low, names-and-keys:internal): "`class TestBothSurfacesAgree:`" -> "`class TestListAndDashboardAgree:`"
- [x] term-drift-13.26 tests/test_issue_queries.py:111 (Low, term-drift): """"Parent loops are found once each, and only the loop itself."""" -> """"Parent cycles are found once each, and only the cycle itself.""""
- [x] term-drift-13.946 tests/test_issue_queries.py:113 (Low, term-drift): "`def test_no_loop(self) -> None:`" -> "`def test_no_cycle(self) -> None:`"
- [x] term-drift-13.27 tests/test_issue_queries.py:114 (Low, term-drift): """"A plain chain has no loop."""" -> """"A plain chain has no cycle.""""
- [x] term-drift-13.28 tests/test_issue_queries.py:118 (Low, term-drift): """"An issue that is its own parent is a loop of one."""" -> """"An issue that is its own parent is a cycle of one.""""
- [x] term-drift-13.947 tests/test_issue_queries.py:121 (Low, term-drift): "`def test_two_issue_loop_reported_once(self) -> None:`" -> "`def test_two_issue_cycle_reported_once(self) -> None:`"
- [x] term-drift-13.29 tests/test_issue_queries.py:122 (Low, term-drift): """"Two issues that are each other's parent form one loop."""" -> """"Two issues that are each other's parent form one cycle.""""
- [x] term-drift-13.948 tests/test_issue_queries.py:127 (Low, term-drift): "`def test_tail_into_loop_is_not_part_of_it(self) -> None:`" -> "`def test_tail_into_cycle_is_not_part_of_it(self) -> None:`"
- [x] term-drift-13.30 tests/test_issue_queries.py:128 (Low, term-drift): """"An issue whose chain runs into a loop is not on the loop."""" -> """"An issue whose chain runs into a cycle is not in the cycle.""""
- [x] term-drift-13.31 tests/test_issue_queries.py:134 (Low, term-drift): """"A parent outside the map is not a loop."""" -> """"A parent outside the map is not a cycle.""""
- [x] term-drift-13.949 tests/test_issue_queries.py:137 (Low, term-drift): "`def test_long_chain_into_loop(self) -> None:`" -> "`def test_long_chain_into_cycle(self) -> None:`"
- [x] term-drift-13.32 tests/test_issue_queries.py:144 (Low, term-drift): """"A loop through an issue outside the set is not a loop in the set."""" -> """"A cycle through an issue outside the set is not a cycle in the set.""""
- [x] term-drift-13.950 tests/test_issue_queries.py:150 (Low, term-drift): "`class TestReparentOrphansWithLoops:`" -> "`class TestReparentOrphansWithCycles:`"
- [x] term-drift-13.33 tests/test_issue_queries.py:151 (Low, term-drift): """"Issues on a parent loop are rooted instead of dropped."""" -> """"Issues in a parent cycle are rooted instead of dropped.""""
- [x] term-drift-13.951 tests/test_issue_queries.py:153 (Low, term-drift): "`def test_loop_members_are_rooted(self) -> None:`" -> "`def test_cycle_members_are_rooted(self) -> None:`"
- [x] term-drift-13.34 tests/test_issue_queries.py:154 (Low, term-drift): """"Both issues of a two-issue loop appear under None."""" -> """"Both issues of a two-issue cycle appear under None.""""
- [x] term-drift-13.952 tests/test_issue_queries.py:166 (Low, term-drift): "`def test_child_of_loop_member_stays_nested(self) -> None:`" -> "`def test_child_of_cycle_member_stays_nested(self) -> None:`"
- [x] figurative-verbs-1570 tests/test_issue_queries.py:167 (Low, figurative-verbs): "An issue hanging off a loop keeps its place under its parent." -> "An issue whose parent is in a cycle keeps its place under its parent."
- [x] figurative-verbs-1571 tests/test_json_state.py:3 (Low, figurative-verbs): "The module is a process-wide singleton: a missed reset between invocations leaks JSON mode into the next test (or worse, into a real CLI run that didn't pass ``--json``)." -> "The module is a process-wide singleton: a missed reset between invocations leaves JSON mode on for the next test (or worse, for a real CLI run that didn't pass ``--json``)."
- [x] figurative-verbs-1572 tests/test_json_state.py:5 (Low, figurative-verbs): "The stickiness rule (subcommand ``set_json(False)`` does NOT downgrade after a global ``True``) is subtle and shapes every command's --json behaviour." -> "The stickiness rule (subcommand ``set_json(False)`` does NOT downgrade after a global ``True``) is subtle and affects every command's --json behaviour."
- [x] figurative-verbs-1573 tests/test_json_state.py:28 (Low, figurative-verbs): "Without an explicit reset, leakage from another test would mask set_json/reset_json bugs (a "passing" test could be reading state set by an earlier test)." -> "Without an explicit reset, a flag left set by another test would hide set_json/reset_json bugs (a "passing" test could be reading state set by an earlier test)."
- [x] names-and-keys-111.3 tests/test_json_state.py:115 (Low, names-and-keys:internal): "`def test_second_test_sees_clean_state(self) -> None:`" -> "`def test_second_test_starts_with_clean_state(self) -> None:`"
- [x] figurative-verbs-1574 tests/test_jsonl_io.py:3 (Low, figurative-verbs): "These primitives back every storage/inbox write." -> "Every storage/inbox write uses these primitives."
- [x] figurative-verbs-1575 tests/test_jsonl_io.py:148 (Low, figurative-verbs): "Without this guard, a file that ended mid-line would silently merge the next record onto the corrupt tail." -> "Without this guard, the next record appended to a file that ended mid-line would be joined to the malformed last line without an error."
- [x] term-drift-9.19 tests/test_jsonl_io.py:178 (Low, term-drift): """"Only the first append after a corrupt tail inserts a newline." -> """"Only the first append after a malformed last line inserts a newline."
- [x] figurative-verbs-1576 tests/test_jsonl_io.py:180 (Low, figurative-verbs): "The second append sees a newline-terminated file and must not add a blank line." -> "The second append is made to a newline-terminated file and must not add a blank line."
- [x] figurative-verbs-1577 tests/test_jsonl_io.py:181 (Low, figurative-verbs): "This is the case a ``tell()``-based probe breaks if it leaves the read position where the write lands." -> "This is the case a ``tell()``-based probe breaks if it leaves the read position where the data is written."
- [x] figurative-verbs-1578 tests/test_jsonl_io.py:205 (Low, figurative-verbs): "Bare OSError must be wrapped so callers see one failure mode." -> "Bare OSError must be wrapped so callers catch one exception type."
- [x] figurative-verbs-1579 tests/test_jsonl_io.py:332 (Low, figurative-verbs): "Blank and whitespace-only lines drop out of both partitions." -> "Blank and whitespace-only lines are omitted from both partitions."
- [x] figurative-verbs-1580 tests/test_jsonl_io.py:353 (Low, figurative-verbs): "The fixture carries the cases where the two could diverge — an unterminated final line, a bare ``\r`` mid-file, and a ``\r\n`` pair." -> "The fixture contains the cases where the two could diverge — an unterminated final line, a bare ``\r`` mid-file, and a ``\r\n`` pair."
- [x] figurative-verbs-1581 tests/test_jsonl_io.py:425 (Low, figurative-verbs): "The verdicts from the first pass are replayed by the write passes, so a classifier that parses JSON pays for it once." -> "The verdicts from the first pass are reused by the write passes, so a classifier that parses JSON parses each line once."
- [x] figurative-verbs-1582 tests/test_jsonl_io.py:449 (Low, figurative-verbs): "The old implementation held ~3x the file at once; 4 MB of input under a 64 KiB chunk must now peak well under the file size." -> "The old implementation kept ~3x the file in memory at once; for 4 MB of input under a 64 KiB chunk, peak allocation must now be well under the file size."
- [x] figurative-verbs-1583 tests/test_lazy_issues.py:38 (Low, figurative-verbs): "same object — in-place mutations stick" -> "same object — in-place mutations are kept"
- [x] term-drift-27.15 tests/test_locking.py:1 (Low, term-drift): """"Tests for the advisory file lock used across storage, inbox, and event log."""" -> """"Tests for the advisory lock used across storage, inbox, and event log.""""
- [x] figurative-verbs-1584 tests/test_locking.py:75 (Low, figurative-verbs): "The lower bound prevents a regression where the timeout calculation collapses to zero." -> "The lower bound prevents a regression where the timeout calculation returns zero."
- [x] figurative-verbs-1585 tests/test_locking.py:147 (Low, figurative-verbs): "Regression for dogcat-1z5u: ``inf`` slipped past the ``> 0`` check and disabled the stale-lock timeout." -> "Regression for dogcat-1z5u: ``inf`` passed the ``> 0`` check and disabled the stale-lock timeout."
- [x] term-drift-9.20 tests/test_manual_conflict_recovery.py:164 (Low, term-drift): "Doctor should report bad line numbers without crashing." -> "Doctor should report malformed line numbers without crashing."
- [x] figurative-verbs-1586 tests/test_merge.py:9 (Low, figurative-verbs): "This is because git sees both branches as modifying the same "end of file" region." -> "This is because git treats both branches as modifying the same "end of file" region."
- [x] term-drift-9.21 tests/test_merge.py:79 (Low, term-drift): """"Load storage from disk; raises if the file is unparseable."""" -> """"Load storage from disk; raises if a line is malformed.""""
- [x] figurative-verbs-1587 tests/test_merge.py:102 (Low, figurative-verbs): "Even though the appended lines are completely different, git's default merge strategy sees both branches as modifying the same "end of file" region and reports a conflict." -> "Even though the appended lines are completely different, git's default merge strategy treats both branches as modifying the same "end of file" region and reports a conflict."
- [x] figurative-verbs-1588 tests/test_merge.py:138 (Low, figurative-verbs): "Git sees both branches modifying the EOF region and conflicts." -> "Git treats both branches as modifying the EOF region and reports a conflict."
- [x] figurative-verbs-1589 tests/test_merge.py:252 (Low, figurative-verbs): "Git sees these as changes to different regions and auto-merges successfully." -> "Git treats these as changes to different regions and auto-merges successfully."
- [x] figurative-verbs-1590 tests/test_merge.py:374 (Low, figurative-verbs): "When branch-a is merged into main before branch-b starts, branch-b sees branch-a's changes in its base." -> "When branch-a is merged into main before branch-b starts, branch-b's base contains branch-a's changes."
- [x] figurative-verbs-1591 tests/test_merge.py:450 (Low, figurative-verbs): "On main, create enough to exceed threshold — compaction should fire" -> "On main, create enough to exceed threshold — compaction should run"
- [x] figurative-verbs-1592 tests/test_merge_driver.py:81 (Low, figurative-verbs): "Build a record of a kind this dcat does not know." -> "Build a record whose type this dcat does not recognize."
- [x] figurative-verbs-1593 tests/test_merge_driver.py:127 (Low, figurative-verbs): "Same issue edited on both sides: later updated_at wins." -> "Same issue edited on both sides: the record with the later updated_at is kept."
- [x] figurative-verbs-1594 tests/test_merge_driver.py:150 (Low, figurative-verbs): "Enum values this dcat does not know are merged as raw strings." -> "Enum values this dcat does not recognize are merged as raw strings."
- [x] names-and-keys-104.5 tests/test_merge_driver.py:293 (Low, names-and-keys:internal): "`def test_issue_tombstone_wins_over_later_open_edit(self) -> None:`" -> "`def test_issue_tombstone_is_kept_over_later_open_edit(self) -> None:`"
- [x] figurative-verbs-1595 tests/test_merge_driver.py:296 (Low, figurative-verbs): "Regression for dogcat-mro6: branch A deletes the issue, branch B edits it (later updated_at) without seeing the delete; the merge used to keep the open record and silently lose the tombstone." -> "Regression for dogcat-mro6: branch A deletes the issue, branch B edits it (later updated_at) without having merged the delete; the merge used to keep the open record and drop the tombstone without a warning."
- [x] names-and-keys-104.6 tests/test_merge_driver.py:335 (Low, names-and-keys:internal): "`def test_issue_closed_wins_over_later_open_edit(self) -> None:`" -> "`def test_issue_closed_is_kept_over_later_open_edit(self) -> None:`"
- [x] figurative-verbs-1596 tests/test_merge_driver.py:336 (Low, figurative-verbs): "Issue: closed on one branch beats a later open edit on the other." -> "Issue: closed on one branch is kept over a later open edit on the other."
- [x] figurative-verbs-1597 tests/test_merge_driver.py:384 (Low, figurative-verbs): "merge is not convergent: argument order changed the winner" -> "merge is not convergent: argument order changed which record was kept"
- [x] names-and-keys-104.7 tests/test_merge_driver.py:407 (Low, names-and-keys:internal): "`def test_draft_loses_to_every_active_status(self) -> None:`" -> "`def test_draft_is_replaced_by_every_active_status(self) -> None:`"
- [x] figurative-verbs-1598 tests/test_merge_driver.py:412 (Low, figurative-verbs): "The draft record carries the later timestamp, so only the rank can decide it." -> "The draft record has the later timestamp, so only the rank can decide it."
- [x] figurative-verbs-1599 tests/test_merge_driver.py:440 (Low, figurative-verbs): "draft beat {active} despite ranking below it" -> "draft was kept over {active} despite ranking below it"
- [x] figurative-verbs-1600 tests/test_merge_driver.py:473 (Low, figurative-verbs): "{earlier} vs {later}: later timestamp did not win, so the " f"two do not share a rank" -> "{earlier} vs {later}: later timestamp was not kept, so the " f"two do not share a rank"
- [x] figurative-verbs-1601 tests/test_merge_driver.py:478 (Low, figurative-verbs): "Same status: the record with the later updated_at still wins." -> "Same status: the record with the later updated_at is still kept."
- [x] figurative-verbs-1602 tests/test_merge_driver.py:531 (Low, figurative-verbs): "The UTC record is one hour later in absolute time, so it wins." -> "The UTC record is one hour later in absolute time, so it is kept."
- [x] figurative-verbs-1603 tests/test_merge_driver.py:559 (Low, figurative-verbs): "Which side a tie resolves to is the tie-break's business, and it must not depend on argument order (dogcat-1xgi) — so assert the two orders agree rather than naming a winner here." -> "The tie-break decides which side is kept, and that must not depend on argument order (dogcat-1xgi) — so assert the two orders agree rather than naming the side that is kept."
- [x] figurative-verbs-1604 tests/test_merge_driver.py:640 (Low, figurative-verbs): "Dep deleted by theirs should not be resurrected" -> "Dep deleted by theirs should not be restored"
- [x] figurative-verbs-1605 tests/test_merge_driver.py:651 (Low, figurative-verbs): "Dep deleted by ours should not be resurrected" -> "Dep deleted by ours should not be restored"
- [x] figurative-verbs-1606 tests/test_merge_driver.py:701 (Low, figurative-verbs): "Link deleted by theirs should not be resurrected" -> "Link deleted by theirs should not be restored"
- [x] figurative-verbs-1607 tests/test_merge_driver.py:875 (Low, figurative-verbs): "The driver replaces the ours file via a tempfile rename, and a tempfile is created 0600 — so without carrying the original mode across, a merge leaves the store readable only by whoever merged." -> "The driver replaces the ours file via a tempfile rename, and a tempfile is created 0600 — so unless the original mode is copied to it, a merge leaves the store readable only by whoever merged."
- [x] figurative-verbs-1608 tests/test_merge_driver.py:913 (Low, figurative-verbs): "Everything they merge lives in `.dogcats/issues.jsonl`, which that pattern already covers, so keeping them on it is free coverage of the configuration every user upgraded from an older dcat is still running until they re-run `dcat git setup`." -> "Everything they merge is in `.dogcats/issues.jsonl`, which that pattern already covers, so keeping them on it also tests the configuration that every user upgraded from an older dcat still has until they re-run `dcat git setup`."
- [x] figurative-verbs-1609 tests/test_merge_driver.py:1006 (Low, figurative-verbs): "The one with later updated_at wins (branch-b was created after A)" -> "The one with the later updated_at is kept (branch-b was created after A)"
- [x] term-drift-14.12 tests/test_merge_driver.py:1146 (Low, term-drift): "# Seed issue should have branch-b's title (last-write-wins)" -> "# Seed issue should have branch-b's title (last-writer-wins)"
- [x] term-drift-30.36 tests/test_merge_driver.py:1284 (Low, term-drift): """"Return the records of unrecognised kinds, in output order."""" -> """"Return the records of unrecognised record types, in output order.""""
- [x] figurative-verbs-1610 tests/test_merge_driver.py:1290 (Low, figurative-verbs): "Records of kinds this dcat does not understand survive the merge." -> "Records whose type this dcat does not recognize are kept by the merge."
- [x] term-drift-30.37 tests/test_merge_driver.py:1292 (Low, term-drift): "The merger used to assemble its result from the five known kinds only," -> "The merger used to assemble its result from the five known record types only,"
- [x] figurative-verbs-1611 tests/test_merge_driver.py:1299 (Low, figurative-verbs): "A kind only theirs knows about is still in the merged output." -> "A record of an unknown record type that is only in theirs is still in the merged output."
- [x] figurative-verbs-1612 tests/test_merge_driver.py:1308 (Low, figurative-verbs): "Side symmetry: an unknown kind only ours carries also survives." -> "Side symmetry: a record of an unknown record type that is only in ours is also kept."
- [x] figurative-verbs-1613 tests/test_merge_driver.py:1316 (Low, figurative-verbs): "Both sides carrying the same unknown record collapse to one row." -> "The same unknown record on both sides is written as one record."
- [x] term-drift-30.38 tests/test_merge_driver.py:1346 (Low, term-drift): """"Base is deliberately not consulted for unknown kinds." -> """"Base is deliberately not consulted for unknown record types."
- [x] term-drift-30.39 tests/test_merge_driver.py:1349 (Low, term-drift): "Unknown kinds do not: a tool that cannot parse the kind cannot tell" -> "Unknown record types do not: a tool that cannot parse the record type cannot tell"
- [x] figurative-verbs-1614 tests/test_merge_driver.py:1360 (Low, figurative-verbs): "Unknown records land after the events, keeping compaction order." -> "Unknown records are placed after the events, keeping compaction order."
- [x] term-drift-30.40 tests/test_merge_driver.py:1370 (Low, term-drift): """"Adding an unknown record changes nothing about the five known kinds."""" -> """"Adding an unknown record changes nothing about the five known record types.""""
- [x] figurative-verbs-1615 tests/test_merge_driver.py:1426 (Low, figurative-verbs): "End-to-end through git: an unknown record outlives a driver-run merge." -> "End-to-end through git: an unknown record is still in the file after a driver-run merge."
- [x] figurative-verbs-1616 tests/test_merge_driver.py:1428 (Low, figurative-verbs): "The record is appended to the JSONL directly because no dcat command writes a kind dcat does not know — that is the scenario." -> "The record is appended to the JSONL directly because no dcat command writes a record type dcat does not recognize — that is the scenario."
- [x] term-drift-30.41 tests/test_merge_driver.py:1439 (Low, term-drift): "# Branch A: a newer dcat appends a kind this dcat cannot parse." -> "# Branch A: a newer dcat appends a record type this dcat cannot parse."
- [x] term-drift-30.42 tests/test_merge_driver.py:1462 (Low, term-drift): "# The known kinds still load out of the same file." -> "# The known record types still load out of the same file."
- [x] term-drift-30.43 tests/test_merge_driver.py:1474 (Low, term-drift): "that emitted only the kinds this dcat models (dogcat-68ij)." -> "that emitted only the record types this dcat models (dogcat-68ij)."
- [x] term-drift-30.44 tests/test_merge_driver.py:1528 (Low, term-drift): """"Filter merged output down to one record kind, preserving order."""" -> """"Filter merged output down to one record type, preserving order.""""
- [x] term-drift-12.18 tests/test_merge_driver.py:1629 (Low, term-drift): """"Two branches running the same ``dcat dep add`` keep one audit trail." -> """"Two branches running the same ``dcat dep add`` keep one set of events."
- [x] names-and-keys-104.8 tests/test_merge_driver.py:1655 (Low, names-and-keys:internal): "`def test_deletion_still_wins_over_silence_both_directions(self) -> None:`" -> "`def test_deletion_is_kept_over_no_change_both_directions(self) -> None:`"
- [x] figurative-verbs-1617 tests/test_merge_driver.py:1683 (Low, figurative-verbs): "Callers reach ``merge_jsonl`` both ways: ``dcat git merge-driver`` parses three files into three sets of distinct dicts, while ``git_rebase`` and the storage tests hand the same list object to more than one argument, so one dict can be reached as ours *and* theirs." -> "``merge_jsonl`` is called both ways: ``dcat git merge-driver`` parses three files into three sets of distinct dicts, while ``git_rebase`` and the storage tests pass the same list object as more than one argument, so one dict can be in ours *and* theirs."
- [x] term-drift-13.953 tests/test_merge_driver.py:1720 (Low, term-drift): "`def _two_branches_into_a_loop() -> tuple[`" -> "`def _two_branches_into_a_cycle() -> tuple[`"
- [x] figurative-verbs-1618 tests/test_merge_driver.py:1725 (Low, figurative-verbs): "Neither branch holds a loop on its own, and ``dcat update`` accepts both." -> "Neither branch contains a cycle on its own, and ``dcat update`` accepts both."
- [x] term-drift-13.954 tests/test_merge_driver.py:1748 (Low, term-drift): "`def _loop_already_on_ours() -> tuple[`" -> "`def _cycle_already_in_ours() -> tuple[`"
- [x] figurative-verbs-1619 tests/test_merge_driver.py:1751 (Low, figurative-verbs): "Build a merge where ours carried the loop in, and theirs adds an issue." -> "Build a merge where the cycle was already in ours, and theirs adds an issue."
- [x] term-drift-13.955 tests/test_merge_driver.py:1758 (Low, term-drift): "`class TestParentLoopFromMerge:`" -> "`class TestParentCycleFromMerge:`"
- [x] figurative-verbs-1620 tests/test_merge_driver.py:1759 (Low, figurative-verbs): "Two valid parent changes merge into a loop, and the callers say so." -> "Two valid parent changes merge into a cycle, and the callers report it."
- [x] term-drift-13.956 tests/test_merge_driver.py:1765 (Low, term-drift): "`def test_two_valid_branches_merge_into_a_loop(self) -> None:`" -> "`def test_two_valid_branches_merge_into_a_cycle(self) -> None:`"
- [x] figurative-verbs-1621 tests/test_merge_driver.py:1766 (Low, figurative-verbs): "Neither side holds a loop, the merged result does, both edits kept." -> "Neither side contains a cycle, the merged result does, both edits kept."
- [x] names-and-keys-107.6 tests/test_merge_driver.py:1778 (Low, names-and-keys:internal): "`def test_loop_one_side_already_held_is_not_new(self) -> None:`" -> "`def test_cycle_one_side_already_had_is_not_new(self) -> None:`"
- [x] figurative-verbs-1622 tests/test_merge_driver.py:1779 (Low, figurative-verbs): "A loop ours carried in is in the result, but this merge did not make it." -> "A cycle that was already in ours is in the result, but this merge did not make it."
- [x] term-drift-13.35 tests/test_merge_driver.py:1789 (Low, term-drift): """"A side is a log: a later record that clears the parent ends the loop."""" -> """"A side is a log: a later record that clears the parent ends the cycle.""""
- [x] term-drift-13.957 tests/test_merge_driver.py:1797 (Low, term-drift): "`def test_same_issues_looped_the_other_way_round_is_new(self) -> None:`" -> "`def test_same_issues_in_a_reversed_cycle_is_new(self) -> None:`"
- [x] term-drift-13.36 tests/test_merge_driver.py:1798 (Low, term-drift): """"A loop is its links, not its members: reversed, it is another loop."""" -> """"A cycle is its links, not its members: reversed, it is another cycle.""""
- [x] term-drift-13.958 tests/test_merge_driver.py:1809 (Low, term-drift): "`def test_no_loop_in_an_ordinary_merge(self) -> None:`" -> "`def test_no_cycle_in_an_ordinary_merge(self) -> None:`"
- [x] term-drift-13.37 tests/test_merge_driver.py:1810 (Low, term-drift): """"A parent chain and a parent outside the records are not loops."""" -> """"A parent chain and a parent outside the records are not cycles.""""
- [x] term-drift-30.45 tests/test_merge_driver.py:1820 (Low, term-drift): """"Other kinds are skipped, and a non-string parent is no parent."""" -> """"Other record types are skipped, and a non-string parent is no parent.""""
- [x] term-drift-13.38 tests/test_merge_driver.py:1832 (Low, term-drift): """"The loop check adds no second unknown-kind warning to a merge."""" -> """"The cycle check adds no second unknown-record-type warning to a merge.""""
- [x] term-drift-13.959 tests/test_merge_driver.py:1840 (Low, term-drift): "`def test_description_names_the_loop_and_the_fix(self) -> None:`" -> "`def test_description_names_the_cycle_and_the_fix(self) -> None:`"
- [x] term-drift-13.39 tests/test_merge_driver.py:1841 (Low, term-drift): """"The rendered line closes the loop and gives a runnable command."""" -> """"The rendered line closes the cycle and gives a runnable command.""""
- [x] term-drift-13.40 tests/test_merge_driver.py:1867 (Low, term-drift): """"The driver writes the merge as it resolved and names the loop."""" -> """"The driver writes the merge as it resolved and names the cycle.""""
- [x] names-and-keys-110.2 tests/test_merge_driver.py:1890 (Low, names-and-keys:internal): "`def test_merge_driver_is_silent_without_a_loop(`" -> "`def test_merge_driver_logs_no_warning_without_a_cycle(`"
- [x] names-and-keys-110.3 tests/test_merge_driver.py:1908 (Low, names-and-keys:internal): "`def test_merge_driver_is_silent_about_a_loop_it_did_not_make(`" -> "`def test_merge_driver_logs_no_warning_about_a_cycle_it_did_not_make(`"
- [x] figurative-verbs-1623 tests/test_merge_driver.py:1911 (Low, figurative-verbs): "A loop ours already held merges through without a warning." -> "A cycle that was already in ours is merged without a warning."
- [x] term-drift-30.46 tests/test_merge_edge_cases.py:172 (Low, term-drift): "that skipping an unknown kind was the conservative choice. It is not:" -> "that skipping an unknown record type was the conservative choice. It is not:"
- [x] term-drift-30.47 tests/test_merge_edge_cases.py:174 (Low, term-drift): "erased the record. The kinds this dcat understands merge exactly as" -> "erased the record. The record types this dcat understands merge exactly as"
- [x] figurative-verbs-1624 tests/test_merge_properties.py:102 (Low, figurative-verbs): "With only id and updated_at varying, two lists that collided on the same id *and* the same timestamp produced byte-identical records, so the convergence property held trivially and could not see the argument-order bug." -> "With only id and updated_at varying, two lists that collided on the same id *and* the same timestamp produced byte-identical records, so the convergence property held trivially and could not detect the argument-order bug."
- [x] figurative-verbs-1625 tests/test_merge_properties.py:139 (Low, figurative-verbs): "Both sides draw identities from one small pool so keys collide often, and vary created_by/created_at so a collision is not byte-identical — a convergence property over identical records cannot see a side-label resolution (dogcat-4ol3, same trap as the issue generator above)." -> "Both sides draw identities from one small pool so keys collide often, and vary created_by/created_at so a collision is not byte-identical — a convergence property over identical records cannot detect a side-label resolution (dogcat-4ol3, same problem as in the issue generator above)."
- [x] term-drift-30.48 tests/test_merge_properties.py:191 (Low, term-drift): """"Filter merged output to one record kind, preserving output order."""" -> """"Filter merged output to one record type, preserving output order.""""
- [x] figurative-verbs-1626 tests/test_merge_properties.py:335 (Low, figurative-verbs): "When both sides edit an issue, later timestamp wins." -> "When both sides edit an issue, the record with the later timestamp is kept."
- [x] figurative-verbs-1627 tests/test_merge_properties.py:367 (Low, figurative-verbs): "When both sides edit, ours wins if it has the later timestamp." -> "When both sides edit, ours is kept if it has the later timestamp."
- [x] names-and-keys-104.9 tests/test_merge_properties.py:442 (Low, names-and-keys:internal): "`class TestDeletionWinsOverSilence:`" -> "`class TestDeletionIsKeptOverNoChange:`"
- [x] figurative-verbs-1628 tests/test_merge_properties.py:443 (Low, figurative-verbs): "Invariant: delete on one side wins over no-op on other." -> "Invariant: a delete on one side is kept when the other side did not change the record."
- [x] names-and-keys-104.10 tests/test_merge_properties.py:445 (Low, names-and-keys:internal): "`def test_delete_issue_wins_over_no_op(self) -> None:`" -> "`def test_deleted_issue_is_kept_over_no_change(self) -> None:`"
- [x] figurative-verbs-1629 tests/test_merge_properties.py:446 (Low, figurative-verbs): "A deleted issue is not resurrected if other side doesn't observe it." -> "A deleted issue stays deleted if the other side has no record of it."
- [x] figurative-verbs-1630 tests/test_merge_properties.py:452 (Low, figurative-verbs): "Not mentioned on theirs (silent)" -> "Not in theirs"
- [x] names-and-keys-104.11 tests/test_merge_properties.py:463 (Low, names-and-keys:internal): "`class TestReAddWinsOverDelete:`" -> "`class TestReAddIsKeptOverDelete:`"
- [x] figurative-verbs-1631 tests/test_merge_properties.py:464 (Low, figurative-verbs): "Invariant: re-add by one side wins over a stale delete." -> "Invariant: a re-add by one side is kept over a stale delete."
- [x] names-and-keys-104.12 tests/test_merge_properties.py:466 (Low, names-and-keys:internal): "`def test_readd_issue_wins_over_stale_delete(self) -> None:`" -> "`def test_readded_issue_is_kept_over_stale_delete(self) -> None:`"
- [x] figurative-verbs-1632 tests/test_merge_properties.py:467 (Low, figurative-verbs): "A re-add after a delete wins because it's not in base." -> "A re-add after a delete is kept because it's not in base."
- [x] copula-dressing-38 tests/test_merge_scale.py:16 (Low, copula-dressing): "slow CI (esp. macOS arm64) regularly exhibits 2-3x variance." -> "slow CI (esp. macOS arm64) regularly has 2-3x variance."
- [x] figurative-verbs-1633 tests/test_models.py:233 (Low, figurative-verbs): "Build an issue record carrying enum values a newer dcat might write." -> "Build an issue record with enum values a newer dcat might write."
- [x] figurative-verbs-1634 tests/test_models.py:276 (Low, figurative-verbs): "A record with only known values carries no raw values." -> "A record with only known values has no raw values."
- [x] names-and-keys-111.4 tests/test_models.py:294 (Low, names-and-keys:internal): "`def test_display_and_filters_still_see_unknown(self) -> None:`" -> "`def test_display_and_filters_still_receive_unknown(self) -> None:`"
- [x] figurative-verbs-1635 tests/test_models.py:295 (Low, figurative-verbs): "Display uses the UNKNOWN glyph and filters see ``unknown``." -> "Display uses the UNKNOWN symbol and filters receive ``unknown``."
- [x] fixtures-12 tests/test_models.py:635 (Low, fixtures): "`external_ref="https://github.com/project/issues/123",`" -> "`external_ref="https://example.com/project/issues/123",`"
- [x] fixtures-13 tests/test_models.py:636 (Low, fixtures): "`design="https://figma.com/file/...",`" -> "`design="https://example.com/design",`"
- [x] fixtures-10 tests/test_models.py:640 (Low, fixtures): "`updated_by="agent@bot.com",`" -> "`updated_by="agent@example.com",`"
- [x] fixtures-11 tests/test_models.py:887 (Low, fixtures): "`updated_by="agent@bot.com",`" -> "`updated_by="agent@example.com",`"
- [x] term-drift-41.18 tests/test_models.py:1079 (Low, term-drift): """"Draft status has pencil emoji."""" -> """"Draft status has symbol ✎.""""
- [x] figurative-verbs-1636 tests/test_models.py:1195 (Low, figurative-verbs): "Field-sniffing is bypassed when ``record_type`` is set explicitly — otherwise a future new record kind could be silently merged with the wrong semantics (e.g. 'link' field shape misread as 'issue')." -> "Field-sniffing is bypassed when ``record_type`` is set explicitly — otherwise a future new record type could be merged with the wrong semantics without a warning (e.g. 'link' field shape misread as 'issue')."
- [x] figurative-verbs-1637 tests/test_models.py:1221 (Low, figurative-verbs): "The lazy issue map (dogcat-4g8d) relies on this: records that pass validation at load time must materialize without raising later, and records that would crash materialization must be rejected at load time (so they land in ``_bad_lines``)." -> "The lazy issue map (dogcat-4g8d) relies on this: records that pass validation at load time must materialize without raising later, and records that would crash materialization must be rejected at load time (so they are recorded in ``_bad_lines``)."
- [x] names-and-keys-106.3 tests/test_models.py:1306 (Low, names-and-keys:internal): "`def test_bad_field_type_lands_in_bad_lines(self, tmp_path: Any) -> None:`" -> "`def test_bad_field_type_is_recorded_in_bad_lines(self, tmp_path: Any) -> None:`"
- [x] figurative-verbs-1638 tests/test_models.py:1417 (Low, figurative-verbs): "No corpus case leaks a raw byte the terminal would interpret." -> "The output for every corpus case contains no raw byte the terminal would interpret."
- [x] figurative-verbs-1639 tests/test_models.py:1421 (Low, figurative-verbs): "{label}: leaked {leaked!r}" -> "{label}: output contains raw {leaked!r}"
- [x] figurative-verbs-1640 tests/test_multidev_workflows.py:101 (Low, figurative-verbs): "Final: LWW semantics apply - later timestamp wins for issue A." -> "Final: LWW semantics apply - the version of issue A with the later timestamp is kept."
- [x] figurative-verbs-1641 tests/test_multidev_workflows.py:140 (Low, figurative-verbs): "LWW semantics: whichever edit is more recent should be present (in this case, Bob's later edit wins, so his label should be there)" -> "LWW semantics: whichever edit is more recent should be present (in this case, Bob's later edit is kept, so his label should be there)"
- [x] figurative-verbs-1642 tests/test_multidev_workflows.py:218 (Low, figurative-verbs): "Both Dev2 and Dev3 edited Dev1's issues; later one should win" -> "Both Dev2 and Dev3 edited Dev1's issues; the later edit should be kept"
- [x] figurative-verbs-1643 tests/test_multidev_workflows.py:333 (Low, figurative-verbs): "Each issue carries the title set by its author — the merge must not have shuffled titles between records." -> "Each issue has the title set by its author — the merge must not have shuffled titles between records."
- [x] fixtures-18 tests/test_namespace_slug.py:28 (Low, fixtures): "`("caddy-dns-gigahost", "caddy-dns-gigahost"),`" -> "`("my-cool-project", "my-cool-project"),`"
- [x] fixtures-19 tests/test_namespace_slug.py:31 (Low, fixtures): "`("ren.no", "ren-no"),`" -> "`("example.com", "example-com"),`"
- [x] term-drift-27.16 tests/test_persistence.py:6 (Low, term-drift): "buffer and a fixture source file — no storage instance, no file lock." -> "buffer and a fixture source file — no storage instance, no advisory lock."
- [x] term-drift-9.22 tests/test_persistence.py:194 (Low, term-drift): """"A corrupt line in the source must not abort the rewrite (dogcat-5tix)."""" -> """"A malformed line in the source must not abort the rewrite (dogcat-5tix).""""
- [x] figurative-verbs-1644 tests/test_pull_variants.py:114 (Low, figurative-verbs): "A merge driver that quietly mixes fields, drops one side, or returns the wrong record entirely will fail this — ``is not None`` will not." -> "A merge driver that mixes fields, drops one side, or returns the wrong record entirely without an error will fail this — ``is not None`` will not."
- [x] figurative-verbs-1645 tests/test_pull_variants.py:119 (Low, figurative-verbs): "test setup must produce distinct updated_at timestamps so LWW has" " a definite winner" -> "test setup must produce distinct updated_at timestamps so that" " one side is definitely the later one"
- [x] figurative-verbs-1646 tests/test_pull_variants.py:125 (Low, figurative-verbs): "LWW lost {field_name}: merged=" -> "LWW did not keep {field_name}: merged="
- [x] figurative-verbs-1647 tests/test_pull_variants.py:137 (Low, figurative-verbs): "LWW semantics: latest updated_at wins for contested edits." -> "LWW semantics: the record with the latest updated_at is kept for contested edits."
- [x] figurative-verbs-1648 tests/test_pull_variants.py:161 (Low, figurative-verbs): "Capture each side's view of the contested issue BEFORE the merge so we can assert which side wins under LWW after merging." -> "Capture each side's view of the contested issue BEFORE the merge so we can assert which side is kept under LWW after merging."
- [x] figurative-verbs-1649 tests/test_pull_variants.py:178 (Low, figurative-verbs): "Shared issue: the LATER updated_at must win exactly." -> "Shared issue: the record with the LATER updated_at must be kept exactly."
- [x] figurative-verbs-1650 tests/test_pull_variants.py:178 (Low, figurative-verbs): "The earlier-side's edits are lost — that's the documented LWW contract, and asserting it explicitly guards against a future merge driver that quietly mixes fields." -> "The earlier-side's edits are lost — that's the documented LWW contract, and asserting it explicitly guards against a future merge driver that mixes fields without an error."
- [x] figurative-verbs-1651 tests/test_pull_variants.py:219 (Low, figurative-verbs): "Verify integrity AND that each record carries the title its author wrote — a merge driver that drops/swaps fields would leave the records present but with the wrong content." -> "Verify integrity AND that each record has the title its author wrote — a merge driver that drops/swaps fields would leave the records present but with the wrong content."
- [x] figurative-verbs-1652 tests/test_pull_variants.py:270 (Low, figurative-verbs): "Verify integrity and that the later-updated_at side won." -> "Verify integrity and that the side with the later updated_at was kept."
- [x] figurative-verbs-1653 tests/test_pull_variants.py:396 (Low, figurative-verbs): "Verify both unique issues exist + LWW winner on contested record." -> "Verify both unique issues exist + the contested record is the side with the later updated_at."
- [x] term-drift-18.19 tests/test_queries.py:85 (Low, term-drift): """"Dangling scan flags edges whose endpoints are gone."""" -> """"Dangling scan flags dependencies whose endpoints are gone.""""
- [x] figurative-verbs-1654 tests/test_records.py:30 (Low, figurative-verbs): "A plain add serializes every field and carries no op key." -> "A plain add serializes every field and has no op key."
- [x] figurative-verbs-1655 tests/test_records.py:66 (Low, figurative-verbs): "A plain add serializes every field and carries no op key." -> "A plain add serializes every field and has no op key."
- [x] figurative-verbs-1656 tests/test_records.py:205 (Low, figurative-verbs): "Older records carry the full id (with dash) directly in ``id``." -> "Older records contain the full id (with dash) directly in ``id``."
- [x] figurative-verbs-1657 tests/test_records.py:224 (Low, figurative-verbs): "A dependency reaching outside the set is kept, not archived." -> "A dependency with an endpoint outside the set is kept, not archived."
- [x] figurative-verbs-1658 tests/test_records.py:238 (Low, figurative-verbs): "A link reaching outside the set is kept, not archived." -> "A link with an endpoint outside the set is kept, not archived."
- [x] term-drift-12.19 tests/test_regression.py:192 (Low, term-drift): "# --- Audit trail ---" -> "# --- Who changed the issue ---"
- [x] term-drift-8.15 tests/test_regression.py:223 (Low, term-drift): "# --- Tombstone / soft-delete ---" -> "# --- Tombstone ---"
- [x] term-drift-8.16 tests/test_regression.py:226 (Low, term-drift): """"Fixture contains tombstone (soft-deleted) issues."""" -> """"Fixture contains tombstone (deleted) issues.""""
- [x] fixtures-4 tests/test_release_prep.py:26 (Low, fixtures): "`"GIT_AUTHOR_EMAIL": "test@test.com",`" -> "`"GIT_AUTHOR_EMAIL": "test@example.com",`"
- [x] fixtures-5 tests/test_release_prep.py:28 (Low, fixtures): "`"GIT_COMMITTER_EMAIL": "test@test.com",`" -> "`"GIT_COMMITTER_EMAIL": "test@example.com",`"
- [x] figurative-verbs-1659 tests/test_release_prep.py:109 (Low, figurative-verbs): "Checking only `refs/heads/<branch>` sent this case down the `worktree add -b` path, which branched off main and produced a sibling of the remote tip that no push could fast-forward." -> "Checking only `refs/heads/<branch>` made this case run `worktree add -b`, which branched off main and produced a sibling of the remote tip that no push could fast-forward."
- [x] figurative-verbs-1660 tests/test_release_prep.py:129 (Low, figurative-verbs): "A fix lands on main after that RC, which is why we cut another." -> "A fix is committed to main after that RC, which is why we cut another."
- [x] figurative-verbs-1661 tests/test_release_prep.py:143 (Low, figurative-verbs): "The branch carries the fix, so it was re-cut from main rather than left at the previous RC." -> "The branch contains the fix, so it was re-cut from main rather than left at the previous RC."
- [x] figurative-verbs-1662 tests/test_release_prep.py:160 (Low, figurative-verbs): "The remote branch holds a commit this clone's branch does not, so the non-fast-forward push is rejected." -> "The remote branch contains a commit this clone's branch does not, so the non-fast-forward push is rejected."
- [x] figurative-verbs-1663 tests/test_rename_namespace.py:322 (Low, figurative-verbs): "A concurrent process that appended between our last ``_load()`` and our ``_save_locked()`` would have its record silently overwritten by the rewrite." -> "If a concurrent process appended between our last ``_load()`` and our ``_save_locked()``, the rewrite would drop its record without an error."
- [x] figurative-verbs-1664 tests/test_rename_namespace.py:335 (Low, figurative-verbs): "A second long-lived storage instance (simulating a web server) has not seen the next append yet." -> "A second long-lived storage instance (simulating a web server), loaded before the next append."
- [x] term-drift-22.38 tests/test_rename_namespace.py:403 (Low, term-drift): """"rename-namespace refuses to run via the global fallback. (dogcat-mbk1)." -> """"rename-namespace refuses to run on the global default store. (dogcat-mbk1)."
- [x] copula-dressing-39 tests/test_reopen.py:20 (Low, copula-dressing): "Provide storage fixture." -> "Return a JSONLStorage in the temporary .dogcats directory."
- [x] copula-dressing-40 tests/test_reopen.py:27 (Low, copula-dressing): "Provide event log fixture." -> "Return an EventLog in the temporary .dogcats directory."
- [x] figurative-verbs-1665 tests/test_reopen.py:110 (Low, figurative-verbs): "Reopen on a tombstoned issue must raise, not resurrect it." -> "Reopen on a tombstoned issue must raise, not undo the deletion."
- [x] figurative-verbs-1666 tests/test_reopen.py:113 (Low, figurative-verbs): "Without this guard, a reopen would clear deleted_* fields and change status to OPEN — silently resurrecting a tombstone and losing its forensic record." -> "Without this guard, a reopen would clear deleted_* fields and change status to OPEN — undoing the deletion without an error and losing its forensic record."
- [x] figurative-verbs-1667 tests/test_schema.py:72 (Low, figurative-verbs): "Highest version wins, not first / last." -> "The highest version is returned, not the first / last."
- [x] figurative-verbs-1668 tests/test_schema.py:84 (Low, figurative-verbs): "Garbage versions are silently skipped." -> "Garbage versions are skipped without an error or a warning."
- [x] figurative-verbs-1669 tests/test_schema.py:124 (Low, figurative-verbs): "Records with the same MAJOR.MINOR.PATCH as the tool stay quiet." -> "Records with the same MAJOR.MINOR.PATCH as the tool log no warning."
- [x] figurative-verbs-1670 tests/test_schema.py:176 (Low, figurative-verbs): "A normal database (older or equal version) loads silently." -> "A normal store (older or equal version) loads without a warning."
- [x] term-drift-5.30 tests/test_schema.py:190 (Low, term-drift): """"A database written by a newer tool triggers a warning on load."""" -> """"A store written by a newer tool triggers a warning on load.""""
- [x] term-drift-41.19 tests/test_status_display.py:1 (Low, term-drift): """"Tests for the shared blocked-status glyph resolution (dogcat-4gj6)."""" -> """"Tests for the shared blocked-status symbol resolution (dogcat-4gj6).""""
- [x] term-drift-41.20 tests/test_status_display.py:30 (Low, term-drift): """"An open, dependency-blocked issue shows the blocked glyph + color."""" -> """"An open, dependency-blocked issue shows the blocked symbol + color.""""
- [x] term-drift-41.21 tests/test_status_display.py:44 (Low, term-drift): """"in_review / deferred / closed keep their natural glyph even if blocked."""" -> """"in_review / deferred / closed keep their natural symbol even if blocked.""""
- [x] term-drift-41.22 tests/test_status_display.py:52 (Low, term-drift): """"An issue not in blocked_ids always uses its natural glyph."""" -> """"An issue not in blocked_ids always uses its natural symbol.""""
- [x] term-drift-41.23 tests/test_status_display.py:67 (Low, term-drift): """"All three renderers resolve the same glyph for the same issue."""" -> """"All three renderers resolve the same symbol for the same issue.""""
- [x] term-drift-41.24 tests/test_status_display.py:82 (Low, term-drift): "# TUI Rich Text label starts with the glyph." -> "# TUI Rich Text label starts with the symbol."
- [x] figurative-verbs-1671 tests/test_status_display.py:88 (Low, figurative-verbs): "An issue you have started is not blocked, whatever its deps say (dogcat-132j)." -> "An issue you have started is not shown as blocked, whatever the status of its deps (dogcat-132j)."
- [x] figurative-verbs-1672 tests/test_status_display.py:91 (Low, figurative-verbs): "in_progress survives the blocked override the way in_review does." -> "The blocked symbol does not replace in_progress, the same as for in_review."
- [x] term-drift-41.25 tests/test_status_display.py:100 (Low, term-drift): """"Return the leading status glyph of the output line naming ``full_id``."""" -> """"Return the leading status symbol of the output line naming ``full_id``.""""
- [x] term-drift-41.26 tests/test_status_display.py:120 (Low, term-drift): """"``dcat list`` and ``dcat pr`` resolve one glyph per issue (dogcat-132j)."""" -> """"``dcat list`` and ``dcat pr`` resolve one symbol per issue (dogcat-132j).""""
- [x] term-drift-41.27 tests/test_status_display.py:144 (Low, term-drift): """"Both surfaces show the in-progress glyph, not the blocked one."""" -> """"Both surfaces show the in-progress symbol, not the blocked one.""""
- [x] figurative-verbs-1673 tests/test_status_display.py:161 (Low, figurative-verbs): "The override survives for the statuses it was written for." -> "The override still applies to the statuses it was written for."
- [x] figurative-verbs-1674 tests/test_storage.py:545 (Low, figurative-verbs): "The truncated line matches the event prefix but lacks the closing brace, so it takes the slow path and lands in _bad_lines." -> "The truncated line matches the event prefix but lacks the closing brace, so it takes the slow path and is recorded in _bad_lines."
- [x] figurative-verbs-1675 tests/test_storage.py:566 (Low, figurative-verbs): "Documented trade-off: skipped events don't feed the version check." -> "Documented trade-off: skipped events are not passed to the version check."
- [x] term-drift-9.23 tests/test_storage.py:597 (Low, term-drift): """"A corrupt non-last line is logged, skipped, and tracked for repair."""" -> """"A malformed non-last line is logged, skipped, and tracked for repair.""""
- [x] term-drift-9.24 tests/test_storage.py:601 (Low, term-drift): "# Valid first line, corrupt second, valid third" -> "# Valid first line, malformed second, valid third"
- [x] term-drift-9.25 tests/test_storage.py:618 (Low, term-drift): """"Test that a corrupted last line is tolerated (crash recovery)."""" -> """"Test that a malformed last line is tolerated (crash recovery).""""
- [x] term-drift-9.26 tests/test_storage.py:636 (Low, term-drift): """"Test that a single corrupt line (only line) is tolerated."""" -> """"Test that a single malformed line (only line) is tolerated.""""
- [x] term-drift-9.27 tests/test_storage.py:642 (Low, term-drift): "# Single corrupt line is the last line — tolerated" -> "# Single malformed line is the last line — tolerated"
- [x] figurative-verbs-1676 tests/test_storage.py:649 (Low, figurative-verbs): "A JSON-valid record dict_to_issue would choke on is caught at load." -> "A JSON-valid record that would make dict_to_issue raise is rejected at load."
- [x] figurative-verbs-1677 tests/test_storage.py:651 (Low, figurative-verbs): "With lazy materialization (dogcat-4g8d), validation must stay eager: the malformed record lands in _bad_lines during _load, not as an exception at some later access." -> "With lazy materialization (dogcat-4g8d), validation must stay eager: the malformed record is recorded in _bad_lines during _load, instead of raising an exception at some later access."
- [x] term-drift-9.28 tests/test_storage.py:746 (Low, term-drift): "Regression for dogcat-5tix: _load tolerated a corrupt last line and" -> "Regression for dogcat-5tix: _load tolerated a malformed last line and"
- [x] figurative-verbs-1678 tests/test_storage.py:784 (Low, figurative-verbs): "Regression for dogcat-3o3b: setattr-with-anything would silently persist e.g. ``priority=True``, ``labels='bug'``, ``status=42``." -> "Regression for dogcat-3o3b: setattr-with-anything would persist e.g. ``priority=True``, ``labels='bug'``, ``status=42`` without an error."
- [x] figurative-verbs-1679 tests/test_storage.py:828 (Low, figurative-verbs): "Without this guard ``priority=True`` would slip through ``validate_priority`` and persist on disk." -> "Without this guard ``priority=True`` would pass ``validate_priority`` and persist on disk."
- [x] figurative-verbs-1680 tests/test_storage.py:924 (Low, figurative-verbs): "Documents the current best-effort save contract: the in-memory state already mutated, and flushing keeps disk consistent with memory rather than silently dropping completed writes." -> "Documents the current best-effort save contract: the in-memory state already mutated, and flushing keeps disk consistent with memory rather than dropping completed writes without a warning."
- [x] figurative-verbs-1681 tests/test_storage.py:949 (Low, figurative-verbs): "Tombstone status is final — close/update/delete must not resurrect it." -> "Tombstone status is final — close/update/delete must not undo the deletion."
- [x] figurative-verbs-1682 tests/test_storage.py:958 (Low, figurative-verbs): "close() on a tombstoned issue raises rather than resurrecting it." -> "close() on a tombstoned issue raises rather than undoing the deletion."
- [x] figurative-verbs-1683 tests/test_storage.py:1085 (Low, figurative-verbs): "``_control_char_pattern`` covers ``\\x7f-\\x9f`` — pin that with a test so a regex change that drops the upper range silently re-opens a prompt-injection vector via ``\\x9b`` (CSI in C1)." -> "``_control_char_pattern`` covers ``\\x7f-\\x9f`` — pin that with a test, because a regex change that drops the upper range would re-open a prompt-injection vector via ``\\x9b`` (CSI in C1) without an error."
- [x] figurative-verbs-1684 tests/test_storage.py:1118 (Low, figurative-verbs): "Most existing storage tests use ASCII titles; without a multi-byte test, a regression in the JSON encoding (e.g. ``ensure_ascii=True``) or in the byte-size cap would slip through." -> "Most existing storage tests use ASCII titles; without a multi-byte test, a regression in the JSON encoding (e.g. ``ensure_ascii=True``) or in the byte-size cap would not be detected."
- [x] figurative-verbs-1685 tests/test_storage.py:1132 (Low, figurative-verbs): "Most tests use ``namespace='test'``; pin the format whitelist with realistic alternatives so a regression to the namespace validator surfaces here." -> "Most tests use ``namespace='test'``; test the accepted format with realistic alternatives so a regression to the namespace validator fails this test."
- [x] figurative-verbs-1686 tests/test_storage.py:1163 (Low, figurative-verbs): "Compaction must not silently demote 0644 → 0600." -> "Compaction must not change the file mode from 0644 to 0600."
- [x] figurative-verbs-1687 tests/test_storage.py:1206 (Low, figurative-verbs): "Regression for dogcat-4tl1: ``result.stderr.lower()`` substring checked for ``"not a git repository"``, but git emits localized strings under non-English LC_ALL, so the check failed and auto-compaction was silently disabled." -> "Regression for dogcat-4tl1: ``result.stderr.lower()`` substring checked for ``"not a git repository"``, but git emits localized strings under non-English LC_ALL, so the check failed and auto-compaction did not run."
- [x] term-drift-13.960 tests/test_storage.py:1342 (Low, term-drift): "`class TestParentLoopRefused:`" -> "`class TestParentCycleRefused:`"
- [x] figurative-verbs-1688 tests/test_storage.py:1381 (Low, figurative-verbs): "Nothing of the refused update reaches disk." -> "Nothing of the refused update is written to disk."
- [x] term-drift-13.41 tests/test_storage.py:1395 (Low, term-drift): """"Clearing a parent never counts as a loop."""" -> """"Clearing a parent never counts as a cycle.""""
- [x] term-drift-13.42 tests/test_storage.py:1401 (Low, term-drift): """"A non-string parent is rejected by the type check, not the loop check."""" -> """"A non-string parent is rejected by the type check, not the cycle check.""""
- [x] term-drift-13.961 tests/test_storage.py:1406 (Low, term-drift): "`def test_existing_loop_above_does_not_hang(self, storage: JSONLStorage) -> None:`" -> "`def test_existing_cycle_above_does_not_hang(self, storage: JSONLStorage) -> None:`"
- [x] term-drift-13.43 tests/test_storage.py:1407 (Low, term-drift): """"A loop already further up (merge, hand edit) ends the check."""" -> """"A cycle already further up (merge, hand edit) ends the check.""""
- [x] term-drift-24.8 tests/test_storage.py:1621 (Low, term-drift): """"Test that close() and delete() accept operator parameters."""" -> """"Test that close() and delete() accept the name of the user.""""
- [x] term-drift-14.13 tests/test_storage.py:1754 (Low, term-drift): "# Last-write-wins: the final record is the tombstone" -> "# The last record for the id is kept: it is the tombstone"
- [x] figurative-verbs-1689 tests/test_storage.py:1987 (Low, figurative-verbs): "Fields not in UPDATABLE_FIELDS are silently skipped." -> "Fields not in UPDATABLE_FIELDS are skipped without an error."
- [x] term-drift-14.14 tests/test_storage.py:2205 (Low, term-drift): "collapse into one under last-write-wins replay." -> "collapse into one when replay keeps the last record for an id."
- [x] term-drift-5.31 tests/test_storage.py:2209 (Low, term-drift): """"An empty database has no collisions."""" -> """"An empty store has no collisions.""""
- [x] figurative-verbs-1690 tests/test_storage.py:2259 (Low, figurative-verbs): "Both verdicts now come off the load pass." -> "Both results are now computed in the load pass."
- [x] figurative-verbs-1691 tests/test_storage.py:2265 (Low, figurative-verbs): "Repeat calls parse nothing: the load pass already answered." -> "Repeat calls parse nothing: the load pass already computed the result."
- [x] figurative-verbs-1692 tests/test_storage.py:2309 (Low, figurative-verbs): "No title: precheck rejects it, so it lands in _bad_lines." -> "No title: precheck rejects it, so it is recorded in _bad_lines."
- [x] figurative-verbs-1693 tests/test_storage.py:2344 (Low, figurative-verbs): "The orphan verdict is unchanged now that it comes off the load pass." -> "The orphan result is unchanged now that it is computed in the load pass."
- [x] figurative-verbs-1694 tests/test_storage.py:2362 (Low, figurative-verbs): "The event-line fast path stays free for every other command." -> "On every other command, the event-line fast path does not collect event issue ids."
- [x] term-drift-30.49 tests/test_storage.py:2368 (Low, term-drift): """"A record kind this dcat does not model survives the prune rewrite."""" -> """"A record type this dcat does not model survives the prune rewrite.""""
- [x] term-drift-32.10 tests/test_storage.py:2576 (Low, term-drift): "# The c<->d relations remain untouched" -> "# The c<->d dependencies and links remain untouched"
- [x] term-drift-27.17 tests/test_storage.py:2587 (Low, term-drift): """"Test that file lock creates a lock file."""" -> """"Test that advisory lock creates a lock file.""""
- [x] figurative-verbs-1695 tests/test_storage.py:2618 (Low, figurative-verbs): "Asserts no errors and exact issue count so a regression that drops writes (e.g. lost wakeup, truncate-vs-rename ordering) shows up instead of silently passing." -> "Asserts no errors and exact issue count so a regression that drops writes (e.g. lost wakeup, truncate-vs-rename ordering) fails this test instead of passing."
- [x] figurative-verbs-1696 tests/test_storage.py:3081 (Low, figurative-verbs): "All forwarded kwargs land on the constructed Issue." -> "All forwarded kwargs are set on the constructed Issue."
- [x] figurative-verbs-1697 tests/test_storage.py:3116 (Low, figurative-verbs): "``timestamp`` lands on created_at and updated_at, and survives reload." -> "``timestamp`` is stored in created_at and updated_at, and is unchanged after reload."
- [x] figurative-verbs-1698 tests/test_storage.py:3118 (Low, figurative-verbs): "Regression for dogcat-2wng: only the ID generator saw it, so a backdated import or test fixture still stamped "now"." -> "Regression for dogcat-2wng: it was passed only to the ID generator, so a backdated import or test fixture was still stamped "now"."
- [x] figurative-verbs-1699 tests/test_storage.py:3143 (Low, figurative-verbs): "Regression for dogcat-5l16: any non-zero git returncode used to fall through to "safe to compact", silently disabling the feature-branch protection on permission errors / lock contention." -> "Regression for dogcat-5l16: any non-zero git returncode used to fall through to "safe to compact", which disabled the feature-branch protection on permission errors / lock contention without a message."
- [x] figurative-verbs-1700 tests/test_storage.py:3325 (Low, figurative-verbs): "Every branch check lands at lock depth 0, and compaction still fires." -> "Every branch check runs at lock depth 0, and compaction still runs."
- [x] figurative-verbs-1701 tests/test_storage.py:3341 (Low, figurative-verbs): "Compaction dropped superseded issue records: 15 creates + 25 updates write 80 lines, and the file holds fewer." -> "Compaction dropped superseded issue records: 15 creates + 25 updates write 80 lines, and the file contains fewer."
- [x] figurative-verbs-1702 tests/test_storage.py:3362 (Low, figurative-verbs): "Warming is gated on the same counts, so a small store forks nothing." -> "The memo is warmed only when the same counts make compaction due, so a small store forks nothing."
- [x] figurative-verbs-1703 tests/test_storage.py:3373 (Low, figurative-verbs): "Regression guard for dogcat-e252: the ``_save_locked`` write closure now reuses ``_dep_record`` / ``_link_record`` instead of re-typing the record dicts inline, so a persisted field can't be silently dropped on rewrite." -> "Regression guard for dogcat-e252: the ``_save_locked`` write closure now reuses ``_dep_record`` / ``_link_record`` instead of re-typing the record dicts inline, so a persisted field can't be dropped on rewrite without an error."
- [x] figurative-verbs-1704 tests/test_storage.py:3418 (Low, figurative-verbs): "Return the raw lines of the store carrying an unmodelled record_type." -> "Return the raw lines of the store that have an unmodelled record_type."
- [x] figurative-verbs-1705 tests/test_storage.py:3434 (Low, figurative-verbs): "The merge driver stopped erasing these in dogcat-68ij, but the storage layer still did: ``_load`` sent them to the issue parser, which raised on the missing title, so they landed in ``_bad_lines``, set ``_needs_compaction``, and the next append rewrote the file without them." -> "The merge driver stopped erasing these in dogcat-68ij, but the storage layer still did: ``_load`` sent them to the issue parser, which raised on the missing title, so they were recorded in ``_bad_lines``, set ``_needs_compaction``, and the next append rewrote the file without them."
- [x] figurative-verbs-1706 tests/test_storage.py:3532 (Low, figurative-verbs): "It must not divert to _preserved." -> "It must not be stored in _preserved."
- [x] figurative-verbs-1707 tests/test_storage_coverage.py:256 (Low, figurative-verbs): "``_save`` is a known public-ish seam used elsewhere in the suite (see also TestAtomicRewrite)." -> "``_save`` is a private method that other tests in the suite also call (see also TestAtomicRewrite)."
- [x] figurative-verbs-1708 tests/test_storage_coverage.py:288 (Low, figurative-verbs): "The probe is now hung on the public _file_lock boundary instead: from a sibling lock-holder's perspective, the lock is held iff a non-blocking acquire fails." -> "The probe now wraps _file_lock instead: when tested through a second file descriptor, the lock is held iff a non-blocking acquire fails."
- [x] figurative-verbs-1709 tests/test_storage_coverage.py:302 (Low, figurative-verbs): "Wrap _file_lock so we can witness the lock state from a second file descriptor while the locked region runs." -> "Wrap _file_lock so we can check the lock state from a second file descriptor while the locked region runs."
- [x] term-drift-9.29 tests/test_storage_integrity.py:124 (Low, term-drift): """"Verify _load() tolerates a corrupt last line but rejects corrupt middle lines."""" -> """"Verify _load() tolerates a malformed last line but rejects malformed middle lines.""""
- [x] term-drift-9.30 tests/test_storage_integrity.py:154 (Low, term-drift): """"A corrupt line in the middle is logged, skipped, and tracked."""" -> """"A malformed line in the middle is logged, skipped, and tracked.""""
- [x] term-drift-9.31 tests/test_storage_integrity.py:168 (Low, term-drift): """"A corrupt second-to-last line is also skipped (not just very-last)."""" -> """"A malformed second-to-last line is also skipped (not just very-last).""""
- [x] term-drift-9.32 tests/test_storage_integrity.py:208 (Low, term-drift): """"After recovering from a corrupt last line, normal operations still work."""" -> """"After recovering from a malformed last line, normal operations still work.""""
- [x] figurative-verbs-1710 tests/test_storage_integrity.py:256 (Low, figurative-verbs): "'manual' should not be in UPDATABLE_FIELDS (it lives in metadata)." -> "'manual' should not be in UPDATABLE_FIELDS (it is stored in metadata)."
- [x] term-drift-9.33 tests/test_storage_integrity.py:261 (Low, term-drift): """"Verify _save() (compaction) handles corrupt lines in the existing file."""" -> """"Verify _save() (compaction) handles malformed lines in the existing file.""""
- [x] term-drift-9.34 tests/test_storage_integrity.py:271 (Low, term-drift): "# Inject a corrupt line" -> "# Inject a malformed line"
- [x] term-drift-9.35 tests/test_storage_integrity.py:275 (Low, term-drift): "# Reload (tolerates corrupt last line)" -> "# Reload (tolerates malformed last line)"
- [x] term-drift-9.36 tests/test_storage_integrity.py:279 (Low, term-drift): "# Compaction should succeed — not crash on the corrupt line" -> "# Compaction should succeed — not crash on the malformed line"
- [x] term-drift-9.37 tests/test_storage_integrity.py:289 (Low, term-drift): """"Event records are preserved even when the file has a corrupt line."""" -> """"Event records are preserved even when the file has a malformed line.""""
- [x] term-drift-9.38 tests/test_storage_integrity.py:337 (Low, term-drift): """"After recovering from corrupt last line, compaction produces a clean file."""" -> """"After recovering from malformed last line, compaction produces a clean file.""""
- [x] term-drift-9.39 tests/test_storage_integrity.py:347 (Low, term-drift): "# Reload (tolerates corrupt last line)" -> "# Reload (tolerates malformed last line)"
- [x] figurative-verbs-1711 tests/test_storage_integrity.py:409 (Low, figurative-verbs): "Our in-memory state doesn't know about "ext"." -> "Our in-memory state does not contain "ext"."
- [x] figurative-verbs-1712 tests/test_storage_stale_writes.py:3 (Low, figurative-verbs): "The TUI and web UI hold one storage instance for their whole life." -> "The TUI and web UI use one storage instance for as long as they run."
- [x] names-and-keys-114 tests/test_storage_stale_writes.py:78 (Low, names-and-keys:internal): "`def test_update_does_not_revive_external_tombstone(`" -> "`def test_update_keeps_external_tombstone(`"
- [x] figurative-verbs-1713 tests/test_storage_stale_writes.py:81 (Low, figurative-verbs): "Update does not revive external tombstone." -> "Update does not undo an external deletion."
- [x] names-and-keys-111 tests/test_storage_stale_writes.py:117 (Low, names-and-keys:internal): "`def test_parent_loop_check_sees_external_parent(`" -> "`def test_parent_cycle_check_reads_external_parent(`"
- [x] figurative-verbs-1714 tests/test_storage_stale_writes.py:120 (Low, figurative-verbs): "Parent loop check sees external parent." -> "The parent-cycle check includes a parent set by another process."
- [x] names-and-keys-111.1 tests/test_storage_stale_writes.py:129 (Low, names-and-keys:internal): "`def test_reopen_sees_external_close(`" -> "`def test_reopen_reads_external_close(`"
- [x] figurative-verbs-1715 tests/test_storage_stale_writes.py:132 (Low, figurative-verbs): "Reopen sees external close." -> "Reopen works on an issue closed by another process."
- [x] names-and-keys-111.2 tests/test_storage_stale_writes.py:140 (Low, names-and-keys:internal): "`def test_create_sees_externally_created_id(`" -> "`def test_create_reads_externally_created_id(`"
- [x] figurative-verbs-1716 tests/test_storage_stale_writes.py:143 (Low, figurative-verbs): "Create sees externally created id." -> "Create rejects an id already created by another process."
- [x] term-drift-9.40 tests/test_storage_stale_writes.py:168 (Low, term-drift): """"A corrupt-line rewrite works from the file, never from stale memory."""" -> """"A rewrite after a malformed line works from the file, never from stale memory.""""
- [x] figurative-verbs-1717 tests/test_storage_stale_writes.py:298 (Low, figurative-verbs): "Events keep the raw string of a status this dcat does not know." -> "Events keep the raw string of a status this dcat does not recognize."
- [x] term-drift-18.20 tests/test_storage_stale_writes.py:322 (Low, term-drift): """"Removing one unknown-typed edge leaves a different unknown type."""" -> """"Removing one dependency of an unknown type leaves a different unknown type.""""
- [x] figurative-verbs-1718 tests/test_stream.py:272 (Low, figurative-verbs): "Every event still reaches stdout; only retention is capped." -> "Every event is still printed to stdout; only retention is capped."
- [x] figurative-verbs-1719 tests/test_stream.py:626 (Low, figurative-verbs): "One updated issue means a one-record diff, whatever the store holds." -> "One updated issue means a one-record diff, however many issues the store contains."
- [x] figurative-verbs-1720 tests/test_stream.py:686 (Low, figurative-verbs): "A create and an update in one batch both surface." -> "A create and an update in one batch both emit an event."
- [x] figurative-verbs-1721 tests/test_stream.py:745 (Low, figurative-verbs): "Anything consuming `dcat stream` as a feed sees that order, so narrowing the diff must not reorder it." -> "Anything consuming `dcat stream` as a feed receives events in that order, so narrowing the diff must not reorder them."
- [x] figurative-verbs-1722 tests/test_stream.py:755 (Low, figurative-verbs): "A create written before an update still lands after it." -> "A create written before an update is still emitted after it."
- [x] figurative-verbs-1723 tests/test_stream.py:1031 (Low, figurative-verbs): "on_moved handles a FileMovedEvent landing on issues.jsonl." -> "on_moved handles a FileMovedEvent whose destination is issues.jsonl."
- [x] figurative-verbs-1724 tests/test_stream.py:1033 (Low, figurative-verbs): "Atomic-rewrite renames a tempfile onto issues.jsonl, so the move event is the load-bearing notification on macOS/Linux." -> "Atomic-rewrite renames a tempfile onto issues.jsonl, so on macOS/Linux the emitter has to handle the move event to detect the rewrite."
- [x] figurative-verbs-1725 tests/test_stream.py:1086 (Low, figurative-verbs): "Uses a real watchdog Observer against a temp file to make sure the schedule call wires the right handler types and doesn't choke on realistic FS events." -> "Uses a real watchdog Observer against a temp file to make sure the schedule call registers the right handler types and doesn't raise on realistic FS events."
- [x] figurative-verbs-1726 tests/test_tui_concurrency.py:121 (Low, figurative-verbs): "And the write has not landed: the lock holder still has it." -> "And the issue has not been written: the lock is still held."
- [x] names-and-keys-109.1 tests/test_tui_concurrency.py:238 (Low, names-and-keys:internal): "`class TestWorkerErrorsSurface:`" -> "`class TestWorkerErrorsAreReported:`"
- [x] figurative-verbs-1727 tests/test_tui_concurrency.py:239 (Low, figurative-verbs): "Errors raised on the worker thread reach the UI, as the sync path did." -> "Errors raised on the worker thread are shown in the UI, as they were on the sync path."
- [x] figurative-verbs-1728 tests/test_tui_correctness.py:1 (Low, figurative-verbs): "TUI correctness: crashes, refresh reach, unsaved edits, list drift." -> "TUI correctness: crashes, which views a refresh updates, unsaved edits, list drift."
- [x] figurative-verbs-1729 tests/test_tui_correctness.py:4 (Low, figurative-verbs): "Every test drives the real app over a real ``JSONLStorage`` in a temp store, because the bugs live in how the dashboard, the panel and the store interact." -> "Every test drives the real app over a real ``JSONLStorage`` in a temp store, because the bugs are in how the dashboard, the panel and the store interact."
- [x] figurative-verbs-1730 tests/test_tui_correctness.py:120 (Low, figurative-verbs): "Picker OptionList/Input messages must not reach the dashboard." -> "Picker OptionList/Input messages must not be handled by the dashboard."
- [x] term-drift-25.14 tests/test_tui_correctness.py:143 (Low, term-drift): "# Moving the picker highlight used to swap the split panel." -> "# Moving the picker highlight used to swap the split-pane panel."
- [x] names-and-keys-112.1 tests/test_tui_correctness.py:377 (Low, names-and-keys:internal): "`class TestRefreshReachesUser:`" -> "`class TestRefreshUpdatesScreen:`"
- [x] figurative-verbs-1731 tests/test_tui_correctness.py:378 (Low, figurative-verbs): "Refresh reaches whatever the user is looking at (dogcat-4r6t)." -> "Refresh updates whatever the user is looking at (dogcat-4r6t)."
- [x] figurative-verbs-1732 tests/test_tui_correctness.py:536 (Low, figurative-verbs): "The cursor lands on the row that took its place, and the panel follows it." -> "The cursor moves to the row that took its place, and the panel shows that row's issue."
- [x] names-and-keys-106.4 tests/test_tui_correctness.py:639 (Low, names-and-keys:internal): "`async def test_save_landing_after_panel_swap_updates_list(`" -> "`async def test_save_finishing_after_panel_swap_updates_list(`"
- [x] figurative-verbs-1733 tests/test_tui_correctness.py:642 (Low, figurative-verbs): "Save landing after panel swap updates list." -> "A save that completes after a panel swap updates the list."
- [x] names-and-keys-106.5 tests/test_tui_correctness.py:669 (Low, names-and-keys:internal): "`async def test_save_landing_after_panel_removed_updates_list(`" -> "`async def test_save_finishing_after_panel_removed_updates_list(`"
- [x] figurative-verbs-1734 tests/test_tui_correctness.py:672 (Low, figurative-verbs): "Save landing after panel removed updates list." -> "A save that completes after the panel is removed updates the list."
- [x] term-drift-29.10 tests/test_tui_correctness.py:853 (Low, term-drift): """"Retyping blocker by short id keeps it."""" -> """"Retyping blocker by partial id keeps it.""""
- [x] figurative-verbs-1735 tests/test_tui_dashboard.py:37 (Low, figurative-verbs): "``spec=JSONLStorage`` makes MagicMock raise ``AttributeError`` on references to methods the real class does not have, so a TUI/storage rename surfaces here instead of silently passing." -> "``spec=JSONLStorage`` makes MagicMock raise ``AttributeError`` on references to methods the real class does not have, so a TUI/storage rename makes these tests fail instead of pass."
- [x] figurative-verbs-1736 tests/test_tui_dashboard.py:42 (Low, figurative-verbs): "Without this, the dashboard's namespace/prefix config silently falls back to defaults because the path lookup short-circuits on a missing dir." -> "Without this, the dashboard's namespace config falls back to defaults without a message because the path lookup short-circuits on a missing dir."
- [x] fixtures-9 tests/test_tui_dashboard.py:194 (Low, fixtures): "`return_value="alice@test.com",`" -> "`return_value="alice@example.com",`"
- [x] figurative-verbs-1737 tests/test_tui_dashboard.py:366 (Low, figurative-verbs): "``storage.delete`` writes ``Status.TOMBSTONE`` and ``reopen`` gates on ``Status.CLOSED``, so the dialog's earlier "recoverable with dcat reopen" hint sent the user after a command that raises." -> "``storage.delete`` writes ``Status.TOMBSTONE`` and ``reopen`` accepts only ``Status.CLOSED``, so the dialog's earlier "recoverable with dcat reopen" hint named a command that raises."
- [x] figurative-verbs-1738 tests/test_tui_dashboard.py:443 (Low, figurative-verbs): "Cancel must own initial focus so reflexive Enter does not delete." -> "Cancel must have initial focus so reflexive Enter does not delete."
- [x] figurative-verbs-1739 tests/test_tui_dashboard.py:570 (Low, figurative-verbs): "Refresh should pick up the new issue" -> "Refresh should load the new issue"
- [x] figurative-verbs-1740 tests/test_tui_dashboard.py:577 (Low, figurative-verbs): "Surface deleted-out-from-under-us issues (dogcat-4g9i)." -> "Report issues that another process deleted (dogcat-4g9i)."
- [x] figurative-verbs-1741 tests/test_tui_dashboard.py:579 (Low, figurative-verbs): "Refresh and panel re-mount must not silently re-show stale data when the issue was tombstoned by another process." -> "Refresh and panel re-mount must not re-show stale data without a warning when the issue was tombstoned by another process."
- [x] figurative-verbs-1742 tests/test_tui_dashboard.py:588 (Low, figurative-verbs): "If the highlighted issue is gone after reload, surface a warning." -> "If the highlighted issue is gone after reload, show a warning."
- [x] figurative-verbs-1743 tests/test_tui_dashboard.py:745 (Low, figurative-verbs): "Panel must still be present and still hold the typed text" -> "Panel must still be present and still contain the typed text"
- [x] term-drift-25.15 tests/test_tui_dashboard.py:758 (Low, term-drift): """"After save, a sub-threshold terminal collapses out of split mode."""" -> """"After save, a sub-threshold terminal collapses out of split-pane mode.""""
- [x] term-drift-25.16 tests/test_tui_dashboard.py:778 (Low, term-drift): "# Shrink — the guard preserves split mode mid-edit" -> "# Shrink — the guard preserves split-pane mode mid-edit"
- [x] term-drift-25.17 tests/test_tui_dashboard.py:784 (Low, term-drift): "# Save — the post-save reapply must now collapse split mode" -> "# Save — the post-save reapply must now collapse split-pane mode"
- [x] names-and-keys-107.7 tests/test_tui_detail.py:543 (Low, names-and-keys:internal): "`async def test_deps_inputs_hold_bare_ids_in_edit_mode(self) -> None:`" -> "`async def test_deps_inputs_contain_bare_ids_in_edit_mode(self) -> None:`"
- [x] figurative-verbs-1744 tests/test_tui_detail.py:546 (Low, figurative-verbs): "`dcat edit` builds the panel with view_mode=False, so it never reaches ``enter_edit``; prefixed text left in the fields parsed as ids and aborted every save (dogcat-1iie)." -> "`dcat edit` builds the panel with view_mode=False, so ``enter_edit`` is never called; prefixed text left in the fields parsed as ids and aborted every save (dogcat-1iie)."
- [x] figurative-verbs-1745 tests/test_tui_detail.py:705 (Low, figurative-verbs): "Title > MAX_TITLE_LEN must notify and not reach storage." -> "Title > MAX_TITLE_LEN must notify and not be passed to storage."
- [x] figurative-verbs-1746 tests/test_tui_detail.py:736 (Low, figurative-verbs): "Description > MAX_DESC_LEN must notify and not reach storage." -> "Description > MAX_DESC_LEN must notify and not be passed to storage."
- [x] term-drift-13.44 tests/test_tui_detail.py:889 (Low, term-drift): "# would close the loop." -> "# would close the cycle."
- [x] term-drift-18.21 tests/test_tui_detail.py:912 (Low, term-drift): "# No new edge should have been added in either direction" -> "# No new dependency should have been added in either direction"
- [x] figurative-verbs-1747 tests/test_tui_detail.py:925 (Low, figurative-verbs): "Tombstoned parent picks up the ``parent-broken`` class." -> "A tombstoned parent's button is given the ``parent-broken`` class."
- [x] names-and-keys-102 tests/test_tui_feature_gate.py:1 (Low, names-and-keys:internal): "tests/test_tui_feature_gate.py (file name)" -> "tests/test_tui_command.py (file name; git mv)"
- [x] term-drift-25.18 tests/test_tui_split_pane.py:46 (Low, term-drift): """"Test that split mode activates/deactivates at the right thresholds."""" -> """"Test that split-pane mode activates/deactivates at the right thresholds.""""
- [x] term-drift-25.19 tests/test_tui_split_pane.py:50 (Low, term-drift): """"Split mode should activate when terminal is >= 200x40."""" -> """"Split-pane mode should activate when terminal is >= 200x40.""""
- [x] term-drift-25.20 tests/test_tui_split_pane.py:59 (Low, term-drift): """"Split mode should be inactive at default 80x24 size."""" -> """"Split-pane mode should be inactive at default 80x24 size.""""
- [x] term-drift-25.21 tests/test_tui_split_pane.py:68 (Low, term-drift): """"Split mode should be inactive when width < 200."""" -> """"Split-pane mode should be inactive when width < 200.""""
- [x] term-drift-25.22 tests/test_tui_split_pane.py:77 (Low, term-drift): """"Split mode should be inactive when height < 40."""" -> """"Split-pane mode should be inactive when height < 40.""""
- [x] term-drift-25.23 tests/test_tui_split_pane.py:106 (Low, term-drift): """"Test that the detail panel populates on highlight in split mode."""" -> """"Test that the detail panel populates on highlight in split-pane mode.""""
- [x] term-drift-25.24 tests/test_tui_split_pane.py:110 (Low, term-drift): """"Highlighting an issue in split mode shows the detail panel."""" -> """"Highlighting an issue in split-pane mode shows the detail panel.""""
- [x] term-drift-25.25 tests/test_tui_split_pane.py:137 (Low, term-drift): """"Test inline editing via 'e' key in split mode."""" -> """"Test inline editing via 'e' key in split-pane mode.""""
- [x] term-drift-25.26 tests/test_tui_split_pane.py:141 (Low, term-drift): """"Pressing 'e' in split mode triggers inline editing."""" -> """"Pressing 'e' in split-pane mode triggers inline editing.""""
- [x] term-drift-25.27 tests/test_tui_split_pane.py:177 (Low, term-drift): """"Test Enter key behavior in split vs narrow mode."""" -> """"Test Enter key behavior in split-pane and single-pane mode.""""
- [x] term-drift-25.28 tests/test_tui_split_pane.py:181 (Low, term-drift): """"Enter in split mode should NOT push a modal editor."""" -> """"Enter in split-pane mode should NOT push a modal editor.""""
- [x] term-drift-25.29 tests/test_tui_split_pane.py:200 (Low, term-drift): """"Enter in narrow mode should push a modal editor."""" -> """"Enter in single-pane mode should push a modal editor.""""
- [x] figurative-verbs-1748 tests/test_tui_split_pane.py:253 (Low, figurative-verbs): "Before the swap lock, a second swap starting mid-mount removed widgets whose Mount message was still queued, and Textual's Select answers Mount by querying its own children — so it raised NoMatches into the app (dogcat-xur2, seen as a Python 3.10 CI failure)." -> "Before the swap lock, a second swap starting mid-mount removed widgets whose Mount message was still queued, and Textual's Select handles Mount by querying its own children — so it raised NoMatches in the app (dogcat-xur2, seen as a Python 3.10 CI failure)."
- [x] term-drift-25.30 tests/test_tui_split_pane.py:306 (Low, term-drift): """"Pressing escape while editing in split mode should not quit."""" -> """"Pressing escape while editing in split-pane mode should not quit.""""
- [x] figurative-verbs-1749 tests/test_tui_split_pane.py:350 (Low, figurative-verbs): "The watcher returns quietly when #main-pane is not in the DOM." -> "The watcher returns without raising when #main-pane is not in the DOM."
- [x] figurative-verbs-1750 tests/test_tui_split_pane.py:370 (Low, figurative-verbs): "State set while the pane was missing lands once it exists." -> "State set while the pane was missing is applied once it exists."
- [x] figurative-verbs-1751 tests/test_tui_split_pane.py:391 (Low, figurative-verbs): "A value applied to a torn-down select is absorbed." -> "Applying a value to a torn-down select does not raise."
- [x] figurative-verbs-1752 tests/test_tui_split_pane.py:393 (Low, figurative-verbs): "Textual's Select answers Mount by pushing the value through SelectCurrent.update, which queries #label." -> "Textual's Select handles Mount by passing the value to SelectCurrent.update, which queries #label."
- [x] names-and-keys-112.2 tests/test_tui_split_pane.py:419 (Low, names-and-keys:internal): "`async def test_value_reaches_label_that_comes_back(self) -> None:`" -> "`async def test_value_is_set_on_label_that_comes_back(self) -> None:`"
- [x] figurative-verbs-1753 tests/test_tui_split_pane.py:420 (Low, figurative-verbs): "A swallowed update is re-applied once the child exists again." -> "An update that was skipped because the child was missing is re-applied once the child exists again."
- [x] figurative-verbs-1754 tests/test_utils.py:3 (Low, figurative-verbs): "The heuristic underwrites the ``dcat prime`` token budget — if it drifts silently the prime command can balloon past its budget without any test catching it." -> "The ``dcat prime`` token budget is checked with this heuristic — if the heuristic changes, the prime output can exceed its budget without any test failing."
- [x] term-drift-13.45 tests/test_validate.py:275 (Low, term-drift): """"Detect circular dependency chains."""" -> """"Detect dependency cycles.""""
- [x] term-drift-13.962 tests/test_validate.py:288 (Low, term-drift): "`def test_parent_loop(self) -> None:`" -> "`def test_parent_cycle(self) -> None:`"
- [x] term-drift-13.963 tests/test_validate.py:308 (Low, term-drift): "`def test_parent_loop_uses_resolved_state(self) -> None:`" -> "`def test_parent_cycle_uses_resolved_state(self) -> None:`"
- [x] term-drift-13.46 tests/test_validate.py:309 (Low, term-drift): """"A loop that a later record undoes is not reported."""" -> """"A cycle that a later record undoes is not reported.""""
- [x] term-drift-14.15 tests/test_validate.py:341 (Low, term-drift): "Last-write-wins: only the resolved record's references matter — the" -> "The last record for an id is kept: only the resolved record's references matter — the"
- [x] figurative-verbs-1755 tests/test_validate.py:557 (Low, figurative-verbs): "When ``git show ref:path`` fails, surface a warning instead of []." -> "When ``git show ref:path`` fails, return a warning instead of []."
- [x] figurative-verbs-1756 tests/test_validate.py:620 (Low, figurative-verbs): "This is the field-level loss case: A edits title, B edits priority, B's timestamp is later so B's entire record wins via LWW, losing A's title change." -> "This is the case where a concurrent edit is lost: A edits title, B edits priority, B's timestamp is later so B's entire record is kept via LWW, losing A's title change."
- [x] figurative-verbs-1757 tests/test_validate.py:622 (Low, figurative-verbs): "The detection should surface both field changes." -> "The detection should report both field changes."
- [x] figurative-verbs-1758 tests/test_validate.py:656 (Low, figurative-verbs): "Both fields must be surfaced — the whole point of field-level detection is that the user can see what each branch tried to change." -> "Both fields must be reported — the whole point of field-level detection is that the user can see what each branch tried to change."
- [x] figurative-verbs-1759 tests/test_validate.py:683 (Low, figurative-verbs): "Doctor --post-merge surfaces field names of concurrent edits." -> "Doctor --post-merge prints the field names of concurrent edits."
- [x] figurative-verbs-1760 tests/test_validate.py:685 (Low, figurative-verbs): "Stresses the user-facing case from dogcat-46xd: branches edit DIFFERENT fields, so LWW silently drops one — doctor's CLI output must name both affected fields so the user can recover." -> "Stresses the user-facing case from dogcat-46xd: branches edit DIFFERENT fields, so LWW drops one without a message — doctor's CLI output must name both affected fields so the user can recover."
- [x] figurative-verbs-1761 tests/test_validate.py:704 (Low, figurative-verbs): "Branch B: change priority only (later timestamp wins entire record)" -> "Branch B: change priority only (later timestamp, so B's entire record is kept)"
- [x] figurative-verbs-1762 tests/test_write_hook.py:86 (Low, figurative-verbs): "A store's config.toml is often committed, so it can't carry a hook." -> "A store's config.toml is often committed, so a hook set in it is not used."
- [x] names-and-keys-106.6 tests/test_write_hook.py:104 (Low, names-and-keys:internal): "`def test_allowed_write_lands_and_hook_sees_the_records(`" -> "`def test_allowed_write_is_written_and_hook_receives_the_records(`"
- [x] term-drift-10.8 tests/test_write_hook.py:121 (Low, term-drift): """"A refused create leaves the file and the in-memory store untouched."""" -> """"A rejected create leaves the file and the in-memory store untouched.""""
- [x] term-drift-10.9 tests/test_write_hook.py:137 (Low, term-drift): """"A long-lived process must not keep showing the refused value."""" -> """"A long-lived process must not keep showing the rejected value.""""
- [x] term-drift-11.9 tests/test_write_hook.py:151 (Low, term-drift): """"The buffered batch is vetted as one payload at flush."""" -> """"The buffered batch is validated as one payload at flush.""""
- [x] term-drift-9.41 tests/test_write_hook.py:165 (Low, term-drift): """"The corrupt-tail compaction runs after the hook, not before it." -> """"The compaction that drops a malformed last line runs after the hook, not before it."
- [x] figurative-verbs-1763 tests/test_write_hook.py:167 (Low, figurative-verbs): "That rewrite is made from memory, where the refused record already sits, so running it first would write the secret to disk." -> "That rewrite is made from memory, which already contains the rejected record, so running it first would write the secret to disk."
- [x] figurative-verbs-1764 tests/test_write_hook.py:188 (Low, figurative-verbs): "A typo in the command must not quietly disable scanning." -> "A typo in the command must not disable scanning without an error."
- [x] term-drift-10.10 tests/test_write_hook.py:197 (Low, term-drift): """"A hung hook is cut off and the write refused."""" -> """"A hung hook is cut off and the write rejected.""""
- [x] term-drift-10.11 tests/test_write_hook.py:225 (Low, term-drift): """"What a refused write looks like from the command line."""" -> """"What a rejected write looks like from the command line.""""
- [x] term-drift-10.12 tests/test_write_hook.py:274 (Low, term-drift): """"A refused multi-id command prints only the error, no success lines." -> """"A rejected multi-id command prints only the error, no success lines."
- [x] figurative-verbs-1765 tests/test_write_hook.py:300 (Low, figurative-verbs): "`dcat reopen` holds its success lines until the flush too." -> "`dcat reopen` also prints its success lines only after the flush."
- [x] figurative-verbs-1766 tests/test_write_hook.py:356 (Low, figurative-verbs): "The held success lines are printed once the flush succeeds." -> "The success lines are printed once the flush succeeds."
- [x] term-drift-10.13 tests/test_write_hook.py:407 (Low, term-drift): """"Broken TOML, a non-string hook or bad bytes refuse the write." -> """"Broken TOML, a non-string hook or bad bytes reject the write."
- [x] term-drift-10.14 tests/test_write_hook.py:421 (Low, term-drift): """"A config path that exists but can't be read refuses and is named."""" -> """"A config path that exists but can't be read rejects the write, and the error names it.""""
- [x] figurative-verbs-1767 tests/test_write_hook.py:446 (Low, figurative-verbs): "A command that can't be spawned refuses without leaking the OS error." -> "A command that can't be spawned rejects the write without including the OS error in the message."
- [x] figurative-verbs-1768 tests/test_write_hook.py:498 (Low, figurative-verbs): "Neither output stream reaches the terminal on success." -> "Neither output stream is printed to the terminal on success."
- [x] term-drift-10.15 tests/test_write_hook.py:552 (Low, term-drift): """"A refused first write creates no file, and a later clean write works."""" -> """"A rejected first write creates no file, and a later clean write works.""""
- [x] term-drift-10.16 tests/test_write_hook.py:571 (Low, term-drift): """"`change_namespace` vets once, rolls back on refusal, and keeps its event."""" -> """"`change_namespace` validates once, rolls back on rejection, and keeps its event.""""
- [x] term-drift-11.10 tests/test_write_hook.py:606 (Low, term-drift): """"`rename_namespace` vets every changed record and event in one run."""" -> """"`rename_namespace` validates every changed record and event in one run.""""
- [x] term-drift-10.17 tests/test_write_hook.py:674 (Low, term-drift): """"The shipped example refuses in_progress without acceptance, end to end."""" -> """"The shipped example rejects in_progress without acceptance, end to end.""""
- [x] term-drift-10.18 tests/test_write_hook_example.py:34 (Low, term-drift): """"One bad issue refuses the batch, named by id without echoing the record."""" -> """"One bad issue rejects the batch, named by id without echoing the record.""""
- [x] term-drift-9.42 tests/test_write_hook_example.py:54 (Low, term-drift): """"Unparseable input is refused without echoing what was read."""" -> """"Malformed input is rejected without echoing what was read.""""
- [x] term-drift-27.18 tests/tui_test_helpers.py:22 (Low, term-drift): "Wrap the call in ``asyncio.wait_for`` when a test holds the store lock —" -> "Wrap the call in ``asyncio.wait_for`` when a test holds the advisory lock —"
- [x] figurative-verbs-1769 tests/tui_test_helpers.py:54 (Low, figurative-verbs): "A worker finishing does not mean the messages it posts have been handled: a save hops through ``_SaveComplete`` and ``Saved`` before the app's handler runs, and that handler awaits a re-render before touching split mode." -> "A worker finishing does not mean the messages it posts have been handled: a save posts ``_SaveComplete`` and then ``Saved`` before the app's handler runs, and that handler awaits a re-render before changing split-pane mode."

## Contract names to change in dogcat 1.0

None of these names changes in this cleanup (`decisions.md`: `contracts: keep`). Names that only the inbox, proposals or web form use are left out, because epic dogcat-11ue deletes them.

"Alias" means that the old name is still accepted, or still printed beside the new one, for at least one release. The reasons and readers in the High table were checked in the code. The Medium tables come from the reviewers; their reader counts were spot-checked with `git grep`.

## High: the name states something that is not true

| # | current name | proposed name | reason | readers | alias or data migration |
|---|---|---|---|---|---|
| 1 | config key `git_tracking` (src/dogcat/config.py:307, src/dogcat/cli/_cmd_config.py:62) | `git_checks` | The key does not control whether git tracks the store. Two places read it, `dcat git check` (_cmd_docs.py:429) and the checks in `dcat prime` (_cmd_docs.py:1439), and both only skip the checks. `dcat init --no-git` keeps the store out of git by writing .gitignore. | every `.dogcats/config.toml`; 18 src lines, 59 test lines | Data migration: read both keys and rename in `migrate_config_keys` (config.py:965), as for `issue_prefix`. |
| 2 | dependency type `related` (src/dogcat/models.py:98) | remove the value; use a link of type `relates_to` | A dependency of type `related` blocks: `get_ready_work` and `get_blocked_issues` (src/dogcat/deps.py) never read `dep_type`. `dcat dep A add --depends-on B --type related` accepts it (storage.py:1706). | `issues.jsonl`, `dcat dep --type`, tests/test_models.py, the vulture recipe in the justfile | Data migration needed. A person must decide whether old records become `blocks`, which is how they behave, or links. |
| 3 | dependency type `parent-child` (src/dogcat/models.py:97) | remove the value; use the `parent` field | As for `related`: it blocks. Parentage is stored in the issue's `parent` field. The edge type `parent-child` in `dcat graph --json` is a different value and stays. | `issues.jsonl`, `dcat dep --type`, tests/test_idgen.py, tests/test_models.py | Data migration: convert stored records to `blocks`, which is how they behave. |
| 4 | link types `blocks` and `depends_on` (src/dogcat/models.py:186-187) | remove both; use a dependency | A link never blocks: `src/dogcat/deps.py` reads dependencies only. `dcat link A add --related B --type blocks` leaves B in `dcat ready`. | `issues.jsonl`, `dcat link --type`, `dcat export` | Link types are free text, so `add_link` must also reject the two words. Data migration: a person must decide between a dependency and another link type. |
| 5 | `dcat git check --json` key `dogcats_ignored` (_cmd_docs.py:362) | `dogcats_not_ignored` | `"dogcats_ignored": {"passed": true}` is printed when `.dogcats/` is **not** ignored (`passed=not dogcats_ignored`). The key next to it, `lock_ignored`, passes when the file **is** ignored. | scripts that parse `dcat git check --json`; no test names the key | Print both keys for one release. |
| 6 | flag `--open` on `list`, `show-all` and `random` (_cmd_read.py:709, 1003, 1173) | drop it and make `--status` repeatable: `--status open --status in_progress` | The flag also keeps `in_progress` issues (_cmd_read.py:402), while `dcat open` and `--status open` keep only `open`. `--active` was proposed too, but the merge documentation uses "active" for five statuses. | user scripts; 1 test line | Alias: keep `--open` as a hidden flag. |
| 7 | command `dcat git rebase` (_cmd_docs.py:538) | `dcat git resolve` | The command rebases nothing. It finds conflict markers, writes the merged records and runs `git add`. git's verb for that is resolve. | users in the middle of a rebase, `dcat git guide`, the message of `dcat git setup`, AGENTS.md, docs/merge-coverage.md; 11 test lines | Alias: keep `rebase`. |
| 8 | `dcat diff --json` event type `deleted` for a record that is gone (_cmd_diff.py:230) | `removed` | The event is printed when an id is in the old file and not in the new one, which is what `dcat archive` and `dcat prune` cause. Everywhere else `deleted` means that the status became `tombstone`. | `dcat diff --json`, `EVENT_SYMBOLS` in constants.py, the event colours in _formatting.py, tests/test_cmd_diff.py, tests/test_diff.py | New value; `dcat diff` events are not stored. |
| 9 | status value `removed` in the same event (_cmd_diff.py:235) | `null` | `removed` is not a member of `Status`. A reader that maps the value to a status fails. | as above | None. |
| 10 | command `dcat pr` (_cmd_workflow.py:1066) | `dcat wip` | In a tool with git commands, `pr` reads as pull request. The command lists issues with status in_progress or in_review and reads no pull request. | README.md, prime; 7 test lines | Alias: keep `pr`. |

## Medium: commands and flags

| current name | proposed name | reason | readers | alias or data migration |
|---|---|---|---|---|
| `--agent-only` (6 definitions) | `--exclude-manual` | It leaves out issues marked `--manual`; no issue is marked for agents. | 15 src lines, 13 test lines, and the example-md template that users copy into their repositories | permanent alias |
| `--all` on `list`, `show-all`, `random`, `chart` | `--all-statuses` | The namespace filter still applies, and `-A` is `--all-namespaces`. | scripts, tests, `dcat guide` | alias |
| `dcat blocked` | `dcat blocked-by-dependency` | It does not list `--status blocked`, while `open`, `in-progress`, `in-review` and `deferred` do list by status. | README.md, prime, tests/test_cmd_workflow.py | alias |
| `dcat status` | `dcat stats` | `status` is an issue's status everywhere else; this command prints the namespace and counts. | scripts on `dcat status --json` | alias |
| `dcat manual` | drop it for `dcat list --manual` | Next to `dcat guide`, `manual` reads as documentation. | README.md, tests/test_cmd_workflow.py | alias |
| `dcat features` | `dcat feature-flags` | `feature` is an issue type. | 1 guide line, 1 test line | optional; the registry is empty |
| `dcat info` | `dcat field-values` | It prints valid types, statuses and priorities, not information about the store. | 1 guide line, 4 test lines | alias |
| `dcat recently-added` | `dcat recently-created` | The field is `created_at`, the event is `created` and the command is `create`. | 3 src lines, 24 test lines, README.md | alias, also for `ra` |
| `dcat new` | `dcat create --edit` | `new`, `create`, `add` and `c` are four names for creating an issue. `new` does not say that it opens the TUI editor and blocks. | README.md, AGENTS.md, guide, tests | alias, also for `n` |
| `dcat prime` | `dcat agent-guide` | "Prime" is a figure; the command prints the workflow guide. | users' AGENTS.md and CLAUDE.md files, installed PreCompact hooks; 19 src, 17 test and 9 doc lines | permanent alias; `_upgrade_precompact_hook` can rewrite hooks |
| `dcat prime --replay` | `--last-flags` | `replay` means replaying JSONL records everywhere else. | installed PreCompact hooks (`PRECOMPACT_HOOK_COMMAND`, constants.py:364) | permanent alias |
| `dcat comment <id> delete` | `remove` | `dep`, `link` and `label` use `remove` for the same action. | completions, 2 test files | accept `delete` |
| `dcat chart --by` | `--group-by` | `--by` is the person who made a change on every other command, and the JSON key is `group_by`. | tests/test_cmd_chart.py | alias |
| `dcat link --related` | `--to` | The target is `to_id` in the record. With `--type duplicates` the issue is not "related". | guide, prime; 14 test lines | alias |
| `--use-existing-folder`, `--dir` on `init` | `--use-existing-store`, `--external-store` | Three flags for a store path use three nouns; the term is store. | README.md, docs/sharing-a-database.md, tests/test_cmd_init.py | alias |
| `--labels` on `create` and `update` | `--label` | The filters use `--label`, which `create` already accepts. | 30 test lines, AGENTS.md, guide, prime, example-md | alias |
| `--body`, `--acceptance-criteria`, `--snooze` | drop, or list in help as aliases | Second spellings of `--description`, `--acceptance` and `--snooze-until`. If the `acceptance` field is renamed (below), keep `--acceptance-criteria` instead. | scripts | alias |
| `--expand` | `--show-deferred-descendants` | The flag does not say what it expands. | 7 test lines, guide, prime | alias |
| `--without-comments` | `--no-comments` | The other negative filter is `--no-parent`. | 4 definitions, 5 test lines | alias |
| `--closed-after`, `--closed-before`, `--since` | `--since` and `--until` on every date filter | `recently-closed --since` and `list --closed-after` filter on the same field, with different names and date formats. An issue closed exactly at the `--closed-after` time is kept. | 3 definitions, 11 test lines | alias |

## Medium: config keys and environment variables

| current name | proposed name | reason | readers | alias or data migration |
|---|---|---|---|---|
| `default_storage` | `default_store`, or `fallback_store` if that term is chosen in the glossary | The term is store, not storage. | `~/.config/dogcat/config.toml` on each machine; 30 src lines, 82 test lines | read both keys; a config with only the old key must keep working |
| `pinned_namespaces` | `always_listed_namespaces` | The key adds a namespace with no issues to `dcat namespaces`; it does not make its issues visible. | config files; 15 src and 15 test lines | read both keys |
| `disable_legend_colors` | `legend_colors`, default true | `false` is a double negative. | config files | read the old key and invert it |
| `issue_prefix` | remove | `namespace` replaced it. | old config files | `dcat doctor --fix` already renames it |
| `DCAT_UNSAFE_CROSS_USER` | `DCAT_ALLOW_OTHER_USER_STORE` | The name does not say what crosses users. Any non-empty value turns it on, also `0`. | CI settings, docs/sharing-a-database.md | read both |
| `DCAT_RC_WALKUP_UNRESTRICTED` | `DCAT_SEARCH_RC_TO_ROOT` | "rc walkup" is an internal term. Any non-empty value turns it on. | as above | read both |

## Medium: `--json` keys and values

| command | current name | proposed name | reason | alias |
|---|---|---|---|---|
| `status` | `prefix` | `namespace` | The text output of the same command prints `Namespace:`. | print both |
| `doctor`, `git check` | `"status": "issues_found"` | `"checks_failed"` | An issue is a tracker record; the text says `Some checks failed`. CI steps read it. | none possible for a value; announce it |
| `doctor` | `optional` | `"failure_level": "warning"` | The check always runs; its failure is a warning. | print both |
| `doctor --post-merge` | `post_merge_skipped` | `post_merge_skip_reason` | The value is the reason as text. | print both |
| `doctor --post-merge` | `branch_1`, `branch_2` | `parent_1`, `parent_2` | The values are from the parents of the merge commit; `failed_refs` in the same output says `parent_1`. | print both |
| `doctor --check-id-distribution` | `p_cumulative`, `p_step` | `any_collision_probability`, `next_id_collision_probability` | The table and docs/id-collisions.md call the first one `p_all`. | print both |
| `stage` | `held_back` | `not_staged` | git's term. The entries are the dependencies and links that were not staged. | print both |
| `stage` | `rewritten` | `file_was_rewritten` | Next to `staged` and `unchanged` it reads as a list of issues. | print both |
| `repair-jsonl` | `bad_lines`, `lineno`, `sidecar` | `malformed_line_count`, `malformed_line_numbers`, `malformed_lines_file` | The values are a count, a list and a path. | print both |
| `prune` | `count` and `pruned` | `pruned_count`, with `dry_run` always present | A dry run, a real run and an empty dry run print three different shapes. | print both |
| `archive` | `archived`, `skipped` | `archived_count`, `skipped_count` | The values are numbers. | print both |
| `namespaces` | `issues` | `issue_count` | `issues` is a list in `dcat export`. | print both |
| `namespaces` | `visibility` | `visible` and `primary`, both booleans | The value can be `primary`, which is not a visibility. | print both |
| `link list` | `type` | `link_type` | The stored record and `dcat export` say `link_type`. | print both |
| `graph` | `from`, `to` | `from_id`, `to_id` | Every other output and the stored record use these. | print both |
| `config keys` | `default`, `values` | `default_text`, `allowed_values_text` | The values are sentences for a person; `unset_value` is the machine value. | print both |

## Medium: stored JSONL fields and Python names

| current name | proposed name | reason | readers | alias or data migration |
|---|---|---|---|---|
| issue field `acceptance` | `acceptance_criteria` | Issue trackers say "acceptance criteria", and so does the help text. | `issues.jsonl`, `--json` output, pre_write_hook scripts (examples/hooks/require_acceptance.py), older dcat versions | read both fields; write the new one only with a schema-breaking release (`SCHEMA_BREAKING_THRESHOLD` in _schema.py) |
| dependency field `type` | `dep_type` | The same concept is `issue_type` on an issue and `link_type` on a link. | `issues.jsonl`, the merge driver, `dcat dep list --json`, hook scripts, older dcat versions, which fail on a record without `type` | as above. High cost for a small gain: do it last, or not at all. |
| `metadata.no_agent` | remove | `manual` replaced it. | old records; 6 src and 9 test lines | rewrite it to `metadata.manual` first, or `--agent-only` stops leaving those issues out |
| `get_issue_prefix`, `set_issue_prefix`, `extract_prefix` (config.py:905-907) | remove | Aliases with the old word for namespace. | importers of the Python package; 10 test lines | none |

## File name

`docs/sharing-a-database.md` describes a store and could be `docs/sharing-a-store.md`. README.md, AGENTS.md, a comment in src/dogcat/config.py and published links name the file.

## Notes

| id | note |
|---|---|
| all rows in src/dogcat/cli/_cmd_docs.py lines 350-399 and 1271-1425 | `dcat prime` has a size limit: tests/test_git_commands.py:1025-1050 fails when the plain output is longer than MAX_PRIME_TOKENS (1500 tokens, 6003 characters). The output was 6002 characters before this cleanup. A scratch copy with the rows of this file applied printed 5992, and 7484 of 8003 for `--opinionated`. Do not make these rewrites longer. |
| all `identifiers` rows | Each rename includes every comment, docstring, `__all__` entry and docs/merge-coverage.md cell that names the old identifier. docs/merge-coverage.md cites tests by name. Released CHANGELOG entries keep the old name. |
| term-drift-13 rows, field-terms-87 to field-terms-132 | Depend on glossary question 1 (parent cycle). |
| term-drift-7 rows | Depend on glossary question 2 (descendant). |
| term-drift-22 rows, term-drift-5.8 | Depend on glossary question 3 (global default store). |
| field-terms-49, field-terms-50 | tests/test_cmd_doctor.py:89 asserts `issues.jsonl is valid JSON`, which is still a substring of the new text. The inbox check next to it is deleted by dogcat-11ue and keeps its wording. |
| field-terms-55 | tests/test_git_rebase.py:392 asserts `remove the lock file`, which is still a substring of the new text. |
| term-drift-20.6, figurative-verbs-20 | Two sentences on one line; apply both. |
| names-and-keys-103 | [CONFLICT] names-and-keys proposed new names for 47 tests with the word survive(s); figurative-verbs-B and -D read `survives` as accepted usage for a record. The rule does not name the word, so the renames were dropped as preference. |
| fixtures-1 to fixtures-25 | No fixture is regenerated: tests/fixtures/** is output of released versions. |
| term-drift-12.1 | Concept: event / history / event log. |
| figurative-verbs-107 | Misstates: src/dogcat/storage.py:448-453 logs a warning per line at load; the rewrite is storage.py:708-720. Concept: malformed line. |
| figurative-verbs-108 | "until it does" has no clear subject in the original. |
| term-drift-34.1 | Concept: opinionated. |
| figurative-verbs-114 | Concept: record type. |
| term-drift-5.1 | Concept: store. |
| field-terms-135 | Also flagged by figurative-verbs-121; one rewrite covers both. |
| term-drift-10.1 | Concept: a write hook rejects, validate / hook. |
| figurative-verbs-123 | High: "silently" contradicts the sentence before it and src/dogcat/global_config.py:79, which logs "Failed to read global config at %s". |
| field-terms-96 | Also flagged by figurative-verbs-124; one rewrite covers both. |
| field-terms-97 | Concepts: parent cycle, descendant. |
| field-terms-98 | Also flagged by figurative-verbs-125; one rewrite covers both. |
| term-drift-27.1 | Concept: advisory lock, malformed line. |
| figurative-verbs-126 | Concept: record type. 'kind' has no matching field here. |
| term-drift-12.2 | Concept: event / history / event log. |
| term-drift-36.1 | Concept: alias / shorthand. |
| term-drift-25.1 | Concept: split-pane / single-pane mode. |
| term-drift-25.2 | Concept: split-pane / single-pane mode. |
| term-drift-29.1 | Concept: partial id. |
| term-drift-22.1 | Concept: global default store / global config. |
| term-drift-11.1 | Concept: validate / hook. |
| term-drift-34.2 | Concept: opinionated. |
| term-drift-20.1 | Concept: manual issue. |
| term-drift-1.1 | Concept: status open. |
| field-terms-53.1 | Concept: JSONL. |
| term-drift-12.3 | Concept: event / history / event log. |
| term-drift-3.1 | Concept: blocked by a dependency. |
| term-drift-3.2 | Concept: blocked by a dependency. |
| field-terms-76 | Concept: deleted. |
| term-drift-26.1 | Concept: TUI editor. |
| term-drift-26.2 | Concept: TUI editor. |
| term-drift-12.4 | Concept: event / history / event log. |
| field-terms-15 | Concept: record type. |
| term-drift-31.1 | Concept: dcat. |
| field-terms-9 | Concept: status rank. |
| figurative-verbs-39 | Concept: status rank. |
| field-terms-14 | Also flagged by figurative-verbs-42; one rewrite covers both. |
| field-terms-21 | Concept: concurrent edit. Corrected: the reviewer dropped the advice to coordinate edits; it is kept. |
| term-drift-26.3 | Concept: TUI editor. |
| term-drift-26.4 | Concept: TUI editor. |
| term-drift-26.5 | Concept: TUI editor. |
| fixtures-20 | github.com/example is an account path on a real host; mapping github.com/example/repo -> example.com/repo at 3 sites: fixtures-20 to fixtures-22. |
| fixtures-24 | card_id is random hex from line 329, so the old URL can have the form of a real card's; keep the `{card_id}` placeholder. |
| term-drift-39.1 | Concept: external reference. |
| term-drift-23.1 | Concept: local config. |
| figurative-verbs-62 | Misstates: src/dogcat/cli/__init__.py:120-130 logs "Failed to load CLI command module", so it is not silent. |
| field-terms-69 | Also flagged by figurative-verbs-82; one rewrite covers both. |
| field-terms-10 | Concept: status rank. |
| figurative-verbs-86 | Concept: status rank. |
| field-terms-28 | Also flagged by figurative-verbs-89; one rewrite covers both. |
| field-terms-29 | Also flagged by figurative-verbs-90; one rewrite covers both. |
| term-drift-30.1 | Concept: record type. |
| term-drift-30.2 | Concept: record type. |
| term-drift-30.3 | Concept: record type. |
| term-drift-30.4 | Concept: record type. |
| field-terms-100 | Also flagged by figurative-verbs-95; one rewrite covers both. |
| field-terms-30 | Also flagged by figurative-verbs-97; one rewrite covers both. |
| term-drift-14.1 | Concept: last-writer-wins. |
| term-drift-30.5 | Concept: record type. |
| field-terms-102 | Also flagged by figurative-verbs-99; one rewrite covers both. |
| field-terms-103 | Also flagged by figurative-verbs-100; one rewrite covers both. |
| field-terms-104 | Concepts: parent cycle, record type. |
| term-drift-30.6 | Concept: record type. |
| term-drift-30.7 | Concept: record type. |
| term-drift-30.8 | Concept: record type. |
| field-terms-26 | Also flagged by figurative-verbs-103; one rewrite covers both. |
| term-drift-30.9 | Concept: record type. |
| field-terms-139 | Also flagged by figurative-verbs-68; one rewrite covers both. |
| field-terms-142 | Also flagged by figurative-verbs-70; one rewrite covers both. |
| field-terms-144 | Also flagged by figurative-verbs-79; one rewrite covers both. |
| term-drift-22.2 | Concept: global default store / global config. |
| term-drift-22.3 | Concept: global default store / global config. |
| term-drift-5.2 | Concept: store. |
| term-drift-22.4 | Concept: global default store / global config. |
| term-drift-23.2 | Concept: local config. |
| figurative-verbs-45 | Concept: local config. |
| figurative-verbs-46 | Concept: precedence of settings. |
| figurative-verbs-47 | Concepts: store, dcat. |
| figurative-verbs-48 | Concept: precedence of settings. |
| figurative-verbs-51 | Concept: store. |
| term-drift-23.3 | Concept: local config. |
| term-drift-23.4 | Concept: local config. |
| figurative-verbs-52 | Concept: global default store. |
| term-drift-22.5 | Concept: global default store / global config, store. |
| term-drift-22.6 | Concept: global default store / global config. |
| term-drift-5.3 | Concept: store. |
| figurative-verbs-66 | Misstates: the locked pytest 9.2.0 calls `fail()` in `async_fail`, _pytest/python.py:167-185. |
| term-drift-5.4 | Concept: store. |
| term-drift-27.2 | Concept: advisory lock. |
| term-drift-11.2 | Concept: validate / hook. |
| term-drift-31.2 | Concept: dcat. |
| term-drift-11.3 | Concept: validate / hook. |
| term-drift-22.7 | Concept: global default store / global config. |
| term-drift-11.4 | Concept: validate / hook. |
| term-drift-31.3 | Concept: dcat. |
| term-drift-11.5 | Concept: validate / hook. |
| term-drift-10.2 | Concept: a write hook rejects. |
| term-drift-27.3 | Concept: advisory lock. |
| term-drift-11.6 | Concept: validate / hook. |
| term-drift-10.3 | Concept: a write hook rejects. |
| term-drift-27.4 | Concept: advisory lock. |
| figurative-verbs-604 | Note: The code returns False (no compaction) and logs a warning. |
| figurative-verbs-605 | Note: The code logs a warning on this path (_branch.py:95). |
| copula-dressing-8 | same verb as _events.py:43. |
| copula-dressing-9 | Also flagged by figurative-verbs-609; one rewrite covers both. |
| term-drift-29.2 | Concept: partial id. |
| term-drift-18.1 | Concept: record; dependency or link. |
| term-drift-18.2 | Concept: record; dependency or link. |
| term-drift-9.1 | Concept: malformed line. |
| names-and-keys-88 | `carry` becomes `partial_line` at 5 line(s): src/dogcat/_jsonl_io.py (5). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-89 | `_replay_verdicts` becomes `_copy_marked_lines` at 3 line(s): src/dogcat/_jsonl_io.py (3). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-89.1 | `verdicts` becomes `marks` at 9 line(s): src/dogcat/_jsonl_io.py (9). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. The loop variable `verdict` becomes `mark`. |
| figurative-verbs-617 | Concepts: malformed line, record. |
| figurative-verbs-618 | Note: "hold the store's file lock" in this sentence is literal and stays. Glossary terms applied to the rewrite. |
| names-and-keys-90 | `frozen` becomes `marks_bytes` at 3 line(s): src/dogcat/_jsonl_io.py (3). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-14.2 | Concept: last-writer-wins. |
| term-drift-27.5 | Concept: advisory lock. |
| term-drift-12.5 | Concept: event / history / event log. |
| term-drift-30.10 | Concept: record type. |
| term-drift-18.3 | Concept: record; dependency or link. |
| term-drift-18.4 | Concept: record; dependency or link. |
| term-drift-30.11 | Concept: record type. |
| term-drift-9.2 | Concept: malformed line. |
| term-drift-30.12 | Concept: record type. |
| term-drift-30.13 | Concept: record type. |
| term-drift-9.3 | Concept: malformed line. |
| term-drift-18.5 | Concept: record; dependency or link. |
| term-drift-18.6 | Concept: record; dependency or link. |
| figurative-verbs-628 | Concept: record type. |
| term-drift-42.1 | Concept: scratch copy. |
| figurative-verbs-634 | Concept: scratch copy. |
| term-drift-42.2 | Concept: scratch copy. |
| term-drift-42.3 | Concept: scratch copy. |
| term-drift-42.4 | Concept: scratch copy. |
| names-and-keys-91 | `_touched_ids` becomes `_appended_ids` at 2 line(s): src/dogcat/branch_store.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-42.5 | Concept: scratch copy. |
| field-terms-39 | Also flagged by figurative-verbs-36; one rewrite covers both. |
| term-drift-5.5 | Concept: store. |
| term-drift-5.6 | Concept: store. |
| term-drift-8.1 | Concept: deleted. |
| term-drift-8.2 | Concept: deleted. |
| term-drift-8.3 | Concept: deleted. |
| field-terms-53 | JSONL is the term for the format. |
| term-drift-12.6 | Concept: event / history / event log. |
| term-drift-9.4 | Concept: malformed line. |
| term-drift-9.5 | Concept: malformed line. |
| term-drift-27.6 | Concept: advisory lock. |
| term-drift-5.7 | Concept: store. |
| term-drift-41.1 | Concept: symbol. |
| term-drift-37.1 | Concept: label. |
| term-drift-2.1 | Concept: closed, deleted and snoozed issues. |
| term-drift-20.2 | Concept: manual issue. |
| term-drift-37.2 | Concept: label. |
| term-drift-2.2 | Concept: closed, deleted and snoozed issues. |
| term-drift-8.4 | Concept: deleted. |
| term-drift-8.5 | Concept: deleted. |
| term-drift-8.6 | Concept: deleted. |
| term-drift-22.8 | Concept: global default store / global config. |
| term-drift-22.9 | Concept: global default store / global config. |
| term-drift-10.4 | Concept: a write hook rejects. |
| term-drift-23.5 | Concept: local config. |
| term-drift-22.10 | Concept: global default store / global config. |
| term-drift-23.6 | Concept: local config. |
| term-drift-23.7 | Concept: local config. |
| term-drift-18.7 | Concept: record; dependency or link. |
| term-drift-20.3 | Concept: manual issue. |
| term-drift-24.1 | Concept: user. |
| term-drift-26.6 | Concept: TUI editor. |
| term-drift-26.7 | Concept: TUI editor. |
| term-drift-26.8 | Concept: TUI editor. |
| term-drift-39.2 | Concept: external reference. |
| term-drift-32.1 | Concept: link. |
| term-drift-31.4 | Concept: dcat. |
| field-terms-16 | Concept: concurrent edit. |
| field-terms-6 | Concept: status rank. The old sentence covered all record types, but the rule applies only to issues and proposals. |
| field-terms-7 | Concept: status rank. |
| figurative-verbs-8 | "wins" for a merged record becomes "is kept" at every site in this report; the term "Last-Writer-Wins" stays. Concept: status rank. |
| field-terms-8 | Also flagged by figurative-verbs-9; one rewrite covers both. |
| term-drift-9.6 | Concept: malformed line. |
| term-drift-16.1 | Concept: common ancestor. |
| term-drift-18.8 | Concept: record; dependency or link. |
| figurative-verbs-21 | Concept: record type. |
| term-drift-4.1 | Concept: git checks. |
| field-terms-90 | Also flagged by figurative-verbs-13; one rewrite covers both. |
| term-drift-13.907 | `parent_loops` becomes `parent_cycles` at 3 line(s): src/dogcat/cli/_cmd_docs.py (3). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| field-terms-3 | Also flagged by figurative-verbs-31; one rewrite covers both. |
| term-drift-26.9 | Concept: TUI editor. |
| term-drift-1.2 | Concept: status open. |
| term-drift-28.1 | Concept: separator line. |
| field-terms-53.2 | Concept: JSONL. |
| term-drift-28.2 | Concept: separator line. |
| field-terms-53.3 | Concept: JSONL. |
| field-terms-53.4 | Concept: JSONL. |
| term-drift-12.7 | Concept: event / history / event log. |
| term-drift-36.2 | Concept: alias / shorthand. |
| term-drift-36.3 | Concept: alias / shorthand. |
| field-terms-75 | Concept: deleted. |
| term-drift-26.10 | Concept: TUI editor. |
| term-drift-38.1 | Concept: issue. |
| term-drift-3.3 | Concept: blocked by a dependency. |
| copula-dressing-1 | Concept: link. Corrected: the reviewer wrote that links are "general relationships"; get_blocked_issues in src/dogcat/deps.py reads dependencies only. |
| term-drift-36.4 | Concept: alias / shorthand. |
| term-drift-7.1 | Concept: child issue / descendant. |
| term-drift-20.4 | Concept: manual issue. |
| term-drift-31.5 | Concept: dcat. |
| term-drift-12.8 | Concept: event / history / event log. |
| term-drift-32.2 | Concept: link. |
| term-drift-34.3 | Concept: opinionated. |
| term-drift-34.4 | Concept: opinionated. |
| term-drift-4.2 | Concept: git checks. |
| term-drift-35.1 | Concept: workflow guide. |
| term-drift-22.11 | Concept: global default store / global config. |
| term-drift-5.8 | Concept: store. |
| term-drift-22.12 | Concept: global default store / global config. |
| field-terms-33 | Also flagged by figurative-verbs-19; one rewrite covers both. |
| term-drift-1.3 | Concept: status open. |
| term-drift-3.4 | Concept: blocked by a dependency. |
| term-drift-33.1 | Concept: dependency. |
| term-drift-8.7 | Concept: deleted. |
| term-drift-12.9 | Concept: event / history / event log. |
| term-drift-38.2 | Concept: issue. |
| term-drift-38.3 | Concept: issue. |
| term-drift-20.5 | Concept: manual issue. |
| term-drift-20.6 | Concept: manual issue. |
| term-drift-37.3 | Concept: label. |
| term-drift-4.3 | Concept: git checks. |
| term-drift-19.1 | Concept: problem. |
| term-drift-19.2 | Concept: problem. |
| term-drift-19.3 | Concept: problem. |
| field-terms-49 | JSONL is the term for the format. |
| field-terms-50 | JSONL is the term for the format. |
| figurative-verbs-520 | Note: The code logs a warning (config.py:478-483), so "no signal" is out of date. |
| term-drift-43.1 | Concept: allowlist. |
| term-drift-23.8 | Concept: local config. |
| term-drift-5.9 | Concept: store. |
| term-drift-5.10 | Concept: store. |
| term-drift-20.7 | Concept: manual issue. |
| term-drift-12.10 | Concept: event / history / event log. |
| figurative-verbs-524 | Concept: event / history. |
| term-drift-22.13 | Concept: global default store / global config. |
| term-drift-5.11 | Concept: store. |
| term-drift-22.14 | Concept: global default store / global config. |
| term-drift-5.12 | Concept: store. |
| fixtures-25 | "Aeroprosjekt" is ASCII, so it is not an example of the case; "Ærøprosjekt" is the directory name in the test of this code, tests/test_cmd_init.py:131. |
| term-drift-23.9 | Concept: local config. |
| term-drift-22.15 | Concept: global default store / global config. |
| field-terms-107 | Also flagged by figurative-verbs-527; one rewrite covers both. |
| term-drift-7.2 | Concept: child issue / descendant. |
| term-drift-12.11 | Concept: event / history / event log. |
| term-drift-7.3 | Concept: child issue / descendant. |
| term-drift-36.5 | Concept: alias / shorthand. |
| term-drift-1.4 | Concept: status open. |
| names-and-keys-8 | The flag name `--all` is kept. The flag never reads .dogcats/archive/: _apply_default_visibility (src/dogcat/cli/_cmd_read.py:217-242) only stops leaving out closed, deleted and snoozed issues. |
| term-drift-7.4 | Concept: child issue / descendant. |
| term-drift-41.2 | Concept: symbol. |
| term-drift-12.12 | Concept: event / history / event log. |
| term-drift-28.3 | Concept: separator line. |
| field-terms-53.5 | Concept: JSONL. |
| term-drift-36.6 | Concept: alias / shorthand. |
| term-drift-1.5 | Concept: status open. |
| names-and-keys-9 | The flag name `--all` is kept. The flag never reads .dogcats/archive/: _apply_default_visibility (src/dogcat/cli/_cmd_read.py:217-242) only stops leaving out closed, deleted and snoozed issues. |
| term-drift-28.4 | Concept: separator line. |
| field-terms-53.6 | Concept: JSONL. |
| term-drift-36.7 | Concept: alias / shorthand. |
| term-drift-1.6 | Concept: status open. |
| names-and-keys-10 | The flag name `--all` is kept. The flag never reads .dogcats/archive/: _apply_default_visibility (src/dogcat/cli/_cmd_read.py:217-242) only stops leaving out closed, deleted and snoozed issues. |
| term-drift-20.8 | Concept: manual issue. |
| term-drift-26.11 | Concept: TUI editor. |
| term-drift-26.12 | Concept: TUI editor. |
| term-drift-22.16 | Concept: global default store / global config. |
| term-drift-22.17 | Concept: global default store / global config. |
| term-drift-20.9 | Concept: manual issue. |
| field-terms-34 | Also flagged by figurative-verbs-5; one rewrite covers both. 3 sites say "held back": here, line 123 and _cmd_docs.py:1265. The JSON key `held_back` stays. |
| names-and-keys-81 | `held_ids` becomes `not_staged_ids` at 2 line(s): src/dogcat/cli/_cmd_stage.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-82 | `held` becomes `item` at 5 line(s): src/dogcat/cli/_cmd_stage.py (5). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| field-terms-35 | Concept: not staged. The JSON key `held_back` is kept. Also flagged by figurative-verbs-6; one rewrite covers both. |
| term-drift-36.8 | Concept: alias / shorthand. |
| term-drift-20.10 | Concept: manual issue. |
| term-drift-1.7 | Concept: status open. |
| term-drift-36.9 | Concept: alias / shorthand. |
| term-drift-36.10 | Concept: alias / shorthand. |
| term-drift-1.8 | Concept: status open. |
| term-drift-33.2 | Concept: dependency. |
| term-drift-20.11 | Concept: manual issue. |
| term-drift-24.2 | Concept: user. |
| term-drift-3.5 | Concept: blocked by a dependency. |
| term-drift-3.6 | Concept: blocked by a dependency. |
| field-terms-83 | Concept: blocked by a dependency. src/dogcat/deps.py:21 and 140-160. |
| term-drift-1.9 | Concept: status open. |
| term-drift-20.12 | Concept: manual issue. |
| term-drift-21.1 | Concept: recently added. |
| term-drift-7.903 | `preview_subtasks` becomes `preview_children` at 30 line(s): src/dogcat/cli/_cmd_read.py (8), src/dogcat/cli/_formatting.py (13), tests/test_formatting.py (9). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-7.901 | `hidden_subtask_count` becomes `hidden_descendant_count` at 12 line(s): src/dogcat/cli/_cmd_read.py (1), src/dogcat/cli/_formatting.py (5), tests/test_formatting.py (6). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-7.5 | Concept: child issue / descendant. |
| term-drift-41.3 | Concept: symbol. |
| term-drift-41.4 | Concept: symbol. |
| term-drift-7.6 | Concept: child issue / descendant. |
| term-drift-7.7 | Concept: child issue / descendant. |
| term-drift-13.910 | `looped` becomes `in_cycle` at 3 line(s): src/dogcat/cli/_formatting.py (3). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| field-terms-110 | Also flagged by figurative-verbs-536; one rewrite covers both. |
| term-drift-7.8 | Concept: child issue / descendant. |
| term-drift-7.9 | Concept: child issue / descendant. |
| term-drift-7.10 | Concept: child issue / descendant. |
| term-drift-7.11 | Concept: child issue / descendant. |
| term-drift-39.3 | Concept: external reference. |
| term-drift-41.5 | Concept: symbol. |
| term-drift-39.4 | Concept: external reference. |
| term-drift-41.6 | Concept: symbol. |
| term-drift-7.902 | `_hidden_subtask_suffix` becomes `_hidden_descendant_suffix` at 2 line(s): src/dogcat/cli/_formatting.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-7.12 | Concept: child issue / descendant. |
| term-drift-7.13 | Concept: child issue / descendant. |
| term-drift-41.7 | Concept: symbol. |
| term-drift-7.14 | Concept: child issue / descendant. |
| term-drift-7.15 | Concept: child issue / descendant. |
| term-drift-24.3 | Concept: user. |
| term-drift-22.18 | Concept: global default store / global config. |
| term-drift-22.19 | Concept: global default store / global config. |
| term-drift-42.6 | Concept: scratch copy. |
| term-drift-36.11 | Concept: alias / shorthand. |
| term-drift-20.13 | Concept: manual issue. |
| term-drift-24.4 | Concept: user. |
| term-drift-16.2 | Concept: common ancestor. |
| term-drift-14.3 | Concept: last-writer-wins. |
| term-drift-14.4 | Concept: last-writer-wins. |
| term-drift-13.1 | Concept: parent cycle / dependency cycle. |
| term-drift-13.2 | Concept: parent cycle / dependency cycle. |
| term-drift-13.3 | Concept: parent cycle / dependency cycle. |
| figurative-verbs-556 | Concept: store. |
| term-drift-23.10 | Concept: local config. |
| figurative-verbs-645 | Note: Mechanism not confirmed (Path.resolve on a NUL byte); ask the author. Corrected: the reviewer could not confirm the mechanism. Path.resolve() on a path with a NUL byte raises ValueError "embedded null character in path". |
| term-drift-23.11 | Concept: local config. |
| term-drift-23.12 | Concept: local config. |
| term-drift-23.13 | Concept: local config. |
| term-drift-23.14 | Concept: local config. |
| term-drift-23.15 | Concept: local config. |
| figurative-verbs-656 | Note: The code logs a warning (config.py:478-483), so "silently" and "without a signal" are wrong. |
| term-drift-22.20 | Concept: global default store / global config. |
| term-drift-23.16 | Concept: local config. |
| term-drift-6.1 | Concept: namespace. |
| term-drift-22.21 | Concept: global default store / global config. |
| term-drift-6.2 | Concept: namespace. |
| term-drift-6.3 | Concept: namespace. |
| term-drift-6.4 | Concept: namespace. |
| term-drift-6.5 | Concept: namespace. |
| figurative-verbs-661 | Concept: global default store. |
| term-drift-6.6 | Concept: namespace. |
| term-drift-6.7 | Concept: namespace. |
| term-drift-6.8 | Concept: namespace. |
| term-drift-6.9 | Concept: namespace. |
| term-drift-6.10 | Concept: namespace. |
| term-drift-6.11 | Concept: namespace. |
| term-drift-22.22 | Concept: global default store / global config. |
| term-drift-22.23 | Concept: global default store / global config. |
| term-drift-5.13 | Concept: store. |
| term-drift-7.16 | Concept: child issue / descendant. |
| term-drift-7.904 | `MAX_PREVIEW_SUBTASKS` becomes `MAX_PREVIEW_CHILDREN` at 8 line(s): src/dogcat/cli/_cmd_read.py (2), src/dogcat/constants.py (1), tests/test_cmd_prime.py (5). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-22.24 | Concept: global default store / global config. |
| term-drift-41.8 | Concept: symbol. |
| term-drift-43.2 | Concept: allowlist. |
| term-drift-6.12 | Concept: namespace. |
| term-drift-7.17 | Concept: child issue / descendant. |
| figurative-verbs-668 | Concept: blocked by a dependency. |
| term-drift-3.7 | Concept: blocked by a dependency. |
| field-terms-114 | Also flagged by figurative-verbs-670; one rewrite covers both. |
| term-drift-13.908 | `looped` becomes `in_cycle` at 2 line(s): src/dogcat/deps.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-3.8 | Concept: blocked by a dependency. |
| term-drift-13.4 | Concept: parent cycle / dependency cycle. |
| term-drift-13.5 | Concept: parent cycle / dependency cycle. |
| term-drift-9.7 | Concept: malformed line. |
| term-drift-9.8 | Concept: malformed line. |
| term-drift-27.7 | Concept: advisory lock. |
| term-drift-16.3 | Concept: common ancestor. |
| term-drift-22.25 | Concept: global default store / global config. |
| copula-dressing-11 | the file contains no namespace policy; `derive_fallback_namespace` in this module derives it. Concept: global default store. Corrected: the file contains no namespace policy; derive_fallback_namespace in this module derives the namespace. |
| term-drift-31.6 | Concept: dcat. |
| term-drift-22.26 | Concept: global default store / global config. |
| term-drift-11.7 | Concept: validate / hook. |
| term-drift-22.27 | Concept: global default store / global config. |
| term-drift-22.28 | Concept: global default store / global config. |
| figurative-verbs-680 | Concept: global default store. |
| term-drift-22.29 | Concept: global default store / global config. |
| figurative-verbs-682 | Concept: global default store. |
| term-drift-22.30 | Concept: global default store / global config. |
| term-drift-22.31 | Concept: global default store / global config. |
| term-drift-5.14 | Concept: store. |
| term-drift-5.15 | Concept: store. |
| term-drift-5.16 | Concept: store. |
| term-drift-5.17 | Concept: store. |
| term-drift-5.18 | Concept: store. |
| term-drift-5.19 | Concept: store. |
| term-drift-5.20 | Concept: store. |
| names-and-keys-93 | `hide_terminal` becomes `exclude_closed_and_tombstoned` at 7 line(s): src/dogcat/cli/_cmd_read.py (2), src/dogcat/issue_queries.py (2), tests/test_issue_queries.py (3). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-94 | `hide_snoozed` becomes `exclude_snoozed` at 7 line(s): src/dogcat/cli/_cmd_read.py (2), src/dogcat/issue_queries.py (2), tests/test_issue_queries.py (3). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.6 | Concept: parent cycle / dependency cycle. |
| term-drift-13.7 | Concept: parent cycle / dependency cycle. |
| term-drift-13.8 | Concept: parent cycle / dependency cycle. |
| figurative-verbs-687 | Concept: parent cycle. |
| field-terms-115 | Also flagged by figurative-verbs-688; one rewrite covers both. |
| term-drift-13.909 | `looped` becomes `in_cycle` at 2 line(s): src/dogcat/issue_queries.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-27.8 | Concept: advisory lock. |
| figurative-verbs-689 | Note: "holding the lock" in this sentence is literal and stays. |
| term-drift-30.14 | Concept: record type. |
| field-terms-11 | Concept: status rank. |
| figurative-verbs-691 | Concept: status rank. |
| term-drift-15.1 | Concept: status rank. |
| figurative-verbs-694 | Concept: status rank. |
| figurative-verbs-695 | Concept: a deletion is kept when the other side did not change the record. |
| term-drift-30.15 | Concept: record type. |
| term-drift-30.16 | Concept: record type. |
| term-drift-30.17 | Concept: record type. |
| term-drift-30.18 | Concept: record type. |
| figurative-verbs-697 | Concept: record type. |
| term-drift-30.19 | Concept: record type. |
| figurative-verbs-698 | Concept: a deletion is kept when the other side did not change the record. |
| term-drift-14.5 | Concept: last-writer-wins. |
| field-terms-119 | Also flagged by figurative-verbs-702; one rewrite covers both. |
| term-drift-15.2 | Concept: status rank. |
| term-drift-30.20 | Concept: record type. |
| figurative-verbs-710 | Concept: record type. |
| term-drift-30.21 | Concept: record type. |
| term-drift-30.22 | Concept: record type. |
| term-drift-15.3 | Concept: status rank. |
| term-drift-15.4 | Concept: status rank. |
| names-and-keys-87 | `held` becomes `best_so_far` at 14 line(s): src/dogcat/merge_driver.py (14). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-30.23 | Concept: record type. |
| copula-dressing-14 | Concept: record type. |
| figurative-verbs-716 | Concept: a deletion is kept when the other side did not change the record. |
| term-drift-13.901 | `find_parent_loops` becomes `find_parent_cycles_in_records` at 14 line(s): docs/merge-coverage.md (1), src/dogcat/merge_driver.py (3), tests/test_merge_driver.py (10). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-30.24 | Concept: record type. |
| term-drift-30.25 | Concept: record type. |
| term-drift-13.904 | `_loop_edges` becomes `_cycle_links` at 3 line(s): src/dogcat/merge_driver.py (3). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.902 | `find_new_parent_loops` becomes `find_new_parent_cycles` at 14 line(s): docs/merge-coverage.md (1), src/dogcat/cli/_cmd_docs.py (4), src/dogcat/merge_driver.py (3), tests/test_merge_driver.py (6). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| field-terms-123 | Also flagged by figurative-verbs-718; one rewrite covers both. |
| field-terms-126 | Also flagged by figurative-verbs-719; one rewrite covers both. |
| field-terms-127 | Also flagged by figurative-verbs-720; one rewrite covers both. |
| term-drift-13.905 | `loops` becomes `cycles` at 5 line(s): src/dogcat/merge_driver.py (5). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.903 | `describe_parent_loop` becomes `describe_parent_cycle` at 7 line(s): src/dogcat/cli/_cmd_docs.py (4), src/dogcat/merge_driver.py (1), tests/test_merge_driver.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-30.26 | Concept: record type. |
| figurative-verbs-721 | Concept: status rank. |
| term-drift-30.27 | Concept: record type. |
| term-drift-30.28 | Concept: record type. |
| term-drift-30.29 | Concept: record type. |
| term-drift-30.30 | Concept: record type. |
| term-drift-30.31 | Concept: record type. |
| figurative-verbs-723 | Note: Same replacement ("does not recognize") at models_serde.py:224 and storage.py:1519, 1573, 1626. Concept: record type. |
| term-drift-32.3 | Concept: link. |
| term-drift-32.4 | Concept: link. |
| term-drift-32.5 | Concept: link. |
| term-drift-32.6 | Concept: link. |
| term-drift-32.7 | Concept: link. |
| term-drift-8.8 | Concept: deleted. |
| copula-dressing-16 | Glossary terms applied to the rewrite. |
| term-drift-9.9 | Concept: malformed line. |
| field-terms-54 | Concept: record type. |
| term-drift-18.9 | Concept: record; dependency or link. |
| figurative-verbs-742 | Concept: not staged. The JSON key `held_back` is kept. |
| figurative-verbs-743 | Note: "left out" is the wording at stage.py:58; `dcat stage --help` (_cmd_stage.py:39) and _cmd_docs.py:1266 say "held back". Use one term at all sites. Concept: not staged. The JSON key `held_back` is kept. |
| names-and-keys-83 | `HeldEdge` becomes `UnstagedRecord` at 4 line(s): src/dogcat/stage.py (4). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-18.10 | Concept: record; dependency or link. |
| names-and-keys-84 | `held_back` becomes `not_staged` only as the attribute of `StagePlan`: src/dogcat/stage.py:74 and 320, src/dogcat/cli/_cmd_stage.py:101, 110 and 120. The JSON key "held_back" (src/dogcat/cli/_cmd_stage.py:93) and the 3 test lines that read it are a contract name and stay. |
| figurative-verbs-744 | Concept: not staged. The JSON key `held_back` is kept. |
| names-and-keys-85 | `held` becomes `not_staged` at 5 line(s): src/dogcat/stage.py (5). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| figurative-verbs-745 | Concept: not staged. The JSON key `held_back` is kept. |
| names-and-keys-86 | `touches` becomes `names_staged_id` at 5 line(s): src/dogcat/stage.py (5). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-41.9 | Concept: symbol. |
| term-drift-41.10 | Concept: symbol. |
| term-drift-41.11 | Concept: symbol. |
| term-drift-41.12 | Concept: symbol. |
| names-and-keys-96 | `_BRANCH_WARM_SLACK` becomes `_BRANCH_CHECK_MARGIN_LINES` at 3 line(s): src/dogcat/storage.py (3). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-14.6 | Concept: last-writer-wins. |
| term-drift-30.32 | Concept: record type. |
| figurative-verbs-748 | Concept: malformed line. |
| term-drift-9.10 | Concept: malformed line. |
| figurative-verbs-749 | Concept: malformed line. |
| term-drift-14.7 | Concept: last-writer-wins. |
| term-drift-5.21 | Concept: store. |
| term-drift-30.33 | Concept: record type. |
| term-drift-14.8 | Concept: last-writer-wins. |
| term-drift-27.9 | Concept: advisory lock. |
| term-drift-27.10 | Concept: advisory lock. |
| term-drift-27.11 | Concept: advisory lock. |
| figurative-verbs-763 | Concept: malformed line. |
| names-and-keys-95 | `_vet_payload` becomes `_run_pre_write_hook` at 5 line(s): src/dogcat/inbox.py (1), src/dogcat/storage.py (4). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-9.11 | Concept: malformed line. |
| term-drift-10.5 | Concept: a write hook rejects. |
| term-drift-10.6 | Concept: a write hook rejects. |
| term-drift-9.12 | Concept: malformed line. |
| term-drift-27.12 | Concept: advisory lock. |
| term-drift-13.906 | `_refuse_parent_loop` becomes `_refuse_parent_cycle` at 2 line(s): src/dogcat/storage.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-29.3 | Concept: partial id. |
| term-drift-8.9 | Concept: deleted. |
| term-drift-8.10 | Concept: deleted. |
| term-drift-24.5 | Concept: user. |
| term-drift-8.11 | Concept: deleted. |
| term-drift-8.12 | Concept: deleted. |
| term-drift-24.6 | Concept: user. |
| term-drift-8.13 | Concept: deleted. |
| term-drift-24.7 | Concept: user. |
| term-drift-13.9 | Concept: parent cycle / dependency cycle. |
| term-drift-13.10 | Concept: parent cycle / dependency cycle. |
| term-drift-13.11 | Concept: parent cycle / dependency cycle. |
| figurative-verbs-787 | Concept: advisory lock. |
| term-drift-18.11 | Concept: record; dependency or link. |
| term-drift-18.12 | Concept: record; dependency or link. |
| term-drift-18.13 | Concept: record; dependency or link. |
| term-drift-14.9 | Concept: last-writer-wins. |
| term-drift-18.14 | Concept: record; dependency or link. |
| names-and-keys-92 | `_order_touched` becomes `_order_changed` at 4 line(s): src/dogcat/stream.py (4). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-92.1 | `touched` becomes `changed_records` at 16 line(s): src/dogcat/stream.py (16). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-8.14 | Concept: deleted. |
| term-drift-25.3 | Concept: split-pane / single-pane mode. |
| term-drift-25.4 | Concept: split-pane / single-pane mode. |
| term-drift-25.5 | Concept: split-pane / single-pane mode. |
| term-drift-25.6 | Concept: split-pane / single-pane mode. |
| term-drift-25.7 | Concept: split-pane / single-pane mode. |
| figurative-verbs-563 | Note: Same wording as detail_panel.py:260. |
| term-drift-25.8 | Concept: split-pane / single-pane mode. |
| term-drift-25.9 | Concept: split-pane / single-pane mode. |
| figurative-verbs-567 | Concept: split-pane mode. |
| term-drift-25.10 | Concept: split-pane / single-pane mode. |
| names-and-keys-99 | `skeleton` becomes `blank_issue` at 2 line(s): src/dogcat/tui/dashboard.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-25.11 | Concept: split-pane / single-pane mode. |
| term-drift-5.22 | Concept: store. |
| figurative-verbs-573 | Concept: store. |
| term-drift-5.23 | Concept: store. |
| term-drift-25.12 | Concept: split-pane / single-pane mode. |
| names-and-keys-97 | `landed` becomes `written` at 5 line(s): src/dogcat/tui/detail_panel.py (5). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-25.13 | Concept: split-pane / single-pane mode. |
| figurative-verbs-581 | Glossary terms applied to the rewrite. |
| figurative-verbs-582 | Note: "holds the advisory lock" in this sentence is literal and stays. |
| figurative-verbs-585 | Concept: partial id. |
| names-and-keys-98 | `_report_orphaned_outcome` becomes `_report_outcome_to_app` at 2 line(s): src/dogcat/tui/detail_panel.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-26.13 | Concept: TUI editor. |
| term-drift-26.14 | Concept: TUI editor. |
| term-drift-6.13 | Concept: namespace. |
| names-and-keys-100 | `skeleton` becomes `blank_issue` at 2 line(s): src/dogcat/tui/editor.py (2). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-41.13 | Concept: symbol. |
| term-drift-41.14 | Concept: symbol. |
| term-drift-11.8 | Concept: validate / hook. |
| figurative-verbs-797 | Concept: a write hook rejects a write. |
| figurative-verbs-798 | Concept: a write hook rejects a write. |
| term-drift-10.7 | Concept: a write hook rejects. |
| fixtures-1 | test.com is a registered domain; mapping test@test.com -> test@example.com at 5 sites: fixtures-1 to fixtures-5; no test asserts the value. |
| term-drift-23.17 | Concept: local config. |
| term-drift-32.8 | Concept: link. |
| term-drift-32.9 | Concept: link. |
| term-drift-12.13 | Concept: event / history / event log. |
| term-drift-12.14 | Concept: event / history / event log. |
| term-drift-12.15 | Concept: event / history / event log. |
| term-drift-27.13 | Concept: advisory lock. |
| figurative-verbs-1005 | Concept: advisory lock. |
| figurative-verbs-1006 | assertion message; keep the two adjacent string literals. Concept: advisory lock. Keep the two adjacent string literals of the assertion message. |
| figurative-verbs-1019 | 4 S16 sites use "lock down" for a test: this one, test_cmd_close.py:231, test_cmd_search_helpers.py:11, test_constants.py:11. |
| figurative-verbs-1022 | 2 sites: "lands on main" is a commit here and at :197; other "lands" sites mean different things. |
| names-and-keys-106 | `test_event_record_lands_with_issue` becomes `test_event_record_is_committed_with_issue`; 1 line. |
| names-and-keys-106.1 | `test_mutation_lands_on_target` becomes `test_mutation_is_committed_on_target`; 1 line. |
| names-and-keys-106.2 | `test_dep_and_link_land_on_target` becomes `test_dep_and_link_are_committed_on_target`; 1 line. |
| term-drift-41.15 | Concept: symbol. |
| term-drift-33.3 | Concept: dependency. |
| term-drift-33.4 | Concept: dependency. |
| term-drift-33.5 | Concept: dependency. |
| names-and-keys-110 | `test_empty_id_list_returns_false_silently` becomes `test_empty_id_list_returns_false_and_prints_nothing`; 1 line. |
| figurative-verbs-1049 | Corrected: the docstring said the second close is rejected. The sentence cell quotes the second sentence; replace the whole docstring, including its first line "Closing an already-closed issue exits non-zero." storage.close returns early for Status.CLOSED (src/dogcat/storage.py:1516-1517). |
| term-drift-22.32 | Concept: global default store / global config. |
| names-and-keys-108 | `test_unset_namespace_json_carries_the_resolved_namespace` becomes `test_unset_namespace_json_contains_the_resolved_namespace`; 1 line. |
| figurative-verbs-1063 | Concept: store. |
| names-and-keys-104 | `test_repo_value_wins_over_global_for_a_shared_key` becomes `test_repo_value_takes_precedence_over_global_for_a_shared_key`; 1 line. |
| figurative-verbs-1064 | Concept: precedence of settings. |
| term-drift-7.18 | Concept: child issue / descendant. |
| term-drift-7.19 | Concept: child issue / descendant. |
| term-drift-7.20 | Concept: child issue / descendant. |
| fixtures-6 | asserted at line 956, fixtures-7; change both together. |
| copula-dressing-21 | 2 sites: also tests/test_cmd_update.py:1230. |
| copula-dressing-24 | Glossary terms applied to the rewrite. |
| term-drift-9.13 | Concept: malformed line. |
| term-drift-12.16 | Concept: event / history / event log. |
| term-drift-5.24 | Concept: store. |
| names-and-keys-115 | `test_in_review_precedes_the_closure_gate` becomes `test_in_review_precedes_the_closing_approval`; 1 line. |
| term-drift-34.5 | Concept: opinionated. |
| term-drift-13.930 | `TestGraphWithParentLoop` becomes `TestGraphWithParentCycle`; 1 line. |
| term-drift-13.12 | Concept: parent cycle / dependency cycle. |
| term-drift-13.13 | Concept: parent cycle / dependency cycle. |
| term-drift-13.931 | `test_loop_members_and_their_children_shown` becomes `test_cycle_members_and_their_children_shown`; 1 line. |
| figurative-verbs-1075 | 3 S16 sites share "hanging off the loop": this one, test_cmd_list.py:2251, test_deps.py:235. Concept: parent cycle. |
| figurative-verbs-1076 | Concept: event / history. |
| term-drift-22.33 | Concept: global default store / global config. |
| figurative-verbs-1077 | Concept: store. |
| term-drift-38.4 | Concept: issue. |
| term-drift-7.21 | Concept: child issue / descendant. |
| term-drift-7.22 | Concept: child issue / descendant. |
| term-drift-7.23 | Concept: child issue / descendant. |
| term-drift-7.24 | Concept: child issue / descendant. |
| term-drift-7.25 | Concept: child issue / descendant. |
| term-drift-7.26 | Concept: child issue / descendant. |
| term-drift-7.27 | Concept: child issue / descendant. |
| term-drift-7.28 | Concept: child issue / descendant. |
| term-drift-36.12 | Concept: alias / shorthand. |
| term-drift-13.932 | `TestListWithParentLoop` becomes `TestListWithParentCycle`; 1 line. |
| figurative-verbs-1080 | 3 S16 sites say a store "holds" a record or loop: this one, test_cmd_stage.py:342, test_deps.py:177. Concept: parent cycle. |
| term-drift-13.14 | Concept: parent cycle / dependency cycle. |
| term-drift-13.933 | `_store_with_loop` becomes `_store_with_cycle` at 4 line(s): tests/test_cmd_list.py (4). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.934 | `test_list_finishes_and_shows_loop` becomes `test_list_finishes_and_shows_cycle`; 1 line. |
| term-drift-13.15 | Concept: parent cycle / dependency cycle. |
| term-drift-13.935 | `test_ready_and_list_both_show_open_issue_on_loop_with_deferred` becomes `test_ready_and_list_both_show_open_issue_in_cycle_with_deferred`; 1 line. |
| term-drift-13.16 | Concept: parent cycle / dependency cycle. |
| term-drift-13.936 | `test_ready_and_list_both_hide_issue_below_loop_with_deferred` becomes `test_ready_and_list_both_hide_issue_below_cycle_with_deferred`; 1 line. |
| figurative-verbs-1081 | Concept: parent cycle. |
| term-drift-13.937 | `test_two_deferred_issues_on_one_loop_both_listed` becomes `test_two_deferred_issues_in_one_cycle_both_listed`; 1 line. |
| term-drift-13.17 | Concept: parent cycle / dependency cycle. |
| term-drift-36.13 | Concept: alias / shorthand. |
| term-drift-22.34 | Concept: global default store / global config. |
| term-drift-36.14 | Concept: alias / shorthand. |
| names-and-keys-116 | `test_random_honors_label_filter` becomes `test_random_applies_label_filter`; 1 line. |
| names-and-keys-116.1 | `test_random_honors_closed_filter` becomes `test_random_applies_closed_filter`; 1 line. |
| term-drift-9.14 | Concept: malformed line. |
| term-drift-9.15 | Concept: malformed line. |
| names-and-keys-109 | `test_doctor_surfaces_bad_line_count` becomes `test_doctor_prints_malformed_line_count`; 1 line. |
| term-drift-30.34 | Concept: record type. |
| term-drift-9.16 | Concept: malformed line. |
| term-drift-41.16 | Concept: symbol. |
| term-drift-41.17 | Concept: symbol. |
| term-drift-42.7 | Concept: scratch copy. |
| names-and-keys-108.1 | `test_blob_carries_events_comments_close_and_deps` becomes `test_blob_contains_events_comments_close_and_deps`; 1 line. |
| names-and-keys-108.2 | `test_commit_carries_staged_issue_only` becomes `test_commit_contains_staged_issue_only`; 1 line. |
| names-and-keys-107.1 | `TestHeldBackEdges` becomes `TestRecordsNotStaged`; 1 line. |
| term-drift-18.15 | Concept: record; dependency or link. |
| names-and-keys-107 | `test_edge_to_uncommitted_issue_held_back` becomes `test_dependency_on_uncommitted_issue_not_staged`; 1 line. |
| names-and-keys-107.2 | `test_held_back_edge_named_in_text_output` becomes `test_dependency_not_staged_is_named_in_text_output`; 1 line. |
| term-drift-18.16 | Concept: record; dependency or link. |
| names-and-keys-107.3 | `test_restage_with_only_held_edge_left` becomes `test_restage_with_only_unstaged_dependency_left`; 1 line. |
| figurative-verbs-1097 | "Held back" is the text dcat stage prints. Concept: not staged. The JSON key `held_back` is kept. |
| term-drift-18.17 | Concept: record; dependency or link. |
| term-drift-18.18 | Concept: record; dependency or link. |
| term-drift-30.35 | Concept: record type. |
| term-drift-36.15 | Concept: alias / shorthand. |
| term-drift-7.29 | Concept: child issue / descendant. |
| term-drift-13.938 | `TestCLIUpdateParentLoop` becomes `TestCLIUpdateParentCycle`; 1 line. |
| term-drift-13.18 | Concept: parent cycle / dependency cycle. |
| term-drift-13.939 | `test_loop_refused` becomes `test_cycle_refused`; 1 line. |
| term-drift-3.9 | Concept: blocked by a dependency. |
| term-drift-36.16 | Concept: alias / shorthand. |
| term-drift-36.17 | Concept: alias / shorthand. |
| term-drift-36.18 | Concept: alias / shorthand. |
| term-drift-29.4 | Concept: partial id. |
| term-drift-29.5 | Concept: partial id. |
| term-drift-29.6 | Concept: partial id. |
| term-drift-6.14 | Concept: namespace. |
| term-drift-22.35 | Concept: global default store / global config. |
| term-drift-6.15 | Concept: namespace. |
| term-drift-6.16 | Concept: namespace. |
| names-and-keys-104.1 | `test_namespace_wins_over_issue_prefix` becomes `test_namespace_is_kept_over_issue_prefix`; 1 line. |
| term-drift-23.18 | Concept: local config. |
| term-drift-23.19 | Concept: local config. |
| term-drift-23.20 | Concept: local config. |
| term-drift-23.21 | Concept: local config. |
| term-drift-23.22 | Concept: local config. |
| term-drift-23.23 | Concept: local config. |
| term-drift-23.24 | Concept: local config. |
| figurative-verbs-1115 | Concept: allowlist. |
| term-drift-7.30 | Concept: child issue / descendant. |
| term-drift-13.940 | `TestReadyWorkWithParentLoops` becomes `TestReadyWorkWithParentCycles`; 1 line. |
| figurative-verbs-1118 | Concept: parent cycle. |
| term-drift-13.19 | Concept: parent cycle / dependency cycle. |
| term-drift-13.941 | `test_two_issue_loop_does_not_hang` becomes `test_two_issue_cycle_does_not_hang`; 1 line. |
| term-drift-13.942 | `test_open_issue_on_loop_with_deferred_issue_is_ready` becomes `test_open_issue_in_cycle_with_deferred_issue_is_ready`; 1 line. |
| term-drift-13.20 | Concept: parent cycle / dependency cycle. |
| names-and-keys-107.4 | `test_issue_below_loop_with_deferred_issue_is_held_back` becomes `test_issue_below_cycle_with_deferred_issue_is_not_ready`; 1 line. |
| figurative-verbs-1119 | Concept: parent cycle. |
| term-drift-13.21 | Concept: parent cycle / dependency cycle. |
| term-drift-7.31 | Concept: child issue / descendant. |
| term-drift-7.32 | Concept: child issue / descendant. |
| term-drift-7.33 | Concept: child issue / descendant. |
| term-drift-7.34 | Concept: child issue / descendant. |
| term-drift-7.35 | Concept: child issue / descendant. |
| figurative-verbs-1123 | Concept: store. |
| figurative-verbs-1501 | Note: 29 sites in S17 and S18 share this wording: silently / quietly -> without a message, a warning or an error. |
| copula-dressing-30 | 2 sites: also tests/test_reopen.py:20. |
| copula-dressing-31 | 3 sites: also tests/test_event_log.py:26 and tests/test_reopen.py:27. |
| figurative-verbs-1502 | Concept: event log. |
| term-drift-12.17 | Concept: event / history / event log. |
| figurative-verbs-1503 | Concept: event log. |
| fixtures-8 | the test compares with `original.by`, so no assertion changes. |
| term-drift-9.17 | Concept: malformed line, malformed line. |
| figurative-verbs-1504 | Note: 21 sites in S17 and S18 share this wording: land -> be written, recorded, placed or present. Concept: malformed line. |
| term-drift-9.18 | Concept: malformed line. |
| term-drift-39.5 | Concept: external reference. |
| term-drift-39.6 | Concept: external reference. |
| term-drift-39.7 | Concept: external reference. |
| term-drift-39.8 | Concept: external reference. |
| term-drift-39.9 | Concept: external reference. |
| term-drift-39.10 | Concept: external reference. |
| term-drift-7.36 | Concept: child issue / descendant. |
| term-drift-7.37 | Concept: child issue / descendant. |
| term-drift-7.38 | Concept: child issue / descendant. |
| term-drift-7.39 | Concept: child issue / descendant. |
| term-drift-7.40 | Concept: child issue / descendant. |
| term-drift-7.41 | Concept: child issue / descendant. |
| term-drift-7.42 | Concept: child issue / descendant. |
| term-drift-7.43 | Concept: child issue / descendant. |
| term-drift-7.44 | Concept: child issue / descendant. |
| term-drift-7.45 | Concept: child issue / descendant. |
| term-drift-7.46 | Concept: child issue / descendant. |
| term-drift-7.47 | Concept: child issue / descendant. |
| term-drift-7.48 | Concept: child issue / descendant. |
| term-drift-7.49 | Concept: child issue / descendant. |
| term-drift-7.50 | Concept: child issue / descendant. |
| figurative-verbs-1511 | Glossary terms applied to the rewrite. |
| term-drift-13.943 | `TestFormatIssueTreeParentLoops` becomes `TestFormatIssueTreeParentCycles`; 1 line. |
| term-drift-13.22 | Concept: parent cycle / dependency cycle. |
| term-drift-13.944 | `test_loop_members_shown_at_top_level` becomes `test_cycle_members_shown_at_top_level`; 1 line. |
| term-drift-13.23 | Concept: parent cycle / dependency cycle. |
| figurative-verbs-1525 | Note: 17 sites in S17 and S18 share this wording: carry -> have or contain. |
| names-and-keys-112 | `test_rebase_reaches_an_archive_file` becomes `test_rebase_resolves_an_archive_file` at 2 line(s): docs/merge-coverage.md (1), tests/test_git_commands.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-4.4 | Concept: git checks. |
| figurative-verbs-1531 | Concept: opinionated. |
| term-drift-14.10 | Concept: last-writer-wins. |
| term-drift-14.11 | Concept: last-writer-wins. |
| term-drift-27.14 | Concept: advisory lock. |
| names-and-keys-110.1 | `test_vanished_file_is_skipped_silently` becomes `test_vanished_file_is_skipped_and_prints_nothing` at 2 line(s): docs/merge-coverage.md (1), tests/test_git_rebase.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.945 | `test_names_a_parent_loop_the_resolve_produced` becomes `test_names_a_parent_cycle_the_resolve_produced` at 2 line(s): docs/merge-coverage.md (1), tests/test_git_rebase.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.24 | Concept: parent cycle / dependency cycle. |
| term-drift-13.25 | Concept: parent cycle / dependency cycle. |
| names-and-keys-107.5 | `test_does_not_name_a_parent_loop_one_side_already_held` becomes `test_does_not_name_a_parent_cycle_one_side_already_had` at 2 line(s): docs/merge-coverage.md (1), tests/test_git_rebase.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| figurative-verbs-1541 | Concept: parent cycle. |
| figurative-verbs-1542 | Note: 5 sites in S17 and S18 share this wording: does not know -> does not recognize. Concept: record type. |
| copula-dressing-35 | the test body asserts only valid JSONL and status `open`, not event order. |
| names-and-keys-104.2 | `test_local_dogcats_wins_over_global` becomes `test_local_dogcats_takes_precedence_over_global`; 1 line. |
| names-and-keys-104.3 | `test_rc_wins_over_global` becomes `test_rc_takes_precedence_over_global`; 1 line. |
| figurative-verbs-1550 | Concept: global default store. |
| term-drift-22.36 | Concept: global default store / global config. |
| term-drift-22.37 | Concept: global default store / global config. |
| names-and-keys-105 | `test_cwd_slug_beats_shared_store_config_namespace` becomes `test_cwd_slug_takes_precedence_over_shared_store_config_namespace`; 1 line. |
| figurative-verbs-1553 | Concept: global default store. |
| names-and-keys-113 | `TestGlobalFallbackDoesNotLeak` becomes `TestGlobalDefaultStoreUsedOnlyWithoutLocalStore`; 1 line. |
| names-and-keys-104.4 | `test_exact_match_wins` becomes `test_exact_match_is_returned`; 1 line. |
| term-drift-29.7 | Concept: partial id. |
| term-drift-29.8 | Concept: partial id. |
| names-and-keys-101 | `_ExplodingIterMap` becomes `_RaisingIterMap` at 4 line(s): tests/test_id_resolve.py (4). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-29.9 | Concept: partial id. |
| term-drift-5.25 | Concept: store. |
| term-drift-5.26 | Concept: store. |
| term-drift-5.27 | Concept: store. |
| term-drift-5.28 | Concept: store. |
| term-drift-5.29 | Concept: store. |
| fixtures-14 | asserted at line 308, fixtures-16; change both together. |
| fixtures-15 | asserted at line 309, fixtures-17; change both together. |
| names-and-keys-109.2 | `TestBothSurfacesAgree` becomes `TestListAndDashboardAgree`; 1 line. |
| term-drift-13.26 | Concept: parent cycle / dependency cycle. |
| term-drift-13.946 | `test_no_loop` becomes `test_no_cycle`; 1 line. |
| term-drift-13.27 | Concept: parent cycle / dependency cycle. |
| term-drift-13.28 | Concept: parent cycle / dependency cycle. |
| term-drift-13.947 | `test_two_issue_loop_reported_once` becomes `test_two_issue_cycle_reported_once`; 1 line. |
| term-drift-13.29 | Concept: parent cycle / dependency cycle. |
| term-drift-13.948 | `test_tail_into_loop_is_not_part_of_it` becomes `test_tail_into_cycle_is_not_part_of_it`; 1 line. |
| term-drift-13.30 | Concept: parent cycle / dependency cycle. |
| term-drift-13.31 | Concept: parent cycle / dependency cycle. |
| term-drift-13.949 | `test_long_chain_into_loop` becomes `test_long_chain_into_cycle`; 1 line. |
| term-drift-13.32 | Concept: parent cycle / dependency cycle. |
| term-drift-13.950 | `TestReparentOrphansWithLoops` becomes `TestReparentOrphansWithCycles`; 1 line. |
| term-drift-13.33 | Concept: parent cycle / dependency cycle. |
| term-drift-13.951 | `test_loop_members_are_rooted` becomes `test_cycle_members_are_rooted`; 1 line. |
| term-drift-13.34 | Concept: parent cycle / dependency cycle. |
| term-drift-13.952 | `test_child_of_loop_member_stays_nested` becomes `test_child_of_cycle_member_stays_nested`; 1 line. |
| figurative-verbs-1570 | Concept: parent cycle. |
| names-and-keys-111.3 | `test_second_test_sees_clean_state` becomes `test_second_test_starts_with_clean_state`; 1 line. |
| figurative-verbs-1575 | Concept: malformed line. |
| term-drift-9.19 | Concept: malformed line. |
| term-drift-27.15 | Concept: advisory lock. |
| term-drift-9.20 | Concept: malformed line. |
| figurative-verbs-1586 | Note: 4 sites in S17 and S18 share this wording: git sees -> git treats. |
| term-drift-9.21 | Concept: malformed line. |
| figurative-verbs-1592 | Concept: record type. |
| figurative-verbs-1593 | Note: 23 sites in S17 and S18 share this wording: selected record: wins / won / beat -> is kept. |
| names-and-keys-104.5 | `test_issue_tombstone_wins_over_later_open_edit` becomes `test_issue_tombstone_is_kept_over_later_open_edit` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-104.6 | `test_issue_closed_wins_over_later_open_edit` becomes `test_issue_closed_is_kept_over_later_open_edit` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-104.7 | `test_draft_loses_to_every_active_status` becomes `test_draft_is_replaced_by_every_active_status` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-14.12 | Concept: last-writer-wins. |
| term-drift-30.36 | Concept: record type. |
| figurative-verbs-1610 | Concept: record type. |
| term-drift-30.37 | Concept: record type. |
| figurative-verbs-1611 | Concept: record type. |
| figurative-verbs-1612 | Concept: record type. |
| figurative-verbs-1613 | Concept: record. |
| term-drift-30.38 | Concept: record type. |
| term-drift-30.39 | Concept: record type. |
| term-drift-30.40 | Concept: record type. |
| figurative-verbs-1616 | Concept: record type. |
| term-drift-30.41 | Concept: record type. |
| term-drift-30.42 | Concept: record type. |
| term-drift-30.43 | Concept: record type. |
| term-drift-30.44 | Concept: record type. |
| term-drift-12.18 | Concept: event / history / event log. |
| names-and-keys-104.8 | `test_deletion_still_wins_over_silence_both_directions` becomes `test_deletion_is_kept_over_no_change_both_directions` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.953 | `_two_branches_into_a_loop` becomes `_two_branches_into_a_cycle` at 5 line(s): tests/test_merge_driver.py (5). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| figurative-verbs-1618 | Concept: parent cycle. |
| term-drift-13.954 | `_loop_already_on_ours` becomes `_cycle_already_in_ours` at 3 line(s): tests/test_merge_driver.py (3). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| figurative-verbs-1619 | Concept: parent cycle. |
| term-drift-13.955 | `TestParentLoopFromMerge` becomes `TestParentCycleFromMerge` at 5 line(s): docs/merge-coverage.md (4), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| figurative-verbs-1620 | Concept: parent cycle. |
| term-drift-13.956 | `test_two_valid_branches_merge_into_a_loop` becomes `test_two_valid_branches_merge_into_a_cycle` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| figurative-verbs-1621 | Concept: parent cycle. |
| names-and-keys-107.6 | `test_loop_one_side_already_held_is_not_new` becomes `test_cycle_one_side_already_had_is_not_new` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| figurative-verbs-1622 | Concept: parent cycle. |
| term-drift-13.35 | Concept: parent cycle / dependency cycle. |
| term-drift-13.957 | `test_same_issues_looped_the_other_way_round_is_new` becomes `test_same_issues_in_a_reversed_cycle_is_new` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.36 | Concept: parent cycle / dependency cycle. |
| term-drift-13.958 | `test_no_loop_in_an_ordinary_merge` becomes `test_no_cycle_in_an_ordinary_merge` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.37 | Concept: parent cycle / dependency cycle. |
| term-drift-30.45 | Concept: record type. |
| term-drift-13.38 | Concept: parent cycle / dependency cycle, record type. |
| term-drift-13.959 | `test_description_names_the_loop_and_the_fix` becomes `test_description_names_the_cycle_and_the_fix` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| term-drift-13.39 | Concept: parent cycle / dependency cycle. |
| term-drift-13.40 | Concept: parent cycle / dependency cycle. |
| names-and-keys-110.2 | `test_merge_driver_is_silent_without_a_loop` becomes `test_merge_driver_logs_no_warning_without_a_cycle` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-110.3 | `test_merge_driver_is_silent_about_a_loop_it_did_not_make` becomes `test_merge_driver_logs_no_warning_about_a_cycle_it_did_not_make` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_driver.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| figurative-verbs-1623 | Concept: parent cycle. |
| term-drift-30.46 | Concept: record type. |
| term-drift-30.47 | Concept: record type. |
| term-drift-30.48 | Concept: record type. |
| names-and-keys-104.9 | `TestDeletionWinsOverSilence` becomes `TestDeletionIsKeptOverNoChange` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_properties.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| figurative-verbs-1628 | Concept: a deletion is kept when the other side did not change the record. |
| names-and-keys-104.10 | `test_delete_issue_wins_over_no_op` becomes `test_deleted_issue_is_kept_over_no_change` at 2 line(s): docs/merge-coverage.md (1), tests/test_merge_properties.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-104.11 | `TestReAddWinsOverDelete` becomes `TestReAddIsKeptOverDelete` at 3 line(s): docs/merge-coverage.md (2), tests/test_merge_properties.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-104.12 | `test_readd_issue_wins_over_stale_delete` becomes `test_readded_issue_is_kept_over_stale_delete` at 3 line(s): docs/merge-coverage.md (2), tests/test_merge_properties.py (1). The rename includes the comments, docstrings and docs/merge-coverage.md cells that name it. |
| names-and-keys-111.4 | `test_display_and_filters_still_see_unknown` becomes `test_display_and_filters_still_receive_unknown`; 1 line. |
| figurative-verbs-1635 | Glossary terms applied to the rewrite. |
| fixtures-12 | the code stores external_ref as text and does not parse github.com; 3 sites: fixtures-12, fixtures-14, fixtures-16. |
| fixtures-13 | not asserted; same value as fixtures-15. |
| fixtures-10 | bot.com is not a reserved domain; 2 sites: fixtures-10 and fixtures-11; not asserted as a literal. |
| term-drift-41.18 | Concept: symbol. |
| figurative-verbs-1636 | Glossary terms applied to the rewrite. |
| names-and-keys-106.3 | `test_bad_field_type_lands_in_bad_lines` becomes `test_bad_field_type_is_recorded_in_bad_lines`; 1 line. |
| fixtures-18 | the old value reads as a real project that names a hosting company; the new one is also lowercase ASCII with two hyphens and is already used in tests/test_storage.py:1136. |
| fixtures-19 | ren.no is a name under the real .no TLD; the new value still tests a dot replaced by a hyphen. |
| term-drift-27.16 | Concept: advisory lock. |
| term-drift-9.22 | Concept: malformed line. |
| term-drift-18.19 | Concept: record; dependency or link. |
| term-drift-12.19 | Concept: event / history / event log. |
| term-drift-8.15 | Concept: deleted. |
| term-drift-8.16 | Concept: deleted. |
| term-drift-22.38 | Concept: global default store / global config. |
| figurative-verbs-1670 | Glossary terms applied to the rewrite. |
| term-drift-5.30 | Concept: store. |
| term-drift-41.19 | Concept: symbol. |
| term-drift-41.20 | Concept: symbol. |
| term-drift-41.21 | Concept: symbol. |
| term-drift-41.22 | Concept: symbol. |
| term-drift-41.23 | Concept: symbol. |
| term-drift-41.24 | Concept: symbol. |
| figurative-verbs-1672 | Glossary terms applied to the rewrite. |
| term-drift-41.25 | Concept: symbol. |
| term-drift-41.26 | Concept: symbol. |
| term-drift-41.27 | Concept: symbol. |
| term-drift-9.23 | Concept: malformed line. |
| term-drift-9.24 | Concept: malformed line. |
| term-drift-9.25 | Concept: malformed line. |
| term-drift-9.26 | Concept: malformed line. |
| term-drift-9.27 | Concept: malformed line. |
| term-drift-9.28 | Concept: malformed line. |
| figurative-verbs-1685 | Concept: allowlist. |
| term-drift-13.960 | `TestParentLoopRefused` becomes `TestParentCycleRefused`; 1 line. |
| term-drift-13.41 | Concept: parent cycle / dependency cycle. |
| term-drift-13.42 | Concept: parent cycle / dependency cycle. |
| term-drift-13.961 | `test_existing_loop_above_does_not_hang` becomes `test_existing_cycle_above_does_not_hang`; 1 line. |
| term-drift-13.43 | Concept: parent cycle / dependency cycle. |
| term-drift-24.8 | Concept: user. |
| term-drift-14.13 | Concept: last-writer-wins. |
| term-drift-14.14 | Concept: last-writer-wins. |
| term-drift-5.31 | Concept: store. |
| term-drift-30.49 | Concept: record type. |
| term-drift-32.10 | Concept: link. |
| term-drift-27.17 | Concept: advisory lock. |
| term-drift-9.29 | Concept: malformed line. |
| term-drift-9.30 | Concept: malformed line. |
| term-drift-9.31 | Concept: malformed line. |
| term-drift-9.32 | Concept: malformed line. |
| term-drift-9.33 | Concept: malformed line. |
| term-drift-9.34 | Concept: malformed line. |
| term-drift-9.35 | Concept: malformed line. |
| term-drift-9.36 | Concept: malformed line. |
| term-drift-9.37 | Concept: malformed line. |
| term-drift-9.38 | Concept: malformed line. |
| term-drift-9.39 | Concept: malformed line. |
| names-and-keys-114 | `test_update_does_not_revive_external_tombstone` becomes `test_update_keeps_external_tombstone`; 1 line. |
| names-and-keys-111 | `test_parent_loop_check_sees_external_parent` becomes `test_parent_cycle_check_reads_external_parent`; 1 line. |
| figurative-verbs-1714 | Concept: parent cycle. |
| names-and-keys-111.1 | `test_reopen_sees_external_close` becomes `test_reopen_reads_external_close`; 1 line. |
| names-and-keys-111.2 | `test_create_sees_externally_created_id` becomes `test_create_reads_externally_created_id`; 1 line. |
| term-drift-9.40 | Concept: malformed line. |
| term-drift-18.20 | Concept: record; dependency or link. |
| names-and-keys-109.1 | `TestWorkerErrorsSurface` becomes `TestWorkerErrorsAreReported`; 1 line. |
| term-drift-25.14 | Concept: split-pane / single-pane mode. |
| names-and-keys-112.1 | `TestRefreshReachesUser` becomes `TestRefreshUpdatesScreen`; 1 line. |
| names-and-keys-106.4 | `test_save_landing_after_panel_swap_updates_list` becomes `test_save_finishing_after_panel_swap_updates_list`; 1 line. |
| names-and-keys-106.5 | `test_save_landing_after_panel_removed_updates_list` becomes `test_save_finishing_after_panel_removed_updates_list`; 1 line. |
| term-drift-29.10 | Concept: partial id. |
| figurative-verbs-1736 | Concept: namespace. |
| fixtures-9 | not asserted. |
| term-drift-25.15 | Concept: split-pane / single-pane mode. |
| term-drift-25.16 | Concept: split-pane / single-pane mode. |
| term-drift-25.17 | Concept: split-pane / single-pane mode. |
| names-and-keys-107.7 | `test_deps_inputs_hold_bare_ids_in_edit_mode` becomes `test_deps_inputs_contain_bare_ids_in_edit_mode`; 1 line. |
| term-drift-13.44 | Concept: parent cycle / dependency cycle. |
| term-drift-18.21 | Concept: record; dependency or link. |
| names-and-keys-102 | The TUI has no feature flag any more; the test checks that the command is registered. No other file names this one. |
| term-drift-25.18 | Concept: split-pane / single-pane mode. |
| term-drift-25.19 | Concept: split-pane / single-pane mode. |
| term-drift-25.20 | Concept: split-pane / single-pane mode. |
| term-drift-25.21 | Concept: split-pane / single-pane mode. |
| term-drift-25.22 | Concept: split-pane / single-pane mode. |
| term-drift-25.23 | Concept: split-pane / single-pane mode. |
| term-drift-25.24 | Concept: split-pane / single-pane mode. |
| term-drift-25.25 | Concept: split-pane / single-pane mode. |
| term-drift-25.26 | Concept: split-pane / single-pane mode. |
| term-drift-25.27 | Concept: split-pane / single-pane mode. |
| term-drift-25.28 | Concept: split-pane / single-pane mode. |
| term-drift-25.29 | Concept: split-pane / single-pane mode. |
| term-drift-25.30 | Concept: split-pane / single-pane mode. |
| names-and-keys-112.2 | `test_value_reaches_label_that_comes_back` becomes `test_value_is_set_on_label_that_comes_back`; 1 line. |
| term-drift-13.45 | Concept: parent cycle / dependency cycle. |
| term-drift-13.962 | `test_parent_loop` becomes `test_parent_cycle`; 1 line. |
| term-drift-13.963 | `test_parent_loop_uses_resolved_state` becomes `test_parent_cycle_uses_resolved_state`; 1 line. |
| term-drift-13.46 | Concept: parent cycle / dependency cycle. |
| term-drift-14.15 | Concept: last-writer-wins. |
| figurative-verbs-1756 | Concept: concurrent edit. |
| names-and-keys-106.6 | `test_allowed_write_lands_and_hook_sees_the_records` becomes `test_allowed_write_is_written_and_hook_receives_the_records`; 1 line. |
| term-drift-10.8 | Concept: a write hook rejects. |
| term-drift-10.9 | Concept: a write hook rejects. |
| term-drift-11.9 | Concept: validate / hook. |
| term-drift-9.41 | Concept: malformed line. |
| figurative-verbs-1763 | Concept: a write hook rejects a write. |
| term-drift-10.10 | Concept: a write hook rejects. |
| term-drift-10.11 | Concept: a write hook rejects. |
| term-drift-10.12 | Concept: a write hook rejects. |
| term-drift-10.13 | Concept: a write hook rejects. |
| term-drift-10.14 | Concept: a write hook rejects. |
| figurative-verbs-1767 | Concept: a write hook rejects a write. |
| term-drift-10.15 | Concept: a write hook rejects. |
| term-drift-10.16 | Concept: a write hook rejects. |
| term-drift-11.10 | Concept: validate / hook. |
| term-drift-10.17 | Concept: a write hook rejects. |
| term-drift-10.18 | Concept: a write hook rejects. |
| term-drift-9.42 | Concept: malformed line. |
| term-drift-27.18 | Concept: advisory lock. |
| figurative-verbs-1769 | Glossary terms applied to the rewrite. |

## Dropped as literal

| path:line | word | reason |
|---|---|---|
| src/dogcat/cli/_cmd_docs.py:84 | Wins | Last-Writer-Wins is a term of art |
| src/dogcat/cli/_cmd_docs.py:215 | wins | last-writer-wins is a term of art (the rest of the sentence is a finding) |
| src/dogcat/cli/_cmd_docs.py:595 | holding | a process holds a lock |
| src/dogcat/locking.py:84 | holding | a process holds a lock |
| src/dogcat/tui/detail_panel.py:101 | landed | code identifier inside an f-string |
| AGENTS.md:117 | holds | sentence about inbox proposals only, deleted by dogcat-11ue |
| AGENTS.md:196-201 | holds, carries, sits, serves as, lands, lives in, beats, silently, quietly, load-bearing, blast radius, seam, gated | words quoted by the rule itself |
| AGENTS.md:205 | holds | a process holds a lock |
| AGENTS.md:205 | wins | last-writer-wins is a term of art |
| docs/sharing-a-database.md:158 | stalled | a stalled NFS mount is the accepted term |
| docs/write-hooks.md:51 | holding | a process holds a file descriptor open |
| docs/write-hooks.md:72 | holding | a process holds a lock |
| docs/testing.md:76 | holds | the test process holds a lock |
| docs/testing.md:77 | holds | the test process holds a lock |
| docs/merge-coverage.md:38 | wins | row about proposals only, deleted by dogcat-11ue |
| docs/merge-coverage.md:43 | silently | row about proposals only, deleted by dogcat-11ue |
| docs/merge-coverage.md:109 | wins | last-line-wins names the rule, a variant of last-writer-wins |
| justfile:64 | dead | dead code |
| vulture_whitelist.py:1 | dead | dead code |
| scripts/release-prep:107 | stalled | a release that stopped progressing stalled |
| src/dogcat/_archive.py:6 | holding | a process, method or caller holds a lock |
| src/dogcat/_branch.py:70 | stalled | I/O or a subprocess that does not return is stalled; accepted term |
| src/dogcat/_jsonl_io.py:192 | hold | a process, method or caller holds a lock |
| src/dogcat/_lazy_issues.py:61 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/_persistence.py:11 | holding | a process, method or caller holds a lock |
| src/dogcat/cli/_cmd_doctor.py:956 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/cli/_cmd_history.py:158 | silently | not literal: the sentence is only about the inbox or proposals, which epic dogcat-11ue deletes |
| src/dogcat/cli/_validate.py:259 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/cli/_validate.py:269 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/deps.py:229 | dead | dead code is a term of art |
| src/dogcat/git.py:32 | stalled | I/O or a subprocess that does not return is stalled; accepted term |
| src/dogcat/locking.py:16 | holding | a process, method or caller holds a lock |
| src/dogcat/merge_driver.py:105 | hold | an invariant or a check that holds is true; term of art |
| src/dogcat/merge_driver.py:112 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/merge_driver.py:113 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/merge_driver.py:499 | serve as | dressed copula, reported by the copula-dressing lens |
| src/dogcat/merge_driver.py:780 | wins | not literal: the sentence is only about the inbox or proposals, which epic dogcat-11ue deletes |
| src/dogcat/models.py:20 | serves as | dressed copula, reported by the copula-dressing lens |
| src/dogcat/models.py:407 | hold | an invariant or a check that holds is true; term of art |
| src/dogcat/storage.py:210 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/storage.py:325 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/storage.py:439 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/storage.py:509 | Hold | a process, method or caller holds a lock |
| src/dogcat/storage.py:542 | Hold | a process, method or caller holds a lock |
| src/dogcat/storage.py:690 | hold | a process, method or caller holds a lock |
| src/dogcat/storage.py:1989 | Holds | a process, method or caller holds a lock |
| src/dogcat/storage.py:2100 | wins | last-write-wins / last-writer-wins is a term of art |
| src/dogcat/storage.py:2249 | silently | not literal: the sentence is only about the inbox or proposals, which epic dogcat-11ue deletes |
| src/dogcat/tui/detail_panel.py:802 | holds | a process, method or caller holds a lock |
| tests/test_archive.py:833 | hold | the archive process holds a lock |
| tests/test_archive.py:839 | holding | the archive process holds a lock (the same sentence is reported at :838 for "landing" and "clobbered") |
| tests/test_archive.py:842 | holds | the archive process holds a lock |
| tests/test_cmd_doctor.py:443 | wins | last-writer-wins is a term of art |
| tests/test_git_rebase.py:63 | Hold | a process, thread or test holds a lock |
| tests/test_git_rebase.py:72 | holding | code identifier |
| tests/test_git_rebase.py:77 | holding | code identifier |
| tests/test_git_rebase.py:83 | holding | code identifier |
| tests/test_git_rebase.py:145 | wins | last-write-wins / last-writer-wins is a term of art |
| tests/test_git_rebase.py:181 | wins | last-write-wins / last-writer-wins is a term of art |
| tests/test_git_rebase.py:694 | holds | a guarantee that holds is true; term of art |
| tests/test_merge_driver.py:266 | wins | not literal: the sentence is only about the inbox or proposals, which epic dogcat-11ue deletes |
| tests/test_merge_driver.py:283 | wins | not literal: the sentence is only about the inbox or proposals, which epic dogcat-11ue deletes |
| tests/test_merge_driver.py:392 | carried | not literal: the sentence is only about the inbox or proposals, which epic dogcat-11ue deletes |
| tests/test_merge_driver.py:594 | wins | not literal: the sentence is only about the inbox or proposals, which epic dogcat-11ue deletes |
| tests/test_merge_driver.py:617 | silently | not literal: the sentence is only about the inbox or proposals, which epic dogcat-11ue deletes |
| tests/test_merge_driver.py:1146 | wins | last-write-wins / last-writer-wins is a term of art |
| tests/test_pull_variants.py:122 | winner | code identifier |
| tests/test_pull_variants.py:124 | winner | code identifier |
| tests/test_pull_variants.py:126 | winner | code identifier |
| tests/test_rename_namespace.py:385 | dead | fixture id or title string |
| tests/test_rename_namespace.py:386 | dead | fixture id or title string |
| tests/test_rename_namespace.py:399 | dead | fixture id or title string |
| tests/test_storage.py:1754 | wins | last-write-wins / last-writer-wins is a term of art |
| tests/test_storage.py:2205 | wins | last-write-wins / last-writer-wins is a term of art |
| tests/test_storage.py:3484 | holds | a property that holds is true; term of art |
| tests/test_tui_concurrency.py:4 | hold | a process, thread or test holds a lock |
| tests/test_tui_concurrency.py:41 | Hold | a process, thread or test holds a lock |
| tests/test_tui_correctness.py:106 | Hold | a process, thread or test holds a lock |
| tests/test_tui_correctness.py:628 | hold | a process, thread or test holds a lock |
| tests/test_validate.py:341 | wins | last-write-wins / last-writer-wins is a term of art |
| tests/test_write_hook.py:336 | hold | not literal: the sentence is only about the inbox or proposals, which epic dogcat-11ue deletes |
| tests/tui_test_helpers.py:22 | holds | a process, thread or test holds a lock |
| tests/tui_test_helpers.py:52 | holds | a condition that holds is true; term of art |

## Unread surfaces

none

## Banned hits

Before: 757. After: 383.

| path:line | word | reason it remains |
|---|---|---|
| AGENTS.md:197 | holds | quoted by the rule, or a field term |
| AGENTS.md:197 | carries | quoted by the rule, or a field term |
| AGENTS.md:197 | sits | quoted by the rule, or a field term |
| AGENTS.md:197 | serves as | quoted by the rule, or a field term |
| AGENTS.md:198 | lands | quoted by the rule, or a field term |
| AGENTS.md:198 | lives in | quoted by the rule, or a field term |
| AGENTS.md:199 | beats | quoted by the rule, or a field term |
| AGENTS.md:200 | silently | quoted by the rule, or a field term |
| AGENTS.md:200 | quietly | quoted by the rule, or a field term |
| AGENTS.md:201 | load-bearing | quoted by the rule, or a field term |
| AGENTS.md:201 | blast radius | quoted by the rule, or a field term |
| AGENTS.md:201 | seam | quoted by the rule, or a field term |
| AGENTS.md:201 | gated | quoted by the rule, or a field term |
| AGENTS.md:206 | holds | quoted by the rule, or a field term |
| AGENTS.md:206 | wins | quoted by the rule, or a field term |
| CHANGELOG.md:14 | holds | released changelog entry (record) |
| CHANGELOG.md:14 | lands | released changelog entry (record) |
| CHANGELOG.md:49 | holding | released changelog entry (record) |
| CHANGELOG.md:55 | carries | released changelog entry (record) |
| CHANGELOG.md:63 | carry | released changelog entry (record) |
| CHANGELOG.md:65 | hold | released changelog entry (record) |
| CHANGELOG.md:65 | surfaced | released changelog entry (record) |
| CHANGELOG.md:69 | landed | released changelog entry (record) |
| CHANGELOG.md:81 | swallows | released changelog entry (record) |
| CHANGELOG.md:81 | landed | released changelog entry (record) |
| CHANGELOG.md:85 | sits | released changelog entry (record) |
| CHANGELOG.md:85 | lands | released changelog entry (record) |
| CHANGELOG.md:92 | surfaced | released changelog entry (record) |
| CHANGELOG.md:96 | sit | released changelog entry (record) |
| CHANGELOG.md:96 | carries | released changelog entry (record) |
| CHANGELOG.md:96 | carrying | released changelog entry (record) |
| CHANGELOG.md:97 | stalled | released changelog entry (record) |
| CHANGELOG.md:103 | stands as | released changelog entry (record) |
| CHANGELOG.md:116 | holding | released changelog entry (record) |
| CHANGELOG.md:117 | sits | released changelog entry (record) |
| CHANGELOG.md:123 | carries | released changelog entry (record) |
| CHANGELOG.md:127 | holds | released changelog entry (record) |
| CHANGELOG.md:132 | holding | released changelog entry (record) |
| CHANGELOG.md:132 | silently | released changelog entry (record) |
| CHANGELOG.md:132 | holds | released changelog entry (record) |
| CHANGELOG.md:134 | landed | released changelog entry (record) |
| CHANGELOG.md:135 | carried | released changelog entry (record) |
| CHANGELOG.md:135 | landed | released changelog entry (record) |
| CHANGELOG.md:135 | holds | released changelog entry (record) |
| CHANGELOG.md:135 | carrying | released changelog entry (record) |
| CHANGELOG.md:136 | carried | released changelog entry (record) |
| CHANGELOG.md:136 | wins | released changelog entry (record) |
| CHANGELOG.md:137 | carries | released changelog entry (record) |
| CHANGELOG.md:137 | carrying | released changelog entry (record) |
| CHANGELOG.md:138 | holding | released changelog entry (record) |
| CHANGELOG.md:142 | winning | released changelog entry (record) |
| CHANGELOG.md:142 | carries | released changelog entry (record) |
| CHANGELOG.md:143 | carries | released changelog entry (record) |
| CHANGELOG.md:147 | carried | released changelog entry (record) |
| CHANGELOG.md:147 | sits | released changelog entry (record) |
| CHANGELOG.md:148 | silently | released changelog entry (record) |
| CHANGELOG.md:148 | surfaced | released changelog entry (record) |
| CHANGELOG.md:149 | lives in | released changelog entry (record) |
| CHANGELOG.md:149 | carrying | released changelog entry (record) |
| CHANGELOG.md:150 | carrying | released changelog entry (record) |
| CHANGELOG.md:150 | carried | released changelog entry (record) |
| CHANGELOG.md:151 | silently | released changelog entry (record) |
| CHANGELOG.md:161 | carry | released changelog entry (record) |
| CHANGELOG.md:161 | lands | released changelog entry (record) |
| CHANGELOG.md:164 | holds | released changelog entry (record) |
| CHANGELOG.md:164 | silently | released changelog entry (record) |
| CHANGELOG.md:165 | carrying | released changelog entry (record) |
| CHANGELOG.md:167 | holds | released changelog entry (record) |
| CHANGELOG.md:167 | winning | released changelog entry (record) |
| CHANGELOG.md:168 | carried | released changelog entry (record) |
| CHANGELOG.md:170 | holding | released changelog entry (record) |
| CHANGELOG.md:171 | landed | released changelog entry (record) |
| CHANGELOG.md:172 | silently | released changelog entry (record) |
| CHANGELOG.md:176 | carry | released changelog entry (record) |
| CHANGELOG.md:176 | surfaced | released changelog entry (record) |
| CHANGELOG.md:187 | holds | released changelog entry (record) |
| CHANGELOG.md:188 | surfaced | released changelog entry (record) |
| CHANGELOG.md:189 | hold | released changelog entry (record) |
| CHANGELOG.md:190 | silently | released changelog entry (record) |
| CHANGELOG.md:190 | sit | released changelog entry (record) |
| CHANGELOG.md:191 | carried | released changelog entry (record) |
| CHANGELOG.md:197 | silently | released changelog entry (record) |
| CHANGELOG.md:198 | load-bearing | released changelog entry (record) |
| CHANGELOG.md:198 | sits | released changelog entry (record) |
| CHANGELOG.md:202 | sit | released changelog entry (record) |
| CHANGELOG.md:210 | wins | released changelog entry (record) |
| CHANGELOG.md:213 | silently | released changelog entry (record) |
| CHANGELOG.md:232 | Landed | released changelog entry (record) |
| CHANGELOG.md:233 | silently | released changelog entry (record) |
| CHANGELOG.md:236 | Dead | released changelog entry (record) |
| CHANGELOG.md:236 | dead | released changelog entry (record) |
| CHANGELOG.md:240 | carried | released changelog entry (record) |
| CHANGELOG.md:241 | holding | released changelog entry (record) |
| CHANGELOG.md:244 | silently | released changelog entry (record) |
| CHANGELOG.md:248 | dead | released changelog entry (record) |
| CHANGELOG.md:248 | load-bearing | released changelog entry (record) |
| CHANGELOG.md:286 | carried | released changelog entry (record) |
| CHANGELOG.md:287 | silently | released changelog entry (record) |
| CHANGELOG.md:300 | silently | released changelog entry (record) |
| CHANGELOG.md:300 | silently | released changelog entry (record) |
| CHANGELOG.md:306 | dead | released changelog entry (record) |
| CHANGELOG.md:307 | silently | released changelog entry (record) |
| CHANGELOG.md:313 | dead | released changelog entry (record) |
| CHANGELOG.md:322 | silently | released changelog entry (record) |
| CHANGELOG.md:328 | carrying | released changelog entry (record) |
| CHANGELOG.md:329 | stalled | released changelog entry (record) |
| CHANGELOG.md:329 | dead | released changelog entry (record) |
| CHANGELOG.md:330 | silently | released changelog entry (record) |
| CHANGELOG.md:336 | lives in | released changelog entry (record) |
| CHANGELOG.md:343 | holding | released changelog entry (record) |
| CHANGELOG.md:344 | silently | released changelog entry (record) |
| CHANGELOG.md:357 | hold | released changelog entry (record) |
| CHANGELOG.md:357 | silently | released changelog entry (record) |
| CHANGELOG.md:358 | silently | released changelog entry (record) |
| CHANGELOG.md:360 | silently | released changelog entry (record) |
| CHANGELOG.md:360 | wins | released changelog entry (record) |
| CHANGELOG.md:360 | silently | released changelog entry (record) |
| CHANGELOG.md:363 | carried | released changelog entry (record) |
| CHANGELOG.md:363 | lands | released changelog entry (record) |
| CHANGELOG.md:365 | silently | released changelog entry (record) |
| CHANGELOG.md:367 | silently | released changelog entry (record) |
| CHANGELOG.md:370 | silently | released changelog entry (record) |
| CHANGELOG.md:371 | silently | released changelog entry (record) |
| CHANGELOG.md:372 | lands | released changelog entry (record) |
| CHANGELOG.md:374 | silently | released changelog entry (record) |
| CHANGELOG.md:374 | silently | released changelog entry (record) |
| CHANGELOG.md:375 | wins | released changelog entry (record) |
| CHANGELOG.md:376 | silently | released changelog entry (record) |
| CHANGELOG.md:382 | lives in | released changelog entry (record) |
| CHANGELOG.md:389 | lives in | released changelog entry (record) |
| CHANGELOG.md:394 | swallows | released changelog entry (record) |
| CHANGELOG.md:394 | swallow | released changelog entry (record) |
| CHANGELOG.md:397 | silently | released changelog entry (record) |
| CHANGELOG.md:405 | holds | released changelog entry (record) |
| CHANGELOG.md:406 | surfaced | released changelog entry (record) |
| CHANGELOG.md:406 | silently | released changelog entry (record) |
| CHANGELOG.md:407 | wins | released changelog entry (record) |
| CHANGELOG.md:430 | silently | released changelog entry (record) |
| CHANGELOG.md:435 | silently | released changelog entry (record) |
| CHANGELOG.md:435 | silently | released changelog entry (record) |
| CHANGELOG.md:436 | silently | released changelog entry (record) |
| CHANGELOG.md:439 | silently | released changelog entry (record) |
| CHANGELOG.md:440 | silently | released changelog entry (record) |
| CHANGELOG.md:443 | silently | released changelog entry (record) |
| CHANGELOG.md:445 | silently | released changelog entry (record) |
| CHANGELOG.md:446 | surfacing | released changelog entry (record) |
| CHANGELOG.md:449 | silently | released changelog entry (record) |
| CHANGELOG.md:450 | swallowed | released changelog entry (record) |
| CHANGELOG.md:451 | wins | released changelog entry (record) |
| CHANGELOG.md:452 | silently | released changelog entry (record) |
| CHANGELOG.md:460 | silently | released changelog entry (record) |
| CHANGELOG.md:461 | silently | released changelog entry (record) |
| CHANGELOG.md:463 | silently | released changelog entry (record) |
| CHANGELOG.md:474 | silently | released changelog entry (record) |
| CHANGELOG.md:474 | landed | released changelog entry (record) |
| CHANGELOG.md:475 | carried | released changelog entry (record) |
| CHANGELOG.md:481 | gated | released changelog entry (record) |
| CHANGELOG.md:482 | wins | released changelog entry (record) |
| CHANGELOG.md:482 | surfaced | released changelog entry (record) |
| CHANGELOG.md:485 | silently | released changelog entry (record) |
| CHANGELOG.md:488 | silently | released changelog entry (record) |
| CHANGELOG.md:686 | surfaced | released changelog entry (record) |
| CHANGELOG.md:686 | silently | released changelog entry (record) |
| CHANGELOG.md:776 | lives in | released changelog entry (record) |
| CHANGELOG.md:776 | silently | released changelog entry (record) |
| CHANGELOG.md:777 | silently | released changelog entry (record) |
| CHANGELOG.md:779 | silently | released changelog entry (record) |
| CHANGELOG.md:916 | silently | released changelog entry (record) |
| CHANGELOG.md:916 | wins | released changelog entry (record) |
| README.md:145 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| docs/merge-coverage.md:18 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| docs/sharing-a-database.md:159 | stalled | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| docs/testing.md:77 | holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| docs/testing.md:78 | holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| docs/web-ui.md:13 | fans out | file deleted by dogcat-11ue |
| docs/web-ui.md:18 | lives in | file deleted by dogcat-11ue |
| docs/web-ui.md:27 | silently | file deleted by dogcat-11ue |
| docs/web-ui.md:27 | carries | file deleted by dogcat-11ue |
| docs/web-ui.md:48 | wins | file deleted by dogcat-11ue |
| docs/web-ui.md:49 | wins | file deleted by dogcat-11ue |
| docs/write-hooks.md:49 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| docs/write-hooks.md:68 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| justfile:64 | dead | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| scripts/release-prep:107 | stalled | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/_archive.py:6 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/_branch.py:69 | stalled | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/_jsonl_io.py:191 | hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/_persistence.py:10 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/cli/_cmd_archive.py:113 | Hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/cli/_cmd_docs.py:87 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/cli/_cmd_docs.py:90 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/cli/_cmd_docs.py:215 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/cli/_cmd_docs.py:598 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/cli/_cmd_doctor.py:955 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/cli/_cmd_web.py:110 | silently | file deleted by dogcat-11ue |
| src/dogcat/deps.py:228 | dead | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/git.py:31 | stalled | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/inbox.py:90 | wins | file deleted by dogcat-11ue |
| src/dogcat/inbox.py:103 | carry | file deleted by dogcat-11ue |
| src/dogcat/inbox.py:138 | holding | file deleted by dogcat-11ue |
| src/dogcat/inbox.py:197 | hold | file deleted by dogcat-11ue |
| src/dogcat/inbox.py:218 | holds | file deleted by dogcat-11ue |
| src/dogcat/inbox.py:257 | load-bearing | file deleted by dogcat-11ue |
| src/dogcat/inbox.py:260 | carries | file deleted by dogcat-11ue |
| src/dogcat/inbox.py:485 | silently | file deleted by dogcat-11ue |
| src/dogcat/locking.py:16 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/locking.py:84 | holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/merge_driver.py:19 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/merge_driver.py:103 | hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/models.py:406 | hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/storage.py:507 | Hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/storage.py:542 | Hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/storage.py:691 | hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/storage.py:1985 | Holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/tui/detail_panel.py:801 | holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| src/dogcat/web/propose/__init__.py:68 | lives in | file deleted by dogcat-11ue |
| src/dogcat/web/propose/__init__.py:128 | carries | file deleted by dogcat-11ue |
| src/dogcat/web/propose/__init__.py:147 | Hold | file deleted by dogcat-11ue |
| src/dogcat/web/propose/routes.py:63 | lives in | file deleted by dogcat-11ue |
| src/dogcat/web/propose/routes.py:290 | carrying | file deleted by dogcat-11ue |
| src/dogcat/web/propose/routes.py:501 | silently | file deleted by dogcat-11ue |
| tests/fixtures/v0.1.0_issues.jsonl:6 | gated | output of a released version (record) |
| tests/fixtures/v0.10.1_issues.jsonl:34 | gated | output of a released version (record) |
| tests/fixtures/v0.10.1_issues.jsonl:35 | gated | output of a released version (record) |
| tests/fixtures/v0.12.0_issues.jsonl:34 | gated | output of a released version (record) |
| tests/fixtures/v0.12.0_issues.jsonl:35 | gated | output of a released version (record) |
| tests/fixtures/v0.13.0_issues.jsonl:34 | gated | output of a released version (record) |
| tests/fixtures/v0.13.0_issues.jsonl:35 | gated | output of a released version (record) |
| tests/fixtures/v0.2.0_issues.jsonl:6 | gated | output of a released version (record) |
| tests/fixtures/v0.3.0_issues.jsonl:6 | gated | output of a released version (record) |
| tests/fixtures/v0.4.0_issues.jsonl:6 | gated | output of a released version (record) |
| tests/fixtures/v0.5.0_issues.jsonl:6 | gated | output of a released version (record) |
| tests/fixtures/v0.6.3_issues.jsonl:6 | gated | output of a released version (record) |
| tests/fixtures/v0.6.3_issues.jsonl:57 | gated | output of a released version (record) |
| tests/fixtures/v0.8.0_issues.jsonl:34 | gated | output of a released version (record) |
| tests/fixtures/v0.8.0_issues.jsonl:35 | gated | output of a released version (record) |
| tests/fixtures/v0.9.0_issues.jsonl:34 | gated | output of a released version (record) |
| tests/fixtures/v0.9.0_issues.jsonl:35 | gated | output of a released version (record) |
| tests/test_archive.py:833 | hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_archive.py:839 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_archive.py:841 | holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_cmd_doctor.py:443 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_cmd_inbox.py:906 | silently | file deleted by dogcat-11ue |
| tests/test_cmd_propose.py:120 | landed | file deleted by dogcat-11ue |
| tests/test_git.py:364 | stalled | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_git_rebase.py:63 | Hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_git_rebase.py:72 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_git_rebase.py:77 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_git_rebase.py:83 | holding | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_git_rebase.py:145 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_git_rebase.py:181 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_git_rebase.py:691 | holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_inbox.py:456 | dead | file deleted by dogcat-11ue |
| tests/test_inbox.py:457 | dead | file deleted by dogcat-11ue |
| tests/test_inbox.py:460 | dead | file deleted by dogcat-11ue |
| tests/test_inbox.py:463 | dead | file deleted by dogcat-11ue |
| tests/test_inbox.py:591 | wins | file deleted by dogcat-11ue |
| tests/test_inbox.py:886 | silently | file deleted by dogcat-11ue |
| tests/test_inbox.py:996 | carrying | file deleted by dogcat-11ue |
| tests/test_inbox.py:1106 | holds | file deleted by dogcat-11ue |
| tests/test_inbox.py:1153 | carried | file deleted by dogcat-11ue |
| tests/test_inbox_merge.py:108 | wins | file deleted by dogcat-11ue |
| tests/test_merge_driver.py:1144 | wins | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_prose_verbs.py:22 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:22 | holding | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:22 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:22 | landed | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:22 | sits | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:22 | sitting | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:23 | surfaced | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:23 | surfacing | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:24 | load-bearing | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:24 | blast radius | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:24 | seams | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:24 | gated | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:24 | quietly | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:24 | silently | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:26 | wins | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:26 | winning | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:26 | winners | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:26 | losers | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:26 | beats | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:27 | dead | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:27 | stalled | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:27 | swallow | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:78 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:79 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:80 | STALLED | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:80 | stalled | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:81 | dead | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:86 | wins | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:87 | wins | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:95 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:96 | holding | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:97 | hold | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:98 | holding | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:99 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:100 | hold | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:101 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:102 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:103 | hold | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:104 | hold | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:107 | holding | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:108 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:110 | hold | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:111 | hold | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:112 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:113 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:114 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:115 | stalled | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:115 | STALLED | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:116 | stalled | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:116 | STALLED | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:117 | stalled | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:117 | STALLED | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:118 | stalled | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:118 | STALLED | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:121 | stalled | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:122 | stalled | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:124 | dead | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:125 | dead | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:126 | dead | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:309 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:309 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:310 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:310 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:316 | load-bearing | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:317 | load-bearing | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:319 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:320 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:328 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:328 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:329 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:333 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:333 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:334 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:334 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:338 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:338 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:338 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:338 | wins | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:339 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:339 | wins | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:344 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:344 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:345 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:346 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:346 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:346 | lands | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:350 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:350 | holds | the guard test lists and tests the banned words |
| tests/test_prose_verbs.py:351 | holds | the guard test lists and tests the banned words |
| tests/test_pull_variants.py:121 | winner | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_pull_variants.py:123 | winner | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_pull_variants.py:125 | winner | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_pull_variants.py:125 | winner | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_rename_namespace.py:385 | dead | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_rename_namespace.py:385 | Dead | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_rename_namespace.py:386 | dead | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_rename_namespace.py:399 | dead | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_storage.py:3484 | holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_tui_concurrency.py:4 | hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_tui_concurrency.py:4 | hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_tui_concurrency.py:41 | Hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_tui_correctness.py:105 | Hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_tui_correctness.py:627 | hold | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/test_web_propose.py:260 | landed | file deleted by dogcat-11ue |
| tests/test_web_propose.py:529 | carried | file deleted by dogcat-11ue |
| tests/test_web_propose.py:765 | silently | file deleted by dogcat-11ue |
| tests/test_web_propose.py:872 | silently | file deleted by dogcat-11ue |
| tests/test_web_propose.py:979 | carries | file deleted by dogcat-11ue |
| tests/test_web_propose.py:981 | silently | file deleted by dogcat-11ue |
| tests/test_web_propose.py:1268 | wins | file deleted by dogcat-11ue |
| tests/test_web_propose.py:1347 | silently | file deleted by dogcat-11ue |
| tests/test_web_propose.py:1434 | holds | file deleted by dogcat-11ue |
| tests/test_web_propose.py:1437 | lives on | file deleted by dogcat-11ue |
| tests/test_web_propose.py:1636 | silently | file deleted by dogcat-11ue |
| tests/test_web_propose.py:1718 | landed | file deleted by dogcat-11ue |
| tests/test_web_propose.py:1747 | carries | file deleted by dogcat-11ue |
| tests/test_web_propose.py:1753 | lives in | file deleted by dogcat-11ue |
| tests/tui_test_helpers.py:22 | holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| tests/tui_test_helpers.py:52 | holds | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
| vulture_whitelist.py:1 | dead | literal use, code name or test data; prose uses have a reason in the guard test allowlist |
