"""Web UI command for dogcat CLI."""

from __future__ import annotations

import os
from typing import Annotated

import typer


def register(app: typer.Typer) -> None:
    """Register the web UI command."""

    @app.command("web")
    def web(
        host: str | None = typer.Option(
            None,
            "--host",
            help="Address to listen on. Default: DCAT_WEB_HOST, "
            "dogcatweb.toml, 127.0.0.1.",
        ),
        port: int | None = typer.Option(
            None,
            "--port",
            help="Port to listen on. Default: DCAT_WEB_PORT, dogcatweb.toml, 48042.",
        ),
        depth: int | None = typer.Option(
            None,
            "--depth",
            min=0,
            help="Show every repo in this folder and up to this many levels below it.",
        ),
        exclude: Annotated[
            list[str] | None,
            typer.Option(
                "--exclude",
                metavar="PATTERN",
                help="With --depth, leave out the folders whose path below this one "
                "matches, such as archive or 'forks/*'. Can be repeated.",
            ),
        ] = None,
        allow_host: Annotated[
            list[str] | None,
            typer.Option(
                "--allow-host",
                metavar="NAME",
                help="Also answer requests for this host name. Can be repeated.",
            ),
        ] = None,
        reload: bool = typer.Option(
            False,
            "--reload",
            hidden=True,
            help="Restart when the code of dcat changes. For development.",
        ),
    ) -> None:
        """Show the issues in a read-only web page, until Ctrl+C."""
        from dogcat.cli._json_state import echo_error
        from dogcat.web import reloader
        from dogcat.web.address import (
            AddressError,
            bind,
            exposure_warning,
            format_url,
            resolve_address,
            trusted_hosts,
        )
        from dogcat.web.config import EXCLUDE_NEEDS_DEPTH, ConfigError, choose

        if exclude and depth is None:
            echo_error(EXCLUDE_NEEDS_DEPTH)
            raise typer.Exit(1)
        if reload:
            raise typer.Exit(
                reloader.reload(host, port, depth, allow_host or (), exclude or ())
            )

        def warn(text: str) -> None:
            if not os.environ.get(reloader.RESTART_VARIABLE):
                typer.echo(f"Warning: {text}", err=True)

        from dogcat.web.app import create_app
        from dogcat.web.server import serve
        from dogcat.web.stores import Stores

        try:
            choice = choose(depth, warn, exclude or ())
            file = choice.config
            host, port = resolve_address(host, port, file.host, file.port)
            inherited = reloader.inherited_socket()
            stores = Stores(
                choice.sources,
                single=choice.single,
                identities=choice.identities,
            )
            app = create_app(
                stores,
                folder=choice.scope,
                trusted_hosts=trusted_hosts(host, allow_host or ()),
                reload=inherited is not None,
            )
            sock = inherited or bind(host, port)
        except (AddressError, ConfigError) as exc:
            echo_error(str(exc))
            raise typer.Exit(1) from exc
        if inherited is None:
            if warning := exposure_warning(host):
                warn(warning)
            print(format_url(host, sock.getsockname()[1]), flush=True)
        serve(app, sock, stores)
