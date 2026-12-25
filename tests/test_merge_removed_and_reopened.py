"""Merges where one branch removed an issue or reopened it.

The ``TestRealMerge`` tests run ``dcat`` commands on two branches and a real
``git merge`` with the merge driver, most of them in both directions.
``TestConflictedFileOrder`` parses conflict markers, and ``TestRemovalEvents`` runs
commands without a merge. The other tests call ``merge_jsonl`` with records, for the
cases that commands do not easily produce.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import meteorjson as orjson
import pytest
from typer.testing import CliRunner

from dogcat.cli import app
from dogcat.constants import MERGE_DRIVER_CMD
from dogcat.event_log import build_removal_record, is_removal_record
from dogcat.merge_driver import merge_jsonl, parse_conflicted_jsonl
from dogcat.models import Issue, Status, dict_to_issue, issue_to_dict

if TYPE_CHECKING:
    from collections.abc import Iterator

    from conftest import GitRepo

Record = dict[str, Any]


def _dcat(repo: GitRepo, *args: str) -> None:
    result = CliRunner().invoke(app, [*args, "--dogcats-dir", str(repo.dogcats_dir)])
    assert result.exit_code == 0, result.output


@pytest.fixture
def repo(git_repo: GitRepo) -> GitRepo:
    """Return a repo with the driver, open issues t-a and t-b, and closed t-done."""
    git_repo.git("config", "merge.dcat-jsonl.driver", MERGE_DRIVER_CMD)
    attributes = ".dogcats/**/*.jsonl merge=dcat-jsonl\n"
    (git_repo.path / ".gitattributes").write_text(attributes)
    storage = git_repo.storage()
    for issue_id in ("a", "b", "done"):
        storage.create(Issue(id=issue_id, namespace="t", title=issue_id))
    storage.close("t-done")
    git_repo.commit_all("Seed")
    return git_repo


def _diverge(repo: GitRepo, main: list[list[str]], feature: list[list[str]]) -> None:
    """Run commands on ``feature`` and on ``main``, both starting from the seed.

    Each branch also gets an issue of its own, so that no merge is a fast-forward.
    """
    repo.create_branch("feature")
    for args in [["create", "On feature", "--namespace", "t"], *feature]:
        _dcat(repo, *args)
    repo.commit_all("Feature")
    repo.switch_branch("main")
    for args in [*main, ["create", "On main", "--namespace", "t"]]:
        _dcat(repo, *args)
    repo.commit_all("Main")


def _merge(repo: GitRepo, into: str) -> dict[str, Issue]:
    repo.switch_branch(into)
    result = repo.merge("feature" if into == "main" else "main")
    assert result.returncode == 0, result.stdout + result.stderr
    issues = {issue.full_id: issue for issue in repo.storage().list()}
    assert {"On feature", "On main"} <= {issue.title for issue in issues.values()}
    return issues


def _merges(repo: GitRepo) -> Iterator[dict[str, Issue]]:
    """Merge feature into main, and then main into feature as if that was the first."""
    for into in ("main", "feature"):
        yield _merge(repo, into)
        repo.git("reset", "-q", "--hard", "HEAD~1")


def _event_ids(repo: GitRepo) -> set[str]:
    records = [orjson.loads(line) for line in repo.read_jsonl_lines()]
    return {
        r["issue_id"]
        for r in records
        if r.get("record_type") == "event" and not is_removal_record(r)
    }


class TestRealMerge:
    """Commands on two branches, then ``git merge``."""

    def test_archived_issue_stays_out(self, repo: GitRepo) -> None:
        """The archived issue and its events are not restored."""
        _diverge(repo, main=[["archive", "--yes"]], feature=[])

        for issues in _merges(repo):
            assert "t-done" not in issues
            assert "t-done" not in _event_ids(repo)

    def test_closed_and_archived_after_the_branch(self, repo: GitRepo) -> None:
        """An issue that was open when the branch was created does not come back."""
        _diverge(repo, main=[["close", "t-a"], ["archive", "--yes"]], feature=[])

        for issues in _merges(repo):
            assert "t-a" not in issues
            assert "t-b" in issues

    @pytest.mark.parametrize(
        "change",
        [
            ["reopen", "t-done"],
            ["update", "t-done", "--title", "Edited"],
            ["comment", "t-done", "add", "--text", "New"],
            ["update", "t-a", "--parent", "t-done"],
            ["update", "t-a", "--depends-on", "t-done"],
            ["link", "t-a", "add", "--related", "t-done"],
        ],
        ids=" ".join,
    )
    def test_archived_issue_in_use_is_kept(
        self, repo: GitRepo, change: list[str]
    ) -> None:
        """An issue the other branch changed or referred to is kept."""
        _diverge(repo, main=[["archive", "--yes"]], feature=[change])

        for issues in _merges(repo):
            assert "t-done" in issues
            assert "t-done" in _event_ids(repo)

    def test_reference_that_the_archive_ignored_does_not_restore(
        self, repo: GitRepo
    ) -> None:
        """``dcat archive`` archives an issue that an open duplicate refers to."""
        _dcat(repo, "update", "t-a", "--duplicate-of", "t-done")
        repo.commit_all("Duplicate")
        _diverge(repo, main=[["archive", "--yes"]], feature=[])

        for issues in _merges(repo):
            assert "t-done" not in issues

    def test_pruned_issue_stays_out(self, repo: GitRepo) -> None:
        """A deleted and pruned issue is not restored."""
        _diverge(repo, main=[["delete", "t-a"], ["prune"]], feature=[])

        for issues in _merges(repo):
            assert "t-a" not in issues

    def test_old_id_does_not_come_back(self, repo: GitRepo) -> None:
        """A namespace change on one branch leaves one issue."""
        _diverge(repo, main=[["update", "t-a", "--namespace", "new"]], feature=[])

        for issues in _merges(repo):
            assert "new-a" in issues
            assert "t-a" not in issues

    def test_issue_lost_in_a_merge_without_the_driver_is_restored(
        self, repo: GitRepo
    ) -> None:
        """A conflict committed with one side only is not a removal."""
        _diverge(repo, main=[], feature=[])
        repo.git("merge", "-s", "ours", "feature")
        repo.switch_branch("feature")
        _dcat(repo, "create", "Later", "--namespace", "t")
        repo.commit_all("Later")

        assert "Later" in {issue.title for issue in _merge(repo, "main").values()}

    def test_archive_after_a_squash_merge(self, repo: GitRepo) -> None:
        """An issue that base does not have stays archived."""
        _diverge(repo, main=[], feature=[["close", "t-a"]])
        repo.git("merge", "--squash", "feature")
        repo.commit_all("Squash feature")
        _dcat(repo, "archive", "--yes")
        repo.commit_all("Archive")
        repo.switch_branch("feature")
        result = repo.merge("main")

        assert result.returncode == 0, result.stdout
        assert repo.storage().get("t-a") is None

    def test_revert_of_the_archive_restores_the_issue(self, repo: GitRepo) -> None:
        """The issue is live again, also after a merge with an older branch."""
        _diverge(repo, main=[["archive", "--yes"]], feature=[])
        repo.git("revert", "--no-edit", "HEAD")
        _dcat(repo, "create", "On main", "--namespace", "t")
        repo.commit_all("After the revert")

        assert "t-done" in _merge(repo, "main")

    @pytest.mark.parametrize(
        ("change", "field", "value"),
        [
            (["update", "t-a", "--title", "Edited"], "title", "Edited"),
            (["close", "t-a"], "status", Status.CLOSED),
            (["comment", "t-a", "add", "--text", "New"], "title", "a"),
            (["update", "t-b", "--parent", "t-a"], "title", "a"),
            (["update", "t-b", "--depends-on", "t-a"], "title", "a"),
            (["update", "t-a", "--parent", "t-b"], "parent", "t-b"),
        ],
        ids=["edit", "close", "comment", "child", "dependent", "parent"],
    )
    def test_moved_issue_gets_the_change_from_the_other_branch(
        self, repo: GitRepo, change: list[str], field: str, value: Any
    ) -> None:
        """A namespace change and another change leave one issue with both."""
        _diverge(repo, main=[["update", "t-a", "--namespace", "new"]], feature=[change])

        for issues in _merges(repo):
            assert "t-a" not in issues
            assert getattr(issues["new-a"], field) == value
            assert len(issues["new-a"].comments) == (change[0] == "comment")
            assert issues["t-b"].parent in (None, "new-a")
            assert (issues["t-b"].parent is not None) == (
                change[1:3] == ["t-b", "--parent"]
            )
            ends = [d.depends_on_id for d in repo.storage().all_dependencies]
            assert ends == (["new-a"] if "--depends-on" in change else [])

    def test_edit_before_the_move_is_kept(self, repo: GitRepo) -> None:
        """The later ``updated_at`` of the move does not replace an older edit."""
        _diverge(
            repo,
            feature=[["update", "t-a", "--title", "Edited"]],
            main=[
                ["update", "t-a", "--namespace", "x"],
                ["update", "x-a", "--namespace", "new"],
            ],
        )

        for issues in _merges(repo):
            assert issues["new-a"].title == "Edited"
            assert issues.keys().isdisjoint({"t-a", "x-a"})

    def test_move_and_change_after_a_squash_merge(self, repo: GitRepo) -> None:
        """Both branches have the move, and base has the old ID."""
        _diverge(
            repo,
            main=[["update", "t-a", "--status", "in_progress"]],
            feature=[["update", "t-a", "--namespace", "new"]],
        )
        repo.git("merge", "--squash", "feature", check=False)
        repo.commit_all("Squash feature")

        assert _merge(repo, "feature")["new-a"].status == Status.IN_PROGRESS
        repo.git("reset", "-q", "--hard", "HEAD~1")
        assert _merge(repo, "main")["new-a"].status == Status.IN_PROGRESS

    def test_move_and_back(self, repo: GitRepo) -> None:
        """An ID that is in use again is not replaced."""
        _diverge(
            repo,
            feature=[["update", "t-a", "--title", "Edited"]],
            main=[
                ["update", "t-a", "--namespace", "x"],
                ["update", "x-a", "--namespace", "t"],
            ],
        )

        for issues in _merges(repo):
            assert issues["t-a"].title == "Edited"
            assert "x-a" not in issues

    def test_moves_to_different_namespaces(self, repo: GitRepo) -> None:
        """Both copies are kept, because neither branch is more right."""
        _diverge(
            repo,
            main=[["update", "t-a", "--namespace", "x"]],
            feature=[["update", "t-a", "--namespace", "y"]],
        )

        for issues in _merges(repo):
            assert {"x-a", "y-a"} <= issues.keys()
            assert "t-a" not in issues

    def test_reopened_issue_stays_open(self, repo: GitRepo) -> None:
        """A reopen on one branch is kept."""
        _diverge(repo, main=[], feature=[["reopen", "t-done"]])

        for issues in _merges(repo):
            issue = issues["t-done"]
            assert issue.status == Status.OPEN
            assert issue.closed_at is None

    def test_comment_on_the_closed_issue_is_kept_with_a_reopen(
        self, repo: GitRepo
    ) -> None:
        """A reopen on one branch does not drop a comment from the other."""
        _diverge(
            repo,
            main=[["comment", "t-done", "add", "--text", "Still broken"]],
            feature=[["reopen", "t-done"]],
        )

        for issues in _merges(repo):
            issue = issues["t-done"]
            assert issue.status == Status.OPEN
            assert [c.text for c in issue.comments] == ["Still broken"]

    def test_comments_from_both_branches_are_kept(self, repo: GitRepo) -> None:
        """Both branches add comment c1, and the later one gets a new number."""
        _diverge(
            repo,
            feature=[["comment", "t-a", "add", "--text", "First"]],
            main=[["comment", "t-a", "add", "--text", "Second"]],
        )

        for issues in _merges(repo):
            comments = issues["t-a"].comments
            assert [(c.id, c.text) for c in comments] == [
                ("t-a-c1", "First"),
                ("t-a-c2", "Second"),
            ]

    def test_move_to_draft_is_kept(self, repo: GitRepo) -> None:
        """A change is kept when the other branch did not touch the issue."""
        _diverge(repo, main=[], feature=[["update", "t-a", "--status", "draft"]])

        for issues in _merges(repo):
            assert issues["t-a"].status == Status.DRAFT

    def test_later_comment_does_not_undo_a_status(self, repo: GitRepo) -> None:
        """A comment on one branch and a status change on the other are both kept."""
        _diverge(
            repo,
            feature=[["update", "t-a", "--status", "in_progress"]],
            main=[["comment", "t-a", "add", "--text", "Later"]],
        )

        for issues in _merges(repo):
            issue = issues["t-a"]
            assert issue.status == Status.IN_PROGRESS
            assert [c.text for c in issue.comments] == ["Later"]

    def test_reopen_after_a_squash_merge_is_kept(self, repo: GitRepo) -> None:
        """The base is older than the close, so the events have to show the order."""
        _diverge(repo, main=[], feature=[["close", "t-a"]])
        repo.git("merge", "--squash", "feature")
        repo.commit_all("Squash feature")
        _dcat(repo, "reopen", "t-a")
        repo.commit_all("Reopen")

        assert _merge(repo, "feature")["t-a"].status == Status.OPEN
        assert _merge(repo, "main")["t-a"].status == Status.OPEN

    def test_close_is_kept_over_a_later_edit(self, repo: GitRepo) -> None:
        """A close still counts more than an edit to the open issue."""
        _diverge(
            repo,
            feature=[["close", "t-a"]],
            main=[["update", "t-a", "--title", "Edited later"]],
        )

        for issues in _merges(repo):
            assert issues["t-a"].status == Status.CLOSED


def _issue(status: str = "open", day: int = 1, **fields: Any) -> Record:
    return {
        "record_type": "issue",
        "namespace": "t",
        "id": "x",
        "title": "X",
        "status": status,
        "updated_at": f"2026-01-{day:02}T00:00:00+00:00",
        **fields,
    }


def _closed(day: int, **fields: Any) -> Record:
    return _issue("closed", day, closed_at=f"2026-01-{day:02}T00:00:00Z", **fields)


def _event(issue_id: str = "t-x", day: int = 1) -> Record:
    return {
        "record_type": "event",
        "event_type": "created",
        "issue_id": issue_id,
        "timestamp": f"2026-01-{day:02}T00:00:00+00:00",
    }


def _merged(base: list[Record], ours: list[Record], theirs: list[Record]) -> Any:
    """Merge in both directions, check that they agree, and return issues by id."""
    forward = merge_jsonl(base, ours, theirs)
    backward = merge_jsonl(base, theirs, ours)
    assert sorted(map(orjson.dumps, forward)) == sorted(map(orjson.dumps, backward))
    return {
        f"{r['namespace']}-{r['id']}": r for r in forward if r["record_type"] == "issue"
    }


def _removal(
    issue_id: str = "t-x", version: int = 9, comments: tuple[int, ...] = ()
) -> Record:
    """Return a removal event, for the version that was updated on day ``version``."""
    updated_at = datetime(2026, 1, version, tzinfo=UTC)
    times = [datetime(2026, 1, day, tzinfo=UTC) for day in comments]
    return build_removal_record(issue_id, updated_at, times, "archived")


class TestRemovedIssueRule:
    """An issue is dropped only when every condition is true."""

    def test_dropped_with_a_removal_event(self) -> None:
        """The plain archive case."""
        base = [_issue(), _event()]
        assert _merged(base, [_removal()], base) == {}

    def test_other_dcat_version_is_not_a_change(self) -> None:
        """A record rewritten by another dcat version still counts as unchanged."""
        base = [_issue(dcat_version="1", day=5), _event()]
        theirs = [_issue(dcat_version="2", day=5), _event()]
        assert _merged(base, [_removal()], theirs) == {}

    def test_fields_that_a_newer_dcat_adds_are_not_a_change(self) -> None:
        """The other side was rewritten, and nobody changed the issue."""
        dates = {"created_at": "2026-01-01T00:00:00+00:00"}
        old = _closed(5, close_reason="Done", **dates)
        rewritten = issue_to_dict(dict_to_issue(old))
        assert rewritten.keys() != old.keys()
        assert _merged([old], [_removal()], [rewritten]) == {}

    def test_field_that_this_dcat_does_not_know_is_a_change(self) -> None:
        """A newer dcat changed the issue in a way this one cannot read."""
        dates = {"created_at": "2026-01-01T00:00:00+00:00"}
        old, new = _closed(5, **dates), _closed(5, **dates, sprint="7")
        assert "t-x" in _merged([old], [_removal()], [new])

    def test_namespace_inside_the_id(self) -> None:
        """An old record and a new one for the same issue are one issue."""
        old = {k: v for k, v in _issue(id="t-x").items() if k != "namespace"}
        result = merge_jsonl([old], [old], [_issue(day=2, title="Edited")])
        assert [r["title"] for r in result] == ["Edited"]

    @pytest.mark.parametrize("ours", [[], [_event()]], ids=["all lost", "line lost"])
    def test_lost_issue_is_restored(self, ours: list[Record]) -> None:
        """Without a removal event, a missing issue was lost."""
        base = [_issue(), _event()]
        assert "t-x" in _merged(base, ours, base)

    def test_restored_issue_is_not_dropped_by_an_old_removal(self) -> None:
        """A removal event that base has too is older than the issue in base."""
        base = [_issue(), _event(), _removal()]
        assert "t-x" in _merged(base, [base[-1]], base)

    def test_same_version_is_dropped_without_a_base(self) -> None:
        """The removal event names the version, as after a squash merge."""
        assert _merged([], [_removal(version=1)], [_issue(day=1), _event()]) == {}

    def test_other_version_is_kept_without_a_base(self) -> None:
        """An issue that is newer than the removed version is kept."""
        assert "t-x" in _merged([], [_removal(version=1)], [_issue(day=2), _event()])

    def test_kept_with_a_comment_that_the_removed_version_lacks(self) -> None:
        """An earlier merge added the comment without changing ``updated_at``."""
        comment = {"id": "t-x-c1", "author": "a", "text": "New"}
        comment["created_at"] = "2026-01-04T00:00:00+00:00"
        base, theirs = [_closed(5)], [_closed(5, comments=[comment])]
        for other_comments in ((), (3,)):
            removal = _removal(version=5, comments=other_comments)
            assert "t-x" in _merged(base, [removal], theirs)
            assert "t-x" in _merged(theirs, [_removal(comments=other_comments)], theirs)
        assert _merged(base, [_removal(version=5, comments=(3, 4))], theirs) == {}

    def test_kept_if_the_removed_version_is_older(self) -> None:
        """The removal was made before the change that base has."""
        base = [_issue(day=5), _event()]
        assert "t-x" in _merged(base, [_removal(version=3)], base)

    def test_kept_if_the_side_with_the_issue_has_the_removal_too(self) -> None:
        """The issue was put back after it was removed."""
        base, removal = [_issue(), _event()], _removal()
        assert "t-x" in _merged(base, [removal], [*base, removal])

    def test_malformed_removal_events_are_ignored(self) -> None:
        """An event without a readable version removes nothing."""
        base = [_issue(), _event()]
        for old in (None, "", "yesterday", 5):
            changes: Record = {"removed": {"old": old}, "comments": {"old": []}}
            assert "t-x" in _merged(base, [{**_removal(), "changes": changes}], base)

    def test_kept_with_an_edit_that_is_only_in_an_event(self) -> None:
        """An earlier merge kept a close instead; the edit is only in an event."""
        base = [_closed(5), _event()]
        change = {"description": {"old": None, "new": "Important"}}
        edit = {**_event(day=3), "changes": change}
        removal = _removal(version=5)
        assert "t-x" in _merged(base, [removal], [*base, edit])

        backfilled = {
            **edit,
            "changes": {"description": {"old": None, "new": "changed"}},
        }
        assert _merged(base, [removal], [*base, backfilled]) == {}

        has_edit = _closed(5, description="Important")
        assert _merged([], [removal], [has_edit, _event(), edit]) == {}

    def test_parents_of_a_kept_issue_are_kept(self) -> None:
        """An edited child keeps its parent, which keeps its own parent."""
        top = _issue(id="top")
        middle = _issue(id="middle", parent="t-top")
        child = _issue(id="child", parent="t-middle")
        edited = _issue(id="child", parent="t-middle", title="Edited", day=2)
        removals = [_removal("t-top"), _removal("t-middle"), _removal("t-child")]

        merged = _merged([top, middle, child], removals, [top, middle, edited])

        assert set(merged) == {"t-top", "t-middle", "t-child"}

    @pytest.mark.parametrize("in_base", [False, True])
    def test_dependency_between_removed_issues(self, in_base: bool) -> None:
        """It keeps them only if it is new, not if base lacks the issues too."""
        issues = [_issue(id="a"), _issue(id="b")]
        dependency = {
            "record_type": "dependency",
            "issue_id": "t-a",
            "depends_on_id": "t-b",
            "type": "blocks",
        }
        removals = [_removal("t-a", version=1), _removal("t-b", version=1)]
        base = issues if in_base else []

        result = merge_jsonl(base, removals, [*issues, dependency])

        kept = [r["record_type"] for r in result if r["record_type"] != "event"]
        assert kept == (["issue", "issue", "dependency"] if in_base else [])

    def test_unchanged_family_is_dropped(self) -> None:
        """References between removed issues do not keep them."""
        base = [_issue(id="top"), _issue(id="child", parent="t-top")]
        assert _merged(base, [_removal("t-top"), _removal("t-child")], base) == {}


def _change(old: str, new: str, day: int) -> Record:
    """Return the event of a status change."""
    return {**_event(day=day), "changes": {"status": {"old": old, "new": new}}}


class TestReopenRule:
    """A reopen of the close in base is kept, and other pairs go by status rank."""

    def test_reopen_is_kept_over_a_later_edit_to_the_closed_issue(self) -> None:
        """The other side did not decide anything about the status."""
        edited = {**_closed(1), "title": "Edited", "updated_at": "2026-01-09T00:00:00Z"}
        merged = _merged([_closed(1)], [_issue(day=2)], [edited])
        assert merged["t-x"]["status"] == "open"

    def test_new_close_is_kept_over_a_reopen(self) -> None:
        """The other side reopened and closed again, which is a new decision."""
        merged = _merged([_closed(1)], [_issue(day=2)], [_closed(3)])
        assert merged["t-x"]["status"] == "closed"

    def test_old_close_in_the_same_file_is_not_read(self) -> None:
        """Only the last line of a side counts."""
        side = [_issue(), _closed(2), _issue(day=3)]
        merged = _merged([_issue()], side, [_issue()])
        assert merged["t-x"]["updated_at"] == side[-1]["updated_at"]
        assert merged["t-x"]["status"] == "open"

    def test_record_from_before_base_is_not_a_reopen(self) -> None:
        """A side whose close was lost does not undo it."""
        close = {**_event(day=2), "changes": {"status": {"old": "open"}}}
        base = [_closed(2), _event(), close]
        for stale in ([_issue(), _event()], [_issue(), _event(), close]):
            assert _merged(base, stale, base)["t-x"]["status"] == "closed"

    def test_change_with_a_slow_clock_is_kept(self) -> None:
        """An event of its own shows that the side changed the issue after base."""
        base = [_issue(day=5), _event()]
        edited = [_issue(day=3, title="Edited"), _event(), _event(day=3)]
        assert _merged(base, edited, base)["t-x"]["title"] == "Edited"

    def test_same_close_in_another_timezone(self) -> None:
        """``closed_at`` is compared as a time."""
        other = _closed(1, title="Edited")
        other["closed_at"] = "2026-01-01T02:00:00+02:00"
        merged = _merged([_closed(1)], [_issue(day=2)], [other])
        assert merged["t-x"]["status"] == "open"

    def test_newer_close_replaces_the_one_it_followed(self) -> None:
        """An old branch does not bring back the close that was undone."""
        first = [_event(), _change("open", "closed", 2)]
        again = [_change("closed", "open", 3), _change("open", "closed", 4)]
        old_branch = {**_closed(2), "updated_at": "2026-01-09T00:00:00Z", "notes": "n"}

        merged = _merged(
            [_closed(2), *first], [_closed(4), *first, *again], [old_branch, *first]
        )

        assert merged["t-x"]["closed_at"] == _closed(4)["closed_at"]

    def test_close_that_the_other_side_never_had_is_kept(self) -> None:
        """Only the close in the record counts, not a merged one in the events."""
        own, merged_in = _change("open", "closed", 2), _change("open", "closed", 3)
        ours = [_closed(2), _event(), own, merged_in]
        reopened = [_issue(day=4), _event(), merged_in, _change("closed", "open", 4)]
        merged = _merged([_issue(), _event()], ours, reopened)
        assert merged["t-x"]["status"] == "closed"

    def test_tombstone_is_kept_over_a_reopen(self) -> None:
        """A delete cannot be undone."""
        merged = _merged([_closed(1)], [_issue(day=3)], [_issue("tombstone", 2)])
        assert merged["t-x"]["status"] == "tombstone"

    def test_tombstone_before_another_line_is_kept(self) -> None:
        """A line after a tombstone does not revive the issue."""
        merged = _merged([], [_issue("tombstone", 1), _issue(day=2)], [])
        assert merged["t-x"]["status"] == "tombstone"


class TestMalformedValues:
    """A bad value in one record must not make the whole merge fail."""

    @pytest.mark.parametrize("value", [None, 5, [], ["a"], {"a": 1}, "?"], ids=repr)
    @pytest.mark.parametrize(
        "field", ["issue_id", "timestamp", "event_type", "by", "changes"]
    )
    def test_event(self, field: str, value: Any) -> None:
        """The issue is merged as usual."""
        base = [_closed(1), {**_event(), field: value}]
        ours = [*base, _issue(day=2), _change("closed", "open", 2)]
        theirs = [*base, _closed(1, title="Edited")]
        assert _merged(base, ours, theirs)["t-x"]["status"] == "open"

    @pytest.mark.parametrize("value", [None, 5, [], ["a"], {"a": 1}, "?"], ids=repr)
    @pytest.mark.parametrize("field", ["updated_at", "closed_at", "status", "comments"])
    def test_issue(self, field: str, value: Any) -> None:
        """The change on the other side is kept."""
        base = [{**_issue(), field: value}, _event()]
        edited = [_issue(day=5, title="Edited"), _event(), _event(day=5)]
        assert _merged(base, base, edited)["t-x"]["title"] == "Edited"
        assert _merged(base, [_removal()], edited)["t-x"]["title"] == "Edited"

    def test_two_versions_of_one_event(self) -> None:
        """The same one is kept in both merge directions."""
        first, second = _change("open", "closed", 1), _change("draft", "closed", 1)
        _merged([], [first], [second])


class TestComments:
    """The comments of both sides are kept."""

    @staticmethod
    def _comment(number: int, day: int) -> Record:
        return {
            "id": f"t-x-c{number}",
            "author": "a",
            "text": f"day {day}",
            "created_at": f"2026-01-{day:02}T00:00:00+00:00",
        }

    def test_deleted_comment_stays_deleted(self) -> None:
        """A comment in base that one side lacks was deleted there."""
        old, new = self._comment(1, 1), self._comment(2, 2)
        merged = _merged(
            [_issue(comments=[old])],
            [_issue(day=2, comments=[])],
            [_issue(day=3, comments=[old, new])],
        )
        assert merged["t-x"]["comments"] == [new]

    def test_change_without_an_event_survives_repeated_merges(self) -> None:
        """The merged record is newer than both versions it was made from."""
        base = [_issue(day=1), _event()]
        marked = [_issue(day=2, duplicate_of="t-other"), _event()]
        commented = [_issue(day=3, comments=[self._comment(1, 3)]), _event()]

        merged = merge_jsonl(base, marked, commented)
        again = _merged(commented, merged, commented)["t-x"]
        edited = [*commented, _issue(day=3, comments=[self._comment(1, 3)])]
        third = _merged(commented, merged, edited)["t-x"]

        for result in (again, third):
            assert result["duplicate_of"] == "t-other"
            assert result["comments"] == [self._comment(1, 3)]
            assert result["updated_at"] > commented[0]["updated_at"]

    def test_deletion_that_came_from_a_merge_is_kept(self) -> None:
        """The record then has the ``updated_at`` of base, without the comment."""
        base = [_issue(day=3, comments=[self._comment(1, 1)]), _event()]
        without = [_issue(day=3, comments=[]), _event()]
        added = [
            _issue(day=4, comments=[self._comment(1, 1), self._comment(2, 4)]),
            _event(),
        ]
        merged = _merged(base, without, added)
        assert merged["t-x"]["comments"] == [self._comment(2, 4)]

    def test_comment_against_an_event_of_a_lost_edit(self) -> None:
        """Both sides have the content of base, and the direction does not matter."""
        base = [_closed(3), _event()]
        commented = [
            {**_closed(3, comments=[self._comment(1, 5)]), "updated_at": "2026-01-05"},
            _event(),
        ]
        merged = _merged(base, [*base, _event(day=2)], commented)
        assert merged["t-x"]["comments"] == [self._comment(1, 5)]

    def test_record_from_before_base_did_not_delete_a_comment(self) -> None:
        """A side that never had the comment does not remove it."""
        base = [_issue(day=3, comments=[self._comment(1, 2)])]
        edited = [_issue(day=4, title="Edited", comments=[self._comment(1, 2)])]
        merged = _merged(base, [_issue(day=1)], edited)
        assert merged["t-x"]["comments"] == [self._comment(1, 2)]

    def test_renumbered_comment_is_not_added_twice(self) -> None:
        """Merging the same branch again finds the comment under its new number."""
        ours = _issue(day=2, comments=[self._comment(1, 2)])
        theirs = _issue(day=3, comments=[self._comment(1, 3)])
        first = _merged([_issue()], [ours], [theirs])["t-x"]

        again = _merged([_issue()], [first], [theirs])["t-x"]

        assert first["comments"] == [self._comment(1, 2), self._comment(2, 3)]
        assert again["comments"] == first["comments"]


class TestConflictedFileOrder:
    """``dcat git rebase`` reads the sides out of a file with conflict markers."""

    def test_lines_are_in_file_order_and_shared_lines_are_in_base(self) -> None:
        """A shared line after the conflict is newer than the ones inside it."""

        def _line(title: str) -> bytes:
            return orjson.dumps(_issue(title=title)) + b"\n"

        raw = b"".join(
            [
                _line("before"),
                b"<<<<<<< HEAD\n",
                _line("ours"),
                b"||||||| base\n",
                _line("base"),
                b"=======\n",
                _line("theirs"),
                b">>>>>>> branch\n",
                _line("after"),
            ]
        )

        base, ours, theirs = parse_conflicted_jsonl(raw)

        assert [r["title"] for r in base] == ["before", "base", "after"]
        assert [r["title"] for r in ours] == ["before", "ours", "after"]
        assert [r["title"] for r in theirs] == ["before", "theirs", "after"]

    def test_markers_inside_the_base_section(self) -> None:
        """Git nests longer markers there when the base is a merge with conflicts."""

        def _line(title: str) -> bytes:
            return orjson.dumps(_issue(title=title)) + b"\n"

        raw = b"".join(
            [
                b"<<<<<<< HEAD\n",
                _line("ours"),
                b"||||||| merged common ancestors\n",
                b"<<<<<<<<< Temporary merge branch 1\n",
                _line("base 1"),
                b"=========\n",
                _line("base 2"),
                b">>>>>>>>> Temporary merge branch 2\n",
                b"=======\n",
                _line("theirs"),
                b">>>>>>> branch\n",
            ]
        )

        base, ours, theirs = parse_conflicted_jsonl(raw)

        assert [r["title"] for r in base] == ["base 1", "base 2"]
        assert [r["title"] for r in ours] == ["ours"]
        assert [r["title"] for r in theirs] == ["theirs"]


class TestRemovalEvents:
    """Which commands write a removal event, and which output leaves it out."""

    @staticmethod
    def _removals(repo: GitRepo) -> dict[str, str]:
        records = [orjson.loads(line) for line in repo.read_jsonl_lines()]
        return {
            r["issue_id"]: r["changes"]["removed"]["new"]
            for r in records
            if is_removal_record(r)
        }

    def test_each_command_writes_one_and_rewrites_keep_them(
        self, repo: GitRepo
    ) -> None:
        """Later rewrites of the file drop and rename none of them."""
        _dcat(repo, "archive", "--yes")
        _dcat(repo, "delete", "t-a")
        _dcat(repo, "prune")
        _dcat(repo, "update", "t-b", "--namespace", "new")
        expected = {
            "t-done": "archived",
            "t-a": "pruned",
            "t-b": "moved to new-b",
        }
        assert self._removals(repo) == expected

        _dcat(repo, "prune")
        repo.storage()._save()
        assert self._removals(repo) == expected

    def test_history_and_doctor_do_not_mention_them(self, repo: GitRepo) -> None:
        """They are not part of the history of an issue."""
        _dcat(repo, "archive", "--yes")

        for command in (["history", "--all-namespaces"], ["doctor"]):
            result = CliRunner().invoke(
                app, [*command, "--dogcats-dir", str(repo.dogcats_dir)]
            )
            assert "t-done" not in result.output
