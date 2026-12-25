# Comparing designs of `dcat web`

Read this when a change to `dcat web` can look or behave in more than one reasonable way. Do not
describe the alternatives in words: build two to four of them on the real pages, and let the user
choose in the browser. `web-ui.md` has what is already decided and rejected, so read it first.

## A round

1. **Name the alternatives.** Each one changes one thing. If a page is "hard to read", list the
   possible causes, and make one variant per cause. Leave out what `web-ui.md` has under "Rejected",
   unless the user asks for it.
2. **Build them** in a new folder below `scratch/compare/`, for example
   `scratch/compare/row-density/`. Git ignores `scratch/`. Do not change `src/dogcat/web` yet.
3. **Check them** with `--check`, and look at the screenshots. See "Checking".
4. **Start the comparison** and give the user the address of the index page.
5. **Ask** with your question tool, if you have one. See "Asking".
6. **Build the chosen one** in `src/dogcat/web`, with tests. The code of a variant is a sketch, so
   write it again.
7. **Record the decision** in `web-ui.md` in the same change: the choice under "Decided", and the
   others under "Rejected". Without that, a later session proposes them again.

The user often chooses none of the variants and describes another one. That is a new round: make a new
folder, and keep what is already chosen in its `baseline` folder.

## Running it

```bash
just web                                                      # in one terminal
just web-compare scratch/compare/row-density --page /ready    # in another
```

If `dcat web` already runs, use that one. When it has another address than the default, because of
`--host`, `--port` or a dogcatweb.toml, pass the address that it printed with `--upstream`.

Open the address that `just web-compare` prints. The keys 1-9 or the buttons switch panels, and a panel is scrolled to
the same place as the one before it. Panel 1, `current`, is the page without a variant. "open alone"
opens a panel in its own tab, and the Page field shows another page in every panel. The buttons 390, 820
and Full and the Width field set the width of all panels.

| Option | Default | What it does |
| --- | --- | --- |
| `--page` | `/` | The page to show, such as `/ready` or `/latest`. |
| `--baseline` | | A folder whose `baseline.css` and `baseline.js` are added to every panel. |
| `--width` | as wide as the window | The width of the panels in pixels. |
| `--upstream` | `http://127.0.0.1:48042` | The address of the `dcat web` to show. |
| `--port` | `48060` | The port of the index page. The panels use the ports after it. |
| `--host` | `127.0.0.1` | The address to listen on, for example to open it on a phone. |
| `--allow-host` | | Also answer requests for this host name. Can be repeated. |
| `--check` | | Check the panels and exit. See "Checking". |

There is no login, so anyone who can reach `--host` can read the issues. Use another address than the
default only when the user asks for it.

Nothing can be edited in a panel. `dcat web` lets every client on this machine edit, and a request
through a panel comes from this machine, so the recipe always passes `--read-only`. The menus for
editing are shown, but a change is refused with 405.

`scripts/compare_pages.py` is a copy that is maintained elsewhere. Do not edit it: put what is specific
to `dcat web` in the recipe.

Another session can have a `dcat web` or a comparison running. Choose another `--port`, and do not stop
a server that you did not start.

## Writing a variant

The files with the same name are one variant, and the panels are sorted by name. The number keys reach eight.

```
scratch/compare/row-density/
  baseline/baseline.css   what is already chosen, with --baseline scratch/compare/row-density/baseline
  B-lines.css             /* Lines between the rows */
  C-dense.css             /* 4 px between the rows instead of 8 */
  C-dense.js
  D-bugs.toml             a query parameter, see below
```

- The first line of the comment at the top is shown above the panel. Write what differs, with the
  numbers.
- The CSS is added after `ui.css`, so the same selector is enough to replace a rule. The colours are
  custom properties at the top of `ui.css`.
- Reload the index page to see a file that was changed, added or removed.
- The Content-Security-Policy of `dcat web` still applies. A script cannot add a `<style>` element or a
  `style` attribute; use the CSS file, or set `element.style`.
- When a store changes, `live.js` makes the page equal to the server's HTML again, which removes what
  a script added. Use CSS where possible, or a changed template as below.
- The choices under Display that are cookies apply to every panel, because cookies are the same for
  all ports. Those in local storage, such as one-line titles, are separate for each panel.

### When a query parameter shows the variant

A `.toml` file adds query parameters to every page that the panel requests, also after a link is
followed. It can also set the caption, and another `dcat web` for this panel only:

```toml
caption = "Only bugs"
upstream = "http://127.0.0.1:48050"

[query]
type = "bug"
```

Every key is optional. `[query]` is last, because TOML reads the keys after it as part of the table.

### When the HTML has to change

Let a copy of the server render every alternative, hide them all in the baseline, and let each
variant be a CSS file that shows one. `live.js` then has nothing to remove, and links and filters work.

Save this as `serve.py` in the folder of the round, and change `CHANGES`:

```python
"""dcat web for the repo in the current folder, with changed templates."""

from jinja2 import BaseLoader

from dogcat.web.address import bind, trusted_hosts
from dogcat.web.app import create_app
from dogcat.web.config import choose
from dogcat.web.server import serve
from dogcat.web.stores import Stores

PORT = 48050
# Template name to the text to replace, and what to replace it with.
CHANGES = {
    "frame.html": {
        '<section class="mid" aria-label="Issues">': '<section class="mid" aria-label="Issues">'
        '<p class="try-b">B</p><p class="try-c">C</p>',
    },
}


class Changed(BaseLoader):
    def __init__(self, inner):
        self.inner = inner

    def get_source(self, environment, template):
        source, name, fresh = self.inner.get_source(environment, template)
        for old, new in CHANGES.get(template, {}).items():
            assert old in source, f"{template} does not have {old!r}"
            source = source.replace(old, new)
        return source, name, fresh


choice = choose(None, print)
stores = Stores(choice.sources, single=choice.single, identities=choice.identities)
app = create_app(stores, trusted_hosts=trusted_hosts("127.0.0.1"))
app.jinja_env.loader = Changed(app.jinja_env.loader)
serve(app, bind("127.0.0.1", PORT), stores)
```

```bash
uv run python scratch/compare/<round>/serve.py
just web-compare scratch/compare/<round> --baseline scratch/compare/<round>/baseline --upstream http://127.0.0.1:48050
```

For several repos, where the left column has the repos, go to their parent folder first. The
arguments of `choose` are then those of `--depth` and `--exclude`:

```python
os.chdir(Path.home() / "src")  # import os, and Path from pathlib
choice = choose(1, print, ["archive", "forks/*"])
```

It reads the real stores and must never write to one. If a variant needs data that the templates do not
get, replace functions in `dogcat.web.pages` from this file too, for one round only.

## Checking

```bash
just web-compare scratch/compare/row-density --page /ready --check
```

It opens the index page in Chromium at 390, 820 and 1440 pixels, one for each layout, and shows every
panel. It prints pages that are not shown in the frame, script and console errors and pages that scroll
sideways, and exits with 1 if there are any. The screenshots are in `check/` in the folder of the round. It needs
`uv run playwright install chromium`.

- Look at the screenshots. Overlapping elements are not found by the check, for example below the first
  row of the left column, which stays at the top.
- Check the panels on the index page and not on their own ports: a page can work alone and be blocked
  in a frame.
- Try the behaviour too: the keyboard, a click on an issue, Back and Reload.
- Check numbers that a variant shows against the rows. The same work in two repos is one row with two
  issues.
- Check dark mode when colours change. Text needs a contrast of at least 4.5:1 against its background,
  and the border of a control 3:1.
- Try a single repo as well as several, since the left column and the filters differ.

## Asking

- List the decisions first, and ask one question for each.
- Do not ask yes/no questions. Give one option per panel, with the change in 1-5 words as its label and
  your recommendation first.
- Put the address in the question.
- Text in the UI states facts. Do not add text that explains how a list is sorted, or that names the
  normal state.

dogcat is public. Do not put screenshots, titles or repo names from real stores in a commit, an issue or
a document.
