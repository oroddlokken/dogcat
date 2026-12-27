"""Global dogcat config at $XDG_CONFIG_HOME/dogcat/config.toml.

This file is opt-in. When it sets `default_storage`, that path is the global default
store for repos that have no local .dogcats/, no walk-up .dogcatrc, and no other
configuration, and the namespace in those repos is derived from the project root name.

Without this file dcat behaves exactly as before.

Only the keys in :data:`GLOBAL_CONFIG_KEYS` are read from this file;
`dcat config set --global` rejects anything else so the file can't
accumulate settings that look configured but are never honored.
"""

from __future__ import annotations

import logging
import os
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dogcat.constants import GLOBAL_CONFIG_DIRNAME, GLOBAL_CONFIG_FILENAME

_logger = logging.getLogger(__name__)

# Keys the runtime actually reads from the global config file.
GLOBAL_CONFIG_KEYS: frozenset[str] = frozenset(
    {"default_storage", "visible_namespaces", "my_identities", "pre_write_hook"}
)


@dataclass
class GlobalConfig:
    """Parsed global config. All fields are optional."""

    default_storage: Path | None = None
    visible_namespaces: list[str] = field(default_factory=list[str])
    # Every email and username the user has been recorded under. The current one need
    # not be listed; see dogcat.cli._helpers.my_identities.
    my_identities: list[str] = field(default_factory=list[str])
    # Shell command that validates records before they are written; see
    # dogcat.write_hook. Empty means no hook.
    pre_write_hook: str | None = None


def get_global_config_path() -> Path:
    """Return the path to the global config file.

    Honors ``$XDG_CONFIG_HOME`` per the XDG Base Directory spec; falls
    back to ``~/.config`` when unset.
    """
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / GLOBAL_CONFIG_DIRNAME / GLOBAL_CONFIG_FILENAME


def _expand_path(value: str) -> Path:
    """Expand ``~`` and ``$VAR`` in a path string."""
    return Path(os.path.expandvars(value)).expanduser()


def load_global_config_raw() -> dict[str, Any]:
    """Load the raw TOML as a dict. Empty dict on missing/malformed file.

    Parse errors are logged rather than raised, matching
    :func:`dogcat.config._load_toml`; ``dcat doctor`` reports them via
    :func:`dogcat.config.check_toml_parseable`.
    """
    path = get_global_config_path()
    if not path.is_file():
        return {}
    try:
        with path.open("rb") as f:
            return tomllib.load(f)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as e:
        _logger.warning("Failed to read global config at %s: %s", path, e)
        return {}


def load_pre_write_hook_strict() -> str | None:
    """Read the hook; raise ``ValueError`` on a configuration error.

    Returning None there would disable the hook.
    """
    path = get_global_config_path()
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except FileNotFoundError:
        if os.path.lexists(path):
            msg = f"cannot read {path}"
            raise ValueError(msg) from None
        return None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError):
        msg = f"cannot read {path}"
        raise ValueError(msg) from None
    if "pre_write_hook" not in data:
        return None
    hook = data["pre_write_hook"]
    if not isinstance(hook, str):
        msg = f"pre_write_hook in {path} must be a string"
        raise ValueError(msg)  # noqa: TRY004  # malformed configuration
    return hook.strip() or None


def load_global_config() -> GlobalConfig:
    """Load the global config. Returns defaults if missing or malformed."""
    data = load_global_config_raw()
    if not data:
        return GlobalConfig()

    storage_raw = data.get("default_storage")
    storage = _expand_path(storage_raw) if isinstance(storage_raw, str) else None

    visible_raw: object = data.get("visible_namespaces")
    visible: list[str] = (
        [str(v) for v in visible_raw]  # type: ignore[reportUnknownVariableType]
        if isinstance(visible_raw, list)
        else []
    )

    identities_raw: object = data.get("my_identities")
    identities: list[str] = (
        [v.strip() for v in identities_raw if isinstance(v, str) and v.strip()]  # type: ignore[reportUnknownVariableType]
        if isinstance(identities_raw, list)
        else []
    )

    hook_raw = data.get("pre_write_hook")
    hook = hook_raw.strip() if isinstance(hook_raw, str) else None

    return GlobalConfig(
        default_storage=storage,
        visible_namespaces=visible,
        my_identities=identities,
        pre_write_hook=hook or None,
    )


def save_global_config_value(key: str, value: Any) -> None:
    """Set a single key in the global config. Creates dir + file if needed."""
    from dogcat.config import atomic_write_toml

    data = load_global_config_raw()
    data[key] = value
    atomic_write_toml(get_global_config_path(), data)


def unset_global_config_value(key: str) -> None:
    """Remove a key from the global config. No-op if file or key is missing."""
    from dogcat.config import atomic_write_toml

    path = get_global_config_path()
    if not path.is_file():
        return
    data = load_global_config_raw()
    if key in data:
        del data[key]
        atomic_write_toml(path, data)


# Resolution state
#
# Namespace derivation and default filtering behave differently when the global default
# store is used (no local .dogcats, no .dogcatrc). That fact is recorded here at the
# resolution site instead of being re-derived later by path comparison — a repo whose
# .dogcatrc points at the same store, or the store's own home repo, must NOT get
# fallback semantics. Process-global state is fine for a one-shot CLI (same pattern as
# cli._json_state).

_global_fallback_path: Path | None = None


def derive_fallback_namespace() -> str | None:
    """Namespace slug for the global default store.

    Derived from the git worktree root name when cwd is inside a repo — running dcat
    from myrepo/src/ must yield 'myrepo', never 'src', or generic folder names (src,
    tests, lib) become the namespace for issues from unrelated repos. Outside a repo the
    cwd name itself is used.

    In a linked worktree the name of the main worktree root is used, so every worktree
    of a repo has the namespace of that repo, and not one named after its own folder.
    """
    from dogcat.git import common_dir, repo_root
    from dogcat.namespace_slug import slug_from_dir

    root = repo_root(Path.cwd()) or Path.cwd()
    # .git is a file in a linked worktree and in a submodule. Only the common dir of
    # a linked worktree is named .git: a submodule's is in .git/modules/ of its
    # superproject, and a bare repo has no main worktree to name the namespace after.
    if (root / ".git").is_file():
        git_dir = common_dir(root)
        if git_dir is not None and git_dir.name == ".git":
            root = git_dir.resolve().parent
    return slug_from_dir(root.name)


def resolve_global_fallback() -> str | None:
    """Return ``default_storage`` if configured and an existing directory.

    Records that the global default store is used (see
    :func:`was_resolved_via_global`) and prints a one-time stderr notice
    so issues are never written to the shared store without a message.
    """
    global _global_fallback_path  # noqa: PLW0603  # see the module note above

    cfg = load_global_config()
    if cfg.default_storage is None or not cfg.default_storage.is_dir():
        return None

    if _global_fallback_path is None:
        _global_fallback_path = cfg.default_storage.resolve()
        slug = derive_fallback_namespace()
        namespace_note = (
            f" (namespace '{slug}' from project root name)"
            if slug
            else " (namespace from store config)"
        )
        print(
            f"dcat: no local .dogcats or .dogcatrc found, using global "
            f"default_storage at {_global_fallback_path}{namespace_note}",
            file=sys.stderr,
        )

    return str(cfg.default_storage)


def was_resolved_via_global(dogcats_dir: str | Path) -> bool:
    """Return True if ``dogcats_dir`` is the global default store used as a fallback."""
    if _global_fallback_path is None:
        return False
    try:
        return Path(dogcats_dir).resolve() == _global_fallback_path
    except OSError:
        return False


def reset_resolution_state() -> None:
    """Forget any recorded use of the global default store.

    Test-isolation hook. It is here rather than in a conftest fixture because it resets
    this module's process-global ``_global_fallback_path``; called from
    tests/conftest.py between tests so one test's resolution state is never used in the
    next.
    """
    global _global_fallback_path  # noqa: PLW0603  # see the module note above
    _global_fallback_path = None
