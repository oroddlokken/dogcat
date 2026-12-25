"""Pytest configuration and shared fixtures."""

import os
import shutil
import subprocess
from collections.abc import Generator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar

import pytest
import typer.testing

from dogcat import config as dogcat_config
from dogcat import global_config
from dogcat.storage import JSONLStorage

if TYPE_CHECKING:
    from typing import Any

    from playwright.sync_api import Browser, ConsoleMessage, Page

T = TypeVar("T")

# Textual reads this when it is first imported. The TUI tests assert on the final state,
# not on the frames between.
os.environ.setdefault("TEXTUAL_ANIMATIONS", "none")

# CliRunner.invoke builds every dcat command again on each call, which is most of the
# time of a CLI test. The app is in the value so that its id is not used again.
_build_command = typer.testing._get_command  # pyright: ignore[reportPrivateImportUsage]
_commands: "dict[int, tuple[typer.Typer, Any]]" = {}


def _cached_command(app: typer.Typer) -> "Any":
    """Return the command tree of ``app``, built once per process."""
    if id(app) not in _commands:
        _commands[id(app)] = (app, _build_command(app))
    return _commands[id(app)][1]


typer.testing._get_command = _cached_command  # pyright: ignore[reportPrivateImportUsage]  # ty: ignore[invalid-assignment]

# Environment variables that eliminate per-repo git config calls and skip
# system/global config lookups, saving 2 subprocess calls per git_repo fixture
# and speeding up every subsequent git operation.
_GIT_TEST_ENV = {
    **os.environ,
    "GIT_CONFIG_NOSYSTEM": "1",
    "HOME": "/dev/null",
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
    "GIT_TERMINAL_PROMPT": "0",
}


def pytest_addoption(parser: pytest.Parser) -> None:
    """Add ``--shard``, with which CI divides the browser tests between jobs."""
    parser.addoption("--shard", metavar="I/N", help="run part I of N of the tests")


def split_shard(items: "list[T]", shard: str) -> "tuple[list[T], list[T]]":
    """Return the items of a shard such as ``1/2``, and the items of the others."""
    try:
        index, count = (int(part) for part in shard.split("/"))
    except ValueError:
        index = count = 0
    if not 1 <= index <= count:
        msg = f"--shard must be I/N with I from 1 to N, not {shard!r}"
        raise pytest.UsageError(msg)
    kept = items[index - 1 :: count]
    others = [item for n, item in enumerate(items) if n % count != index - 1]
    return kept, others


# Last, so that the tests that -m leaves out are not counted.
@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    """Keep the tests of the shard."""
    shard = config.getoption("--shard")
    if shard:
        items[:], others = split_shard(items, shard)
        config.hook.pytest_deselected(items=others)


@pytest.fixture(autouse=True)
def _isolate_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Run every test from a pristine temp cwd.

    Storage and config resolution walk up from the current directory,
    so tests run from the checkout inherit the developer's real
    filesystem context: an untracked .dogcatrc above (or at) the
    checkout root redirects every walk-up, failing tests in bulk and — via
    the repo's local config — making tests WRITE to the real
    .dogcats/config.local.toml. Tests that need a specific cwd chdir
    themselves.
    """
    monkeypatch.chdir(tmp_path)


@pytest.fixture(autouse=True)
def _isolate_xdg_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent tests from writing to the real ~/.cache/dogcat/."""
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg-cache"))


@pytest.fixture(autouse=True)
def _isolate_global_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests away from the developer's real ~/.config/dogcat/config.toml.

    Without this, a machine with ``default_storage`` configured would
    make tests resolve to — and write issues into — the real shared
    store. Also resets the process-global "resolved via global
    fallback" marker between tests.
    """
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg-config"))
    global_config.reset_resolution_state()


@pytest.fixture(autouse=True)
def _clear_config_caches() -> None:
    """Empty dogcat.config's per-process memos before each test.

    The memos are module-level variables and are not cleared when a test ends. They key
    on a stat signature, so a fresh tmp_path never collides — but a test that creates a
    git repo, or a .dogcatrc, under a directory an earlier test already queried would
    read the earlier answer.
    """
    dogcat_config.clear_caches()


@pytest.fixture
def temp_dogcats_dir(tmp_path: Path) -> Path:
    """Create a temporary .dogcats directory for testing."""
    dogcats_path = tmp_path / ".dogcats"
    dogcats_path.mkdir()
    return dogcats_path


@pytest.fixture
def temp_workspace(tmp_path: Path) -> Path:
    """Create a temporary workspace directory for testing."""
    return tmp_path


@dataclass
class GitRepo:
    """A temporary git repository with dogcats initialized."""

    path: Path
    dogcats_dir: Path
    storage_path: Path

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        """Run a git command in this repo."""
        return subprocess.run(
            ["git", *args],
            cwd=self.path,
            capture_output=True,
            text=True,
            check=check,
            env=_GIT_TEST_ENV,
        )

    def storage(self) -> JSONLStorage:
        """Create a fresh JSONLStorage instance pointing at this repo's JSONL file."""
        return JSONLStorage(str(self.storage_path))

    def commit_all(self, message: str) -> None:
        """Stage all changes and commit."""
        self.git("add", "-A")
        self.git("commit", "-m", message)

    def create_branch(self, name: str) -> None:
        """Create and switch to a new branch from current HEAD."""
        self.git("checkout", "-b", name)

    def switch_branch(self, name: str) -> None:
        """Switch to an existing branch."""
        self.git("checkout", name)

    def merge(self, branch: str) -> subprocess.CompletedProcess[str]:
        """Merge a branch. Returns the CompletedProcess (does not raise on conflict)."""
        return self.git("merge", branch, check=False)

    def read_jsonl_lines(self) -> list[str]:
        """Read all non-empty lines from issues.jsonl."""
        return [
            line for line in self.storage_path.read_text().splitlines() if line.strip()
        ]


@pytest.fixture(scope="session")
def _git_template_dir(tmp_path_factory: pytest.TempPathFactory) -> str:
    """Empty template dir to skip copying sample hooks during git init."""
    return str(tmp_path_factory.mktemp("git-tpl"))


@pytest.fixture(scope="session")
def _git_repo_seed(
    tmp_path_factory: pytest.TempPathFactory,
    _git_template_dir: str,
) -> Path:
    """Create the repository that ``git_repo`` copies, once per worker."""
    repo_path = tmp_path_factory.mktemp("git-seed")
    dogcats_dir = repo_path / ".dogcats"
    dogcats_dir.mkdir()
    (dogcats_dir / "issues.jsonl").touch()

    for args in (
        ["init", "-b", "main", "--template", _git_template_dir],
        ["add", "-A"],
        ["commit", "-m", "Initial commit with empty .dogcats"],
    ):
        subprocess.run(
            ["git", *args],
            cwd=repo_path,
            check=True,
            capture_output=True,
            env=_GIT_TEST_ENV,
        )
    return repo_path


@pytest.fixture
def git_repo(tmp_path: Path, _git_repo_seed: Path) -> GitRepo:
    """Create a temporary git repository with dogcats initialized."""
    shutil.copytree(_git_repo_seed, tmp_path, dirs_exist_ok=True)
    dogcats_dir = tmp_path / ".dogcats"
    return GitRepo(
        path=tmp_path,
        dogcats_dir=dogcats_dir,
        storage_path=dogcats_dir / "issues.jsonl",
    )


@pytest.fixture(scope="session")
def web_stores(tmp_path_factory: pytest.TempPathFactory) -> list[tuple[str, Path]]:
    """Return the shared stores of the browser tests. A test must not write to them."""
    from web_test_helpers import make_stores

    return make_stores(tmp_path_factory.mktemp("web"))


@pytest.fixture(scope="session")
def several_repos(web_stores: list[tuple[str, Path]]) -> Generator[str]:
    """Return the address of ``dcat web`` for all the shared stores."""
    from web_test_helpers import running

    from dogcat.web.stores import Stores

    with running(Stores(web_stores)) as address:
        yield address


@pytest.fixture(scope="session")
def single_repo(web_stores: list[tuple[str, Path]]) -> Generator[str]:
    """Return the address of ``dcat web`` for the repo ``orchard`` alone."""
    from web_test_helpers import running

    from dogcat.web.stores import Stores

    with running(Stores(web_stores[:1], single=True)) as address:
        yield address


# Not session scope: while Playwright runs, its event loop is the running one of the
# thread, and an asyncio test in the same process would fail.
@pytest.fixture(scope="module")
def web_browser() -> Generator["Browser"]:
    """Start the browser, or skip where it is not installed. In CI that is an error."""
    from playwright.sync_api import Error, sync_playwright

    name = os.environ.get("DCAT_TEST_BROWSER", "chromium")
    with sync_playwright() as playwright:
        kind = {
            "chromium": playwright.chromium,
            "firefox": playwright.firefox,
            "webkit": playwright.webkit,
        }[name]
        visible = "DCAT_TEST_VISIBLE" in os.environ
        try:
            browser = kind.launch(headless=not visible, slow_mo=400 if visible else 0)
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            message = f"No browser. Run: uv run playwright install {name}"
            if os.environ.get("CI"):
                pytest.fail(message)
            pytest.skip(message)
        yield browser
        browser.close()


@pytest.fixture
def page(web_browser: "Browser") -> Generator["Page"]:
    """Return a new page without cookies. An error in its JavaScript fails the test."""
    context = web_browser.new_context(viewport={"width": 1440, "height": 900})
    context.set_default_timeout(8000)
    page = context.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def log(message: "ConsoleMessage") -> None:
        # The browser writes these itself: for a page with status 404, for a change
        # that the server refuses, and when the server of a test stops while an open
        # page asks for the version.
        stopped = "net::ERR_" in message.text and message.location["url"].endswith(
            "/version"
        )
        refused = (
            "Failed to load" in message.text and "/edit/" in message.location["url"]
        )
        if (
            message.type == "error"
            and not refused
            and "404 (NOT FOUND)" not in message.text
            and not stopped
        ):
            errors.append(message.text)

    page.on("console", log)
    yield page
    context.close()
    assert not errors
