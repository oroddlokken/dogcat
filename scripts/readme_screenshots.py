#!/usr/bin/env python3
"""Take the screenshots in README.md: four of ``dcat web`` and one of the CLI.

Run it with ``just readme-screenshots``. It writes an invented store to a temporary
folder and shows only that one, so no real issue can be in an image. PyPI shows the
README of every release with the images from ``main``: replace a file under the same
name, and do not rename or delete one that a release refers to.
"""

from __future__ import annotations

import io
import logging
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from playwright.sync_api import sync_playwright  # noqa: E402
from rich.console import Console  # noqa: E402
from rich.text import Text  # noqa: E402
from typer.testing import CliRunner  # noqa: E402
from web_test_helpers import StoreFile, running  # noqa: E402

from dogcat.cli import app  # noqa: E402
from dogcat.models import IssueType, Status  # noqa: E402
from dogcat.web.stores import Stores  # noqa: E402

if TYPE_CHECKING:
    from playwright.sync_api import Browser

OUT = ROOT / "static"
BUG, FEATURE, TASK = IssueType.BUG, IssueType.FEATURE, IssueType.TASK


def webshop(folder: Path) -> Path:
    """Write the invented store, and return its .dogcats folder."""
    s = StoreFile(folder, "webshop")
    login = s.add(
        "5kqa", "Accounts and login", issue_type=IssueType.EPIC, priority=1, days=6
    )
    tokens = s.add(
        "4wb3",
        "Store reset tokens",
        parent=login,
        priority=1,
        labels=["auth"],
        status=Status.IN_PROGRESS,
        days=0.02,
    )
    email = s.add(
        "1eck",
        "Send the reset email",
        parent=login,
        priority=1,
        issue_type=FEATURE,
        labels=["email"],
        days=0.2,
        description=(
            "A customer who forgot the password gets an email with a link.\n\n"
            "- The link works once, for 30 minutes.\n"
            "- An unknown address gets the same answer as a known one.\n\n"
            "Use `send_mail()` in `shop/mail.py`."
        ),
        acceptance="A test requests a reset and follows the link.",
        comments=[
            "The mail queue already retries, so this needs no retry of its own.",
            "Good. Please use the short template, not the one with the banner.",
        ],
    )
    s.records[-1]["comments"][0]["author"] = "claude"
    form = s.add(
        "8dme",
        "Form for a new password",
        parent=login,
        issue_type=FEATURE,
        labels=["auth"],
        days=2,
    )
    limit = s.add("3vhc", "Limit login attempts", parent=login, labels=["auth"], days=1)
    lockout = s.add("9tpx", "Tell a customer who is locked out", parent=login, days=4)
    s.add("7rnb", "Hash passwords", parent=login, status=Status.CLOSED, days=5)
    s.add("4gwz", "Login page", parent=login, status=Status.CLOSED, days=9)
    s.depend(email, tokens)
    s.depend(form, email)
    s.depend(lockout, limit)

    s.add(
        "1or8",
        "Login fails when the password ends with a space",
        issue_type=BUG,
        priority=0,
        labels=["auth"],
        days=0.05,
    )
    s.add("6cya", "Show delivery time in the cart", issue_type=FEATURE, days=3)
    s.add("0fsu", "Compress product photos", priority=3, labels=["images"], days=12)
    s.add(
        "5bte",
        "Total is wrong with two discounts",
        issue_type=BUG,
        priority=1,
        status=Status.IN_PROGRESS,
        labels=["cart"],
        days=0.1,
    )
    s.add(
        "8mzk",
        "Search ignores accents",
        issue_type=BUG,
        status=Status.IN_REVIEW,
        labels=["search"],
        days=0.3,
    )
    s.add(
        "1xge",
        "Print an invoice",
        issue_type=FEATURE,
        status=Status.IN_REVIEW,
        days=1.2,
    )
    s.add("7qdo", "Gift cards", priority=4, status=Status.DEFERRED, days=30)
    for number, title in enumerate(
        ("Sort by price", "Empty cart page", "Move to HTTPS", "Add a sitemap")
    ):
        s.add(f"3c{number}a", title, status=Status.CLOSED, days=4 + 3 * number)
    return s.save()


# Per repo: ID, title, type, priority, status, labels and days since the last change.
OTHER_REPOS: dict[str, list[tuple[str, str, IssueType, int, Status, str, float]]] = {
    "api-gateway": [
        ("7hqa", "Rate limit per API key", FEATURE, 1, Status.IN_PROGRESS, "api", 0.06),
        ("2mfd", "Return 429, not 500", BUG, 1, Status.OPEN, "api", 0.4),
        ("9cxe", "Log slow requests", TASK, 3, Status.OPEN, "logging", 6),
        ("4tua", "Drop the v1 routes", TASK, 2, Status.CLOSED, "api", 2),
    ],
    "auth-service": [
        ("3nwk", "Rotate signing keys", TASK, 1, Status.OPEN, "security", 0.8),
        ("8rjb", "Log in with GitHub", FEATURE, 2, Status.IN_REVIEW, "oauth", 0.2),
        ("5yde", "Session ends too early", BUG, 1, Status.CLOSED, "sessions", 1),
    ],
    "dashboard": [
        ("2yk3", "Crash on mobile Safari", BUG, 0, Status.IN_PROGRESS, "mobile", 0.01),
        ("6pve", "Dark mode", FEATURE, 2, Status.IN_REVIEW, "ux", 1.4),
        ("1gzs", "Export a chart as CSV", FEATURE, 3, Status.OPEN, "charts", 9),
    ],
    "servers": [
        ("4kbt", "Move backups to a new region", TASK, 1, Status.OPEN, "backup", 2),
        ("0wqm", "Upgrade Postgres", TASK, 2, Status.OPEN, "database", 5),
        ("7jcf", "Alert when a disk is full", TASK, 2, Status.IN_REVIEW, "alerts", 0.5),
    ],
    "mobile-app": [
        ("5vra", "Push notifications", FEATURE, 2, Status.OPEN, "ios", 3),
        ("3ezh", "Work offline", FEATURE, 2, Status.IN_PROGRESS, "sync", 0.15),
        ("9lun", "Photo upload stops at 99%", BUG, 1, Status.OPEN, "android", 0.6),
    ],
    "docs-site": [
        ("6sgo", "Fix broken links", TASK, 3, Status.OPEN, "links", 14),
        ("2dxi", "Getting started page", TASK, 2, Status.CLOSED, "guide", 7),
    ],
}


def other_repos(folder: Path) -> list[tuple[str, Path]]:
    """Write the stores that are shown together with the webshop."""
    stores: list[tuple[str, Path]] = []
    for name, issues in OTHER_REPOS.items():
        s = StoreFile(folder / name, name)
        ids: dict[str, str] = {}
        for short_id, title, kind, priority, status, label, days in issues:
            ids[short_id] = s.add(
                short_id,
                title,
                issue_type=kind,
                priority=priority,
                status=status,
                labels=[label],
                days=days,
            )
        if name == "servers":
            s.depend(ids["0wqm"], ids["4kbt"])
        if name == "mobile-app":
            s.depend(ids["5vra"], ids["3ezh"])
        stores.append((name, s.save()))
    return stores


def web_images(
    browser: Browser, stores: Stores, shots: list[tuple[str, str, int, int]]
) -> None:
    """Take pages of ``dcat web``, in light and dark: name, path, width and height."""
    with running(stores) as address:
        for theme in ("light", "dark"):
            context = browser.new_context(
                color_scheme="dark" if theme == "dark" else "light",
                device_scale_factor=2,
            )
            page = context.new_page()
            for name, path, width, height in shots:
                page.set_viewport_size({"width": width, "height": height})
                page.goto(address + path)
                page.evaluate("document.fonts.ready")
                closed = page.locator('[data-col="closed"] h2 button')
                if closed.count() and closed.get_attribute("aria-expanded") == "true":
                    closed.click()
                    page.mouse.move(0, 0)
                    page.evaluate("document.activeElement.blur()")
                if name == "issue":
                    # The page scrolls the list to the open issue, which cuts a row.
                    page.evaluate(
                        "document.querySelectorAll('*').forEach((x) => {"
                        " if (x.scrollTop) x.scrollTop = 0; })"
                    )
                page.screenshot(
                    path=OUT / f"dcat-web-{name}-{theme}.png", animations="disabled"
                )
            context.close()


def cli_image(browser: Browser, store: Path) -> None:
    """Run ``dcat list --tree`` on the store, and draw its output as a terminal."""
    os.chdir(store.parent)
    result = CliRunner().invoke(
        app, ["list", "--tree"], color=True, catch_exceptions=False
    )
    text = Text.from_ansi(f"$ dcat list --tree\n{result.output.rstrip()}")
    width = max(line.cell_len for line in text.split())
    console = Console(record=True, width=width, file=io.StringIO(), force_terminal=True)
    console.print(text)
    svg = console.export_svg(title="")
    # The SVG loads its font from a CDN. Use one of this machine.
    svg = re.sub(r"@font-face\s*\{.*?\}", "", svg, flags=re.DOTALL)
    svg = svg.replace("Fira Code", "Menlo, DejaVu Sans Mono")
    page = browser.new_page(
        viewport={"width": 1200, "height": 800}, device_scale_factor=2
    )
    page.set_content(f"<style>body{{margin:0}}svg{{display:block}}</style>{svg}")
    page.locator("svg").first.screenshot(
        path=OUT / "dcat-cli-tree.png", omit_background=True
    )
    page.close()


def main() -> None:
    """Take every image."""
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    with tempfile.TemporaryDirectory() as folder:
        store = webshop(Path(folder) / "webshop")
        single = Stores([("webshop", store)], single=True)
        several = Stores([("webshop", store), *other_repos(Path(folder))])
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            web_images(
                browser,
                single,
                [
                    ("board", "/", 1060, 600),
                    ("issue", "/i/webshop?id=webshop-1eck", 1060, 860),
                    ("graph", "/graph", 1340, 560),
                ],
            )
            web_images(browser, several, [("repos", "/board", 1340, 760)])
            cli_image(browser, store)
            browser.close()
        os.chdir(ROOT)
    for path in sorted((*OUT.glob("dcat-web-*-*.png"), OUT / "dcat-cli-tree.png")):
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
