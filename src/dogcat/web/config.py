"""Which repos ``dcat web`` shows: ``--depth``, dogcatweb.toml or the current repo.

The parent process of ``--reload`` imports this module, so at module scope it imports
only the standard library and ``dogcat.web.address``.
"""

from __future__ import annotations

import ipaddress
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from dogcat.web.address import short_path

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from dogcat.find_stores import FoundStore
    from dogcat.web.address import Network

WEB_CONFIG_FILENAME = "dogcatweb.toml"
DEFAULT_FOLDER_DEPTH = 2
EXCLUDE_NEEDS_DEPTH = (
    f"--exclude needs --depth. For the folders of a {WEB_CONFIG_FILENAME}, "
    "use the exclude key in the file."
)
AGENTS_VARIABLE = "DCAT_WEB_AGENTS"
# The agent harnesses that can be turned on. Each has an adapter in agents.py, which the
# parent process of --reload must not import.
HARNESSES = ("claude-code", "vibe")
_KEYS = ("host", "port", "agents", "allow_edit", "folder")
_FOLDER_KEYS = ("path", "depth", "exclude", "name", "email")


class ConfigError(Exception):
    """The repos cannot be chosen. The message is shown to the user."""


class Folder(NamedTuple):
    """One ``[[folder]]`` table: a repo, or a folder that contains repos."""

    path: Path
    depth: int = DEFAULT_FOLDER_DEPTH
    exclude: tuple[str, ...] = ()
    name: str | None = None
    email: str | None = None


class Identity(NamedTuple):
    """Where the user's identity in a repo is found.

    ``folder`` is the folder of the repo. With a ``.dogcatrc`` the store can be in
    another repo, which has an identity of its own.
    """

    folder: Path
    email: str | None = None


@dataclass(frozen=True)
class WebConfig:
    """The content of a dogcatweb.toml. ``warnings`` has a text per unknown key."""

    host: str | None = None
    port: int | None = None
    agents: tuple[str, ...] = ()
    allow_edit: tuple[str, ...] = ()
    folders: tuple[Folder, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class Choice:
    """The repos to show.

    Attributes:
        sources: A unique name and the .dogcats folder, per repo.
        scope: What another ``dcat web`` names when it finds this one on its port.
        identities: Where the user's identity is found, per name in ``sources``.
        single: Whether to show the pages of a single repo.
        config: The content of the file that was read. With ``--depth`` it has only the
        current folder, and for a single repo it is empty.
    """

    sources: list[tuple[str, Path]]
    scope: str
    identities: dict[str, Identity]
    single: bool = False
    config: WebConfig = field(default_factory=WebConfig)

    @property
    def folders(self) -> list[tuple[str, Path]]:
        """A repo name and a folder of that repo, for each folder that a repo has.

        With a ``.dogcatrc`` the store is in another folder than the repo.
        """
        own = [(name, x.folder) for name, x in self.identities.items()]
        return [*own, *((name, path.parent) for name, path in self.sources)]


def load_config(path: Path) -> WebConfig:
    """Read a dogcatweb.toml.

    Raises:
        ConfigError: When it is not valid TOML, or a value has the wrong type.
    """
    shown = short_path(path)
    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
    except OSError as exc:
        msg = f"{shown} cannot be read: {exc.strerror}"
        raise ConfigError(msg) from exc
    except ValueError as exc:  # TOMLDecodeError and UnicodeDecodeError
        msg = f"{shown} is not valid TOML: {exc}"
        raise ConfigError(msg) from exc

    def check(ok: bool, text: str) -> None:
        if not ok:
            msg = f"{shown}: {text}"
            raise ConfigError(msg)

    warnings = [
        f"{shown} has an unknown key: {key}" for key in data if key not in _KEYS
    ]
    host, port = data.get("host"), data.get("port")
    check(
        host is None or (isinstance(host, str) and bool(host)),
        "host is not a string, or is empty",
    )
    check(port is None or type(port) is int, "port is not a whole number")
    agents: Any = data.get("agents", [])
    allow_edit: Any = data.get("allow_edit", [])
    for key, names in (("agents", agents), ("allow_edit", allow_edit)):
        check(
            isinstance(names, list)
            and all(isinstance(x, str) for x in cast("list[Any]", names)),
            f"{key} is not a list of strings",
        )
    tables = data.get("folder", [])
    is_list = isinstance(tables, list)
    check(
        is_list and all(isinstance(x, dict) for x in cast("list[Any]", tables)),
        "folder is not a list of [[folder]] tables",
    )
    folders: list[Folder] = []
    for table in cast("list[dict[str, Any]]", tables):
        warnings += [
            f"{shown} has an unknown key in [[folder]]: {key}"
            for key in table
            if key not in _FOLDER_KEYS
        ]
        where, name = table.get("path"), table.get("name")
        email = table.get("email")
        depth = table.get("depth", DEFAULT_FOLDER_DEPTH)
        exclude: Any = table.get("exclude", [])
        if not isinstance(where, str) or not where:
            msg = f"{shown}: the path of a [[folder]] is missing, empty or not a string"
            raise ConfigError(msg)
        check(type(depth) is int and depth >= 0, f"depth of {where} is not 0 or more")
        check(
            isinstance(exclude, list)
            and all(isinstance(x, str) for x in cast("list[Any]", exclude)),
            f"exclude of {where} is not a list of strings",
        )
        check(
            name is None or (isinstance(name, str) and bool(name.strip("/ "))),
            f"name of {where} is not a string, or is empty",
        )
        check(
            email is None or (isinstance(email, str) and bool(email.strip())),
            f"email of {where} is not a string, or is empty",
        )
        try:
            full = (path.parent / Path(where).expanduser()).resolve()
        except (OSError, RuntimeError, ValueError) as exc:
            msg = f"{shown}: the path {where} cannot be used: {exc}"
            raise ConfigError(msg) from exc
        folders.append(
            Folder(
                full,
                depth,
                tuple(cast("list[str]", exclude)),
                name.strip("/ ") if name else None,
                email.strip() if email else None,
            )
        )
    return WebConfig(
        host,
        port,
        tuple(cast("list[str]", agents)),
        tuple(cast("list[str]", allow_edit)),
        tuple(folders),
        tuple(warnings),
    )


def resolve_agents(option: str | None, file_agents: Sequence[str] = ()) -> list[str]:
    """Return the harnesses to show: the option, the variable or the file.

    The option and the variable have names with commas between them. An empty option
    turns off what the variable or the file turns on.

    Raises:
        ConfigError: For a name that is not in ``HARNESSES``.
    """
    text = os.environ.get(AGENTS_VARIABLE) if option is None else option
    names = list(file_agents) if text is None else text.split(",")
    chosen = list(dict.fromkeys(name.strip() for name in names if name.strip()))
    for name in chosen:
        if name not in HARNESSES:
            known = ", ".join(HARNESSES)
            msg = f"Unknown agent harness: {name}. Known: {known}."
            raise ConfigError(msg)
    return chosen


def resolve_editors(
    option: Sequence[str] | None, file_networks: Sequence[str] = ()
) -> list[Network]:
    """Return the networks whose clients can change issues: the option, or the file.

    A single address is a network too, and so is ``10.0.0.5/24``.

    Raises:
        ConfigError: For a text that is not a network.
    """
    found: list[Network] = []
    for text in option or file_networks:
        try:
            found.append(ipaddress.ip_network(text.strip(), strict=False))
        except ValueError:
            msg = f"Not a network for --allow-edit: {text}. Use one like 10.0.0.0/8."
            raise ConfigError(msg) from None
    return found


def _find_config(depth: int | None) -> tuple[Path | None, FoundStore | None]:
    """Return the dogcatweb.toml to read, or else the repo to show, or neither."""
    here = Path.cwd()
    if depth is not None:
        return None, None
    if (here / WEB_CONFIG_FILENAME).is_file():
        return here / WEB_CONFIG_FILENAME, None

    from dogcat.find_stores import find_store_above
    from dogcat.global_config import get_global_config_path

    if store := find_store_above(here):
        return None, store
    path = get_global_config_path().with_name(WEB_CONFIG_FILENAME)
    return (path if path.is_file() else None), None


def read_address(depth: int | None) -> tuple[str | None, int | None]:
    """Return the host and port of the file, for the parent process of ``--reload``.

    An error in the code that is being developed gives no address. The parent then uses
    the default, and the child reports the error.

    Raises:
        ConfigError: When the file is not valid.
    """
    try:
        path, _ = _find_config(depth)
    except Exception:
        return None, None
    config = load_config(path) if path else WebConfig()
    return config.host, config.port


def choose(
    depth: int | None, warn: Callable[[str], None], exclude: Sequence[str] = ()
) -> Choice:
    """Return the repos for ``--depth``, or for the file, or the current repo.

    ``exclude`` has the patterns of ``--exclude``, and is only used with ``depth``.

    Raises:
        ConfigError: When the file is not valid, or when there are no repos.
        SystemExit: When a ``.dogcatrc`` in the current folder or above is broken.
    """
    from dogcat.find_stores import find_stores, unique_names

    here = Path.cwd()
    path, store = _find_config(depth)
    if store:
        name = store.folder.name
        return Choice(
            [(name, store.store)],
            short_path(store.folder),
            {name: Identity(store.folder)},
            single=True,
        )
    if depth is not None:
        config = WebConfig(folders=(Folder(here, depth, tuple(exclude)),))
        scope, missing = short_path(here), f"in {short_path(here)}, depth {depth}."
    elif path:
        config, scope = load_config(path), short_path(path)
        missing = f"in the folders of {scope}."
    else:
        msg = (
            "No .dogcats folder here or above. "
            "Use 'dcat web --depth 2' for the repos below."
        )
        raise ConfigError(msg)
    for text in config.warnings:
        warn(text)

    found: dict[Path, Path] = {}  # store to the folder it was found in
    names: dict[Path, str] = {}
    emails: dict[Path, tuple[int, str]] = {}  # store to the depth of the table's path
    for folder in config.folders:
        if not folder.path.is_dir():
            warn(f"{short_path(folder.path)} does not exist or is not a folder")
            continue
        stores = find_stores(
            folder.path,
            folder.depth,
            exclude=folder.exclude,
            search_upward=False,
            warn=warn,
        )
        for item in stores:
            found.setdefault(item.store, item.folder)
            size = len(folder.path.parts)
            # A repo below two tables gets the email of the one closest to it.
            if folder.email and size > emails.get(item.store, (0, ""))[0]:
                emails[item.store] = size, folder.email
        if folder.name is None:
            continue
        own = next((x.store for x in stores if x.folder == folder.path), None)
        if own is None:
            warn(f"{short_path(folder.path)} is not a repo, so its name is not used")
        else:
            names[found[own]] = folder.name
    if not found:
        msg = f"No dogcat repos {missing}"
        raise ConfigError(msg)
    unique = unique_names(list(found.values()), names)
    for name in sorted({x for x in names.values() if x not in unique}):
        warn(f"{scope} has several folders with the name {name}")
    identities = {
        name: Identity(folder, emails[store][1] if store in emails else None)
        for name, (store, folder) in zip(unique, found.items(), strict=True)
    }
    sources = list(zip(unique, found, strict=True))
    return Choice(sources, scope, identities, config=config)
