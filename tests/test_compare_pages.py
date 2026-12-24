"""Tests for scripts/compare_pages.py, which shows design variants of ``dcat web``."""

from __future__ import annotations

import errno
import http.client
import socket
import threading
from contextlib import contextmanager
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import compare_pages as cp
import pytest
from playwright.sync_api import expect

if TYPE_CHECKING:
    from collections.abc import Generator
    from http.server import ThreadingHTTPServer
    from pathlib import Path

    from playwright.sync_api import Browser, Page


@contextmanager
def comparing(folder: Path, upstream: str, **options: Any) -> Generator[int]:
    """Run the servers on ports that are free, and give the port of the index page."""
    # Other tests look for ports at the same time. The servers listen on all their ports
    # or on none, so a port that is free here cannot be taken before they use it.
    for port in range(20000, 32000, 97):
        try:
            servers, _ = cp.make_servers(
                folder, upstream=upstream, port=port, **options
            )
        except OSError as exc:
            if exc.errno != errno.EADDRINUSE:
                raise
        else:
            break
    else:
        pytest.fail("no free ports")
    for server in servers:
        threading.Thread(
            target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        ).start()
    try:
        yield port
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


def get(port: int, path: str = "/", **headers: str) -> tuple[int, Any, str]:
    """Return the status, the headers and the text of an answer."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        return response.status, response.headers, response.read().decode()
    finally:
        connection.close()


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """Return a folder with two variants."""
    (tmp_path / "B-red.css").write_text("/* Red titles\n more */\n.it b { color: red }")
    (tmp_path / "C-mark.css").write_text(".it { opacity: 1 }")
    (tmp_path / "C-mark.js").write_text(
        '// A mark on the page\ndocument.body.dataset.mark = "yes";'
    )
    (tmp_path / "notes.txt").write_text("not a variant")
    return tmp_path


def test_files_with_the_same_name_are_one_variant(folder: Path) -> None:
    (folder / "baseline.css").write_text("")
    current, red, mark = cp.find_variants(folder)
    assert (current.name, current.css, current.js) == ("current", None, None)
    assert (red.name, red.css, red.js) == ("B-red", folder / "B-red.css", None)
    assert (mark.css, mark.js) == (folder / "C-mark.css", folder / "C-mark.js")


def test_the_note_is_the_first_line_of_the_first_comment(folder: Path) -> None:
    notes = [variant.note for variant in cp.find_variants(folder)]
    assert notes == ["", "Red titles", "A mark on the page"]


def test_the_policy_only_changes_who_can_frame_the_page() -> None:
    policy = "script-src 'self'; frame-ancestors 'none'"
    assert cp.allow_frames(policy, 9000) == (
        "script-src 'self'; frame-ancestors http://*:9000"
    )


def test_a_panel_has_the_page_and_its_variant(folder: Path, several_repos: str) -> None:
    (folder / "baseline.css").write_text("p {}")
    with comparing(folder, several_repos) as port:
        current, red, mark = (get(port + n)[2] for n in (1, 2, 3))
        status, headers, css = get(port + 2, "/__compare/variant.css")
        missing = get(port + 2, "/__compare/variant.js")[0]
        (folder / "B-red.css").write_text("changed")
        changed = get(port + 2, "/__compare/variant.css")[2]
        script_type = get(port + 1, "/static/any/ui.js")[1].get_content_type()
        unknown = get(port + 1, "/no-such-page")[0]
    assert "Clean the press" in current
    assert "variant." not in current
    assert "variant.js" not in red
    assert "variant.js" in mark
    assert red.index("ui.css") < red.index("baseline.css") < red.index("variant.css")
    assert (status, missing, unknown) == (200, 404, 404)
    assert headers["Cache-Control"] == "no-store"
    assert "color: red" in css
    assert changed == "changed"
    assert "javascript" in script_type


def test_only_known_host_names_are_answered(folder: Path, several_repos: str) -> None:
    with comparing(folder, several_repos, allowed=["studio"]) as port:
        for number in (port, port + 1):
            assert get(number, Host="evil.example")[0] == 400
            assert get(number, Host=f"studio:{number}")[0] == 200
        assert f"http://studio:{port + 1}/" in get(port, Host=f"studio:{port}")[2]


def test_the_page_in_the_address_is_escaped(folder: Path, several_repos: str) -> None:
    with comparing(folder, several_repos) as port:
        text = get(port, "/?page=%22%3E%3Cscript%3E")[2]
    assert '"><script>' not in text
    assert f'src="http://127.0.0.1:{port + 1}/&quot;&gt;&lt;script&gt;"' in text


def test_a_stopped_dcat_web_is_named(folder: Path) -> None:
    # The socket is bound and does not listen: nothing answers, and the port is in use.
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        upstream = f"http://127.0.0.1:{unused.getsockname()[1]}"
        with comparing(folder, upstream) as port:
            status, _, text = get(port + 1)
    assert status == 502
    assert upstream in text
    assert "just web" in text


def test_a_folder_that_cannot_be_compared_is_an_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        cp.main([str(tmp_path / "missing")])
    assert "is not a folder" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        cp.main([str(tmp_path)])
    assert "no variants" in capsys.readouterr().err
    for number in range(cp.MAX_PANELS):
        (tmp_path / f"{number}.css").write_text("")
    with pytest.raises(SystemExit):
        cp.main([str(tmp_path)])
    assert "room for 8" in capsys.readouterr().err


def test_a_port_in_use_is_an_error(
    folder: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    started: list[ThreadingHTTPServer] = []

    class Recorded(cp._Server):  # pyright: ignore[reportPrivateUsage]
        def __init__(self, *arguments: Any) -> None:
            super().__init__(*arguments)
            started.append(self)

    monkeypatch.setattr(cp, "_Server", Recorded)
    with socket.create_server(("127.0.0.1", 0)) as used:
        first = used.getsockname()[1] - 2
        assert cp.main([str(folder), "--port", str(first)]) == 1
    assert "--port" in capsys.readouterr().err
    # Those before the used port. Another program can have one of them, so not a number.
    assert all(server.socket.fileno() == -1 for server in started)


@pytest.mark.browser
def test_the_number_keys_switch_panels_and_keep_the_place(
    folder: Path, several_repos: str, page: Page
) -> None:
    with comparing(folder, several_repos, page="/closed") as port:
        page.goto(f"http://127.0.0.1:{port}/")
        panel = [page.frame_locator(f'iframe[data-n="{n}"]') for n in range(1, 4)]
        shown = page.locator("iframe.shown")
        for x in panel:
            expect(x.locator(".it").first).to_be_attached()
        expect(panel[2].locator("body")).to_have_attribute("data-mark", "yes")
        expect(panel[1].locator(".it b").first).to_have_css("color", "rgb(255, 0, 0)")

        panel[0].locator(".mid").evaluate("x => x.scrollTo(0, 300)")
        page.wait_for_function("places.size > 0")
        page.keyboard.press("2")
        expect(shown).to_have_attribute("data-n", "2")
        expect(page.locator("#note")).to_contain_text("Red titles")
        expect(panel[1].locator(".mid")).to_have_js_property("scrollTop", 300)

        # The panel has the focus now, so its script sends the key to the index page.
        page.keyboard.press("3")
        expect(shown).to_have_attribute("data-n", "3")
        page.goto("about:blank")


@pytest.mark.browser
def test_check_reports_what_is_wrong_in_the_frames(
    folder: Path,
    several_repos: str,
    web_browser: Browser,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Playwright cannot start a second time in this thread.
    @contextmanager
    def started() -> Generator[Any]:
        yield SimpleNamespace(chromium=SimpleNamespace(launch=lambda: browser))

    browser = SimpleNamespace(new_page=web_browser.new_page, close=lambda: None)
    monkeypatch.setattr("playwright.sync_api.sync_playwright", started)
    with comparing(folder, several_repos) as port:
        address, variants = f"http://127.0.0.1:{port}", cp.find_variants(folder)
        problems, saved = cp.check(address, variants, folder / "check")
        assert problems == []
        assert len(saved) == len(variants) * len(cp.CHECK_WIDTHS)

        (folder / "B-red.css").write_text("body { width: 3000px }")
        (folder / "C-mark.js").write_text("throw new Error('no mark')")
        problems, _ = cp.check(address, variants, folder / "check")
        assert "B-red at 1440 px: the page scrolls sideways" in problems
        assert "script: no mark" in problems

        def unchanged(policy: str, _port: int) -> str:
            return policy

        monkeypatch.setattr(cp, "allow_frames", unchanged)
        problems, _ = cp.check(address, variants, folder / "check")
        assert "current at 390 px: the page is not shown" in problems
