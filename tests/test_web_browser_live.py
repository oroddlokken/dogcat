"""Tests for changes that agents make while a page of ``dcat web`` is open."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

import pytest
from playwright.sync_api import expect
from web_test_helpers import StoreFile, running

from dogcat.models import Comment, Issue, Status
from dogcat.storage import JSONLStorage
from dogcat.web.app import create_app
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from playwright.sync_api import APIResponse, Browser, Locator, Page, Route

pytestmark = pytest.mark.browser

_LIST = "/r/farm"
_BOARD = "/board?repo=farm"
_LONG = "The gate has to stay shut all day. " * 30


@dataclass
class _Farm:
    """A store of its own, the pages that show it, and an agent that changes it."""

    folder: Path
    address: str

    @property
    def _store(self) -> JSONLStorage:
        return JSONLStorage(str(self.folder / "issues.jsonl"))

    def update(self, name: str, **values: Any) -> None:
        self._store.update(f"farm-{name}", values)

    def add(self, name: str, title: str, **values: Any) -> None:
        self._store.create(Issue(id=name, title=title, namespace="farm", **values))

    def comment(self, name: str, text: str) -> None:
        full_id = f"farm-{name}"
        issue = self._store.get(full_id)
        assert issue
        new = Comment(f"{full_id}-new", full_id, "Robin", text)
        self._store.update(full_id, {"comments": [*issue.comments, new]})


def _write(folder: Path) -> StoreFile:
    store = StoreFile(folder, "farm")
    store.add(
        "gate",
        "Mend the gate",
        priority=1,
        description="\n\n".join(f"Step {n} of the repair. {_LONG}" for n in range(12)),
        comments=[_LONG],
    )
    store.add("barn", "Paint the barn", days=2)
    store.add("well", "Clean the well", days=3)
    for number in range(30):
        store.add(f"f{number:02}", f"Plough field {number}", priority=3, days=4)
    for number in range(40):
        name = f"c{number:02}"
        store.add(name, f"Sow {number}", status=Status.CLOSED, days=5 + number)
    store.save()
    return store


@pytest.fixture
def farm(tmp_path: Path) -> Generator[_Farm]:
    store = _write(tmp_path).folder / ".dogcats"
    with running(Stores([("farm", store)])) as address:
        yield _Farm(store, address)


def _row(page: Page, title: str) -> Locator:
    return page.locator(".mid .it", has_text=title)


def _keep(page: Page, selector: str) -> None:
    """Mark an element, so that a new one in its place is noticed."""
    page.locator(selector).first.evaluate("(x) => { x.sameElement = true }")


def _kept(page: Page, selector: str) -> bool:
    return page.locator(selector).first.evaluate("(x) => x.sameElement === true")


def _top(page: Page, selector: str) -> float:
    box = page.locator(selector).first.bounding_box()
    assert box
    return box["y"]


def test_a_new_issue(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    page.evaluate("window.same = true")
    farm.add("hens", "Feed the hens")
    expect(_row(page, "Feed the hens")).to_have_class("it fresh")
    expect(page.locator(".it.fresh")).to_have_count(1)
    expect(page.locator(".rail a[aria-current=page] span").last).to_have_text("34")
    expect(page.locator(".mid .grp h2")).to_contain_text("(34)")
    assert page.evaluate("window.same")
    assert page.locator("[role=status], [aria-live]").count() == 0


def test_yellow_ends(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    farm.update("barn", title="Paint the big barn")
    row = _row(page, "Paint the big barn")
    expect(row).to_have_class("it fresh")
    expect(row).to_have_class("it", timeout=8000)


def test_a_card_moves_and_an_empty_column_widens(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _BOARD)
    page.locator("[data-col=closed] h2 button").click()
    page.evaluate("document.querySelector('[data-col=ready] .cards').scrollTop = 200")
    doing = page.locator("[data-col=doing]")
    expect(doing).to_have_class("col empty")
    card = page.locator("[data-col=ready] .it[href$=f07]")
    card.focus()
    top = _top(page, ".it[href$=f01]")
    farm.update("f07", status="in_progress")
    moved = doing.locator(".it", has_text="Plough field 7")
    expect(moved).to_be_visible()
    expect(moved).to_have_class("it fresh")
    expect(moved).to_be_focused()
    expect(doing).to_have_class("col")
    expect(page.locator("[data-col=closed]")).to_have_class("col thin")
    assert abs(_top(page, ".it[href$=f01]") - top) < 2


def test_a_folded_column_stays_folded(page: Page, farm: _Farm) -> None:
    page.goto(f"{farm.address}/board?repo=farm")
    ready = page.locator('.col[data-col="ready"]')
    ready.locator("h2 button").click()
    expect(ready.locator(".cards")).to_be_hidden()
    farm.add("hens", "Feed the hens")
    expect(ready.locator(".it", has_text="Feed the hens")).to_have_count(1)
    expect(ready.locator(".cards")).to_be_hidden()
    expect(ready.locator("h2 button")).to_have_attribute("aria-expanded", "false")


@pytest.mark.parametrize("change", ["add", "state", "comment", "close"])
def test_nothing_that_the_reader_does_is_disturbed(
    page: Page, farm: _Farm, change: str
) -> None:
    page.goto(farm.address + _LIST)
    _row(page, "Mend the gate").click()
    expect(page.locator(".read .every, .read .cm")).to_have_count(1)
    page.locator("[data-closed] summary").click()
    page.locator(".hist summary").click()
    page.locator(".mid").evaluate("(x) => { x.scrollTop = 700 }")
    page.locator(".read").evaluate("(x) => { x.scrollTop = 900 }")
    page.locator(".topview summary").click()
    menu = page.locator("details.topview")
    row = page.locator(".mid .it[href$=f12]")
    row.evaluate("(x) => x.focus({ preventScroll: true })")
    page.evaluate(
        "getSelection().selectAllChildren(document.querySelectorAll('.md p')[5])"
    )
    selected = page.evaluate("getSelection().toString()")
    _keep(page, ".mid .it[href$=f12]")
    _keep(page, ".read .md p:nth-child(6)")
    before = [_top(page, ".mid .it[href$=f12]"), _top(page, ".md p:nth-child(6)")]
    assert selected.startswith("Step 5")

    if change == "add":
        farm.add("hens", "Feed the hens", priority=0)
        expect(_row(page, "Feed the hens")).to_have_count(1)
    elif change == "state":
        farm.update("gate", status="in_progress")
        expect(page.locator(".read .state.fresh")).to_contain_text("in progress")
    elif change == "comment":
        farm.comment("gate", "The hinge is new.")
        expect(page.locator(".cm.fresh")).to_contain_text("The hinge is new.")
        # The first one was the newest, and is still open.
        expect(page.locator(".cm .cut")).to_have_class("md cut all")
        expect(page.locator(".cm .more")).to_have_text("Show less")
    else:
        farm.update("barn", status="closed")
        closed = page.locator("[data-closed] .it", has_text="Paint the barn")
        expect(closed).to_have_count(1)

    expect(row).to_be_focused()
    expect(menu).to_have_attribute("open", "")
    expect(page.locator("[data-closed]")).to_have_attribute("open", "")
    expect(page.locator(".hist")).to_have_attribute("open", "")
    expect(page.locator(".it[aria-current] b")).to_have_text("Mend the gate")
    assert page.evaluate("getSelection().toString()") == selected
    assert _kept(page, ".mid .it[href$=f12]")
    assert _kept(page, ".read .md p:nth-child(6)")
    after = [_top(page, ".mid .it[href$=f12]"), _top(page, ".md p:nth-child(6)")]
    assert all(abs(a - b) < 2 for a, b in zip(before, after, strict=True))


def test_changed_text_replaces_only_that_part(page: Page, farm: _Farm) -> None:
    page.goto(f"{farm.address}/i/farm?id=farm-gate")
    _keep(page, ".read .md p:nth-child(2)")
    paragraphs = [f"Step {n} of the repair. {_LONG}" for n in range(12)]
    farm.update("gate", description="\n\n".join(["Bring a saw.", *paragraphs]))
    expect(page.locator(".read .md p").first).to_have_text("Bring a saw.")
    assert _kept(page, ".read .md p:nth-child(3)")


def test_more_closed_subtasks_do_not_fold(page: Page, tmp_path: Path) -> None:
    store = StoreFile(tmp_path, "farm")
    epic = store.add("epic", "Harvest")
    for number in range(6):
        state = Status.CLOSED if number else Status.OPEN
        store.add(f"part{number}", f"Part {number}", parent=epic, status=state)
    folder = store.save()
    with running(Stores([("farm", folder)])) as address:
        page.goto(f"{address}/i/farm?id=farm-epic")
        expect(page.locator(".aside .shut")).to_have_count(0)
        _Farm(folder, address).update("part0", status="closed")
        expect(page.locator(".aside .shut")).to_have_attribute("open", "")


def test_loaded_rows_are_kept(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    page.locator("[data-closed] summary").click()
    rows = page.locator("[data-closed] .it")
    for count in (15, 30):
        expect(rows).to_have_count(count)
        page.locator(".older").scroll_into_view_if_needed()
    expect(rows).to_have_count(40)
    farm.add("hens", "Feed the hens")
    expect(_row(page, "Feed the hens")).to_have_count(1)
    expect(rows).to_have_count(40)


def test_a_damaged_and_a_repaired_file(page: Page, tmp_path: Path) -> None:
    store = _write(tmp_path)
    with running(Stores([("farm", store.folder / ".dogcats")])) as address:
        page.goto(address + _LIST)
        warnings = page.locator(".dmgs")
        expect(warnings).to_be_hidden()
        store.save("=======")
        expect(warnings).to_contain_text("1 line cannot be read")
        expect(page.locator(".rail .mk")).to_have_count(1)
        expect(page.locator(".mid .dmg")).to_be_visible()
        store.save()
        expect(warnings).to_be_hidden()
        expect(page.locator(".rail .mk, .mid .dmg")).to_have_count(0)


def test_no_list_request_without_a_change(page: Page, farm: _Farm) -> None:
    asked: list[str] = []
    page.goto(farm.address + _LIST)
    page.on("request", lambda request: asked.append(request.url))
    with page.expect_response("**/version"):
        pass
    with page.expect_response("**/version"):
        pass
    assert set(asked) == {f"{farm.address}/version"}


class _HeldAnswer:
    """The server's answer to the next request for an address, kept from the page."""

    def __init__(self, page: Page, pattern: str) -> None:
        self._page = page
        self._held: tuple[Route, APIResponse] | None = None
        page.route(pattern, self._hold)

    def _hold(self, route: Route) -> None:
        if self._held:
            route.continue_()
        else:
            self._held = (route, route.fetch())

    def wait(self) -> None:
        """Return when the server has answered."""
        for _ in range(100):
            if self._held:
                return
            self._page.wait_for_timeout(50)
        pytest.fail("The page did not ask")

    def release(self) -> None:
        """Give the page the answer."""
        assert self._held
        route, answer = self._held
        route.fulfill(response=answer)


def test_showing_closed_issues_during_an_update_stays(page: Page, farm: _Farm) -> None:
    page.goto(f"{farm.address}/latest")
    button = page.locator(".shut-too")
    expect(button).to_have_text("Show closed")
    held = _HeldAnswer(page, "**/latest")
    farm.update("barn", title="Paint the big barn")
    held.wait()
    button.click()
    expect(button).to_have_text("Hide closed")
    held.release()
    page.wait_for_timeout(300)
    expect(button).to_have_text("Hide closed")
    expect(_row(page, "Paint the big barn")).to_have_count(1)


def test_turning_the_comments_during_an_update_stays(page: Page, farm: _Farm) -> None:
    farm.comment("gate", "The hinge is new.")
    page.goto(farm.address + _LIST)
    _row(page, "Mend the gate").click()
    chosen = page.locator(".ord button[aria-pressed=false]").inner_text()
    held = _HeldAnswer(page, f"**{_LIST}*")
    farm.update("barn", title="Paint the big barn")
    held.wait()
    page.locator(".ord button", has_text=chosen).click()
    first = page.locator(".read .cm").first.inner_text()
    held.release()
    expect(_row(page, "Paint the big barn")).to_have_count(1)
    expect(page.locator(".ord button[aria-pressed=true]")).to_have_text(chosen)
    assert page.locator(".read .cm").first.inner_text() == first


def test_an_issue_that_changes_while_it_opens(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    held = _HeldAnswer(page, "**/i/farm?id=farm-barn")
    _row(page, "Paint the barn").click()
    held.wait()
    farm.update("barn", title="Paint the big barn")
    expect(_row(page, "Paint the big barn")).to_have_count(1)
    held.release()
    expect(page.locator(".read h1")).to_contain_text("Paint the big barn")


def test_an_issue_that_opens_during_an_update(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    opened = _HeldAnswer(page, "**/i/farm?id=farm-barn")
    _row(page, "Paint the barn").click()
    opened.wait()
    updated = _HeldAnswer(page, f"**{_LIST}")
    farm.update("barn", title="Paint the big barn")
    updated.wait()
    opened.release()
    expect(page.locator(".read h1")).to_contain_text("Paint the barn")
    updated.release()
    expect(page.locator(".read h1")).to_contain_text("Paint the big barn")


def test_a_request_that_is_never_answered(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    lost = page.get_by_role("status")
    held = _HeldAnswer(page, "**/version")
    held.wait()
    farm.add("hens", "Feed the hens")
    expect(lost).to_have_text("dcat web does not answer", timeout=8000)
    expect(_row(page, "Feed the hens")).to_have_count(1)
    expect(lost).to_have_count(0)


def test_an_issue_whose_snooze_ends(page: Page, farm: _Farm) -> None:
    farm.update("barn", snoozed_until=datetime.now(UTC) + timedelta(seconds=4))
    page.clock.install()
    page.goto(farm.address + _BOARD)
    card = page.locator("[data-col=parked] .it", has_text="Paint the barn")
    expect(card).to_have_count(1)
    page.wait_for_timeout(4000)
    expect(card).to_have_count(1)
    page.clock.fast_forward(61_000)
    ready = page.locator("[data-col=ready] .it", has_text="Paint the barn")
    expect(ready).to_have_count(1)
    expect(card).to_have_count(0)
    expect(page.locator(".it.fresh")).to_have_count(1)


@pytest.mark.parametrize("path", ["/closed", _LIST])
def test_a_row_that_moves_up_into_a_full_list(
    page: Page, tmp_path: Path, path: str
) -> None:
    store = StoreFile(tmp_path, "farm")
    store.add("gate", "Mend the gate")
    for number in range(150):
        name = f"c{number:03}"
        store.add(name, f"Sow {number}", status=Status.CLOSED, days=5 + number)
    folder = store.save()
    with running(Stores([("farm", folder)])) as address:
        page.goto(address + path)
        page.locator("[data-closed] summary").click() if path == _LIST else None
        rows = page.locator("[data-list] .it")
        shown = rows.count()
        following = f"Sow {shown}"
        expect(page.locator(".older")).to_have_count(1)
        # Nothing more is loaded, so that the list still has a next row.
        page.evaluate("document.querySelector('.mid').scrollTop = 0")
        _Farm(folder, address)._store.delete("farm-c001")
        expect(rows.last.locator("b")).to_have_text(following)
        expect(page.locator(".it.fresh")).to_have_count(0)


def test_a_reopened_issue_is_marked(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    farm.update("c01", status="open")
    expect(page.locator(".grp:not([data-closed]) .it.fresh b")).to_have_text("Sow 1")
    expect(page.locator(".it.fresh")).to_have_count(1)


@pytest.mark.parametrize("path", [_LIST, _BOARD, "/closed"])
def test_the_title_of_the_tab(page: Page, farm: _Farm, path: str) -> None:
    page.goto(farm.address + path)
    row = page.locator(".mid .it[href$=c02]" if path == "/closed" else "[href$=f03].it")
    row.click()
    expect(page.locator(".read h1")).to_be_visible()
    name = "c02" if path == "/closed" else "f03"
    farm.update(name, title="Harrow the big field")
    expect(page).to_have_title("Harrow the big field · dogcat")


def test_a_hidden_tab_does_not_ask(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    asked: list[str] = []
    page.evaluate(
        "Object.defineProperty(document, 'hidden', { value: true, writable: true })"
    )
    page.wait_for_timeout(200)
    page.on("request", lambda request: asked.append(request.url))
    farm.add("hens", "Feed the hens")
    page.wait_for_timeout(1500)
    assert asked == []
    page.evaluate(
        "document.hidden = false;document.dispatchEvent(new Event('visibilitychange'))"
    )
    expect(_row(page, "Feed the hens")).to_have_count(1, timeout=700)


_SERVE = """
import sys
from pathlib import Path
from dogcat.web.address import bind
from dogcat.web.app import create_app
from dogcat.web.server import serve
from dogcat.web.stores import Stores
sock = bind("127.0.0.1", int(sys.argv[2]))
print(sock.getsockname()[1], flush=True)
serve(create_app(Stores([("farm", Path(sys.argv[1]))])), sock)
"""


def _serve(store: Path, port: int) -> tuple[subprocess.Popen[str], int]:
    process = subprocess.Popen(
        [sys.executable, "-c", _SERVE, str(store), str(port)],
        stdout=subprocess.PIPE,
        text=True,
    )
    assert process.stdout is not None
    return process, int(process.stdout.readline())


def test_a_server_that_stops_and_starts(web_browser: Browser, tmp_path: Path) -> None:
    # The browser logs an error for each refused request, so not the fixture "page".
    page = web_browser.new_page()
    store = _write(tmp_path).folder / ".dogcats"
    process, port = _serve(store, 0)
    try:
        page.goto(f"http://127.0.0.1:{port}{_LIST}")
        process.kill()
        process.communicate()
        lost = page.get_by_role("status")
        expect(lost).to_have_text("dcat web does not answer")
        _Farm(store, "").add("hens", "Feed the hens")
        process, _ = _serve(store, port)
        expect(_row(page, "Feed the hens")).to_have_count(1)
        expect(lost).to_have_count(0)
    finally:
        process.kill()
        process.communicate()
        page.close()


def test_only_changed_code_loads_the_page_again(page: Page, farm: _Farm) -> None:
    """With --reload the version has a second part, for dev.js."""
    client = create_app(Stores([("farm", farm.folder)]), reload=True).test_client()
    before = client.get("/version").get_data(as_text=True).split("-", 1)
    farm.add("hens", "Feed the hens")
    after = client.get("/version").get_data(as_text=True).split("-", 1)
    assert before[0] != after[0]
    assert before[1] == after[1]

    page.goto(farm.address + _LIST)
    page.evaluate(
        "window.same = true; document.documentElement.dataset.version = 'a-b'"
    )
    answer = {"text": "a-b"}
    page.route("**/version", lambda route: route.fulfill(body=answer["text"]))
    live = page.locator("script[src$='/live.js']").get_attribute("src") or ""
    page.add_script_tag(url=live.replace("live.js", "dev.js"), type="module")
    page.wait_for_timeout(1200)
    answer["text"] = "c-b"
    page.wait_for_timeout(1200)
    assert page.evaluate("window.same")
    with page.expect_navigation():
        answer["text"] = "broken-7"
