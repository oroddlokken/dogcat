"""Tests for the menus of ``dcat web`` that change the open issue."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect
from test_web_browser import check_accessibility
from web_test_helpers import StoreFile, running

from dogcat.global_config import get_global_config_path
from dogcat.models import Status
from dogcat.storage import JSONLStorage
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from playwright.sync_api import Locator, Page

    from dogcat.models import Issue

pytestmark = pytest.mark.browser

_ISSUE = "/i/farm?id=farm-gate"
_LIST = "/r/farm?open=farm/farm-gate"
_BOARD = "/board?repo=farm&open=farm/farm-gate"


class _Farm:
    def __init__(self, store: Path, address: str) -> None:
        self.path = store / "issues.jsonl"
        self.address = address

    def issue(self) -> Issue:
        issue = JSONLStorage(str(self.path)).get("farm-gate")
        assert issue
        return issue

    def update(self, name: str, **values: object) -> None:
        JSONLStorage(str(self.path)).update(f"farm-{name}", dict(values))


@pytest.fixture
def farm(tmp_path: Path) -> Generator[_Farm]:
    store = StoreFile(tmp_path, "farm")
    store.add("gate", "Mend the gate")
    store.add("barn", "Paint the barn", days=2)
    store.add("well", "Clean the well", days=3)
    store.depend("farm-well", "farm-gate")
    path = store.save()
    with running(Stores([("farm", path)])) as address:
        yield _Farm(path, address)


def _menu(page: Page, field: str) -> Locator:
    return page.locator(f".read .ed-{field}")


def _open(page: Page, field: str) -> Locator:
    menu = _menu(page, field)
    menu.locator("summary").click()
    return menu


@pytest.mark.parametrize("path", [_ISSUE, _LIST, _BOARD])
def test_each_field(page: Page, farm: _Farm, path: str) -> None:
    page.goto(farm.address + path)
    page.evaluate("window.same = true")
    for field, name, shown in (
        ("priority", "P0 critical", "P0"),
        ("type", "bug", "bug"),
        ("status", "in progress", "in progress"),
    ):
        menu = _open(page, field)
        menu.get_by_role("button", name=name, exact=True).click()
        expect(menu.locator("summary .w")).to_have_text(shown)
        expect(menu).not_to_have_attribute("open", "")
        expect(menu.locator("summary")).to_be_focused()
        expect(menu.locator("[aria-pressed=true]")).to_have_text(name)
    issue = farm.issue()
    assert (issue.priority, issue.issue_type.value) == (0, "bug")
    assert issue.status == Status.IN_PROGRESS
    if path != _ISSUE:
        row = page.locator(".mid .it", has_text="Mend the gate")
        expect(row).to_contain_text("P0, bug")
    if path == _BOARD:
        card = page.locator("[data-col=doing] .it", has_text="Mend the gate")
        expect(card).to_be_visible()
        expect(page.locator("[data-col=doing] h2")).to_contain_text("1")
    assert page.evaluate("window.same")


def test_keyboard(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    menu = _menu(page, "priority")
    menu.locator("summary").focus()
    page.keyboard.press("Enter")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(menu.locator("summary .w")).to_have_text("P0")
    expect(menu.locator("summary")).to_be_focused()
    page.keyboard.press("Enter")
    expect(menu).to_have_attribute("open", "")
    page.keyboard.press("Escape")
    expect(menu).not_to_have_attribute("open", "")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_accessibility_of_an_open_menu(page: Page, farm: _Farm, scheme: str) -> None:
    page.emulate_media(color_scheme="dark" if scheme == "dark" else "light")
    page.goto(farm.address + _ISSUE)
    menu = _open(page, "status")
    menu.get_by_role("button", name="add reason").click()
    check_accessibility(page)


def test_closed_closes_at_once(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _BOARD)
    ready = page.locator("[data-col=ready] .it", has_text="Mend the gate")
    expect(ready).to_have_count(1)
    menu = _open(page, "status")
    menu.get_by_role("button", name="closed", exact=True).click()
    expect(menu.locator("summary .w")).to_have_text("closed")
    expect(ready).to_have_count(0)
    expect(menu.locator(".ask")).to_have_count(0)
    assert farm.issue().closed_reason is None


@pytest.mark.parametrize("width", [1440, 900, 390])
def test_a_reason(page: Page, farm: _Farm, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(farm.address + _ISSUE)
    menu = _open(page, "status")
    menu.get_by_role("button", name="add reason").click()
    field = menu.get_by_label("Close reason")
    expect(field).to_be_focused()
    box = menu.locator("form").bounding_box()
    assert box
    assert box["x"] >= 0
    assert box["x"] + box["width"] <= width
    page.keyboard.type("Mended with wire.")
    page.keyboard.press("Escape")
    expect(field).to_be_hidden()
    assert farm.issue().status == Status.OPEN
    menu.locator("summary").click()
    expect(field).to_be_hidden()
    menu.get_by_role("button", name="add reason").click()
    expect(field).to_have_value("")
    page.keyboard.type("Mended with rope.")
    page.keyboard.press("Enter")
    expect(page.locator(".read .why")).to_contain_text("Mended with rope.")
    assert farm.issue().closed_reason == "Mended with rope."


def test_a_live_update_keeps_the_menu(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    menu = _open(page, "status")
    menu.get_by_role("button", name="add reason").click()
    page.keyboard.type("Half a rea")
    farm.update("gate", title="Mend the old gate", priority=1)
    expect(page.locator(".read > h1")).to_have_text("Mend the old gate")
    expect(_menu(page, "priority").locator("summary .w")).to_have_text("P1")
    page.keyboard.type("son")
    expect(menu.get_by_label("Close reason")).to_have_value("Half a reason")
    expect(menu).to_have_attribute("open", "")


def test_a_refused_change(page: Page, farm: _Farm) -> None:
    config = get_global_config_path()
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text("pre_write_hook = \"echo 'Not today' >&2; exit 1\"\n")
    page.goto(farm.address + _LIST)
    menu = _open(page, "status")
    menu.get_by_role("button", name="add reason").click()
    page.keyboard.type("Done.")
    with page.expect_response("**/edit/**") as answer:
        page.keyboard.press("Enter")
    assert answer.value.status == 409
    expect(page.locator(".said.on")).to_contain_text("Not today")
    expect(menu.locator("summary .w")).to_have_text("open")
    expect(menu.get_by_label("Close reason")).to_have_value("Done.")
    config.unlink()
    page.keyboard.press("Enter")
    expect(menu.locator("summary .w")).to_have_text("closed")


def test_the_saved_status_and_the_state(page: Page, farm: _Farm) -> None:
    """An open issue with an open blocker is "open", and "blocked" beside it."""
    page.goto(f"{farm.address}/i/farm?id=farm-well")
    state = page.locator(".read .state")
    expect(_menu(page, "status").locator("summary .w")).to_have_text("open")
    expect(state.locator("> .s-blocked")).to_have_text("blocked")
    menu = _open(page, "status")
    expect(menu.locator("[aria-pressed=true]")).to_have_text("open")
    menu.get_by_role("button", name="in review", exact=True).click()
    expect(menu.locator("summary .w")).to_have_text("in review")
    expect(state.locator("> .s-blocked")).to_have_count(0)


def _title(page: Page) -> tuple[Locator, Locator]:
    """Return the title and the field that is shown in its place."""
    return page.locator(".read > h1"), page.locator(".title-ed textarea")


@pytest.mark.parametrize("path", [_ISSUE, _LIST, _BOARD])
@pytest.mark.parametrize("button", [True, False])
def test_the_title(page: Page, farm: _Farm, path: str, button: bool) -> None:
    page.goto(farm.address + path)
    page.evaluate("window.same = true")
    title, field = _title(page)
    title.click()
    expect(title).to_have_css("clip-path", "inset(50%)")
    expect(field).to_be_focused()
    expect(field).to_have_value("Mend the gate")
    page.keyboard.type(" and j k d /")
    if button:
        page.get_by_role("button", name="Save").click()
    else:
        page.keyboard.press("Enter")
    expect(title).to_have_text("Mend the gate and j k d /")
    expect(field).to_be_hidden()
    expect(page).to_have_title("Mend the gate and j k d / · dogcat")
    if path != _ISSUE:
        row = page.locator(".mid .it[aria-current]")
        expect(row).to_contain_text("Mend the gate and j k d /")
    assert farm.issue().title == "Mend the gate and j k d /"
    assert page.evaluate("window.same")


@pytest.mark.parametrize("button", [True, False])
def test_a_cancelled_title(page: Page, farm: _Farm, button: bool) -> None:
    """The issue stays open on the board, where Esc otherwise closes it."""
    page.goto(farm.address + _BOARD)
    title, field = _title(page)
    title.click()
    field.fill("Something else")
    if button:
        page.get_by_role("button", name="Cancel").click()
    else:
        page.keyboard.press("Escape")
    expect(field).to_be_hidden()
    expect(title).to_have_text("Mend the gate")
    title.click()
    expect(field).to_have_value("Mend the gate")
    assert farm.issue().title == "Mend the gate"


def test_the_title_with_the_keyboard(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _ISSUE)
    title, field = _title(page)
    button = page.get_by_role("button", name="Edit the title")
    page.locator(".read .id").focus()
    page.keyboard.press("Tab")
    expect(button).to_be_focused()
    expect(title).to_have_css("outline-style", "solid")
    page.keyboard.press("Enter")
    expect(field).to_be_focused()
    page.keyboard.press("Enter")
    expect(field).to_be_hidden()
    expect(button).to_be_focused()


def test_a_refused_title(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    title, field = _title(page)
    title.click()
    for text, reason in (("", "cannot be empty"), ("x" * 501, "501")):
        field.fill(text)
        page.keyboard.press("Enter")
        expect(page.locator(".said.on")).to_contain_text(reason)
        expect(field).to_have_value(text)
        expect(field).to_be_focused()
    assert farm.issue().title == "Mend the gate"


def test_a_live_update_keeps_the_typed_title(page: Page, farm: _Farm) -> None:
    page.goto(farm.address + _LIST)
    title, field = _title(page)
    title.click()
    field.fill("Mend the wooden")
    farm.update("gate", title="Mend the old gate", priority=1)
    expect(_menu(page, "priority").locator("summary .w")).to_have_text("P1")
    page.keyboard.type(" gate")
    expect(field).to_have_value("Mend the wooden gate")
    page.keyboard.press("Enter")
    expect(title).to_have_text("Mend the wooden gate")
    issue = farm.issue()
    assert (issue.title, issue.priority) == ("Mend the wooden gate", 1)


def test_selecting_a_part_of_the_title(page: Page, farm: _Farm) -> None:
    """The text can still be copied."""
    page.goto(farm.address + _ISSUE)
    title, field = _title(page)
    box = title.bounding_box()
    assert box
    page.mouse.move(box["x"] + 5, box["y"] + 15)
    page.mouse.down()
    page.mouse.move(box["x"] + 120, box["y"] + 15, steps=4)
    page.mouse.up()
    assert page.evaluate("String(getSelection())")
    expect(field).to_be_hidden()


@pytest.mark.parametrize("width", [1440, 900, 390])
def test_the_field_has_the_height_of_its_text(
    page: Page, farm: _Farm, width: int
) -> None:
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(farm.address + _ISSUE)
    title, field = _title(page)
    title.click()
    field.fill("Mend the gate " * 12)
    assert field.evaluate("(x) => x.scrollHeight <= x.clientHeight")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    check_accessibility(page)
