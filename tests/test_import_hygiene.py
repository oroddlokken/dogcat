"""Guards on what a plain CLI startup is allowed to import.

`cli/__init__.py` imports every `_cmd_*` module eagerly, so a module-scope import in any
one command module adds to the startup time of every `dcat` invocation. rich is the
expensive one — importing it costs roughly a sixth of `import dogcat.cli` — and only
the commands that print tables, charts or cards need it.
"""

from __future__ import annotations

import subprocess
import sys

_PROBE = (
    "import sys; import dogcat.cli; "
    "print(sorted(m for m in sys.modules if m.split('.')[0] == 'rich'))"
)


def test_cli_import_does_not_pull_in_rich() -> None:
    """Importing dogcat.cli must not import rich."""
    result = subprocess.run(
        [sys.executable, "-c", _PROBE],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "[]", (
        f"dogcat.cli imported rich modules: {result.stdout.strip()}"
    )


_WEB_PROBE = (
    "import sys; import dogcat.cli; "
    "web = {'flask', 'waitress', 'jinja2', 'werkzeug', 'markdown_it', 'textual'}; "
    "print(sorted(web & {m.split('.')[0] for m in sys.modules}))"
)


def test_cli_import_does_not_pull_in_the_web_ui_or_textual() -> None:
    """Only ``dcat web`` and the TUI may import these."""
    result = subprocess.run(
        [sys.executable, "-c", _WEB_PROBE],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "[]", (
        f"dogcat.cli imported: {result.stdout.strip()}"
    )
