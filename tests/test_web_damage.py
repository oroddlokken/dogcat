"""Tests for how ``dcat web`` shows damaged stores, without a browser."""

from __future__ import annotations

import logging
import os
import re
from html import unescape
from typing import TYPE_CHECKING

import pytest
from web_test_helpers import StoreFile

from dogcat.storage import JSONLStorage
from dogcat.web.app import create_app
from dogcat.web.damage import ranges, stop_line_warnings
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

    from flask.testing import FlaskClient


def _store(folder: Path, *extra_lines: str) -> Path:
    """Write a store with one issue on line 1, and the extra lines after it."""
    file = StoreFile(folder, "cellar")
    file.add("jars", "Count the jars")
    return file.save(*extra_lines)


def _client(store: Path, tmp_path: Path) -> FlaskClient:
    """Return the pages for the store as ``cellar``, beside a repo without damage."""
    other = StoreFile(tmp_path / "attic", "attic")
    other.add("hats", "Count the hats")
    return create_app(
        Stores([("cellar", store), ("attic", other.save())])
    ).test_client()


def _html(client: FlaskClient, path: str) -> str:
    answer = client.get(path)
    assert answer.status_code == 200
    return answer.get_data(as_text=True)


def _plain(html: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def _line(html: str) -> str:
    """Return the line below the top bar, "" when it is hidden."""
    aside = re.search(r'<aside class="dmgs"([^>]*)>(.*?)</aside>', html, re.DOTALL)
    assert aside
    return "" if "hidden" in aside[1] else _plain(aside[2])


def _box(html: str) -> str:
    return _plain(
        html.split('<div class="dmg">')[1].split("</div></div>", maxsplit=1)[0]
    )


_MARKERS = ("<<<<<<< HEAD", "=======", ">>>>>>> other")


class TestLines:
    """A file where some lines cannot be read."""

    @pytest.mark.parametrize(
        ("extra", "summary", "reasons"),
        [
            (_MARKERS, "3 lines", "Lines 2–4: merge conflict markers"),  # noqa: RUF001
            (("{}", '{"record_type": "iss'), "2 lines", "Line 3: cut off"),
            (("oops", '{"record_type": "future"}'), "1 line", "Line 2: not valid JSON"),
        ],
    )
    def test_where_it_is_shown(
        self, tmp_path: Path, extra: tuple[str, ...], summary: str, reasons: str
    ) -> None:
        """Every page names the repo; its own list and board also name the lines."""
        client = _client(_store(tmp_path / "cellar", *extra), tmp_path)
        for path in ("/", "/latest", "/ready", "/closed", "/repos", "/r/attic"):
            html = _html(client, path)
            assert _line(html) == f"cellar : {summary} cannot be read"
            assert f'aria-label="{summary} cannot be read"' in html
            assert 'aria-label="1 damaged"' in html
            assert '<div class="dmg">' not in html
        for path in ("/r/cellar", "/board?repo=cellar", "/i/cellar?id=cellar-jars"):
            html = _html(client, path)
            box = _box(html)
            assert box.startswith(f"{summary} of issues.jsonl cannot be read.")
            assert reasons in box
            assert "Count the jars" in html

    @pytest.mark.parametrize(
        ("numbers", "text"),
        [
            ([4], "4"),
            ([811, 813, 815], "811, 813 and 815"),
            ([4, 5, 6, 7, 8, 9], "4–9"),  # noqa: RUF001
            ([1, 4, 5, 9], "1, 4–5 and 9"),  # noqa: RUF001
            (range(1, 17, 2), "1, 3, 5, 7, 9, 11, 13 and 15"),
            (range(1, 19, 2), "1, 3, 5, 7, 9, 11, 13, 15 and more"),
        ],
    )
    def test_ranges(self, numbers: list[int], text: str) -> None:
        """Consecutive lines are one range, and the text has at most eight ranges."""
        assert ranges(numbers) == text


class TestFile:
    """A file that cannot be read at all."""

    def _check(self, client: FlaskClient, reason: str, path: Path) -> None:
        for page in ("/r/cellar", "/board?repo=cellar"):
            html = _html(client, page)
            assert _box(html).startswith(f"issues.jsonl cannot be read: {reason}.")
            assert path.name in _box(html)
            assert "No issues." not in html
            assert 'class="col' not in html
        html = _html(client, "/")
        assert _line(html) == "cellar : file cannot be read"
        column = html.split('<nav class="rail"')[1].split("</nav>")[0]
        rail = _plain(column)
        assert re.search(r"Cannot be read cellar Open issues attic 1", rail)
        assert column.count('href="/r/cellar"') + column.count("?repo=cellar") == 1
        phone = _plain(_html(client, "/repos").split('<h1 class="vh">Repos')[1])
        assert "Cannot be read cellar Open issues attic" in phone

    def test_no_valid_json(self, tmp_path: Path) -> None:
        """A file of another kind has no issues to show."""
        store = tmp_path / "cellar"
        store.mkdir()
        (store / "issues.jsonl").write_text("one\ntwo\n")
        client = _client(store, tmp_path)
        self._check(client, "the file contains no valid JSON", store / "issues.jsonl")

    @pytest.mark.skipif(
        os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
        reason="the file can always be read",
    )
    def test_no_permission(self, tmp_path: Path) -> None:
        """The reason is the one of the system."""
        store = _store(tmp_path / "cellar")
        file = store / "issues.jsonl"
        file.chmod(0)
        try:
            self._check(_client(store, tmp_path), "permission denied", file)
        finally:
            file.chmod(0o600)

    def test_missing_issue(self, tmp_path: Path) -> None:
        """The reason is shown, since the issue may be in the file."""
        store = tmp_path / "cellar"
        store.mkdir()
        (store / "issues.jsonl").write_text("one\n")
        answer = _client(store, tmp_path).get("/i/cellar?id=cellar-jars")
        assert answer.status_code == 404
        html = answer.get_data(as_text=True)
        assert "no valid JSON" in _box(html)
        assert "is not in cellar" not in html


class TestSingleRepo:
    """A repo without a repo column."""

    _PAGES = ("/", "/issues", "/latest", "/closed", "/search?q=jars")

    def test_unreadable(self, tmp_path: Path) -> None:
        """Every tab has the reason in place of its list."""
        (tmp_path / "issues.jsonl").write_text("one\n")
        client = create_app(Stores([("cellar", tmp_path)], single=True)).test_client()
        for path in self._PAGES:
            html = _html(client, path)
            assert "no valid JSON" in _box(html)
            assert _line(html) == "file cannot be read"
            assert "No closed issues." not in html

    def test_lines(self, tmp_path: Path) -> None:
        """The board and the issues say which lines."""
        stores = Stores([("cellar", _store(tmp_path, *_MARKERS))], single=True)
        client = create_app(stores).test_client()
        for path in self._PAGES:
            html = _html(client, path)
            assert _line(html) == "3 lines cannot be read"
            assert ('<div class="dmg">' in html) is (path in {"/", "/issues"})


def test_empty_and_repaired_files_have_no_warning(tmp_path: Path) -> None:
    """An empty file is the same as a new repo."""
    store = _store(tmp_path / "cellar", *_MARKERS)
    client = _client(store, tmp_path)
    assert _line(_html(client, "/"))
    _store(tmp_path / "cellar")
    html = _html(client, "/r/cellar")
    assert _line(html) == ""
    assert "damaged" not in html
    assert '<div class="dmg">' not in html
    (store / "issues.jsonl").write_text("")
    html = _html(client, "/r/cellar")
    assert _line(html) == ""
    assert "No issues." in html


def test_the_server_does_not_log_each_line(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Other warnings of the same module are still logged."""
    store = _store(tmp_path, "oops")
    loggers = [logging.getLogger(f"dogcat.{x}") for x in ("storage", "event_log")]
    before = [list(logger.filters) for logger in loggers]
    try:
        stop_line_warnings()
        JSONLStorage(str(store / "issues.jsonl"))
        loggers[0].warning("Something else")
    finally:
        for logger, filters in zip(loggers, before, strict=True):
            logger.filters[:] = filters
    assert caplog.messages == ["Something else"]
