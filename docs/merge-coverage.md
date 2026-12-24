# Merge Coverage Matrix

This doc maps every claim made in `src/dogcat/merge_driver.py` to the
test(s) that exercise it. It exists so the "works fine with git merges
and rebases" promise has a verifiable backing. The source of truth for
claims is the module docstring at the top of `merge_driver.py`; see
[Maintaining this doc](#maintaining-this-doc) before editing either.

Status is one of three values:

- `green` — the claim is fully covered by the listed test(s).
- `partial` — covered with a stated caveat, spelled out in the cell.
- `gap` — not covered. A `gap` row must contain the id of an open issue.

A row that once shipped broken points at a numbered entry under
[History](#history) rather than telling the story in the cell.

## Issues (the only change, then a reopen, then the higher status rank, then last-writer-wins (LWW) by `updated_at`)

| Claim | Test(s) | Status |
| --- | --- | --- |
| Idempotent: merging a record set with itself returns the same set | `tests/test_merge_properties.py::TestMergeIdempotency::test_issue_idempotency` | green |
| Deterministic: fixed `ours`/`theirs` produce the same result | `tests/test_merge_driver.py::TestMergeJSONL::test_same_issue_latest_wins`, `tests/test_merge_driver.py::TestMergeJSONL::test_equal_timestamps_converge_across_argument_order` | green |
| Convergent across argument order, issues (the whole-file claim is the cross-cutting row below) | `tests/test_merge_properties.py::TestMergeConvergence::test_issue_convergence`, `tests/test_merge_driver.py::TestMergeJSONL::test_equal_timestamps_converge_across_argument_order` | green (History 1) |
| Monotonic within a status rank: the later edit is kept, and an older version never replaces it (edits across ranks are covered by the two rows below) | `tests/test_merge_properties.py::TestMergeMonotonicityUpdatedAt::test_updated_at_monotonic_wins_later`, `tests/test_merge_properties.py::TestMergeMonotonicityUpdatedAt::test_updated_at_monotonic_ours_wins_later` | green |
| Issue tombstone is preserved even when the other side has a later open edit | `tests/test_merge_driver.py::TestMergeJSONL::test_issue_tombstone_is_kept_over_later_open_edit` | green |
| Issue `closed` is kept over a later `open` edit on the other side | `tests/test_merge_driver.py::TestMergeJSONL::test_issue_closed_is_kept_over_later_open_edit` | green |
| Same status → falls back to `updated_at` | `tests/test_merge_driver.py::TestMergeJSONL::test_issue_same_status_falls_back_to_updated_at` | green |
| Cross-timezone: the record with the absolute later timestamp is kept | `tests/test_merge_driver.py::TestMergeJSONL::test_issue_cross_timezone_picks_absolute_later`, `tests/test_merge_driver.py::TestMergeJSONL::test_issue_pdt_vs_utc_picks_absolute_later` | green |
| `Z` vs `+00:00` offsets treated equal | `tests/test_merge_driver.py::TestMergeJSONL::test_issue_z_vs_offset_zero_treated_equal` | green |
| `draft` ranks below every active status (`_ISSUE_STATUS_RANK` in `merge_driver.py`) | `tests/test_merge_driver.py::TestMergeJSONL::test_draft_is_replaced_by_every_active_status` | green |
| The five active statuses (`open`, `in_progress`, `in_review`, `blocked`, `deferred`) share rank 1, so any two of them fall through to `updated_at` | `tests/test_merge_driver.py::TestMergeJSONL::test_active_statuses_share_a_rank_and_fall_through_to_timestamp` | green |
| A reopen of the close in base is kept, in both merge directions, also over a later edit to the still closed issue | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_reopened_issue_stays_open`, `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_reopen_is_kept_over_a_later_edit_to_the_closed_issue` | green (History 6) |
| A new close on the other side (another `closed_at`) is kept over a reopen | `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_new_close_is_kept_over_a_reopen` | green |
| Each side counts with its last record for an issue, except that a tombstone is kept over a line that follows it | `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_old_close_in_the_same_file_is_not_read`, `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_tombstone_before_another_line_is_kept`, `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_tombstone_is_kept_over_a_reopen` | green (History 6) |
| If one side still has the record from base, the record of the other side is kept, whatever its status and clock; a record from before base is not a change | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_move_to_draft_is_kept`, `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_change_with_a_slow_clock_is_kept`, `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_record_from_before_base_is_not_a_reopen` | green |
| A reopen or a newer close is kept over the close it followed, by the events, also when base is older than the close | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_reopen_after_a_squash_merge_is_kept`, `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_newer_close_replaces_the_one_it_followed` | green |
| A side that only commented since base does not undo a change of the other side | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_later_comment_does_not_undo_a_status` | green |
| Only the close in the record can be undone, not another close in the events of that side | `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_close_that_the_other_side_never_had_is_kept` | green |
| A merged record that is a new version gets an `updated_at` after both sides, so a later merge does not undo a change that has no event | `tests/test_merge_removed_and_reopened.py::TestComments::test_change_without_an_event_survives_repeated_merges` | green |
| `closed_at` is compared as a time | `tests/test_merge_removed_and_reopened.py::TestReopenRule::test_same_close_in_another_timezone` | green |
| The comments of both sides are kept, a comment deleted since base stays out, and a comment whose id is taken gets a new number, once | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_comment_on_the_closed_issue_is_kept_with_a_reopen`, `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_comments_from_both_branches_are_kept`, `tests/test_merge_removed_and_reopened.py::TestComments::test_deleted_comment_stays_deleted`, `tests/test_merge_removed_and_reopened.py::TestComments::test_record_from_before_base_did_not_delete_a_comment`, `tests/test_merge_removed_and_reopened.py::TestComments::test_renumbered_comment_is_not_added_twice` | green |

## Removed issues (three-way, by removal event)

| Claim | Test(s) | Status |
| --- | --- | --- |
| `dcat archive`, `dcat prune` and a namespace change write a removal event per issue ID, and no later rewrite drops or renames it | `tests/test_merge_removed_and_reopened.py::TestRemovalEvents::test_each_command_writes_one_and_rewrites_keep_them` | green |
| An issue that one side removed and the other did not change stays out together with its events, in both merge directions | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_archived_issue_stays_out`, `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_closed_and_archived_after_the_branch`, `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_pruned_issue_stays_out`, `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_old_id_does_not_come_back` | green (History 6) |
| It also stays out if base lacks it and the other side has the version that was removed, as after a squash merge | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_archive_after_a_squash_merge`, `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_same_version_is_dropped_without_a_base`, `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_other_version_is_kept_without_a_base` | green |
| It is kept if the other side edited, commented on or reopened it, or if a kept issue, dependency or link refers to it | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_archived_issue_in_use_is_kept`, `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_parents_of_a_kept_issue_are_kept`, `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_unchanged_family_is_dropped` | green |
| An issue that is missing without a removal event is restored, for example after a conflict was committed with one side only | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_issue_lost_in_a_merge_without_the_driver_is_restored`, `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_lost_issue_is_restored` | green (History 6) |
| A removal event that base has too does not remove an issue that was restored after it | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_revert_of_the_archive_restores_the_issue`, `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_restored_issue_is_not_dropped_by_an_old_removal` | green |
| It is kept if the other side has an edit that is in an event only, because it lost to a close in an earlier merge | `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_kept_with_an_edit_that_is_only_in_an_event` | green |
| It is kept if it has a comment that the removed version lacks, if the removed version is older, or if the side with the issue has the removal event too | `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_kept_with_a_comment_that_the_removed_version_lacks`, `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_kept_if_the_removed_version_is_older`, `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_kept_if_the_side_with_the_issue_has_the_removal_too` | green |
| A dependency or link between two removed issues keeps them if both are in base, and is dropped with them otherwise, as after a squash merge | `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_dependency_between_removed_issues` | green |
| A malformed value in an event or issue does not make the merge fail, and two versions of one event resolve by content | `tests/test_merge_removed_and_reopened.py::TestMalformedValues` | green |
| A malformed removal event removes nothing | `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_malformed_removal_events_are_ignored` | green |
| A reference that the removing side has too does not restore the issue | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_reference_that_the_archive_ignored_does_not_restore` | green |
| Fields that a newer dcat adds or renames in a rewrite are not a change, and fields this dcat does not know are | `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_fields_that_a_newer_dcat_adds_are_not_a_change`, `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_field_that_this_dcat_does_not_know_is_a_change` | green |
| A record with the namespace inside `id` is the same issue as one with a `namespace` field | `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_namespace_inside_the_id` | green |
| The `dcat_version` of a record is not a change | `tests/test_merge_removed_and_reopened.py::TestRemovedIssueRule::test_other_dcat_version_is_not_a_change` | green |
| Removal events are not part of an issue's history, and `dcat doctor` does not warn about them | `tests/test_merge_removed_and_reopened.py::TestRemovalEvents::test_history_and_doctor_do_not_mention_them` | green |

## Moved issues

| Claim | Test(s) | Status |
| --- | --- | --- |
| A namespace change on one side and an edit, close, comment, new child or new dependency on the other leave one issue under the new ID, with both changes | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_moved_issue_gets_the_change_from_the_other_branch`, `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_edit_before_the_move_is_kept` | green (History 7) |
| Several moves are followed to the last ID, and an ID that is in use again is not replaced | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_edit_before_the_move_is_kept`, `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_move_and_back` | green |
| A move that both sides have, as after a squash merge, is applied to base, so a change on one side is not lost | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_move_and_change_after_a_squash_merge` | green |
| If the sides moved an issue to different namespaces, both copies are kept | `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_moves_to_different_namespaces` | green |

## Dependencies and Links (three-way merge)

| Claim | Test(s) | Status |
| --- | --- | --- |
| A deletion on either side is kept when the other side did not change the record (deps) | `tests/test_merge_driver.py::TestMergeJSONL::test_dep_deleted_by_theirs_stays_deleted`, `tests/test_merge_driver.py::TestMergeJSONL::test_dep_deleted_by_ours_stays_deleted`, `tests/test_merge_driver.py::TestMergeJSONL::test_dep_deleted_by_both_stays_deleted` | green |
| A deletion on either side is kept when the other side did not change the record (links) | `tests/test_merge_driver.py::TestMergeJSONL::test_link_deleted_by_theirs_stays_deleted` | green |
| Add by one side, not in base, is kept (deps) | `tests/test_merge_driver.py::TestMergeJSONL::test_dep_added_by_ours_not_in_base_kept` | green |
| Add by one side, not in base, is kept (links) | `tests/test_merge_driver.py::TestMergeJSONL::test_link_added_by_theirs_not_in_base_kept` | green |
| A dependency or link in base that one side removed and added again is kept over a delete on the other side; a rewritten record with the same `created_at` is not | `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_a_record_added_again_is_kept_over_a_delete`, `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_the_same_time_in_another_form_is_not_a_new_record` | green |
| An issue that is not in base is kept when the other side does not have it | `tests/test_merge_properties.py::TestReAddIsKeptOverDelete::test_readded_issue_is_kept_over_stale_delete` | green |
| Explicit `op=remove` records are honored (deps) | `tests/test_merge_driver.py::TestMergeJSONL::test_dep_with_remove_record_in_theirs` | green |
| Two records with the same identity on both sides are merged into one record | `tests/test_merge_driver.py::TestMergeJSONL::test_deps_union`, `tests/test_merge_driver.py::TestMergeJSONL::test_deps_deduplicated` | green |
| The record that is kept is picked by canonical content, so concurrent adds differing only in `created_at`/`created_by` resolve the same way in both merge directions | `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_dep_added_on_both_sides_keeps_the_same_record_either_way`, `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_link_added_on_both_sides_keeps_the_same_record_either_way` | green (History 5) |
| Convergent across argument order (deps and links), compared as ordered file content rather than as a set | `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_deps_converge_across_argument_order`, `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_links_converge_across_argument_order`, `tests/test_merge_properties.py::TestMergeConvergence::test_dependency_convergence`, `tests/test_merge_properties.py::TestMergeConvergence::test_link_convergence` | green (History 5) |
| Output order is the sorted identity tuple, so the same inputs give byte-identical output from any process | `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_dep_output_order_is_stable_across_processes`, `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_dep_output_order_matches_sorted_identity_tuples` | green (History 5) |
| Sorting and the content tie-break leave the deletion rule and the unknown-record-type passthrough alone | `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_deletion_is_kept_over_no_change_both_directions`, `tests/test_merge_driver.py::TestDependencyLinkConvergence::test_unknown_records_still_survive_a_dep_merge` | green |

## Events (union, deduplicated)

| Claim | Test(s) | Status |
| --- | --- | --- |
| Two events with the same identity tuple collapse to one | `tests/test_merge_driver.py::TestMergeJSONL::test_events_deduplicated`, `tests/test_merge_driver.py::TestEventDedupKey::test_identical_events_still_deduped` | green |
| Same timestamp + different changes are both kept | `tests/test_merge_driver.py::TestEventDedupKey::test_same_timestamp_different_changes_kept` | green |
| Grow-only for every issue that is kept; the events of a removed issue are dropped with it | `tests/test_merge_driver.py::TestMergeJSONL::test_events_union`, `tests/test_merge_removed_and_reopened.py::TestRealMerge::test_archived_issue_stays_out` | green |
| Idempotent on the event log | `tests/test_merge_properties.py::TestMergeIdempotency::test_event_idempotency` | green |

## Unknown record types (union, deduplicated by exact content)

| Claim | Test(s) | Status |
| --- | --- | --- |
| A record whose `record_type` this dcat does not recognise is kept by the merge, from either side | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_record_from_theirs_survives`, `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_record_from_ours_survives`, `tests/test_merge_edge_cases.py::TestMergeEdgeCases::test_unknown_record_types_preserved` | green (History 3) |
| The same unknown record on both sides is written once | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_record_on_both_sides_appears_once` | green |
| Idempotent: a set containing an unknown record merged with itself is unchanged | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_record_idempotent` | green |
| Convergent across argument order with unknown records on both sides | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_records_converge_across_argument_order` | green |
| Never deleted: base is not consulted, so "in base, absent from one side" is not a deletion | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_record_absent_from_one_side_is_not_deleted` | green |
| Output position: after the events, so the known record types keep compaction order | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_records_sort_last_after_events` | green |
| The four known record types merge identically whether or not an unknown record is present | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_records_do_not_perturb_known_kinds` | green |
| End-to-end: the record is still in the file both callers overwrite | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_record_survives_the_merge_driver_command`, `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_record_survives_a_real_git_merge` | green |
| End-to-end: it also survives the *next local write* after the merge — the guarantee is only worth as much as the storage layer's half of it (`JSONLStorage._preserved`, `compact_snapshot(preserved=…)`) | `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_record_survives_merge_then_local_write`, `tests/test_storage.py::TestPreservedUnknownRecords` | green (History 3) |
| End-to-end through the *other* caller: `dcat git rebase` writes the merged list over the file too, so that list has to contain the record as well | `tests/test_git_rebase.py::TestGitRebaseThreeWayBase::test_unknown_record_kinds_survive_the_resolve` | green |
| The `proposal` records of an `inbox.jsonl` from dcat 0.14 or older merge by this rule, without the unknown-record-type warning: two versions of one proposal are both kept | `tests/test_merge_driver.py::TestLeftoverInbox::test_diverged_proposals_are_all_kept_without_a_warning`, `tests/test_git_rebase.py::TestGitRebase::test_resolves_inbox_conflicts` | green |

## `dcat git rebase` (the second caller of `merge_jsonl`)

The command overwrites each conflicted file with `merge_jsonl`'s output, so the rows above are only
true end-to-end if it passes the merger the same inputs git would. What it can and cannot recover is
a claim in its own right.

| Claim | Test(s) | Status |
| --- | --- | --- |
| The common ancestor is recovered from index stage 1, so a dependency deletion survives a rebase under git's *default* `merge.conflictStyle` (which writes no `\|\|\|\|\|\|\|` section) | `tests/test_git_rebase.py::TestGitRebaseThreeWayBase::test_dependency_removal_survives_a_real_rebase` | green (History 4) |
| Ours and theirs are read from index stages 2 and 3, so the result is that of the merge driver in every `merge.conflictStyle`, also where git applied a change outside the markers | `tests/test_git_rebase.py::TestGitRebaseThreeWayBase::test_same_result_as_the_merge_driver` | green (History 7) |
| A record written to the file while it was in conflict is kept | `tests/test_git_rebase.py::TestGitRebaseThreeWayBase::test_write_during_the_conflict_is_kept` | green |
| With no ancestor reachable at all, the resolve is a union and says so per file instead of reporting a clean three-way merge | `tests/test_git_rebase.py::TestGitRebaseThreeWayBase::test_warns_when_no_base_is_reachable` | green |
| A resolve that combines two valid parent changes into a parent cycle keeps both, exits 0, and prints the cycle for each file with the `dcat update <id> --parent ""` that breaks it; a cycle that was already on one side is not printed | `tests/test_git_rebase.py::TestGitRebaseThreeWayBase::test_names_a_parent_cycle_the_resolve_produced`, `tests/test_git_rebase.py::TestGitRebaseThreeWayBase::test_does_not_name_a_parent_cycle_one_side_already_had` | green |
| A `\|\|\|\|\|\|\|` section is still read when git writes one (`diff3`/`zdiff3`) | `tests/test_git_rebase.py::TestParseConflictedJsonl::test_diff3_conflict` | partial (unit-level: the parser is exercised directly, not through a repo configured with `merge.conflictStyle=diff3`) |
| The read-merge-rewrite runs under the store's advisory lock, so a concurrent `dcat` write is not overwritten | `tests/test_git_rebase.py::TestGitRebaseSafety::test_waits_for_the_store_lock` | green |
| The sides are read in file order, and base includes the shared lines when there is a base section | `tests/test_merge_removed_and_reopened.py::TestConflictedFileOrder::test_lines_are_in_file_order_and_shared_lines_are_in_base` | green |
| Longer markers inside the base section, which git writes when the base is a merge with conflicts, do not end the section | `tests/test_merge_removed_and_reopened.py::TestConflictedFileOrder::test_markers_inside_the_base_section` | green |
| A file that vanishes mid-scan is skipped without output and without changing the exit code: it is a compaction tempfile the user cannot act on, and what was already resolved stays staged (dogcat-3qw3) | `tests/test_git_rebase.py::TestGitRebaseSafety::test_vanished_file_is_skipped_and_prints_nothing` | green |
| The command never exits 0 while a file still contains conflict markers | `tests/test_git_rebase.py::TestGitRebaseSafety::test_unparseable_conflict_is_reported_not_skipped` | green |

## Cross-cutting invariants

| Claim | Test(s) | Status |
| --- | --- | --- |
| No data loss for additive edits (issues), unless the other side has a removal event for that version | `tests/test_merge_properties.py::TestNoDataLossForAdditive::test_additive_issue_preserved` | green |
| A deletion on one side is kept when the other side did not change the issue | `tests/test_merge_properties.py::TestDeletionIsKeptOverNoChange::test_deleted_issue_is_kept_over_no_change` | green |
| The last line for a key is used only among records in the base: concurrent dep/link adds and deletes resolve via the three-way comparison, not by timestamp | `tests/test_merge_driver.py::TestMergeJSONL::test_dep_deleted_by_theirs_stays_deleted`, `tests/test_merge_properties.py::TestReAddIsKeptOverDelete::test_readded_issue_is_kept_over_stale_delete` | partial (transitive — dep/link records have no timestamp tiebreak path) |
| Effectively a CRDT: every record type converges across argument order, so `merge(base, ours, theirs)` and `merge(base, theirs, ours)` agree | `tests/test_merge_properties.py::TestMergeConvergence::test_issue_convergence`, `tests/test_merge_properties.py::TestMergeConvergence::test_dependency_convergence`, `tests/test_merge_properties.py::TestMergeConvergence::test_link_convergence`, `tests/test_merge_driver.py::TestUnknownRecordKinds::test_unknown_records_converge_across_argument_order` | green (History 1, History 5) |
| One dict reachable as both ours and theirs merges the same as two equal-content copies, which is what makes the per-call `id(record)` tie-break cache sound | `tests/test_merge_driver.py::TestTieBreakMemo::test_aliased_records_merge_like_equal_copies`, `tests/test_merge_driver.py::TestTieBreakMemo::test_cached_key_matches_the_uncached_one` | green |
| Empty inputs handled cleanly | `tests/test_merge_driver.py::TestMergeJSONL::test_empty_inputs`, `tests/test_merge_edge_cases.py` | green |
| Mixed record types in one merge invocation | `tests/test_merge_driver.py::TestMergeJSONL::test_mixed_records`, `tests/test_merge_driver.py::TestMergeDriverIntegration::test_mixed_record_types_resolve` | green |

## Scope notes (limitations)

| Limitation | Test(s) | Status |
| --- | --- | --- |
| Whole-record LWW: same-issue edits to different fields drop the older writer | `tests/test_validate.py::TestDetectConcurrentEdits::test_detects_field_level_loss_different_fields` | partial (the detector reports the loss; the merge itself still drops the older writer's record) |
| Doctor `--post-merge` lists the issues that the merge dropped with the reason, those it kept although one side had removed them, and the dependencies and links lost with a removed issue | `tests/test_validate.py::TestDoctorPostMerge::test_post_merge_lists_removed_and_kept_issues` | green |
| Doctor `--post-merge` names the affected fields in CLI output | `tests/test_validate.py::TestDoctorPostMerge::test_post_merge_detects_edits` | green |
| An exact `updated_at` tie is decided by canonical serialization between the two sides, and by file position between two lines in one file, here as in `JSONLStorage._load` | `tests/test_merge_driver.py::TestMergeJSONL::test_equal_timestamps_converge_across_argument_order`, `tests/test_lazy_issues.py::TestLazyIssueMap::test_last_write_wins_replay` | partial (each rule is tested on its own) |
| A merge can create a parent cycle: two branches that each make a valid parent change (A under B, B under A) merge into one, and the merger keeps both changes rather than picking a side | `tests/test_merge_driver.py::TestParentCycleFromMerge::test_two_valid_branches_merge_into_a_cycle` | green |
| `dcat git merge-driver` logs each parent cycle the merge produced with the update that breaks it, still writes the merge and exits 0, and logs nothing when there is no cycle or when the cycle was already on one side | `tests/test_merge_driver.py::TestParentCycleFromMerge::test_merge_driver_warns_and_still_exits_zero`, `tests/test_merge_driver.py::TestParentCycleFromMerge::test_merge_driver_logs_no_warning_without_a_cycle`, `tests/test_merge_driver.py::TestParentCycleFromMerge::test_merge_driver_logs_no_warning_about_a_cycle_it_did_not_make`, `tests/test_merge_driver.py::TestParentCycleFromMerge::test_description_names_the_cycle_and_the_fix` | green |
| Only a cycle that was on neither side counts as made by the merge (`find_new_parent_cycles`): one that was already on a side is left to `dcat doctor`, a side's last record for an id decides its parent, and a cycle through the same issues in the opposite direction is a different cycle | `tests/test_merge_driver.py::TestParentCycleFromMerge::test_cycle_one_side_already_had_is_not_new`, `tests/test_merge_driver.py::TestParentCycleFromMerge::test_last_record_for_an_id_decides_a_sides_parent`, `tests/test_merge_driver.py::TestParentCycleFromMerge::test_same_issues_in_a_reversed_cycle_is_new` | green |
| The cycle check (`find_parent_cycles_in_records`) reads issue records only, treats a non-string or missing parent as no parent, and adds no second unknown-record-type warning, so it cannot fail a merge that succeeded or repeat its warnings | `tests/test_merge_driver.py::TestParentCycleFromMerge::test_no_cycle_in_an_ordinary_merge`, `tests/test_merge_driver.py::TestParentCycleFromMerge::test_only_issue_records_are_read`, `tests/test_merge_driver.py::TestParentCycleFromMerge::test_unknown_kind_is_not_warned_about_twice` | green |
| Octopus merges are not supported (git's strategy bypasses per-file drivers) | `tests/test_git_workflows.py::TestMultipleMerges::test_octopus_merge_aborts_use_sequential` | green |
| `.dogcats/archive/*.jsonl` gets the merge driver | `tests/test_git_commands.py::TestGitSetup::test_setup_covers_archive_subdirectory`, `tests/test_git_commands.py::TestArchiveFileMerging::test_conflicted_archive_file_merges_without_markers`, `tests/test_git_commands.py::TestArchiveFileMerging::test_rebase_resolves_an_archive_file` | green (History 2) |
| A `.gitattributes` that still contains the pre-widening narrow pattern is reported by `dcat git check`, and `dcat git setup` replaces it rather than appending a second entry | `tests/test_git_commands.py::TestGitCheck::test_check_flags_narrow_only_gitattributes`, `tests/test_git_commands.py::TestGitSetup::test_setup_replaces_narrow_entry_in_place`, `tests/test_git_commands.py::TestGitSetup::test_setup_collapses_an_already_duplicated_entry` | green (History 2) |

## End-to-end git workflow coverage

| Scenario | Test(s) | Status |
| --- | --- | --- |
| Standard 3-way merge via the driver | `tests/test_merge_driver.py::TestMergeDriverIntegration::test_non_overlapping_adds_resolve`, `tests/test_merge_driver.py::TestMergeDriverIntegration::test_same_issue_edits_resolve` | green |
| Sequential merge of three branches | `tests/test_git_workflows.py::TestMultipleMerges::test_sequential_merges_three_branches` | green |
| Cherry-pick of an issue-creating commit | `tests/test_git_workflows.py::TestCherryPick::test_cherry_pick_single_issue_create` | green |
| Squash merge with multiple edits | `tests/test_git_workflows.py::TestSquashMerge::test_squash_merge_multiple_edits` | green |
| Revert of a merge commit (`git revert -m 1`) | `tests/test_git_workflows.py::TestRevertMerge::test_revert_merge_creates_revert_commit`, `tests/test_git_workflows.py::TestRevertMerge::test_revert_then_remerge_with_new_commits`, `tests/test_git_workflows.py::TestRevertMerge::test_revert_fast_forward_merge` | green |
| Pull/rebase variants | `tests/test_pull_variants.py` | green |
| Force-push + collaborator pull-rebase recovery | `tests/test_git_force_push.py` | green |
| GitHub server-side merge strategies (squash, rebase, merge commit) | `tests/test_git_server_merge_strategies.py` | green |
| Multi-developer simulation | `tests/test_multidev_workflows.py` | green |
| Manual conflict resolution + doctor detection | `tests/test_manual_conflict_recovery.py` | green |
| Edge cases: unrelated histories, empty files, only-shared records | `tests/test_merge_edge_cases.py` | green |
| Long-divergence and scale stress | `tests/test_merge_scale.py` | green |
| Concurrent compaction race | `tests/test_compaction_merge.py` | green |
| Shallow / sparse / partial clones | `tests/test_git_clones.py` | green |
| Fresh clone without merge driver: `dcat git check` names fix | `tests/test_git_clones.py::TestFreshCloneWithoutMergeDriver` | green |
| `git stash` / `pop` / `apply` with pending .dogcats changes | `tests/test_git_stash.py` | green |
| `git bisect`: detached HEAD and rapid checkouts | `tests/test_git_bisect.py` | green |
| Linked worktree scenarios | `tests/test_git_worktrees.py::TestLinkedWorktrees::test_worktree_main_and_branch_share_dogcats`, `tests/test_git_worktrees.py::TestLinkedWorktrees::test_worktree_detached_head` | green |

## History

Rows that shipped broken, kept because the failure mode explains why the
current rule is shaped the way it is.

1. **Convergence across argument order** was false until dogcat-1xgi. The
   `new_ts >= old_ts` tie-break resolved an equal-timestamp tie by arrival
   order, so two collaborators merging the same pair of branches in opposite
   directions got different content. Ties now break on a canonical
   serialization. The property test was vacuous here as well: its generator
   varied only `id` and `updated_at`, so a collision produced byte-identical
   records. It now varies `title`, and fails against the old rule.
2. **Archive files** merged with git's default text driver until dogcat-1xgi.
   The gitattributes pattern was `.dogcats/*.jsonl`, and a glob without `**`
   does not cross a directory separator. Widened to `.dogcats/**/*.jsonl`,
   with `dcat git rebase` switched to `rglob` to match. Neither half had an
   end-to-end test until dogcat-5tc1, and the upgrade path was broken in two
   more ways in between: `dcat git check` tested for the bare substring
   `merge=dcat-jsonl`, so a checkout still on the narrow pattern passed green
   (dogcat-3lnu), and `dcat git setup` guarded on the *new* string, so it
   appended a second entry instead of replacing the old one (dogcat-12v8).
   The check now asks `git check-attr merge` about an archive path, which
   tests the effect rather than the spelling.
3. **Unknown record types were erased, not preserved,** until dogcat-68ij.
   `merge_jsonl` assembled its result from the five known record types only, and both
   callers overwrite the target file with that result — so merging a branch
   written by a newer dcat deleted every record of the new record type, with no
   warning and no conflict. Unknown records now pass through verbatim. Fixing
   the merger alone was not enough and shipped as one change with the storage
   half: `JSONLStorage._load` passed the same records to the issue parser, which raised on the
   missing `title`, so they were added to `_bad_lines`, `_needs_compaction` was set, and the next
   `_append` rewrote the file without them. A merge-driver claim in this table is therefore only
   true as far as `_persistence.compact_snapshot` re-emits `_preserved`.
4. **`dcat git rebase` reverted dependency and link deletions** until
   dogcat-5cvm. It could only populate `base_records` from a `|||||||`
   section, which git writes under `merge.conflictStyle=diff3`/`zdiff3` and
   not under the default `merge`. On a default configuration the base was empty, `_merge_three_way`
   treated every record as "added by one side", and a dependency removed with `dcat dep X remove
   --depends-on Y` on the rebased branch was restored with no warning. The base now comes from index
   stage 1, which git populates for every conflicted path; the command falls back to a union *plus a
   per-file warning* only where no stage 1 exists.
5. **Dependencies and links were the one record type that did not converge** until
   dogcat-4ol3, and the "Convergent across argument order" row above was green
   through all of it because only issues were ever checked. Two defects: `_merge_three_way` iterated
   `set(base) | set(ours) | set(theirs)`, and Python randomizes string hashing per process, so the
   same merge wrote the same records in a different order on every run — semantically identical
   stores whose merge commits differed byte-for-byte. And a key present on both sides resolved to
   `theirs`, so when two branches both ran `dcat dep A add --depends-on B`, the merge direction
   decided whose `created_at`/`created_by` was kept — the same class of bug dogcat-1xgi fixed for
   issues via `_tie_break_key`, which was never applied to deps and links. The union is now sorted
   and both-sides conflicts resolve on canonical content. The new property tests compare the
   dep/link block as an ordered list, not as a set: a set comparison passes against the unsorted
   union and detects only half the bug.

6. **Archived issues came back and reopened issues were closed again** until dogcat-2z7e and
   dogcat-4pcs. Issues were merged without base. An issue that `dcat archive` had removed on one
   branch read as "added by the other", so merging any older branch restored it, as open if it was
   closed after the branch was created. A closed record always outranked an open one, so a reopen
   was lost in every merge with a branch that had the close. The merger also read every line of a
   side, so an old close outranked a later reopen in the same file. A first version of the fix
   inferred the removal from missing events. It never shipped: a conflict committed with one side
   only leaves the same file as an archive, so it dropped open issues without a message. Hence the
   removal event.

7. **`dcat git rebase` lost records, and a moved issue came back under its old ID,** until
   dogcat-64ar and dogcat-5mob. The command read the sides from the conflict markers, but git applies
   a change that one side made outside them. And a namespace change read as a removal of one issue
   and a new one, so an edit on the other branch kept the old ID too.

## Maintaining this doc

When you edit the module docstring in `src/dogcat/merge_driver.py`, or add a
merge-driver test, do all three in the same change:

1. Add or update the row naming the claim and the test node ids that exercise it.
   A new test for an existing claim belongs in that claim's Test(s) cell — the
   matrix maps claims *and* their tests.
2. If a row would be **gap**, ask the user whether to file an issue (AGENTS.md
   requires that confirmation before any `dcat create`), then put the id in the
   Status column. A **gap** row with no id reads as coverage that does not exist.
3. Run every node id you touched and confirm it passes:
   `uv run pytest "<node id>"`. Node ids here must be class-qualified, because
   nearly every test is a method on a `Test*` class and a bare
   `file.py::test_name` fails to collect. Paste the ids into
   `uv run pytest --collect-only -q` to confirm they resolve.

Mark a row **green** because you ran the test, not because the named test exists.

If the docstring and the tests disagree, the docstring states intent and the
tests record behavior. Report both readings to the user and ask which to change
before editing either: the mismatch is a merge-algebra bug when the tests are
wrong and a stale promise when the docstring is, and the two fixes are not
interchangeable.
