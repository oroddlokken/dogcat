# Web UI and the node toolchain

dogcat has no web page at the moment. The proposal form was removed in epic dogcat-11ue, and
dogcat-5mar decides what the planned read-only web UI does with the tooling described here. Read this
before adding a web page, touching the lint toolchain, or adding an import to a CLI module.

## The node half of the toolchain

oxlint, oxfmt and stylelint are pnpm devDependencies, and djlint is a Python dev dependency.
`just lint-web` and `just fmt-web` run all four on `src/dogcat/web`. `just lint` and `just fmt` call
them only when that directory contains an HTML, CSS or JavaScript file. It contains none today, so
both recipes work without `node_modules`.

Once such a file exists, run `pnpm install --frozen-lockfile` once per checkout. Without
`node_modules` both recipes then fail, and because `lint-all` runs `lint` first, pyright never runs.
`node_modules` is gitignored, so a fresh clone needs this step too.

The TUI has no stylesheet file. Textual CSS is in `CSS = """..."""` class attributes inside
`src/dogcat/tui/*.py`, so stylelint does not cover it and ruff's formatting rules apply to the
surrounding Python instead.

## Deferred imports

`import dogcat.cli` must not import `textual`, or a web framework if one is added. Keep every import of
such a package inside the function that needs it; `src/dogcat/cli/_cmd_tui.py` shows the pattern.
`textual.app` alone costs about as much as the whole CLI import, so moving one import to module scope
roughly doubles the startup time of every `dcat` command. Ruff cannot catch this: `PLC0415` is disabled
globally, and no test asserts it.
