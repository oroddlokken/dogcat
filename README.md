# dogcat

Lightweight issue tracking for AI agents (and humans!), with a CLI and a web UI.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/oroddlokken/dogcat/main/static/dcat-web-board-dark.png">
  <img alt="The board in dcat web" src="https://raw.githubusercontent.com/oroddlokken/dogcat/main/static/dcat-web-board-light.png">
</picture>

## Installation

```bash
brew install oroddlokken/tap/dogcat
# or
uv tool install dogcat
# or
pipx install dogcat
```

Then run this in your repo:

```bash
dcat init
dcat git setup
dcat example-md >> AGENTS.md
```

The last one adds instructions for your agent, like how to create, update and close issues. This is only a starting point - it's up to you to decide how dogcat fits best in your workflow!

For a guide more suited for humans, run `dcat guide`.

If you don't want to store issues in git, use `dcat init --no-git`.

## Command line

I mostly run `dcat list --tree`:

![dcat list --tree](https://raw.githubusercontent.com/oroddlokken/dogcat/main/static/dcat-cli-tree.png)

and `dcat ready`, which skips all the blocked and deferred issues:

```console
$ dcat ready
● [2] dogcat-na5p: Add a paused status for started work that has stopped [feature] [cli, ux] [2026-12-14 17:28]
● [2] dogcat-3f6q: Run pre_write_hook before taking the store lock [bug] [api, config] [2026-12-23 19:56]
● [3] dogcat-69vm: Add Windows/non-POSIX fallback for file locking [feature] [api] [2026-03-09 09:24]
● [3] dogcat-2949: The TUI may crash after a delete when the issue list is not on screen [bug] [tui] [2026-12-25 17:35]
```

`dcat c b 1 "Login is broken"` creates a bug with priority 1.

Personally, I use these aliases:

```bash
alias dcl="dcat list --tree"
alias dct="dcat list --table"

alias dcn="dcat new"
alias dce="dcat edit"
```

There's also a TUI, `dcat tui`.

## Web

`dcat web` shows the repo you're in. `dcat web --depth 2` finds every repo in the current folder and two levels down, and puts them all on one page:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/oroddlokken/dogcat/main/static/dcat-web-repos-dark.png">
  <img alt="The board in dcat web, with issues from seven repos" src="https://raw.githubusercontent.com/oroddlokken/dogcat/main/static/dcat-web-repos-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/oroddlokken/dogcat/main/static/dcat-web-issue-dark.png">
  <img alt="An open issue in dcat web" src="https://raw.githubusercontent.com/oroddlokken/dogcat/main/static/dcat-web-issue-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/oroddlokken/dogcat/main/static/dcat-web-graph-dark.png">
  <img alt="The dependency graph in dcat web" src="https://raw.githubusercontent.com/oroddlokken/dogcat/main/static/dcat-web-graph-light.png">
</picture>

It listens on localhost by default, see [docs/web-ui.md](https://github.com/oroddlokken/dogcat/blob/main/docs/web-ui.md#using-it) for the options.

## Git

The issues are in `.dogcats/`. Commit it with your code. If you have several issues going at once, `dcat stage $id` stages only that one.

`dcat git setup` sets up a merge driver, so git can merge issues from different branches. `dcat git guide` has more about merging.

You can also [share one set of issues between repos](https://github.com/oroddlokken/dogcat/blob/main/docs/sharing-a-database.md).

## FAQ

**What's a dogcat?**  
¯\\\_(ツ)\_/¯ Some cats are dog-like, and some dogs are cat-like.

**Why a new project and just not use or fork beads?**  
Dogcat started out as some tooling on top of [beads](https://github.com/gastownhall/beads), that quickly grew into its own separate project. I found it tricky to integrate against beads, and instead of trying to keep up with changes in beads, it was more fun to just build my own. The goal is to keep it simple and not chase orchestration of tens of agents running at the same time.

**Why Python?**  
I wanted to use [Textual](https://textual.textualize.io/), which is awesome for making TUIs with. It's also the language I am the most familiar with.

## Development

Install `uv`, clone the repo and run `./dcat.py`. For the tests, see [docs/testing.md](https://github.com/oroddlokken/dogcat/blob/main/docs/testing.md).
