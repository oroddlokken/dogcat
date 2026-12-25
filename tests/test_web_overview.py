"""Tests for the Metrics page of ``dcat web``, without a browser."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from typing import TYPE_CHECKING, Any

import pytest
from web_test_helpers import StoreFile, make_stores

from dogcat.models import Status
from dogcat.web.app import create_app
from dogcat.web.metrics import build_metrics
from dogcat.web.overview import Overview, build_overview
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from flask.testing import FlaskClient

NOW = datetime.now(UTC).astimezone().replace(hour=12, minute=0)


def _ago(**time: float) -> datetime:
    return NOW - timedelta(**time)


@pytest.fixture
def shop(tmp_path: Path) -> StoreFile:
    return StoreFile(tmp_path / "shop", "shop")


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> FlaskClient:
    stores = make_stores(tmp_path_factory.mktemp("metrics"))
    return create_app(Stores(stores)).test_client()


def _closed(store: StoreFile, short_id: str, days: float, hours: float = 1) -> None:
    """Add an issue that was closed ``days`` ago, ``hours`` after it was created."""
    store.add(
        short_id,
        short_id,
        status=Status.CLOSED,
        created_at=_ago(days=days, hours=hours),
        closed_at=_ago(days=days),
        updated_at=_ago(days=days),
    )


def _open(store: StoreFile, short_id: str, days: float, **fields: Any) -> None:
    created = _ago(days=days)
    store.add(short_id, short_id, created_at=created, updated_at=created, **fields)


def _overview(*stores: StoreFile, span: str = "") -> Overview:
    sources = [(x.namespace, x.save()) for x in stores]
    repos = Stores(sources).repos(history=True)
    return build_overview(build_metrics(repos, {}, NOW), repos, {"span": span})


def test_columns_have_seven_days_and_end_today(shop: StoreFile) -> None:
    """91 days, and none of them twice."""
    for n in range(100):
        _closed(shop, f"i{n}", n, hours=0)
    columns = _overview(shop, span="3m").columns
    assert [(x.created, x.closed) for x in columns] == [(7, 7)] * 13
    assert columns[-1].last == NOW.date()
    assert all(b.first - a.last == timedelta(days=1) for a, b in pairwise(columns))


@pytest.mark.parametrize(
    ("span", "columns", "days"),
    [
        ("", 7, 1),
        ("x", 7, 1),
        ("4w", 14, 2),
        ("3m", 13, 7),
        ("6m", 13, 14),
        ("1y", 13, 28),
    ],
)
def test_timespans(shop: StoreFile, span: str, columns: int, days: int) -> None:
    """Each column has as many days, and what was closed before is not counted."""
    for n in (0, columns * days - 1, columns * days):
        _closed(shop, f"i{n}", n, hours=0)
    overview = _overview(shop, span=span)
    assert len(overview.columns) == columns
    assert {(x.last - x.first).days + 1 for x in overview.columns} == {days}
    assert [x.closed for x in overview.columns] == [1, *[0] * (columns - 2), 1]
    assert sum(x.issues for x in overview.times) == 2


def test_open_at_the_end_of_each_column(shop: StoreFile) -> None:
    _open(shop, "a", 200)
    _open(shop, "b", 8)
    _closed(shop, "c", 1, hours=24 * 15)
    columns = _overview(shop, span="3m").columns
    assert [x.open for x in columns] == [1] * 10 + [2, 3, 2]


def test_time_to_close(shop: StoreFile) -> None:
    """A time at a limit is in the group above it, and older issues are left out."""
    for n, hours in enumerate((0.01, 0.1, 0.25, 2, 30, 900)):
        _closed(shop, f"a{n}", 1, hours)
    _closed(shop, "old", 7)
    assert [x.issues for x in _overview(shop).times] == [1, 1, 1, 1, 0, 1, 1]


def test_repos_by_what_they_closed(shop: StoreFile, tmp_path: Path) -> None:
    barn = StoreFile(tmp_path / "barn", "barn")
    idle = StoreFile(tmp_path / "idle", "idle")
    _closed(shop, "a", 0)
    for n in range(20):
        _closed(barn, f"b{n}", 7)
    _open(idle, "c", 1)
    rows = _overview(shop, barn, idle, span="3m").repos
    assert [x.name for x in rows] == ["barn", "shop"]
    assert [tuple(x) for x in rows[0].cells[-3:]] == [(0, 0), (20, 3), (0, 0)]
    assert [tuple(x) for x in rows[1].cells[-2:]] == [(0, 0), (1, 1)]


def test_nothing_was_closed(shop: StoreFile) -> None:
    _open(shop, "a", 200)
    overview = _overview(shop)
    assert (overview.highest, overview.most_open) == (0, 1)
    assert (overview.times, overview.repos) == ([], [])


def _html(client: FlaskClient, path: str, status: int = 200) -> str:
    answer = client.get(path)
    assert answer.status_code == status
    return answer.text


def test_page_of_every_repo(client: FlaskClient) -> None:
    html = _html(client, "/metrics")
    assert re.findall(r"<h2>([^<]*)</h2>", html)[:2] == ["Open", "Time to close"]
    assert 'href="/metrics?repo=orchard" title="orchard"' in html
    # It closed nothing, so it is only in the left column.
    assert 'title="lighthouse"' not in html


def test_links_keep_the_timespan(client: FlaskClient) -> None:
    """The default is not in the address. Activity and Open work have no choice."""
    html = _html(client, "/metrics?view=flow&span=6m")
    for link in ("view=activity&amp;span=6m", "repo=teapot&amp;view=flow&amp;span=6m"):
        assert f'href="/metrics?{link}"' in html
    assert 'href="/metrics?view=flow">7 days</a>' in html
    assert 'href="/metrics?view=flow&amp;span=3m">3 months</a>' in html
    assert 'aria-current="true">6 months</a>' in html
    assert 'class="span"' not in _html(client, "/metrics?view=open&span=6m")
    assert "span=x" not in _html(client, "/metrics?span=x")


def test_a_column_of_one_day_has_one_date(client: FlaskClient) -> None:
    titles = r"<g><title>([^<]*)</title>"
    days = re.findall(titles, _html(client, "/metrics"))
    assert len(days) == 7
    assert not any(" to " in x for x in days)
    weeks = re.findall(titles, _html(client, "/metrics?span=3m"))
    assert all(" to " in x for x in weeks)


def test_each_date_has_created_and_closed(client: FlaskClient) -> None:
    """The higher number is above the points and the lower one below them."""
    html = _html(client, "/metrics")
    places = {
        name: [
            float(y)
            for y in re.findall(
                rf'<circle class="{name}"[^>]* cy="([^"]*)" r="4"', html
            )
        ]
        for name in ("created", "closed")
    }
    numbers = {
        name: [
            float(y)
            for y in re.findall(
                rf'<text class="{name}(?: low)?"[^>]* y="([^"]*)"', html
            )
        ]
        for name in ("created", "closed")
    }
    assert len(places["created"]) == len(numbers["created"]) == 7
    assert len(places["closed"]) == len(numbers["closed"]) == 7
    for created, closed, created_text, closed_text in zip(
        places["created"],
        places["closed"],
        numbers["created"],
        numbers["closed"],
        strict=True,
    ):
        assert (created_text < closed_text) is (created <= closed)
        assert min(created_text, closed_text) < min(created, closed)
        assert max(created_text, closed_text) > max(created, closed)


def test_page_of_one_repo(client: FlaskClient) -> None:
    html = _html(client, "/metrics?repo=orchard")
    assert "<title>orchard metrics " in html
    assert 'class="weeks"' not in html
    # The left column has the metrics of the other repos.
    assert '<a href="/metrics?repo=teapot"' in html


def test_page_of_a_single_repo(tmp_path: Path) -> None:
    sources = make_stores(tmp_path)[:1]
    html = _html(create_app(Stores(sources, single=True)).test_client(), "/metrics")
    assert "Time to close" in html
    assert 'class="weeks"' not in html


def test_a_repo_that_was_quiet(tmp_path: Path) -> None:
    store = StoreFile(tmp_path / "shop", "shop")
    _open(store, "a", 200)
    client = create_app(Stores([("shop", store.save())])).test_client()
    html = _html(client, "/metrics?repo=shop")
    assert "Nothing created or closed since " in html
    assert "Time to close" not in html


def test_nothing_to_count(tmp_path: Path) -> None:
    """An empty store, a file that cannot be read, and hidden repos."""
    empty = StoreFile(tmp_path / "empty", "empty").save()
    broken = StoreFile(tmp_path / "broken", "broken").save("not JSON")
    client = create_app(Stores([("empty", empty), ("broken", broken)])).test_client()
    assert "No issues." in _html(client, "/metrics?repo=empty")
    html = _html(client, "/metrics?repo=broken")
    assert "the file contains no valid JSON" in html
    assert "No issues." not in html
    assert "No issues." in _html(client, "/metrics")
    client.set_cookie("dcat_hidden", "empty|broken")
    assert "Every repo is hidden." in _html(client, "/metrics")
