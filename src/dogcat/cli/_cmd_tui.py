"""TUI dashboard command for dogcat CLI."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._list_options import (
    DogcatsDirOpt,
)

if TYPE_CHECKING:
    import typer


def register(app: typer.Typer) -> None:
    """Register the TUI dashboard command."""

    @app.command("tui")
    def tui(
        dogcats_dir: DogcatsDirOpt = ".dogcats",
    ) -> None:
        """Launch the interactive TUI dashboard."""
        import typer

        from dogcat.cli._helpers import get_storage
        from dogcat.cli._json_state import echo_error
        from dogcat.tui.dashboard import DogcatTUI

        # A missing or unreadable store used to surface as a raw ValueError
        # traceback (dogcat-6912). Resolve it before Textual takes the
        # terminal, so the error prints like every other command's.
        try:
            storage = get_storage(dogcats_dir)
        except (ValueError, OSError) as e:
            echo_error(str(e))
            raise typer.Exit(1) from e
        tui_app = DogcatTUI(storage)
        tui_app.run()

    app.command(name="t", hidden=True)(tui)
