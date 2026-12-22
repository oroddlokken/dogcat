# Breaking changes to consider for 1.0

Names that programs or other repositories read, and that say something wrong or unclear: `--json`
keys, flags, subcommands, config keys, environment variables and stored fields. These are proposals.
None of them is decided, and none has changed yet. Add to the list when a review finds another one.

The list comes from the wording review of 2026-12-22, and its line numbers are from commit `8d794ac`.
The reasons and readers in the High table were checked in the code. The other tables were only
spot-checked, so check an entry before acting on it. Names that only the inbox, proposals or web form
use are left out, because epic dogcat-11ue deletes them.

"Alias" means that the old name is still accepted, or still printed beside the new one, for at least
one release.

Two of the High entries are also bugs with their own issue: the dependency types `related` and
`parent-child` (dogcat-2924), and the link types `blocks` and `depends_on` (dogcat-5xir).

## How repositories find out (dogcat-5vpu)

Old names are written in other repositories: in `AGENTS.md` and `CLAUDE.md`, Claude Code hooks and
dcat's config. The plan:

- 1.0 keeps the old name of everything it renames as an alias. Using one prints a warning on stderr with
  the new name. A value that is removed instead, such as a link type, gets an error that names the
  replacement.
- `dcat prime` scans those files. While it finds old names, it asks the agent to run `dcat migrate` and
  to ask the user whether to fix them. When the names are gone, so is the message. Nothing is stored.
- `dcat migrate` lists each old name with its file, line and new name.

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
| `dcat prime --inbox` (hidden) | remove | dogcat-5wsn makes it a flag that does nothing, so that hooks written before the inbox was removed do not fail. | installed SessionStart and PreCompact hooks, flags saved for `--replay` | none; tell users to remove it from their hooks |
| `--without-comments` | `--no-comments` | The other negative filter is `--no-parent`. | 4 definitions, 5 test lines | alias |
| `--closed-after`, `--closed-before`, `--since` | `--since` and `--until` on every date filter | `recently-closed --since` and `list --closed-after` filter on the same field, with different names and date formats. An issue closed exactly at the `--closed-after` time is kept. | 3 definitions, 11 test lines | alias |

## Medium: config keys and environment variables

| current name | proposed name | reason | readers | alias or data migration |
|---|---|---|---|---|
| `default_storage` | `default_store` | The term is store, not storage. | `~/.config/dogcat/config.toml` on each machine; 30 src lines, 82 test lines | read both keys; a config with only the old key must keep working |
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
