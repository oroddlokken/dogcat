"""Tests that ``just web-compare`` works with ``dcat web``.

scripts/compare_pages.py is a copy that is maintained, and tested, elsewhere. These
tests are for what it needs from ``dcat web``, and for the options in the recipe.
"""

from __future__ import annotations

import http.client
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

import compare_pages as cp
import pytest
from playwright.sync_api import expect

if TYPE_CHECKING:
    from collections.abc import Generator

    from playwright.sync_api import Page

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def comparing(folder: Path, upstream: str, page: str = "/") -> Generator[int]:
    """Compare with --read-only on ports that are free, and give the index port."""
    # Other tests look for ports at the same time. The servers listen on all their ports
    # or on none, so a port that is free here cannot be taken before they use it.
    for port in range(20000, 32000, 97):
        try:
            servers, _ = cp.start_servers(folder, upstream, port, page, read_only=True)
        except cp.PortError:
            continue
        break
    else:
        pytest.fail("no free ports")
    try:
        yield port
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


def test_the_recipe_has_the_address_of_dcat_web_and_is_read_only() -> None:
    recipe = (ROOT / "justfile").read_text(encoding="utf-8").split("web-compare ")[1]
    command = recipe.splitlines()[1]
    assert "--upstream http://127.0.0.1:48042 " in command
    # dcat web lets this machine edit, and a request through a panel comes from it.
    assert "--read-only " in command
    # Last, so that an option of the user replaces the one in the recipe.
    assert command.endswith('"$@"')


def test_an_edit_through_a_panel_is_refused(tmp_path: Path, several_repos: str) -> None:
    with comparing(tmp_path, several_repos) as port:
        connection = http.client.HTTPConnection("127.0.0.1", port + 1, timeout=10)
        try:
            connection.request("POST", "/edit/orchard?id=any", body=b"{}")
            assert connection.getresponse().status == 405
        finally:
            connection.close()


@pytest.mark.browser
def test_panels_show_the_variants_and_keep_the_place_in_a_pane(
    tmp_path: Path, several_repos: str, page: Page
) -> None:
    (tmp_path / "B-red.css").write_text("/* Red titles */\n.it b { color: red }")
    (tmp_path / "C-mark.js").write_text('document.body.dataset.mark = "yes";')
    with comparing(tmp_path, several_repos, "/closed") as port:
        page.goto(f"http://127.0.0.1:{port}/")
        panel = [page.frame_locator(f'iframe[data-n="{n}"]') for n in range(1, 4)]
        for x in panel:
            expect(x.locator(".it").first).to_be_attached()
        # The Content-Security-Policy of dcat web allows the stylesheet and the script.
        expect(panel[1].locator(".it b").first).to_have_css("color", "rgb(255, 0, 0)")
        expect(panel[2].locator("body")).to_have_attribute("data-mark", "yes")

        panel[0].locator(".mid").evaluate("x => x.scrollTo(0, 300)")
        page.wait_for_function("places.size > 0")
        page.keyboard.press("2")
        expect(page.locator("iframe.shown")).to_have_attribute("data-n", "2")
        expect(panel[1].locator(".mid")).to_have_js_property("scrollTop", 300)
        page.goto("about:blank")
