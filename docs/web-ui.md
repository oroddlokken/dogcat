# Web UI

The design of `dcat web`, a web page for the issues of one repo or of many. Read it before
changing the web UI, and update it in the same change. Do not build anything under "Rejected" without
asking the user.

## Using it

Run `dcat web` in a repo and open the address that it prints. It runs until Ctrl+C.

| Option | Variable | Key in dogcatweb.toml | Default | What it does |
| --- | --- | --- | --- | --- |
| `--host` | `DCAT_WEB_HOST` | `host` | `127.0.0.1` | The address to listen on. |
| `--port` | `DCAT_WEB_PORT` | `port` | `48042` | The port to listen on. 0 chooses a free one. |
| `--depth` | | `depth` in `[[folder]]` | | Show every repo in the current folder and up to this many levels below it. |
| `--exclude` | | `exclude` in `[[folder]]` | | With `--depth`, leave out the folders that match this pattern. Can be repeated. |
| `--allow-host` | | | | Also answer requests for this host name. Can be repeated. |
| `--allow-edit` | | `allow_edit` | | Let clients in this network, such as `100.64.0.0/10`, change issues. Can be repeated. See "Changing an issue". |
| `--agents` | `DCAT_WEB_AGENTS` | `agents` | | Show the running agents of these harnesses, see "Running agents". Names with commas between them, or a list in the file. |
| `--reload` | | | | For development, see below. `--help` does not list it. |

An option takes precedence over its variable, and the variable over the file. The search for repos skips
hidden folders, symlinked folders, `node_modules`, `venv` and build output (`SKIPPED_DIR_NAMES` in
`src/dogcat/find_stores.py`). A folder with a `.dogcatrc` shows the store that the file names.

The browser remembers the choices under Display, the side of the left column, the order of the cards and of comments, the folded columns of the
board, the hidden repos, whether Latest shows closed issues, the width of the list and the checkboxes of the search. These are cookies and local storage whose names start with `dcat_`.

## Developing

After a change to the board, an open issue or the graph, run `just readme-screenshots` to take the
images in `README.md` again.

To choose between designs, compare them on the real pages first: see
[comparing designs](comparing-designs.md).

`just web` runs the web UI from this checkout for the repo in the current folder, and passes its
arguments on: `just web --port 48050`, or `just web -C ~/git --depth 2` for the repos
below a folder. It is `dcat web --reload`, which `--help` does not list and which needs macOS or
Linux.

- A change to a Python file below `src/dogcat` restarts the server. Templates, CSS and JavaScript are
  read again without a restart.
- An open page shows an edit of `ui.css` or a template without a reload, so scroll, folds, focus and
  typed text stay. It loads again after an edit of Python, JavaScript or the font, and of the head in
  `frame.html`. Reload it yourself to see a changed attribute of an `input`, or a `<details>` that is
  now open or closed at first: `morph.js` leaves those to the person.
- Code that cannot start gives a page with the traceback until it is fixed. An error in one request
  gives a traceback on that page only. Without `--reload` the browser never gets a traceback.
- The parent process (`src/dogcat/web/reloader.py`) has the port and starts the server as a child. At
  module scope it imports only the standard library, `address.py` and `config.py`, so that an error in
  other code does not stop it. After a change to `reloader.py`, `address.py` or `config.py`, or to
  host or port in dogcatweb.toml, stop it and start it again.
- It shows the real store, and a change that you make on the page is saved there.

### HTML and scripts

`templates/frame.html` is the frame of every page, and `templates/parts.html` has the row. Only
`text.py` marks rendered text as safe HTML; other modules build HTML with `Markup.format`, which
escapes its values. The Content-Security-Policy blocks inline
scripts and `style` attributes, so use a file in `static/` and a class.

### Caching of static files

The address of a static file has a version, `/static/<version>/list.js`, and the browser keeps the file
for a year without asking again. `static_files.py` makes the version from the content of every file in
`static/`, and `url_for('static', filename='list.js')` adds it.

- The version is in the path. With `?v=`, `import "./list.js"` in a module would be another address than
  the one in `frame.html`, and the browser would load the module twice. Always use a relative address
  between static files, such as `url("font.woff2")` in `ui.css`.
- The server reads the files once, when it starts. An upgrade of dcat therefore changes nothing until
  `dcat web` is started again, and then the version is new. With `--reload` every request reads them.
- An address with another version, from a page that was opened before an upgrade, gets the current file
  with `no-store`. A file is only cached under the version of its own content.
- The colours of the repos depend on the number of repos, so `/repos-<version>.css` has its own version.
- Every other answer has `no-store`.

### The graph

`graph.py` puts the cards in lines and columns and calculates the arrows, which are one SVG behind the
cards. The browser draws lines and columns of a fixed size, so the sizes in `graph.py` and under
"Graph" in `ui.css` have to be the same. `test_arrows_end_at_the_cards` fails when they are not.

### Reading the stores again

`/version` calls only stat, on the file of each store, and changes when one of them does. A request
for a page compares the same values and reads a store again when they differ. The new snapshot
replaces the old one in one assignment, so a request never reads half of it. While a file is missing,
for example during a git checkout, the last snapshot is shown. States such as "ready" and "snoozed"
depend on the clock, so each request calculates them.

The server reads every store in the background when it starts, one after another. A request that comes
earlier waits only for the stores that are not read yet. The thread is a daemon, so Ctrl+C does not
wait for it.

What is computed from a snapshot is kept with it, until its store changes:

- `Repo.closed` has the closed issues, newest first. `closed_rows` in `lists.py` merges those of the
  repos for the board, Closed and a repo's list, and builds rows only for the issues that are shown.
- The events are read when a page first needs them, with `history=True` in `Stores.repos` and
  `Stores.get`. Latest needs those of every repo, and an open issue those of its own repo; the board
  needs none. Without `history=True`, `Repo.changes` and `Repo.history` raise an error. The events have to
  be from the same file as the issues, so a store that has changed in between is read again. While
  the file is missing, the history has only what the issues say themselves: when they were created, and
  their comments.

An open page asks `/version` every second, but not while its tab is hidden. `live.js` fetches the
page again when the answer has changed, and `morph.js` replaces only the parts that differ.
It also does so once a minute without a change, since times and snoozes depend on the clock. When
something is chosen or opened during the fetch, the answer is not used and the page is fetched again.

`version.js` makes the request, and gives the answer to `live.js` and `dev.js`.

With `--reload`, the answer is `<stores>-<code>-<styles>-<templates>`, and `dev.js` compares the last
three. For the styles it adds the stylesheet again with a query, and removes the old link when the new
one has loaded. For the templates it fetches the page, and `refresh` in `live.js` makes the whole body
like it. For the code, which is Python and every other file in `static/`, it loads the page again. While
the code cannot start, the parent process answers `broken-` and a number, which is also other code.

### Changing an issue

`edit.py` has the only route that writes, `POST /edit/<repo>?id=<ID>`, with a JSON object: `field` is
title, status, priority or type, and `value` is the new value. With the status closed, `reason` is optional.
Every other address answers only GET and HEAD.

- It opens a new `JSONLStorage` for each change, so the file is read again and its lock is taken. The
  snapshots in `stores.py` are never written to. Only the field in the request is changed.
- The name that is saved is the one that Latest leaves out: the git `user.email` of the folder of the
  repo, or `email` in dogcatweb.toml.
- There is no login. A client can edit when its address is one of this machine (127.0.0.1 or ::1), or in
  a network of `--allow-edit`. It is the address of the connection, and headers such as
  X-Forwarded-For are not read. Behind a proxy on this machine every client has the address 127.0.0.1,
  so all of them can edit.
- Your own machine is not 127.0.0.1 when you open the page at another address of it, for example the
  one in a private network. That address then has to be in the network too.
- A request has to have an Origin header with the same host as the Host header, which is checked first.
  This refuses a page of another website, also with DNS rebinding.
- A repo with a damaged file cannot be changed, since a write drops the lines that cannot be read.
- `edit.js` sends the change and then calls `refresh` in `live.js`, so the page is updated as after a
  change by another process. After a refusal the menu stays open and the reason is shown.

### Metrics

`metrics.py` has what is counted. Each view has a module and a template that draws it without a script:
`overview.py`, `flow.py`, `activity.py` and `open_work.py`, with `metrics.html` and `metrics_*.html`.

- `Repo.timelines` has the statuses that each issue has had, from its events. It is kept with the
  snapshot, and needs `history=True`. "Blocked by a dependency" is not a saved status, so its past is
  not known.
- `build_metrics` leaves out the second issue of a pair. Call it for each request, since it depends on
  the clock and on the hidden repos.
- The charts have x and widths in percent and no `viewBox`, which would scale the text too.

### Ready as Markdown

`/ready.md` is the Ready page as Markdown, for an agent that looks for something to work on. `/ready`
returns the same text when the Accept header names `text/markdown` and does not prefer HTML. A browser
gets HTML, and so does `Accept: */*`, which curl sends. `ready_markdown.py` writes the text.

- `/ready` points to it with `<link rel="alternate">` in the head and the link "Markdown version" below
  the filter field, since some tools drop the head when they make text of a page. No other page has them.
  Both have the filter of the address, and the visible link follows the text in the filter field.
- It has the issues of the HTML page with the same address: `type`, `pri`, `label`, `nolabel` and `flt`
  mean the same. The server applies `flt` here, since there is no script.
- Cookies are not used. The issues of a repo that is hidden in the browser are included, and the same
  work in two repos is always one entry, with both IDs.
- Each repo with an issue in the list has its full folder path, which `dcat -C` needs. With a `.dogcatrc`
  that is the folder of the `.dogcatrc`. The path is quoted for the shell. The other repos are only
  counted, except one whose file, or some of its lines, cannot be read: its line says so.
- Each issue has facts that tell how much work it is, so that an agent can find an easy one on this page
  alone: the length of the description, whether there are acceptance criteria, the number of open
  subtasks and the open issues that it blocks. The agent judges from them; there is no score. Criteria
  below a heading or label "Acceptance" in the description count too.
- Below the facts is the start of the description as a quote, cut after a word at 300 characters. With
  about 90 issues the page is then about 50 KB. 160 characters gave 38 KB, but often only the background.
- Titles, labels, names, IDs, folders, excerpts and the filter are in code spans on one line, so that they cannot
  add a heading, a list item or a link. Use `_code` for any other text from users too.

### Running agents

With `--agents claude-code,vibe` there is an Agents tab with the live sessions whose folder is in one of the
repos. The harnesses are `claude-code` and `vibe`. Without the setting no command is run and there is no tab.

- `agents.py` asks each harness in the background: every 2 seconds while a page is open, and otherwise
  every 15 seconds, so that a session that finishes meanwhile is noticed.
- For Claude Code it runs `claude agents --json`. The output does not say when a status changed, so the
  time is from when `dcat web` first read it. A session that already had its status at the first read
  has no time, also after a restart of the server.
- For Vibe there is no command to run. `read_vibe` reads the store that Vibe writes under
  `$VIBE_HOME/logs/session` (or `~/.vibe`): each `unified/<id>/listing-summary.json` has the status
  (`running`, `blocked` for waiting for you, `idle`), the working folder, the title and a preview of the
  first prompt, which is the recap. Only a session whose lease a live process has in
  `active/<id>.lock` is listed; one whose TUI has exited is not shown at all, whatever its last status
  was. The live child sessions of a session (`parentSessionId`) are its subagents, described by the first
  line of their prompt. Vibe does not document these files. A session whose files cannot be read is left
  out, and the page does not say so.
- The command does not list subagents. `running_subagents` reads them from
  `~/.claude/projects/<project>/<session>/subagents/`, or below `CLAUDE_CONFIG_DIR`. Claude Code does not
  document these files. The end of a transcript tells whether the subagent has ended, and a transcript
  from before the session's process started is left out. A file that cannot be read is skipped, and the
  page does not say so.
- The command does not have the recap that Claude Code writes when the user has been away.
  `current_recap` reads it from the end of `~/.claude/projects/<project>/<session>.jsonl`, the last record
  with the subtype `away_summary`. This is not documented either. A recap with a newer message after it is
  outdated and not shown. Many sessions have none, and the user can turn them off in Claude Code.
- The issue of an agent is from the links that `agent_links.py` saves. Only an issue in progress counts.
  dcat commands save links only while the server runs with `--agents`, see
  [agent sessions](sharing-a-database.md#agent-sessions). A status set on a page never links an issue to
  an agent, and one other than in progress removes the issue's links.
- `/version` also changes when an agent's name, status, group, subagents, recap or issues do. It starts no command.
- A harness that cannot be read has the reason on the page.

To add a harness, write a function that returns its sessions, and add it to `ADAPTERS` in `agents.py` and
its name to `HARNESSES` in `config.py`. Tests must not run a real harness.

## dogcatweb.toml

```toml
host = "127.0.0.1"
port = 48042
agents = ["claude-code"]
allow_edit = ["100.64.0.0/10"]

[[folder]]
path = "~/src"
depth = 2
exclude = ["archive", "forks/*"]

[[folder]]
path = "~/work/billing"
name = "work-billing"
email = "me@work.example"
```

- `dcat web` reads it from the current folder. Without one there, and outside a repo, it reads
  `~/.config/dogcat/dogcatweb.toml` (or the same file below `XDG_CONFIG_HOME`). With `--depth` no file
  is read, so its `host` and `port` are not used either.
- `path` is a repo, or a folder that contains repos. A relative path starts from the file's folder.
- `depth` is how many levels below `path` to search, 2 when left out and 0 for only `path` itself.
- `exclude` has patterns for the path relative to `path`, so `archive` is only the folder directly
  below it and `*/archive` is one at any deeper level. An excluded folder is not searched.
  `--exclude` has the same patterns, relative to the current folder. It is an error without `--depth`.
- `name` is for a `path` that is a repo. Two repos with the same `name` give a warning, and each also
  gets the end of its path, for example `billing (work/api)`.
- `email` is who you are in the repos of that folder: the name that Latest leaves out. Without it, each
  repo has the git `user.email` that applies in its own folder, or the machine username. A repo below
  two tables gets the `email` of the one whose `path` is closest to it.
- An unknown key and a missing folder give a warning. Invalid TOML, a value of the wrong type and no
  repos are errors with exit code 1.
- `allow_edit` has the networks of `--allow-edit`, which is used in place of it when it is given.
- `host`, `port`, `agents` and `allow_edit` are at the top of the file. A `port` in use is an error; another one is never chosen.

## Decided

### Scope

- A change uses the git identity of the repo that has the issue, not of the folder where the server was started. With a `.dogcatrc`, that is the folder of the `.dogcatrc`, not the folder of the store.
- Issues in all namespaces are shown. `visible_namespaces` and `hidden_namespaces` are not used, so a repo can have issues here that `dcat list` hides.
- Three ways to choose stores: the current repo, `dcat web --depth N` below a directory, and a dogcatweb.toml that lists folders or parent folders.

### Starting it

- `dcat web` prints only the address, `http://127.0.0.1:48042`. Errors and warnings are printed too, but not the lines of a store that cannot be read: the pages show those.
- A port in use is an error with exit code 1. If the program there is `dcat web`, the error names its folder and address. It never takes another port by itself.
- dogcatweb.toml has a `[[folder]]` table per folder, with `path` and optional `depth`, `exclude`, `name` and `email`; `host` and `port` are at the top. A folder is a repo or contains repos.
- The file is read from the current folder first. In a repo without the file, `dcat web` shows that repo. Anywhere else it reads `~/.config/dogcat/dogcatweb.toml`.
- Flags take precedence over `DCAT_WEB_HOST` and `DCAT_WEB_PORT`, and those over the file. Relative paths start from the file's folder. An unknown key or a missing folder is a warning; invalid TOML is an error.

### Look

- "Enamel": three panes like a mail client (repos, list, issue).
- Green. Dark mode has a black background. Schibsted Grotesk.
- Tab icon: board columns, two white and one yellow on dark green.
- System, Light or Dark is a choice under Display.
- Every control changes under the pointer and when it is pressed. Under the pointer, a row or card has a bar at the left, a button is filled and text is underlined. Two exceptions: a card of the graph has a frame, since a bar there means ready, and the half of Repos and Filters that is not chosen has a tint, since the chosen one is filled. A touch screen has only the press, because hover would stay after a tap.
- No text that explains how a list is sorted or chosen. No marks or words for the normal state ("ready", "task") in lists. The line below an issue's title always gives state and type, so it has them.

### Pages

- Tabs: Board, Ready, Latest, Closed, Metrics. The board is the start page, also for a single repo. Latest lists each issue once, at its last change, with the time and only that change ("closed"). The heading of a day counts its issues by kind, also those that are not loaded yet, and has the year when it is not this year. A name is shown only when someone else made the change.
- Latest: closed issues are hidden until the button beside the filter field, "Show closed" or "Hide closed", shows them. That is every issue that is closed now, also one with a later comment. The browser remembers the choice. The headings count only what is shown, and there is no button without closed issues.
- Closed: by day, like Latest, with the time each issue was closed on the left. The heading of a day counts every issue closed that day, also those that are not loaded yet.
- Latest and Closed have the same filter field as Ready. It finds issues that are not loaded yet, and the headings then count only the matches. Its text is kept between Board, Ready, Latest and Closed. The type, priority and label filters do not apply to these two.
- Ready: the issues whose state is ready, so not those in progress, which `dcat ready` includes. It has a heading with a count for each priority, and the same filter field as the board. The most recently updated is first in each priority. Epics are among the others and have their number of open subtasks. Subtasks name their epic. The link "Markdown version" at the right below the filter field is for agents.
- Every row and card has the issue's ID in the lower right corner. In lists that mix repos it is a badge in the colour of the repo, which replaces the repo's name; a pair has both IDs.
- Repo page: grouped by state by default. Display has six groupings, the same choice for all repos: by state, by state folded, by state with epic name, by epic folded, by epic unfolded, by priority. In progress is always on top, and closed issues are folded. A filter field matches title, ID, type, priority, labels, state and "manual" (its text says "Title, ID or label"), and finds closed issues that are not loaded yet. While it is used, the numbers in the headings are only the matches, "Ready (2)".
- Rows show the full title, or one line (key d, or Display), where the facts and the ID stay on the line and the title is cut. From 761 to 1080 pixels a repo's one-line rows have the facts and the ID on a second line. In lists that mix repos, one-line titles have the facts and the repo on a second line. So do Latest and Closed, also for a single repo.
- Issue page: what blocks the issue is above the text. Parent, subtasks, dependencies and folded history are in a column on the right.
- Issue IDs in text are links that show the ID. Long comments are folded, except the newest one, and "Show all" opens all of them. Comments are oldest first, with a switch, as in Jira.
- Board: one column per state, in this order: deferred (with snoozed and draft), blocked, ready, in progress, in review, closed. An issue with an unknown status, written by a newer dcat, is in the first column. Deferred is folded to a strip, and so is every column without issues; a column widens when an issue arrives. When no other column except closed has issues, deferred is open each time the board opens, and folding it there is not remembered. The phone has the same strips, and shows the edge of the next column. It starts on in progress when something is there, otherwise on ready; Back and Reload return to the column you left. Clicking a heading folds or opens a column, and that is remembered. Cards cannot be dragged.
- Board: a menu beside the filter field sorts the cards by Priority (the most recently updated first in each), Updated (newest first) or Created (oldest first). Priority is the default. Choosing the order in use again reverses it, and an arrow shows the direction: down for highest or newest first. One choice applies to every column, except that closed is always newest first. By Created, a card has the time since it was created. For a single repo on a phone the button has only the arrow.
- Board tab: all repos, with the ID badge on the card. A repo's page has a List / Board / Graph / Metrics switch, and its board names the epic on the card. On a board or a graph, the links in the repo column open the same view of the other repos. Its first row is "All", which stays at the top and is chosen on the pages for all repos; on a repo's pages the repo is chosen there, and no tab at the top is.
- Board: an issue opens beside the columns, and the address keeps it. Esc, Close or a click between the cards closes it. Another click on its card does so only with "Second click hides the issue" under Display, which is off by default. The columns keep their places meanwhile, and scroll sideways. A card that an agent moves goes to its new column and is yellow for a few seconds.
- Graph: one repo at a time, never several together. It shows both what to start next and how the project fits together. A blocker is to the left of the issues it blocks. An epic is a box around its subtasks, with "3 of 8 closed" and a bar, so an arrow only ever means "blocks". Issues that are ready have a green edge and tint.
- Graph: a dependency on a deferred issue is a dashed arrow, since dcat does not count it as blocking. "blocks 5" counts the open issues that wait for this one, directly or not. Closed issues are not drawn.
- Graph: issues without a dependency, parent or subtask are always shown below, under "Not connected (13)". A filter dims the connected issues that do not match, so the others keep their places, and hides the ones below.
- Graph: selecting an issue marks what is before and after it, and dims the other connected ones. The issue opens beside the graph, as on the board.
- Graph: a dependency of or on an epic is written as "blocked by <ID>" and has no arrow, which would cross the cards in the box. The same goes for one of the arrows in a cycle. An epic in an epic is a card in the outer box.
- An issue whose status is blocked, but with every dependency closed, has "No open blockers" in the "Blocked by" box.
- The close reason is in a box like "Blocked by", above the description.
- Opening an issue keeps the list and its address, so Reload and Back return to it. The address has only the ID, `?open=<ID>`, and `?open=<repo>/<ID>` when several repos have an issue with that ID. The filter's text is in the address too.
- A change by an agent never takes the keyboard focus, closes a menu, folds what is open or moves the text you read: only the parts that differ are replaced. On the board, a link in an issue opens beside the columns too.
- Several repos: the repo's name in the ID of the open issue is a link to the repo, and the rest of the ID copies all of it. The link opens the same view as the page, like the repo column: the repo's board from a board, its graph from a graph, and otherwise its list. An issue with another namespace has the repo's name as a link before its ID. With a single repo the whole ID copies it.
- The issue page also shows related issues, duplicate of, duplicates and "snoozed until <date>".
- External references to known issues are below the title, after the words "External reference": ID, title and state, on both issues, also when only one names the other. They are beside the words when they fit there, otherwise below them. The whole chain is there, one below the other, with one link for issues that are the same work, and it folds after five. A URL or an unknown ID is under "External reference" in the right column.
- The same work filed in two repos is one row or card with both ID badges, on Board, Latest, Ready, Closed and in search. That is when one names only the other in its external reference, and title and state are the same; a prefix like "slug: " does not count. The row opens the issue that is named, and counts have the pair once. Display has "Same issue in two repos: One row, Two rows".
- Single repo: an external reference to another repo is a plain ID, since other stores are not read.
- Search: open issues, title matches first. Checkboxes with counts include deferred, closed and deleted issues. Text around the match is shown only when the title does not match. Words match anywhere, in any order, as in the filter field, and matches at the start of a word are first.
- Empty pages state only the fact. A search that matches only closed issues also has "Show 5 closed".
- Long lists load more rows while scrolling. Title matches in search have a "Show 50 more" button instead, so the matches in the text can be reached. If loading fails, the button stays.
- A repo's closed issues are one folded group, "Closed (n)", newest first.
- Single repo: tabs Board, Issues, Graph, Latest, Closed, Metrics, the repo's name at the top left, and filters with counts in the left column. On a phone and below 1081 pixels they are in a Filters menu beside the filter field; its button names the filter in use.
- Several repos: a switch at the top of the left column, "Repos" and "Filters", changes only what the column shows, and the browser remembers it. Filters has the type, priority and label filters of a single repo, and the name of the one in use is on the switch. It is disabled on pages without these filters, such as Latest and Closed, and the column has the repos there. Below 1081 pixels the filters are the same menu as for a single repo.
- Clicking a repo or a filter in the left column keeps the scroll position of the column, so the link stays under the mouse. The column scrolls only when the current one is out of view, for example after Cmd+K. On the first page in a tab the current one is in the middle. "No open issues" stays folded or unfolded as you left it, and is always unfolded when the current repo is in it.
- The last filter under Label is "No label", for one repo and for several. It is there only when an open issue has no label.
- Several repos: the counts of the filters are of the page: all repos on the board, the ready issues on Ready, one repo on its List, Board and Graph. The same work in two repos counts once, for the type, priority and labels of both. "All" above the repos counts it once too. Board and Ready keep the filter between them, and so do a repo's List, Board and Graph. Choosing another repo removes it, since labels differ between repos.
- Several repos: "Choose repos" below "No open issues" replaces the repos in the left column with a checkbox for each, and has the number of hidden ones beside it, "2 hidden". Each click changes the page at once, and Done or Esc brings the repos back. On a phone it is on the Repos tab. A hidden repo is not in the lists, the search, Cmd+K, the line about damaged files or any count. Agents are not affected: those in a hidden repo are listed and counted, with their issues. A direct link to a hidden repo or its issue opens, and so does a link from an issue in another repo. The browser saves the names of the hidden repos, so a new repo is shown.
- Changes made by agents appear at once and are yellow for a few seconds, in the list and in the open issue. They are not announced to screen readers.
- Switching between Board, Issues and Graph, or a repo's List, Board and Graph, keeps the filter field's text and the chosen type, priority or label.
- A repo's List, Board and Graph also keep the open issue. The tabs at the top do not, since the issue may not be in the list there.
- Display is in the top bar. On a phone it is on the Repos tab and beside the filter.
- Keyboard: Cmd+K or Ctrl+K opens one field for pages, repos and issues. A repo's name and "board" or "graph" finds that page, and on a page of the repo "board" or "graph" is enough. Enter waits for the matches of the text in the field. j, k, / and d stay. While a row is selected, Space, Shift+Space, PageDown and PageUp scroll the issue. Esc leaves a text field before it closes anything.
- A tab, repo, view or filter that is followed with the keyboard has the focus on the new page too, or its menu button when the menu is closed there. After a click with the mouse nothing has the focus, so that Space scrolls the open issue.
- Linked issues (parent, subtasks, blockers, related, duplicates) have the ID before the title, and the state.
- The line below the title has "created 4mo ago, updated 2mo ago", or only one of them when both are the same day.
- History has the old and the new value ("priority P1 → P2", "labels + ux"). Long texts are only named: "changed description".
- Rows and cards: "manual" and the labels are in the facts, "P1, bug, 5mo ago, cli, docs", and comments are a speech bubble with the number after them. One-line rows leave the labels out. A blocked issue has "blocked by <ID>" on a line below, and more than two are counted. One-line rows leave that line out; cards keep it.
- Clicking the ID in the open issue copies it; in a list or on a card it opens the issue, like the rest of the row. Printing gives only the issue, with real dates.

- Agents: a tab, grouped by Waiting for you, Working, Idle and Unknown status, with the number of those waiting on every page, except on a phone. The number has no colour of its own. An agent is followed by an indented row for each of its issues in progress, with a bold title, priority and type. Every agent has the repo of its folder, also when its issues are in other repos, unless only one repo is shown. "Waiting for you" has the agents that are stopped until the user answers, and those that finished their turn, or started, less than 10 minutes ago. A session without a first prompt says "started just now".
- An agent with running subagents has the number of them after the time, "Claude Code, 1m, 6 subagents", also on cards and in the open issue. Only the Agents tab has the description of each.
- The recap of a session is below its name on the Agents tab, and nowhere else. An outdated one is hidden, not marked with its age.
- Agents are off by default, and turned on with a list of harnesses. The same setting makes dcat record the issue of an agent; there is no separate config key.
- An issue shows its agents on the card or row, "Claude Code, 12m", and in the open issue below its state, with the name of the session. Working is the normal state and has no word; a waiting agent has "waiting for you". One-line rows leave the line out. The graph and Latest do not have it. An agent that has set several issues to in progress is on each of them.
- The marks of agents have no yellow, and a card is not marked as changed when only its agent's state has changed, which happens at every turn.
- An agent's issue is known only when the agent itself set it to in progress. The page never guesses it.

### Metrics

- Four views, for one repo and for all of them: Overview, Flow, Activity and Open work. The left column keeps the view.
- Overview and Flow have a timespan at the top right: 7 days, 4 weeks, 3 months, 6 months or 1 year, 7 days at first. It is text with a small arrow that opens a menu. The address has it, and other views and repos keep it. Activity and Open work have none.
- Overview has a column per day for 7 days, and 13 or 14 columns for the others, so a column has more days in a longer timespan. The last one ends today, so every column has the same number of days.
- Created and closed: two lines on the same dates, created in amber and closed in green, with a pale fill below closed. Each date has both numbers in the colours of the lines, the higher one above the points and the lower one below. Open issues are a line with its own dates.
- Open and Time to close are beside each other from 1081 pixels, and stacked below that.
- Time to close: how many issues were closed within each time, from under 5 minutes to more than 7 days.
- All repos: a table with a row per repo and the same columns, with the number of closed issues, darker where it is higher and without a fill where it is 0. The colours have the same scale for every repo. The repo that closed most is first, and one that closed nothing is not there.
- In the left column, the repos and "All" lead to their metrics.
- The charts and lists have the full width of the window.
- Text is a heading, a label or a number. No sentence explains a number, and nothing is compared with an earlier period.
- A reopened issue counts as closed only at its last close, and an issue filed in two repos counts once. Archived issues are not counted.
- Flow: how long closed issues were waiting before their start, in progress and in review, in the same groups as Time to close, and the ten that took longest from in progress to closed, with their time in each status. Issues that were never in progress are left out.
- Activity: a calendar of closed issues for up to 52 weeks, and the issues of one day below it. A day is a link. The last day with closed issues is chosen at first. The colours have the same numbers as in the table of the repos.
- Open work: the open issues by age, each bar divided into ready or started, blocked, and deferred or snoozed. Below are the lists In progress too long, P0 and P1 not started, Blockers, Snooze ended, Epics nearly done and Forgotten, without the empty ones.
- Open work: the limits for "too long" and "forgotten" are what 95% of the closed issues of the same repo were at or below: the time in progress, and how many others were closed meanwhile. A repo with fewer than 20 closed issues has none. An issue that is unchanged for 90 days is forgotten in every repo, since nothing passes it where nothing is closed. The page does not explain this.

### Damaged files and names

- A line below the top bar on every page names each damaged repo with a link, and says how many lines, or that the file, cannot be read. The repo has a warning triangle in the repo column, and on a phone the Repos tab has it.
- The repo's own list, board and graph say which lines and why, for example "Lines 811, 813 and 815: merge conflict markers". A file that cannot be read gives the reason and path in place of the list, and the repo is in its own group, "Cannot be read", at the top of the repo column.
- An empty file shows "No issues.", the same as a new repo.
- Two repos with the same folder name get the shortest path that differs (`git/api`, `work/api`), unless dogcatweb.toml gives them a `name`.

### Narrow windows and widths

- From 761 to 1080 pixels a Repos button slides the repo column in over the list.
- From 761 pixels the tabs, a repo's List, Board and Graph links and the filter field have the same place on every page that has them, and opening an issue does not move them. For this the filter of a repo's board and graph is on a line below the name, as in its list. On pages for all repos there is no name, so the filter is on the first line.
- `blocking="render"` on `list.js` and `board.js` in `frame.html` keeps the page from being drawn before the left column is scrolled and the columns are folded. A script that moves something when the page opens needs it too.
- The line between the list and the issue can be dragged; double-click or Home resets it, and the arrow keys work.
- More than five closed subtasks are folded. Titles over 90 characters get smaller type. History goes below the text when it is alone.

### Phone

- Not decided: what the graph is on a phone. For now it is a list, with subtasks indented below their epic and "blocked by <ID>" in place of the arrows.
- With `--agents`, Agents is an eighth tab, before Repos. It does not have the number of agents waiting for you there, only in wider windows.
- The controls at the top of a page are 12 pixels from the edge and 44 pixels high, and Display is the last one. The Agents page has none.
- The chosen tab is bold. Every tab is as wide as its bold label, so the tabs stay in place.
- A tab returns to where it was left, also after an issue was opened, unless the filter is another one by then. The board still starts on what is in progress. A tap on the current tab goes to the top.
- A tapped tab is marked before the server answers. While an issue is open, the tab of its list is marked, and none for a pasted address.
- Links and buttons are at least 44 pixels high, and change colour while they are pressed.
- An issue filed in two repos has both IDs beside the facts when they fit on one line, and otherwise on a line of their own below. A comment count that wraps starts where the facts do.
- Tabs at the bottom, search as a tab. The board is the first one, and these seven always stay: Board, Ready, Latest, Closed, Metrics, Repos, Search. Back is a link above the title. When it scrolls out of view, a bar at the top has Back, and the title too once that is out of view. Back returns to the list you came from.

### Words

- "Open" means not closed. An issue with the status open is "ready" when it can be started, and otherwise "blocked", "snoozed" or "parent deferred".

### Stack

- Flask with Jinja templates, run by waitress. Both are core dependencies of dogcat, not an extra, and are imported only inside the `web` command.
- The browser code is plain ES modules, without a framework or a build step. Types are JSDoc comments, checked with `tsc --noEmit`.
- Plain CSS.
- An open page asks `/version` every second. It fetches again when the answer has changed, and once a minute for times such as "2m ago" and snoozes that end.
- Browser behaviour is tested with Playwright in CI.
- Lint: ruff, oxlint and oxfmt. Node is needed only for development.

### Added while planning the work

These are not from the design of the pages.

- The server answers only requests whose Host header is an IP address, localhost or the chosen host, on every address that it listens on. There is no login, so another website could otherwise read the issues through DNS rebinding; such a request has a domain name in the header, never an IP address. `--allow-host NAME`, which can be repeated, adds a name, for example that of the machine in a private network. The refusal names the option. With `0.0.0.0` or `::` a warning is printed, since every network interface is listened on.
- A Content-Security-Policy allows only the server's own files, so an image in an issue's text is not fetched from the internet.
- The repos are found at startup. A repo that is created later appears after a restart.
- The name that Latest leaves out is the git `user.email` of each repo, read in the repo's folder, or the machine username without one. An optional `email` in a `[[folder]]` table replaces it for the repos in that folder. It is looked up once per repo, at startup.
- `dcat web --reload`, started with `just web`, is for development. It restarts the server when the code changes, and shows the traceback in the page until broken code is fixed.
- Archived issues (`.dogcats/archive/`) are not shown.

### Editing

- A click on the title replaces it with a text field, with Save and Cancel below it. Enter saves and Esc cancels. Selecting a part of the title does not open the field. With the keyboard, Tab stops at the title, and Enter opens it.
- Text that is being typed is never changed by a live update. When two people change a title, the last one that is saved stays.
- The status, priority and type in the line below the title are text with a small arrow, and each opens its own menu.
- Choosing "closed" closes the issue at once. The words "add reason" beside it open a field for the close reason in the menu.
- The status menu has the saved status. When the issue is shown as blocked or snoozed for another reason, that is text beside the menu, "open" and then "blocked". A ready issue has "open" there.
- A client on this machine can edit. Others need `--allow-edit` with their network, since there is no login, and without it their pages have no menus.
- After a change the issue and its row are yellow for a few seconds, like after a change by an agent.
- Closing an issue saves who closed it.

## Rejected

- Hiding the namespaces that a repo's dogcat config hides.
- Stack: FastAPI or Python's http.server; granian or Werkzeug's server; TypeScript with a compile step, htmx, Svelte or React; Sass or Tailwind; server-sent events; an optional `web` extra; oxlint without type checking; Playwright only locally, or only Flask's test client.
- Reusing the look of another project: dogcat should have its own.
- Other own designs: Line map, Territory, Two halves.
- Hover: a darker background on everything; or a frame round rows, cards and buttons.
- Start page with "For you" or priority first; repo groups or "new since last visit" on Latest.
- Blue, graphite and a light repo column; system font and Overpass; softer, grey and nearly black dark modes.
- Phone: tabs at the top, a menu, fixed Previous and Next.
- Repo above the title, as a heading, in its own column, or first on the second line.
- Showing titles in place of issue IDs in text; empty pages with a next step.
- Changes that wait for a click, or that are not marked.
- Long lists that stop, or that only have a button.
- Latest: a row for every change, or a row that lists several changes to an issue.
- Latest: hiding closed issues under Display, where nothing on the page shows that they are hidden; hiding only the rows whose last change is "closed".
- Narrow windows: a Repos tab, or three narrow columns.
- From 761 pixels: the filter above the name of the repo; a visible heading above it on the pages for all repos too; or the filter and List, Board and Graph on one line without the name.
- Board: columns of equal width, since in progress and in review are usually empty; one row per repo or epic, which takes much more scrolling.
- Board: remembering the folded columns per repo.
- Board: sorting under Display, or a menu in each column's heading; the browser's own menu for it; the oldest first in each priority.
- Board: the tab second, last or before Closed; on a phone, empty columns at full width or hidden.
- Latest, or the issue list of a single repo, as the start page.
- Graph: a row "Start next" above it, or columns by the number of steps to wait with the epics in a row above; only around one issue, or a free-form map with related issues.
- Graph: unconnected issues folded or left out; closed issues dimmed, or no count of them; the same arrow, or none, for a deferred blocker; hiding what a filter leaves out, or the groups without a match.
- Metrics: large numbers at the top, "5 more than 4 weeks ago", lists of the open issues by priority, type, state and label, buttons or a row of links for the timespan, and the median time to close; captions that explain the statistics. Created and closed side by side, as a row per week, or as bars above and below a line, wide or slim. Only closed issues. Open issues as numbers below the dates. A small chart or one bar for each repo. Flow as a grid of days and times, and times by priority. Activity with totals, the longest run, the busiest days and the hour of the day. Open work with its counts beside the chart, or as a line on the Overview, and a table by repo and age. A report in sentences. Comparing people, velocity and estimates.
- Tab icon: half cat and half dog, the letter d with an ear, a paw print.
- Agents tab, for an agent with several issues: only the newest, or with a count of the others; a line per issue, which looks like the lines of the subagents; the agent's row repeated for each issue.
- Agents tab, the repo of an agent: only on agents without an issue, or only when an issue is in another repo.
- Startup: the number of repos or a list of them; the next free port, or pointing to a server that already runs.
- dogcatweb.toml: one list of folders, or separate lists of repos and parents; reading it only from the current folder, or only with --config.
- Damaged file: only on the repo's own page, or on each of its issues. A warning for an empty file.
- Repos with the same name: the full path, or an error at startup.
- Numbers while filtering: "2 of 15", or the total. Single repo on narrow screens: filters in a column that slides in, or none.
- Several repos: the filters only in a menu beside the filter field, or in the left column below or above the repos; "All repos 157" as the left half of the switch, or as the first row, which sounds like 157 repos.
- Hiding a repo: "Choose repos" below "All"; a button on each row of the left column, or on the repo's own page, the last two with a folded group "Hidden (2)" at the bottom of the column. A new repo that starts hidden, "not found" for a direct link, and leaving out the agents of a hidden repo.
- Close reason: a Description heading, or the reason after the description. An issue page without "ready" and "task".
- Blocked without open blockers: "blocked (set by hand)", or no explanation.
- One-line titles in mixed lists: without type and age, or not at all. Switching view: keeping only the chosen filter, or nothing. Announcing changes to screen readers: the open issue, or a number.
- External references: only the ID, or the ID and title without words that say what they are; rows in the right column, or a box above the description; only on the issue that has the reference; only direct ones; every issue in a pair.
- The same work in two repos: always two rows, or hiding one of the issues. Single repo: reading the other store for the title.
- The ID in lists: first in the facts, or on a line above the title. One-line titles: without type and age, with a second line in a repo's list, or without the ID.
- Phone: full-width columns, or column names as tabs; starting on blocked, or always on ready; fewer tabs; only the gesture in place of a link Back.
- Copying the ID from a list, with a click or a key.
- The link from an issue to its repo: the repo's name before an ID that starts with it, or "2 open in <repo>" after the ID. Opening the list from every page.
- Linked issues: the ID below the title, or as a tooltip. Created date in the right column, or only in history. History: text changes line by line, or only the field name.
- Rows: labels as a setting, on a line of their own, or only when the filter matches them; the title of the blocker, or no blocker; comments in words, or not at all; a filter for manual.
- Left out on purpose: snooze dates on rows, who deleted an issue and why, and comment IDs.
- With an issue open on the board: folding the other columns, or a narrower issue. A "commented" row on Latest that opens at the comment, or has its first line. Search that shows closed matches at once.
- Enter to move into the issue; Ready by repo, with only a total, or without a filter; epics last in each priority or left out of Ready; all changes counted on Latest, or no numbers; the close reason, in one line, three lines or as a setting; search only from the start of words; short IDs, or no type and age, in narrow windows; comments never folded; the open issue on top of the board; tabs at the top that follow the chosen repo.
- Agents: every agent in the left column, or in a strip below the top bar; only on the board, with dashed cards for those without an issue. A yellow number. Counting only agents that are stopped, or all idle ones; 30 minutes, or no time limit. A plain on/off setting, or a choice under Display. On a phone, on the Repos tab above the repos, where the user did not find them, or a tab in place of Closed; for a single repo, at the top of the board, or in place of Graph.
- Many single-letter keys with a ? overview; only the four old keys.
- Editing the title: a pencil or the word "Edit" after it. Ending it without buttons, where leaving the field saves, or with only Save beside the field.
- Editing: the values as buttons with a border, or one button "Change" with a menu for all three. Beside "closed", a pencil or an arrow that folds out; always asking for a reason, or requiring one. The state in the line, with "open shown as blocked" in the menu or without an explanation.
