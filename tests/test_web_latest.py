"""Tests for the Latest, Ready and Closed pages of ``dcat web``, without a browser."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from html import unescape
from typing import TYPE_CHECKING, Any

import pytest
from cli_test_helpers import runner
from web_test_helpers import make_stores

from dogcat.cli import app as cli
from dogcat.models import Comment, Issue, Status
from dogcat.models_serde import issue_to_dict
from dogcat.web.app import create_app
from dogcat.web.config import Identity
from dogcat.web.latest import (
    CLOSED_PAGE_BATCH,
    LATEST_BATCH,
    closed_days,
    latest_days,
)
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

# Noon, so that a few hours before or after it are the same day.
NOON = datetime.now().astimezone().replace(hour=12, minute=0, second=0, microsecond=0)
ME = "kim@example.org"


class _Shop:
    """A store with invented issues and events at chosen times."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder / "shop"
        self.records: list[dict[str, Any]] = []

    def add(self, name: str, *, at: datetime, comment: str = "", **fields: Any) -> None:
        full_id = f"shop-{name}"
        times: dict[str, Any] = {"created_at": at, "updated_at": at}
        if comment:
            when = at + timedelta(minutes=30)
            fields["comments"] = [Comment("c1", full_id, comment, "Sold", when)]
        values: dict[str, Any] = {"title": f"Title {name}", "namespace": "shop"}
        issue = Issue(id=name, **{**values, **times, **fields})
        self.records.append(issue_to_dict(issue))
        self.event(name, "created", at)

    def event(
        self, name: str, kind: str, at: datetime, by: str = ME, **changes: Any
    ) -> None:
        self.records.append(
            {
                "record_type": "event",
                "event_type": kind,
                "issue_id": f"shop-{name}",
                "timestamp": at.isoformat(),
                "by": by,
                "changes": {
                    field: {"old": None, "new": new} for field, new in changes.items()
                },
            }
        )

    def stores(self) -> Stores:
        store = self.folder / ".dogcats"
        store.mkdir(parents=True)
        lines = [json.dumps(record) for record in self.records]
        (store / "issues.jsonl").write_text("\n".join(lines) + "\n")
        who = {"shop": Identity(self.folder, ME)}
        return Stores([("shop", store)], identities=who)

    def page(self, path: str, *, closed: str = "") -> str:
        client = create_app(self.stores()).test_client()
        if closed:
            client.set_cookie("dcat_closed", closed)
        answer = client.get(path)
        assert answer.status_code == 200
        html = answer.get_data(as_text=True)
        return html.split('class="mid"')[1].split('<section class="read"')[0]


@pytest.fixture
def shop(tmp_path: Path) -> _Shop:
    return _Shop(tmp_path)


def _plain(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def _rows(html: str) -> list[str]:
    return [_plain(x) for x in re.findall(r'<a class="it.*?</a>', html, re.DOTALL)]


def _headings(html: str) -> list[str]:
    return [_plain(x) for x in re.findall(r"<h2>(.*?)</h2>", html, re.DOTALL)]


class TestLatest:
    """Each issue once, at its last change."""

    def test_last_change_and_who_made_it(self, shop: _Shop) -> None:
        """The user's own name is left out."""
        early = NOON - timedelta(hours=5)
        shop.add("aaa1", at=early)
        shop.event("aaa1", "updated", NOON, status="in_progress")
        shop.event("aaa1", "updated", NOON - timedelta(hours=1), priority=1)
        shop.add("bbb2", at=early)
        shop.event(
            "bbb2",
            "updated",
            NOON - timedelta(hours=2),
            by="sam@example.org",
            priority=1,
            issue_type="bug",
        )
        shop.add("ccc3", at=NOON - timedelta(hours=3, minutes=30), comment="sam")
        shop.add("ddd4", at=NOON - timedelta(hours=4))
        assert _rows(shop.page("/latest")) == [
            "12:00 shop -aaa1 Title aaa1 started",
            "10:00 shop -bbb2 Title bbb2 changed priority and type , sam@example.org",
            "09:00 shop -ccc3 Title ccc3 commented , sam",
            "08:00 shop -ddd4 Title ddd4 created",
        ]

    @pytest.mark.parametrize(
        ("kind", "changes", "words"),
        [
            ("updated", {"status": "in_review"}, "sent to review"),
            ("updated", {"status": "deferred", "notes": "x"}, "deferred"),
            ("updated", {"status": "draft"}, "changed status"),
            ("updated", {"metadata.manual": True}, "changed manual"),
            ("updated", {}, "changed"),
            ("closed", {"status": "closed"}, "closed"),
            ("reopened", {"status": "open"}, "reopened"),
        ],
    )
    def test_words(
        self, shop: _Shop, kind: str, changes: dict[str, Any], words: str
    ) -> None:
        """Every kind of change has a short name."""
        shop.add("aaa1", at=NOON - timedelta(hours=1))
        shop.event("aaa1", kind, NOON, **changes)
        assert _rows(shop.page("/latest")) == [f"12:00 shop -aaa1 Title aaa1 {words}"]

    def test_days(self, shop: _Shop) -> None:
        """The heading counts the rows below it, not every change."""
        days = [timedelta(days=n) for n in (0, 0, 1, 3, 10, 800)]
        for number, back in enumerate(days):
            shop.add(f"aa{number}", at=NOON - back)
        shop.event("aa0", "updated", NOON + timedelta(minutes=1), priority=1)
        shop.event("aa0", "closed", NOON + timedelta(minutes=2))
        week, ten, old = (NOON - back for back in days[3:])
        year = "" if ten.year == NOON.year else f" {ten.year}"
        assert _headings(shop.page("/latest")) == [
            "Today 1 closed, 1 created",
            "Yesterday 1 created",
            f"{week:%A} 1 created",
            f"{ten.day} {ten:%B}{year} 1 created",
            f"{old.day} {old:%B} {old.year} 1 created",
        ]

    def test_an_old_issue_after_many_events(self, shop: _Shop) -> None:
        """Its last change is the real one, however many events are newer."""
        old = NOON - timedelta(days=20)
        shop.add("old1", at=old - timedelta(days=1))
        shop.event("old1", "updated", old, status="in_progress")
        shop.add("busy", at=old)
        for number in range(1000):
            when = old + timedelta(minutes=number + 1)
            shop.event("busy", "updated", when, priority=number % 5)
        assert _rows(shop.page("/latest"))[-1].endswith("Title old1 started")

    def _add_closed(self, shop: _Shop) -> None:
        """Add a closed issue, one with a later comment, and a reopened one."""
        early = NOON - timedelta(days=1)
        shut: dict[str, Any] = {"status": Status.CLOSED, "closed_at": early}
        shop.add("shut", at=early, **shut)
        shop.event("shut", "closed", early + timedelta(minutes=1))
        shop.add("late", at=NOON, comment="Thanks", **shut)
        shop.add("back", at=early)
        shop.event("back", "closed", early + timedelta(minutes=1))
        shop.event("back", "reopened", NOON)

    @pytest.mark.parametrize("cookie", ["", "hide", "nonsense"])
    def test_closed_issues_are_hidden(self, shop: _Shop, cookie: str) -> None:
        """Whatever their last change was, and also from the headings."""
        self._add_closed(shop)
        html = shop.page("/latest", closed=cookie)
        assert _rows(html) == ["12:00 shop -back Title back reopened"]
        assert _headings(html) == ["Today 1 reopened"]
        assert _plain(html.split('class="shut-too"')[1].split("</button>")[0]).endswith(
            "Show closed"
        )

    def test_closed_issues_are_shown(self, shop: _Shop) -> None:
        """When the browser has that choice."""
        self._add_closed(shop)
        html = shop.page("/latest", closed="show")
        assert sorted(row.split()[2] for row in _rows(html)) == [
            "-back",
            "-late",
            "-shut",
        ]
        assert _headings(html) == [
            "Today 1 commented, 1 reopened",
            "Yesterday 1 closed",
        ]
        assert "Hide closed" in html

    def test_only_closed_issues(self, shop: _Shop) -> None:
        """The page does not say that there are none, and has the button."""
        shop.add("shut", at=NOON, status=Status.CLOSED, closed_at=NOON)
        html = shop.page("/latest")
        assert "No open issues." in html
        assert "Show closed" in html

    def test_no_button_without_closed_issues(self, shop: _Shop) -> None:
        """It would change nothing."""
        shop.add("aaa1", at=NOON)
        assert "shut-too" not in shop.page("/latest")

    def test_hidden_rows_do_not_fill_a_batch(self, shop: _Shop) -> None:
        """An open issue is shown although many closed ones are newer."""
        shop.add("aaa1", at=NOON - timedelta(hours=9))
        for number in range(LATEST_BATCH + 20):
            when = NOON - timedelta(minutes=number)
            shop.add(f"a{number:03}", at=when, status=Status.CLOSED, closed_at=when)
        repos = shop.stores().repos(history=True)
        days, left = latest_days(repos, with_closed=False)
        assert [(x.count, len(x.rows)) for x in days] == [(1, 1)]
        assert left == 0

    def test_batches(self, shop: _Shop) -> None:
        """The counts include the rows that are not shown yet."""
        for number in range(LATEST_BATCH + 20):
            shop.add(f"a{number:03}", at=NOON - timedelta(minutes=number))
        stores = shop.stores()
        days, more = latest_days(stores.repos(history=True))
        assert (days[0].count, len(days[0].rows), more) == (170, 150, 20)
        client = create_app(stores).test_client()
        html = client.get("/latest").get_data(as_text=True)
        assert "Show 20 more" in html
        html = client.get("/latest?k=2").get_data(as_text=True)
        assert len(_rows(html)) == 170
        assert 'class="older"' not in html


class TestReady:
    """What can be started."""

    def test_same_issues_as_dcat_ready(self, tmp_path: Path) -> None:
        """Except those in progress, which somebody has started already."""
        sources = make_stores(tmp_path)
        html = create_app(Stores(sources)).test_client().get("/ready").data.decode()
        shown = re.findall(r'<a class="it"[^>]*id=([\w-]+)"', html)
        expected: list[str] = []
        for _, store in sources:
            result = runner.invoke(
                cli, ["ready", "--json", "--dogcats-dir", str(store)]
            )
            found = json.loads(result.stdout)
            expected += [
                f"{x['namespace']}-{x['id']}"
                for x in found
                if x["status"] != "in_progress"
            ]
        assert sorted(shown) == sorted(expected)
        rows = html.split('<section class="read"')[0].split("</header>")[-1]
        assert _headings(rows) == [
            "P0 (1)",
            "P1 (2)",
            "P2 (4)",
            "P3 (1)",
            "P4 (1)",
        ]

    def test_order_epics_and_parents(self, tmp_path: Path) -> None:
        """The newest of a priority is first, and a row names its subtasks or parent."""
        html = create_app(Stores(make_stores(tmp_path))).test_client().get("/ready")
        rows = _rows(html.get_data(as_text=True))
        assert "Harvest the apples" in rows[1]  # changed after the lamp
        assert "3 open subtasks" in rows[1]
        assert "Replace the lamp" in rows[2]
        sort = next(row for row in rows if "Sort by size" in row)
        assert "in Pick the upper branches" in sort


class TestClosed:
    """The closed issues of every repo."""

    def test_order_and_batches(self, shop: _Shop) -> None:
        """By the time they were closed, 100 at a time."""
        total = 2 * CLOSED_PAGE_BATCH + 40
        for number in range(total):
            closed = NOON - timedelta(hours=number * 7 % total)
            shop.add(
                f"a{number:03}",
                at=NOON - timedelta(days=50),
                status=Status.CLOSED,
                closed_at=closed,
            )
        shop.add("open", at=NOON)
        client = create_app(shop.stores()).test_client()
        shown: list[list[str]] = []
        for batch, limit, more in (
            (1, "100 of 240", "Show 100 more"),
            (2, "200 of 240", "Show 40 more"),
            (3, "", ""),
        ):
            html = client.get(f"/closed?k={batch}").get_data(as_text=True)
            assert limit in html
            assert more in html
            assert ('class="limit"' in html) is bool(limit)
            shown.append(re.findall(r'<a class="it"[^>]*id=shop-a(\d+)"', html))
        assert [len(ids) for ids in shown] == [100, 200, 240]
        order = [int(number) * 7 % total for number in shown[-1]]
        assert order == sorted(order)

    def test_days_and_times(self, shop: _Shop) -> None:
        """A row has the time it was closed, or last changed, and not its age."""
        for name, back, known in (
            ("aa0", 0, True),
            ("aa1", 1, True),
            ("aa2", 1, False),
        ):
            when = NOON - timedelta(days=back, minutes=int(name[-1]))
            shop.add(
                name,
                at=when,
                status=Status.CLOSED,
                closed_at=when.astimezone(UTC) if known else None,
                labels=["till"],
            )
        html = shop.page("/closed")
        assert _headings(html) == ["Today 1 closed", "Yesterday 2 closed"]
        assert _rows(html) == [
            "12:00 shop -aa0 Title aa0 P2 , till",
            "11:59 shop -aa1 Title aa1 P2 , till",
            "11:58 shop -aa2 Title aa2 P2 , till",
        ]

    def test_a_day_counts_rows_that_are_not_shown(self, shop: _Shop) -> None:
        """Those that a click on Show more would add."""
        for number in range(CLOSED_PAGE_BATCH + 20):
            when = NOON - timedelta(minutes=number)
            shop.add(f"a{number:03}", at=when, status=Status.CLOSED, closed_at=when)
        days, left = closed_days(shop.stores().repos())
        assert [(x.count, len(x.rows)) for x in days] == [(120, 100)]
        assert left == 20


@pytest.mark.parametrize(
    ("path", "text"),
    [
        ("/latest", "No issues."),
        ("/ready", "No ready issues."),
        ("/closed", "No closed issues."),
    ],
)
@pytest.mark.parametrize("single", [True, False])
def test_no_issues(tmp_path: Path, path: str, text: str, single: bool) -> None:
    (tmp_path / "issues.jsonl").touch()
    client = create_app(Stores([("shop", tmp_path)], single=single)).test_client()
    answer = client.get(path)
    assert answer.status_code == 200
    assert text in answer.get_data(as_text=True)
