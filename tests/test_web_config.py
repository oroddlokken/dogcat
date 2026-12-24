"""Tests for ``-C``, ``--depth``, ``--allow-host`` and dogcatweb.toml."""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from cli_test_helpers import _create_issue, _init_with_namespace

from dogcat.find_stores import unique_names
from dogcat.models import Issue
from dogcat.storage import JSONLStorage
from dogcat.web import reloader
from dogcat.web.address import bind, is_trusted, resolve_address, trusted_hosts
from dogcat.web.config import Choice, ConfigError, choose, read_address
from dogcat.web.stores import Stores

if TYPE_CHECKING:
    from collections.abc import Generator

    from dogcat.web.stores import Repo

_RELOADER = [sys.executable, "-m", "dogcat.web.reloader", "--port", "0"]


@pytest.fixture
def base(tmp_path: Path) -> Path:
    folder = tmp_path / "base"
    for name in ("api", "tools/deploy", "a/b/deep"):
        store = folder / name / ".dogcats"
        store.parent.mkdir(parents=True)
        _init_with_namespace(store, store.parent.name)
        _create_issue(store, f"Issue of {store.parent.name}")
    return folder


@contextmanager
def _running(command: list[str], cwd: Path, **env: str) -> Generator[tuple[str, Path]]:
    """Start the command, and give the address and the file with its stderr."""
    errors = cwd / "stderr.txt"
    with errors.open("w") as file:
        process = subprocess.Popen(
            command,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=file,
            text=True,
            env={**os.environ, **env},
        )
        try:
            assert process.stdout is not None
            address = process.stdout.readline().strip()
            assert address, errors.read_text()
            yield address, errors
        finally:
            process.terminate()
            process.communicate(timeout=10)


def _get(address: str, host: str) -> int:
    request = urllib.request.Request(address, headers={"Host": host})  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=20) as answer:  # noqa: S310
            return answer.status
    except urllib.error.HTTPError as error:
        return error.code


def _choose(
    text: str, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Choice, list[str]]:
    """Choose the repos in ``folder`` with this dogcatweb.toml."""
    folder.mkdir(exist_ok=True)
    (folder / "dogcatweb.toml").write_text(text)
    monkeypatch.chdir(folder)
    warnings: list[str] = []
    return choose(None, warnings.append), warnings


def _names(choice: Choice) -> list[str]:
    return [name for name, _ in choice.sources]


def _page(command: list[str], cwd: Path) -> str:
    process = subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE, text=True)
    try:
        assert process.stdout is not None
        address = process.stdout.readline().strip()
        assert address
        with urllib.request.urlopen(address, timeout=20) as answer:  # noqa: S310
            return answer.read().decode()
    finally:
        process.terminate()
        process.communicate(timeout=10)


@pytest.mark.parametrize("reloading", [True, False])
def test_folder_and_depth(base: Path, tmp_path: Path, reloading: bool) -> None:
    plain = [sys.executable, "-m", "dogcat", "-C", str(base), "web", "--port", "0"]
    command = [*_RELOADER, "-C", str(base)] if reloading else plain
    page = _page([*command, "--depth", "2"], tmp_path)
    assert "Issue of api" in page
    assert "Issue of deploy" in page
    assert "Issue of deep" not in page


def test_folder_of_one_repo(base: Path, tmp_path: Path) -> None:
    page = _page([*_RELOADER, f"--repo={base / 'api'}"], tmp_path)
    assert "Issue of api" in page
    assert "Issue of deploy" not in page


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["-C", "missing"], "No such file"),
        (["-C", ".", "--depth", "2"], "No dogcat repos"),
    ],
)
def test_nothing_to_show(tmp_path: Path, args: list[str], message: str) -> None:
    result = subprocess.run(
        [*_RELOADER, *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 1
    assert message in result.stderr


@pytest.mark.parametrize("reloading", [True, False])
def test_allow_edit_is_checked_at_startup(base: Path, reloading: bool) -> None:
    """The parent process of ``just web`` passes every network on to the child."""
    plain = [sys.executable, "-m", "dogcat", "web", "--port", "0"]
    command = [*(_RELOADER if reloading else plain), "--allow-edit", "10.0.0.0/8"]
    with _running(command, base / "api") as (address, _):
        assert _get(address, "localhost") == 200
    result = subprocess.run(
        [*command, "--allow-edit", "laptop"],
        cwd=base / "api",
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 1
    assert "Not a network for --allow-edit: laptop" in result.stderr


def test_unique_names() -> None:
    folders = [Path("/x/git/api"), Path("/x/work/api"), Path("/x/git/web")]
    assert unique_names(folders) == ["git/api", "work/api", "web"]
    assert unique_names([Path("/x/git/api")]) == ["api"]
    assert unique_names([Path("/api"), Path("/x/api")]) == ["api", "x/api"]


def test_unique_names_with_chosen_names() -> None:
    api, work, web = Path("/x/git/api"), Path("/x/work/api"), Path("/x/git/web")
    assert unique_names([api, web], {web: "api"}) == ["git/api", "api"]
    same = unique_names([api, work, web], {api: "main", work: "main"})
    assert same == ["main (git/api)", "main (work/api)", "web"]


def test_allowed_names() -> None:
    hosts = trusted_hosts("10.0.0.5", ["Laptop.example:48042", "fd7a::1", ""])
    for name in ("laptop.example", "LAPTOP.example:1", "[fd7a::1]:1", "10.0.0.5"):
        assert is_trusted(name, hosts), name
    for name in ("other.example", "example", ""):
        assert not is_trusted(name, hosts), name


@pytest.mark.parametrize("reloading", [True, False])
def test_allow_host_option(base: Path, reloading: bool) -> None:
    plain = [sys.executable, "-m", "dogcat", "web", "--port", "0"]
    names = ["--allow-host", "laptop.example", "--allow-host", "desk.example"]
    command = [*(_RELOADER if reloading else plain), *names]
    with _running(command, base / "api") as (address, _):
        assert _get(address, "laptop.example:48042") == 200
        assert _get(address, "desk.example") == 200
        assert _get(address, "other.example") == 400


def test_allowed_name_on_the_page_with_the_traceback() -> None:
    sock = bind("127.0.0.1", 0)
    hosts = trusted_hosts("127.0.0.1", ["laptop.example"])
    server = reloader._ErrorServer(sock, hosts, "SyntaxError")
    try:
        address = f"http://127.0.0.1:{sock.getsockname()[1]}"
        assert _get(address, "laptop.example") == 500
        assert _get(address, "other.example") == 400
    finally:
        server.close()
        sock.close()


class TestFile:
    """Repos from a dogcatweb.toml."""

    def test_folders(
        self, base: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Relative paths, the default depth, exclude and name."""
        text = """
host = "localhost"
port = 5000
[[folder]]
path = "../base"
exclude = ["tools/*"]
[[folder]]
path = "../base/a/b/deep"
name = "bottom"
"""
        choice, warnings = _choose(text, tmp_path / "web", monkeypatch)
        assert sorted(_names(choice)) == ["api", "bottom"]
        assert dict(choice.sources)["api"] == (base / "api" / ".dogcats").resolve()
        assert (choice.single, warnings) == (False, [])
        assert (choice.config.host, choice.config.port) == ("localhost", 5000)

    def test_depth_zero_and_home(
        self, base: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Depth 0 is only the folder itself, and ~ is the home folder."""
        monkeypatch.setenv("HOME", str(base))
        text = (
            '[[folder]]\npath = "~/api"\ndepth = 0\n[[folder]]\npath = "~"\ndepth = 0'
        )
        choice, _ = _choose(text, tmp_path / "web", monkeypatch)
        assert _names(choice) == ["api"]
        assert not choice.single

    def test_name_for_a_repo_that_another_folder_contains(
        self, base: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The repo is shown once, with the name."""
        text = (
            f'[[folder]]\npath = "{base}"\n'
            f'[[folder]]\npath = "{base}/api"\nname = "main"'
        )
        choice, _ = _choose(text, tmp_path / "web", monkeypatch)
        assert sorted(_names(choice)) == ["deploy", "main"]

    def test_equal_names(
        self, base: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Both get the end of their path, and there is one warning."""
        text = (
            f'[[folder]]\npath = "{base}/api"\nname = "main"\n'
            f'[[folder]]\npath = "{base}/tools/deploy"\nname = "main"'
        )
        choice, warnings = _choose(text, tmp_path / "web", monkeypatch)
        assert _names(choice) == ["main (api)", "main (deploy)"]
        assert len(warnings) == 1
        assert "the name main" in warnings[0]

    def test_warnings(
        self, base: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Unknown keys, a missing folder, a name that is not used, a broken rc file."""
        (base / "broken").mkdir()
        (base / "broken" / ".dogcatrc").write_text("gone")
        text = f"""
dept = 1
[[folder]]
path = "{base}"
colour = "red"
name = "all"
[[folder]]
path = "missing"
"""
        choice, warnings = _choose(text, tmp_path / "web", monkeypatch)
        assert sorted(_names(choice)) == ["api", "deploy"]
        assert len(warnings) == 5
        for part in ("dept", "colour", "broken", "name is not used", "does not exist"):
            assert any(part in text for text in warnings), part

    def test_store_that_two_folders_share(
        self, base: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A .dogcatrc that names another repo's store adds nothing."""
        (base / "other").mkdir()
        (base / "other" / ".dogcatrc").write_text(str(base / "api" / ".dogcats"))
        text = f'[[folder]]\npath = "{base}"\ndepth = 1'
        choice, warnings = _choose(text, tmp_path / "web", monkeypatch)
        assert (_names(choice), warnings) == (["api"], [])

    @pytest.mark.parametrize(
        ("text", "message"),
        [
            ("[[folder]", "not valid TOML"),
            ("", "No dogcat repos"),
            ('[[folder]]\nname = "x"', "path of a .* is missing"),
            ('port = "many"', "port"),
            ("port = true", "port"),
            ("host = 1", "host"),
            ('folder = "x"', "folder"),
            ('[[folder]]\npath = "x"\ndepth = -1', "depth"),
            ('[[folder]]\npath = "x"\nexclude = "y"', "exclude"),
            ('[[folder]]\npath = "x"\nname = 1', "name"),
        ],
    )
    def test_errors(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        text: str,
        message: str,
    ) -> None:
        """The message names the file."""
        with pytest.raises(ConfigError, match=message) as error:
            _choose(text, tmp_path / "web", monkeypatch)
        assert "dogcatweb.toml" in str(error.value)

    def test_global_file_only_outside_a_repo(
        self, base: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A repo without a file is shown alone, and with --depth no file is read."""
        path = tmp_path / "xdg-config" / "dogcat" / "dogcatweb.toml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'port = 5000\n[[folder]]\npath = "{base}"')
        monkeypatch.chdir(tmp_path)
        assert sorted(_names(choose(None, print))) == ["api", "deploy"]
        assert read_address(None) == (None, 5000)
        monkeypatch.chdir(base / "api")
        choice = choose(None, print)
        assert (_names(choice), choice.single) == (["api"], True)
        assert read_address(None) == (None, None)
        monkeypatch.chdir(base)
        assert read_address(2) == (None, None)
        choice = choose(1, print)
        assert (_names(choice), choice.single) == (["api"], False)

    def test_exclude_option(self, base: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Each pattern of --exclude leaves out the folders that match it."""
        monkeypatch.chdir(base)
        assert sorted(_names(choose(2, print))) == ["api", "deploy"]
        assert _names(choose(2, print, ["tools/*"])) == ["api"]
        with pytest.raises(ConfigError, match="No dogcat repos"):
            choose(2, print, ["tools/*", "api"])

    def test_precedence(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Flag, variable, file, default."""
        monkeypatch.delenv("DCAT_WEB_HOST", raising=False)
        monkeypatch.delenv("DCAT_WEB_PORT", raising=False)
        assert resolve_address(None, None, "::1", 5000) == ("::1", 5000)
        assert resolve_address(None, None, None, None) == ("127.0.0.1", 48042)
        monkeypatch.setenv("DCAT_WEB_HOST", "localhost")
        monkeypatch.setenv("DCAT_WEB_PORT", "5001")
        assert resolve_address(None, None, "::1", 5000) == ("localhost", 5001)
        assert resolve_address("127.0.0.1", 5002, "::1", 5000) == ("127.0.0.1", 5002)

    @pytest.mark.parametrize("reloading", [True, False])
    def test_command_uses_the_file(
        self, base: Path, tmp_path: Path, reloading: bool
    ) -> None:
        """The address is from the file, and each warning is printed once."""
        text = f'host = "localhost"\nport = 0\ndept = 1\n[[folder]]\npath = "{base}"'
        (tmp_path / "dogcatweb.toml").write_text(text)
        module = "dogcat.web.reloader" if reloading else "dogcat"
        command = [sys.executable, "-m", module, *([] if reloading else ["web"])]
        with _running(command, tmp_path) as (address, errors):
            assert address.startswith("http://localhost:")
            assert _get(address, "localhost") == 200
            assert errors.read_text().count("unknown key: dept") == 1

    @pytest.mark.parametrize("module", ["dogcat.web.reloader", "dogcat"])
    def test_broken_file_is_a_command_error(self, tmp_path: Path, module: str) -> None:
        """No address and no traceback."""
        (tmp_path / "dogcatweb.toml").write_text("[[folder]")
        result = subprocess.run(
            [sys.executable, "-m", module, *(["web"] if module == "dogcat" else [])],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        assert (result.returncode, result.stdout) == (1, "")
        assert result.stderr.startswith("Error: ")
        assert "not valid TOML" in result.stderr
        assert result.stderr.count("\n") == 1


class TestIdentity:
    """Who counts as the user in each repo."""

    @pytest.fixture
    def repos(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """Return a folder with two git repos that have different emails."""
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
        monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        base = tmp_path / "farm"
        for name, email in (("barn", "horse@farm.example"), ("shop", "kim@shop.test")):
            self._git_repo(base / name, email)
            self._add_issue(base / name / ".dogcats", email)
        return base

    @staticmethod
    def _git_repo(folder: Path, email: str | None) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", str(folder)], check=True)
        if email:
            command = ["git", "-C", str(folder), "config", "user.email", email]
            subprocess.run(command, check=True)

    @staticmethod
    def _add_issue(store: Path, by: str) -> None:
        storage = JSONLStorage(str(store / "issues.jsonl"), create_dir=True)
        for number, name in enumerate((by, "kim@shop.test", "horse@farm.example")):
            issue = Issue(id=f"a{number}", title="Hay", namespace="x", created_by=name)
            storage.create(issue)

    @staticmethod
    def _stores(choice: Choice) -> Stores:
        return Stores(choice.sources, identities=choice.identities)

    @staticmethod
    def _mine(repo: Repo | None) -> set[str | None]:
        assert repo is not None
        return {change.by for change in repo.changes if change.by in repo.me}

    def test_each_repo_has_its_own(
        self, repos: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The email of the other repo is somebody else."""
        monkeypatch.chdir(repos)
        stores = self._stores(choose(1, print))
        assert self._mine(stores.get("barn", history=True)) == {"horse@farm.example"}
        assert self._mine(stores.get("shop", history=True)) == {"kim@shop.test"}

    def test_email_in_the_file(
        self, repos: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """It replaces the git value in every repo of the folder."""
        text = '[[folder]]\npath = "."\nemail = "me@home.test"\n'
        choice, warnings = _choose(text, repos, monkeypatch)
        assert warnings == []
        assert {repo.me for repo in self._stores(choice).repos()} == {
            frozenset({"me@home.test"})
        }

    @pytest.mark.parametrize("nearest_first", [True, False])
    def test_email_of_the_nearest_folder(
        self, repos: Path, monkeypatch: pytest.MonkeyPatch, nearest_first: bool
    ) -> None:
        """The order of the tables does not matter."""
        tables = [
            '[[folder]]\npath = "barn"\nemail = "near@farm.test"\n',
            '[[folder]]\npath = "."\nemail = "far@farm.test"\n',
        ]
        text = "".join(tables if nearest_first else tables[::-1])
        stores = self._stores(_choose(text, repos, monkeypatch)[0])
        found = {repo.name: set(repo.me) for repo in stores.repos()}
        assert found == {"barn": {"near@farm.test"}, "shop": {"far@farm.test"}}

    @pytest.mark.parametrize("value", ['""', "7"])
    def test_email_that_is_not_a_text(
        self, repos: Path, monkeypatch: pytest.MonkeyPatch, value: str
    ) -> None:
        """The error names the folder."""
        text = f'[[folder]]\npath = "barn"\nemail = {value}\n'
        with pytest.raises(ConfigError, match="email of barn"):
            _choose(text, repos, monkeypatch)

    def test_repo_without_an_email(
        self, repos: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The machine username is used, as for a change by dcat."""
        self._git_repo(repos / "mill", None)
        self._add_issue(repos / "mill" / ".dogcats", "sam")
        monkeypatch.setattr("getpass.getuser", lambda: "sam")
        monkeypatch.chdir(repos)
        stores = self._stores(choose(1, print))
        assert self._mine(stores.get("mill", history=True)) == {"sam"}

    @pytest.mark.parametrize("depth", [None, 0])
    def test_store_in_another_repo(
        self, repos: Path, monkeypatch: pytest.MonkeyPatch, depth: int | None
    ) -> None:
        """The email is from the repo with the .dogcatrc, not the one with the store."""
        self._git_repo(repos / "field", "horse@farm.example")
        (repos / "field" / ".dogcatrc").write_text("../shop/.dogcats")
        monkeypatch.chdir(repos / "field")
        stores = self._stores(choose(depth, print))
        assert self._mine(stores.repos(history=True)[0]) == {"horse@farm.example"}

    def test_git_is_started_once_per_repo(
        self, repos: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Not for each request, and not again when a store has changed."""
        asked: list[object] = []

        def user_email(cwd: object) -> str:
            asked.append(cwd)
            return "kim@shop.test"

        monkeypatch.setattr("dogcat.web.stores.user_email", user_email)
        monkeypatch.chdir(repos)
        stores = self._stores(choose(1, print))
        assert all(repo.me for repo in stores.repos())
        _create_issue(repos / "shop" / ".dogcats", "Straw")
        assert all(repo.me for repo in stores.repos())
        assert sorted(asked, key=str) == [repos / "barn", repos / "shop"]


def test_restart_does_not_repeat_the_warnings(tmp_path: Path) -> None:
    """The first child may warn, and a child that starts after a change may not."""
    code = tmp_path / "code"
    code.mkdir()
    log = tmp_path / "log"
    child = (
        "import os, sys, time; "
        f"open({str(log)!r}, 'a').write(os.environ['DCAT_WEB_RESTART'] + '.'); "
        "sys.stdin.read()"
    )
    parent = (
        "import sys; from pathlib import Path; "
        "from dogcat.web.address import bind; from dogcat.web import reloader; "
        f"reloader.run_parent([sys.executable, '-c', {child!r}], "
        f"bind('127.0.0.1', 0), watch=Path({str(code)!r}))"
    )
    process = subprocess.Popen([sys.executable, "-c", parent])
    try:
        for expected in (".", ".1."):
            end = time.monotonic() + 15
            while not log.exists() or log.read_text() != expected:
                assert time.monotonic() < end
                time.sleep(0.05)
                if expected == ".1.":
                    (code / "x.py").write_text("")
                    time.sleep(0.4)
    finally:
        process.terminate()
        process.wait(timeout=10)
