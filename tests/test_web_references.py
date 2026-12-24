"""Tests for issues in different repos that belong together in ``dcat web``."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

import pytest
from web_test_helpers import StoreFile

from dogcat.models import Status
from dogcat.web import references
from dogcat.web.app import create_app
from dogcat.web.references import Key, ReferenceCache, build_references
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from pathlib import Path

_CLOSED = Status.CLOSED


class _Town:
    """Stores with invented issues, and the pages that show them."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.files: dict[str, StoreFile] = {}

    def add(self, repo: str, name: str, title: str = "", **fields: Any) -> str:
        namespace = fields.pop("namespace", repo)
        if repo not in self.files:
            self.files[repo] = StoreFile(self.folder / repo, namespace)
        return self.files[repo].add(name, title or f"Title of {name}", **fields)

    def stores(self, *, single: bool = False) -> Stores:
        sources = [(name, file.save()) for name, file in self.files.items()]
        return Stores(sources, single=single)

    def get(self, path: str, *, two: bool = False, single: bool = False) -> str:
        client = create_app(self.stores(single=single)).test_client()
        client.set_cookie("dcat_closed", "show")  # Latest hides them otherwise
        if two:
            client.set_cookie("dcat_pairs", "two")
        answer = client.get(path)
        assert answer.status_code == 200
        return answer.get_data(as_text=True)

    def connected(self, repo: str, full_id: str) -> list[str]:
        """Return the IDs in the line below the title."""
        html = self.get(f"/i/{repo}?id={full_id}").split('<section class="read"')[1]
        line = re.search(r'<div class="also">(.*?)</div></div>', html, re.DOTALL)
        ids = r'<a class="ref"[^>]*><span class="iid">(.*?)</span>'
        return re.findall(ids, line[1]) if line else []

    def pairs(self) -> dict[str, str]:
        repos = self.stores().repos()
        found = build_references(repos).pairs(lambda repo: repo.states())
        return {one.full_id: other.full_id for one, other in found.items()}


@pytest.fixture
def town(tmp_path: Path) -> _Town:
    return _Town(tmp_path)


def _rows(html: str) -> list[list[str]]:
    """Return the ID that each row opens, and then its badges."""
    found: list[list[str]] = []
    for row in re.findall(r'<a class="it.*?</a>', html, re.DOTALL):
        opened = re.findall(r"[?;]id=([^\"&]*)", row)[0]
        badges = re.findall(r'"rn .*?><span>(.*?)</span><span>(.*?)</span>', row)
        found.append([opened, *(namespace + name for namespace, name in badges)])
    return found


class TestConnected:
    """The line below the title."""

    def test_one_direction_is_shown_on_both(self, town: _Town) -> None:
        """Also with other words, and the state is named."""
        bread = town.add("bakery", "aaa1")
        town.add("shop", "bbb2", external_ref=f"after {bread}", status=_CLOSED)
        assert town.connected("bakery", "bakery-aaa1") == ["shop-bbb2"]
        assert town.connected("shop", "shop-bbb2") == ["bakery-aaa1"]
        html = town.get("/i/bakery?id=bakery-aaa1")
        assert 'Title of bbb2</a> <span class="w s-closed">closed</span>' in html

    def test_both_directions_and_a_circle(self, town: _Town) -> None:
        """Every issue is there once."""
        town.add("bakery", "aaa1", external_ref="shop-bbb2")
        town.add("shop", "bbb2", external_ref="bakery-aaa1, mill-ccc3")
        town.add("mill", "ccc3", external_ref="bakery-aaa1")
        assert town.connected("bakery", "bakery-aaa1") == ["shop-bbb2", "mill-ccc3"]
        found = town.connected("mill", "mill-ccc3")
        assert sorted(found) == ["bakery-aaa1", "shop-bbb2"]

    def test_long_chain_is_nearest_first_and_folds(self, town: _Town) -> None:
        """More than five are folded."""
        for number in range(8):
            town.add("shop", f"n{number}xx", external_ref=f"shop-n{number + 1}xx")
        expected = [f"shop-n{number}xx" for number in range(1, 8)]
        assert town.connected("shop", "shop-n0xx") == expected
        assert "<summary>2 more</summary>" in town.get("/i/shop?id=shop-n0xx")

    @pytest.mark.parametrize(
        ("text", "connected", "written"),
        [
            ("bakery-aaa1", True, False),
            ("bakery-aaa1, bakery-aaa1", True, False),
            ("see bakery-aaa1", True, True),
            ("https://example.org/bakery-aaa1", False, True),
            ("bakery-zzz9", False, True),
            ("", False, False),
        ],
    )
    def test_reference_as_written(
        self, town: _Town, text: str, connected: bool, written: bool
    ) -> None:
        """It is in the right column only when it says more than known IDs."""
        town.add("bakery", "aaa1")
        town.add("shop", "bbb2", external_ref=text)
        assert bool(town.connected("shop", "shop-bbb2")) is connected
        html = town.get("/i/shop?id=shop-bbb2")
        assert ("<h2>External reference</h2>" in html) is written

    def test_same_id_in_two_stores(self, town: _Town) -> None:
        """The issue in the same repo is preferred."""
        town.add("first", "aaa1", "In the first", namespace="twin")
        town.add("second", "aaa1", "In the second", namespace="twin")
        town.add("second", "bbb2", external_ref="twin-aaa1")
        html = town.get("/i/second?id=twin-bbb2")
        assert 'href="/i/second?id=twin-aaa1"' in html
        assert "In the second</a>" in html
        assert town.connected("first", "twin-aaa1") == []

    def test_a_pair_has_one_link(self, town: _Town) -> None:
        """On the issue that is named, the other one is still there."""
        town.add("bakery", "aaa1", "Fix the oven")
        town.add("shop", "bbb2", "Fix the oven", external_ref="bakery-aaa1")
        town.add("mill", "ccc3", external_ref="shop-bbb2")
        assert town.connected("mill", "mill-ccc3") == ["bakery-aaa1"]
        assert town.connected("bakery", "bakery-aaa1") == ["shop-bbb2", "mill-ccc3"]


class TestPairs:
    """Which issues are the same work."""

    @pytest.mark.parametrize(
        ("title", "reference", "same"),
        [
            ("Fix the oven", "bakery-aaa1", True),
            ("oven-7: Fix the oven", "bakery-aaa1", True),
            ("Fix the ovens", "bakery-aaa1", False),
            ("Fix the oven", "see bakery-aaa1", False),
            ("Fix the oven", "", False),
        ],
    )
    def test_title_and_reference(
        self, town: _Town, title: str, reference: str, same: bool
    ) -> None:
        """A prefix in the title does not count."""
        town.add("bakery", "aaa1", "Fix the oven")
        town.add("shop", "bbb2", title, external_ref=reference)
        named = {"shop-bbb2": "bakery-aaa1", "bakery-aaa1": "bakery-aaa1"}
        assert town.pairs() == (named if same else {})

    def test_state_and_repo(self, town: _Town) -> None:
        """Different states, a blocked one too, or the same repo are no pair."""
        same: dict[str, Any] = {"title": "Fix the oven", "external_ref": "bakery-aaa1"}
        town.add("bakery", "aaa1", "Fix the oven")
        blocked = town.add("shop", "bbb2", **same)
        town.files["shop"].depend(blocked, town.add("shop", "ccc3"))
        town.add("mill", "ddd4", status=_CLOSED, **same)
        town.add("bakery", "eee5", **same)
        assert town.pairs() == {}

    def test_named_by_each_other(self, town: _Town) -> None:
        """The older one is shown."""
        town.add("bakery", "aaa1", "Fix the oven", external_ref="shop-bbb2", days=1)
        town.add("shop", "bbb2", "Fix the oven", external_ref="bakery-aaa1", days=9)
        assert set(town.pairs().values()) == {"shop-bbb2"}

    def test_three_repos_are_one(self, town: _Town) -> None:
        """Through the one in the middle."""
        town.add("bakery", "aaa1", "Fix the oven")
        town.add("shop", "bbb2", "Fix the oven", external_ref="bakery-aaa1")
        town.add("mill", "ccc3", "Fix the oven", external_ref="shop-bbb2")
        assert set(town.pairs().values()) == {"bakery-aaa1"}
        assert len(town.pairs()) == 3


class TestLists:
    """One row or two."""

    @pytest.fixture
    def pair(self, town: _Town) -> _Town:
        """Return two repos with an open and a closed pair, and one more issue."""
        for state, name in ((Status.OPEN, "open"), (_CLOSED, "shut")):
            for repo, other in (("bakery", None), ("shop", f"bakery-{name}")):
                town.add(
                    repo,
                    name,
                    f"Fix the {name} oven",
                    status=state,
                    external_ref=other,
                    labels=[f"in-{repo}"],
                )
        town.add("shop", "alone", "Fix the door")
        return town

    @pytest.mark.parametrize(
        ("path", "name", "one", "two"),
        [
            ("/ready", "open", "P2 (2)", "P2 (3)"),
            ("/search?q=oven", "open", "In the title (1)", "In the title (2)"),
            ("/search?q=oven", "open", "Closed (1)", "Closed (2)"),
            ("/closed", "shut", "", ""),
            ("/", "open", "<span>Ready</span><span>(2)</span>", "<span>(3)</span>"),
            ("/", "shut", "<span>Closed</span><span>(1)</span>", "<span>(2)</span>"),
        ],
    )
    def test_rows_and_counts(
        self, pair: _Town, path: str, name: str, one: str, two: str
    ) -> None:
        """The row opens the issue that is named, and counts have the pair once."""
        html = pair.get(path)
        row = [x for x in _rows(html) if name in x[0]]
        assert row == [[f"bakery-{name}", f"bakery-{name}", f"shop-{name}"]]
        assert one in html
        assert 'value="one" checked' in html.split("Same issue in two repos")[1]
        html = pair.get(path, two=True)
        rows = [x for x in _rows(html) if name in x[0]]
        assert sorted(rows) == [[f"{x}-{name}"] * 2 for x in ("bakery", "shop")]
        assert two in html

    def test_latest(self, pair: _Town) -> None:
        """A day counts the pair once."""

        def created(html: str) -> int:
            return sum(int(n) for n in re.findall(r"(\d+) created", html))

        one, two = pair.get("/latest"), pair.get("/latest", two=True)
        assert ["bakery-open", "bakery-open", "shop-open"] in _rows(one)
        assert (len(_rows(one)), len(_rows(two))) == (3, 5)
        assert (created(one), created(two)) == (3, 5)

    def test_a_repo_has_its_own_row(self, pair: _Town) -> None:
        """Its list and board have only its own issues."""
        for path in ("/r/shop", "/board?repo=shop"):
            html = pair.get(path)
            assert "shop-open" in [row[0] for row in _rows(html)]
            assert 'class="rns"' not in html

    def test_filter_text_has_both(self, pair: _Town) -> None:
        """The label of either issue finds the row."""
        for word in ("in-bakery", "in-shop", "shop-shut"):
            column = pair.get(f"/?flt={word}").split('data-col="closed"')[1]
            assert "bakery-shut" in [row[0] for row in _rows(column)]

    def test_single_repo(self, pair: _Town) -> None:
        """No choice, and the ID in the other repo is plain text."""
        del pair.files["bakery"]
        html = pair.get("/i/shop?id=shop-open", single=True)
        assert "Same issue in two repos" not in html
        assert '<p class="ext">bakery-open</p>' in html
        assert 'class="also"' not in html


def test_built_again_only_when_a_store_is_read_again(town: _Town) -> None:
    town.add("bakery", "aaa1")
    town.add("shop", "bbb2", external_ref="bakery-aaa1")
    stores = town.stores()
    client = create_app(stores).test_client()
    with patch.object(references, "build_references", wraps=build_references) as build:
        for path in ("/", "/ready", "/i/shop?id=shop-bbb2"):
            client.get(path)
        assert build.call_count == 1
        town.add("shop", "ccc3", external_ref="bakery-aaa1")
        town.files["shop"].save()
        client.get("/")
        assert build.call_count == 2
    found = ReferenceCache().get(stores.repos())
    assert len(found.near[Key("bakery", "bakery-aaa1")]) == 2
