"""Yearly recap command for dogcat CLI."""

from __future__ import annotations

import contextlib
import logging
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any

import meteorjson as orjson
import typer

from ._completions import complete_dates, complete_owners
from ._helpers import my_identities
from ._json_state import echo_error, is_json, set_json
from ._list_options import JsonOpt

if TYPE_CHECKING:
    from collections.abc import Collection, Generator, Sequence

    from rich.console import Console, RenderableType
    from rich.table import Table

    from dogcat.find_stores import FoundStore
    from dogcat.wrapped import Persona, Ranked, RepoData, Span, Stats

_CARD_WIDTH = 64
_BAR_WIDTH = 16
_BLOCK = "\u2588"  # █
_DASH = "\u2013"  # en dash


def _parse_day(option: str, value: str | None) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        msg = f"{option} expects YYYY-MM-DD (got '{value}')"
        raise ValueError(msg) from None


def _warn(message: str) -> None:
    typer.echo(f"Warning: {message}", err=True)


@contextlib.contextmanager
def _no_log_warnings() -> Generator[None]:
    """Log no warnings in this block: they name the path of the store."""
    before = logging.root.manager.disable
    logging.disable(logging.WARNING)
    try:
        yield
    finally:
        logging.disable(before)


def _load_one(name: str, store: Path, *, hide_repos: bool) -> RepoData | None:
    """Read a store. One that cannot be read gives a warning and None."""
    from dogcat.wrapped import load_repo

    try:
        return load_repo(name, store)
    except (OSError, RuntimeError, ValueError) as e:
        _warn(
            "skipped a repo that cannot be read"
            if hide_repos
            else f"skipped {name}: {e}"
        )
        return None


def _load(found: Sequence[FoundStore], *, hide_repos: bool) -> list[RepoData]:
    """Read the stores, without those that cannot be read."""
    from dogcat.find_stores import unique_names

    names = unique_names([f.folder for f in found])
    with _no_log_warnings() if hide_repos else contextlib.nullcontext():
        repos = [
            _load_one(name, f.store, hide_repos=hide_repos)
            for name, f in zip(names, found, strict=True)
        ]
    return [repo for repo in repos if repo]


def _day(day: date, *, year: bool = True) -> str:
    """Format a date without strftime's %-d, which not every platform has."""
    return f"{day.day} {day:%b %Y}" if year else f"{day.day} {day:%b}"


def _span(span: Span) -> str:
    days = f"{span.days} day{'' if span.days == 1 else 's'}"
    if span.days == 1:
        return f"{days} ({_day(span.start)})"
    same_year = span.start.year == span.end.year
    return f"{days} ({_day(span.start, year=not same_year)} {_DASH} {_day(span.end)})"


def _duration(seconds: float) -> str:
    minutes = int(seconds // 60)
    if minutes < 1:
        return "under a minute"
    if minutes < 60:
        return f"{minutes}m"
    hours, minutes = divmod(minutes, 60)
    if hours < 24:
        return f"{hours}h {minutes:02d}m"
    days, hours = divmod(hours, 24)
    return f"{days:,}d {hours}h"


def _facts(rows: Sequence[tuple[str, str]]) -> Table:
    # Text throughout: a title or a name can contain a bracket, which is markup in str.
    from rich.table import Table
    from rich.text import Text

    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="dim", no_wrap=True)
    grid.add_column(overflow="fold")
    for label, value in rows:
        grid.add_row(Text(label), Text(value))
    return grid


def _ranking(items: Sequence[Ranked]) -> Table:
    from rich.table import Table
    from rich.text import Text

    grid = Table.grid(padding=(0, 1), expand=True)
    grid.add_column(style="dim", justify="right", no_wrap=True)
    grid.add_column(ratio=1, no_wrap=True, overflow="ellipsis")
    grid.add_column(style="cyan", width=_BAR_WIDTH, no_wrap=True)
    grid.add_column(justify="right", no_wrap=True)
    grid.add_column(justify="right", style="dim", no_wrap=True)
    for rank, item in enumerate(items, start=1):
        bar = _BLOCK * max(1, round(item.share * _BAR_WIDTH))
        grid.add_row(
            str(rank), Text(item.name), bar, f"{item.count:,}", f"{item.share:.0%}"
        )
    return grid


def _render(
    console: Console,
    stats: Stats,
    persona: Persona | None,
    start: date,
    end: date,
    *,
    scope: str,
    is_me: bool,
    everyone: bool,
) -> None:
    """Print one card per answer, without the cards that have no data."""
    from rich.console import Group
    from rich.panel import Panel
    from rich.text import Text

    def card(title: str, *body: RenderableType) -> None:
        console.print(
            Panel(
                Group(*body),
                title=f"[bold]{title}[/bold]",
                title_align="left",
                border_style="cyan",
                width=min(console.width, _CARD_WIDTH),
                padding=(0, 2),
            )
        )

    header = Text("\n")
    header.append(
        "Your year in issues" if is_me else "The year in issues", style="bold cyan"
    )
    header.append(f"  {_day(start)} {_DASH} {_day(end)} · {scope}\n", style="dim")
    console.print(header)

    card(
        "Issues closed",
        Text(f"{stats.closed:,} closed", style="bold"),
        _facts(
            [
                ("Opened", f"{stats.opened:,}"),
                ("Reopened", f"{stats.reopened:,}"),
                ("Active days", f"{stats.active_days} of {(end - start).days + 1}"),
            ]
        ),
    )
    if stats.repos:
        card(f"Top repos, of {stats.n_repos}", _ranking(stats.repos))
    if everyone and stats.closers:
        card("Top closers", _ranking(stats.closers))
    if stats.types:
        rows: list[tuple[str, str]] = []
        if stats.bugs_per_feature is not None:
            rows.append(("Bugs per feature", f"{stats.bugs_per_feature:.1f}"))
        if stats.labels:
            top = ", ".join(f"{x.name} ({x.count:,})" for x in stats.labels)
            rows.append(("Top labels", top))
        card(
            "What you closed" if is_me else "What was closed",
            _ranking(stats.types),
            *([Text(), _facts(rows)] if rows else []),
        )
    if busiest := stats.busiest:
        card(
            "Busiest day",
            Text(f"{busiest.day:%A} {_day(busiest.day)}", style="bold"),
            _facts(
                [
                    ("Closed", f"{busiest.closed:,}"),
                    ("Opened", f"{busiest.opened:,}"),
                    ("Mostly in", busiest.repo),
                ]
            ),
        )
    if times := stats.open_to_close:
        slowest = times.slowest
        rows = [
            ("Within an hour", f"{times.within_hour:.0%}"),
            ("Slowest", f"{_duration(slowest.seconds)}, in {slowest.repo}"),
        ]
        if slowest.full_id:
            rows.append(("", f"{slowest.full_id}: {slowest.title}"))
        card(
            "Open to close",
            Text(f"{_duration(times.median_seconds)} median", style="bold"),
            _facts(rows),
        )
    if stats.streak:
        rows = [("Longest streak", _span(stats.streak))]
        if stats.longest_break:
            rows.append(("Longest break", _span(stats.longest_break)))
        weekday = min(stats.weekdays, key=lambda d: (-stats.weekdays[d], d))
        hour = min(stats.hours, key=lambda h: (-stats.hours[h], h))
        # 1 January 2024 was a Monday.
        rows.append(("Peak weekday", f"{date(2024, 1, 1 + weekday):%A}"))
        rows.append(("Peak hour", f"{hour:02d}:00 {_DASH} {(hour + 1) % 24:02d}:00"))
        card("Rhythm", _facts(rows))
    if persona:
        card(
            "Your persona" if is_me else "Persona",
            Text(persona.name, style="bold"),
            Text(persona.reason),
        )


def _as_json(
    stats: Stats,
    persona: Persona | None,
    start: date,
    end: date,
    who: Collection[str] | None,
    n_repos: int,
) -> str:
    data: dict[str, Any] = {
        "from": start,
        "to": end,
        "by": None if who is None else sorted(who),
        "repos_read": n_repos,
        **asdict(stats),
        # Lists, Monday first and from 00:00, instead of objects with number keys.
        "weekdays": [stats.weekdays.get(d, 0) for d in range(7)],
        "hours": [stats.hours.get(h, 0) for h in range(24)],
        "persona": asdict(persona) if persona else None,
    }
    data["repos_with_closed"] = data.pop("n_repos")
    for key, span in (("streak", stats.streak), ("longest_break", stats.longest_break)):
        if span:
            data[key]["days"] = span.days
    return orjson.dumps(data).decode()


def register(app: typer.Typer) -> None:
    """Register the wrapped command."""

    @app.command()
    def wrapped(
        everyone: bool = typer.Option(
            False, "--everyone", help="Count the issues of all people, not only yours."
        ),
        by: Annotated[
            list[str] | None,
            typer.Option(
                "--by",
                metavar="WHO",
                help="Count this person instead of you. Can be repeated, to count "
                "several names combined.",
                autocompletion=complete_owners,
            ),
        ] = None,
        depth: int | None = typer.Option(
            None,
            "--depth",
            min=0,
            help="Read the repos in this folder and up to this many levels below it. "
            "Default: 3.",
        ),
        year: int | None = typer.Option(
            None, "--year", help="Cover this calendar year, not the last 12 months."
        ),
        from_day: str | None = typer.Option(
            None,
            "--from",
            metavar="YYYY-MM-DD",
            help="The first day to cover.",
            autocompletion=complete_dates,
        ),
        to_day: str | None = typer.Option(
            None,
            "--to",
            metavar="YYYY-MM-DD",
            help="The last day to cover. Default: today.",
            autocompletion=complete_dates,
        ),
        hide_repos: bool = typer.Option(
            False,
            "--hide-repos",
            help="Print Repo 1, Repo 2 and so on, for screenshots, and no issue IDs "
            "or titles.",
        ),
        json_output: JsonOpt = False,
    ) -> None:
        """Show a recap of your last 12 months of issues, across repos.

        Reads every repo in this folder and up to three levels below it, archived
        issues included. Inside a repo it covers that repo.

        You are your git user.email, or your username without one. Add your other names:

            dcat config set --global my_identities NAME,NAME

        Agents that write under your git email count as you, because the data cannot
        separate them.

        Examples:
            dcat wrapped                      # you, the last 12 months
            dcat wrapped --everyone --year 2026
            dcat wrapped --by ann@example.com --by ann
            dcat wrapped --hide-repos         # for a screenshot
        """
        set_json(json_output)
        if everyone and by:
            echo_error("--everyone cannot be combined with --by")
            raise typer.Exit(1)

        from dogcat.find_stores import DEFAULT_DEPTH, find_stores
        from dogcat.wrapped import build, default_range
        from dogcat.wrapped import persona as persona_of

        try:
            start, end = default_range(
                datetime.now().astimezone().date(),
                year=year,
                start=_parse_day("--from", from_day),
                end=_parse_day("--to", to_day),
            )
        except ValueError as e:
            echo_error(str(e))
            raise typer.Exit(1) from e

        def warn(message: str) -> None:
            _warn("skipped a repo with a broken .dogcatrc" if hide_repos else message)

        levels = DEFAULT_DEPTH if depth is None else depth
        found = find_stores(Path.cwd(), levels, warn=warn)
        if not found:
            echo_error(
                "No dogcat repo in this folder, up to "
                f"{levels} level{'' if levels == 1 else 's'} below it, or above it"
            )
            raise typer.Exit(1)
        repos = _load(found, hide_repos=hide_repos)
        if not repos:
            echo_error("None of the repos can be read")
            raise typer.Exit(1)

        is_me = not everyone and not by
        who = None if everyone else frozenset(by) if by else my_identities()
        stats = build(repos, start, end, who, hide_repos=hide_repos)
        persona = persona_of(stats)
        if is_json():
            typer.echo(_as_json(stats, persona, start, end, who, len(repos)))
            return

        people = "everyone" if who is None else ", ".join(sorted(who))
        if persona is None:
            typer.echo(
                f"No issues opened, closed or changed between {_day(start)} and "
                f"{_day(end)} by {people}."
            )
            if is_me:
                typer.echo(
                    "Add your other names with: "
                    "dcat config set --global my_identities NAME,NAME"
                )
            return

        from rich.console import Console

        scope = f"{len(repos)} repo{'' if len(repos) == 1 else 's'}"
        if not is_me:
            scope += f" · {people}"
        _render(
            Console(),
            stats,
            persona,
            start,
            end,
            scope=scope,
            is_me=is_me,
            everyone=everyone,
        )
