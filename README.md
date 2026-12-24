# Dogcat - lightweight, file-based issue tracking and memory upgrade for AI agents (and humans!)

`dogcat` is a memory upgrade for AI agents. No more tracking issues and progress in Markdown files and burning your context window on them. With a simple command line utility (and some TUI niceties!) you can create, edit, manage and display issues.

- [Installation](#installation)
- [Usage](#usage)
  - [Telling your agent to use dogcat](#telling-your-agent-to-use-dogcat)
  - [Command cheat sheet](#command-cheat-sheet)
  - [Web page](#web-page)
- [Screenshots](#screenshots)
- [Tips & tricks](#tips--tricks)
- [FAQ](#faq)

## Installation

### Homebrew (macOS and Linux)

```bash
brew install oroddlokken/tap/dogcat
```

This installs `dcat`/`dogcat` and handles Python and dependencies automatically.

### pip / pipx / uv (all platforms)

```bash
# With uv (recommended for CLI tools)
uv tool install dogcat

# With pipx
pipx install dogcat

# With pip
pip install dogcat
```

### From source

Install `uv`, then run `./dcat.py`.

## Usage

Run `dcat init` to create a dogcat store in your repository. Then you can run `dcat prime` to see the information an AI agent should use.  
For a guide more suited for humans, run `dcat guide`.

If you don't want to store issues in git, use `dcat init --no-git`.

### Sharing a dogcat store between multiple repos

Three setups, in order of scope:

1. **Per-repo:** `dcat init` creates a local `.dogcats/`. The default.

2. **A few repos sharing one store:** `dcat init --use-existing-folder /path/to/.dogcats` writes a `.dogcatrc` in the repo pointing at the shared directory. Each repo can set its own namespace with `dcat config set --local namespace <name>`.

3. **Global default store:** Set a store that dcat uses in every repo without its own `.dogcats/` or `.dogcatrc`:

   ```bash
   dcat config set --global default_storage ~/dev/issues/.dogcats
   ```

See [docs/sharing-a-database.md](docs/sharing-a-database.md) for the namespace rules, the resolution order, and the config precedence chain.

Use optional [write hooks](docs/write-hooks.md) to validate records with your own command before dcat writes them.

### Telling your agent to use dogcat

Run `dcat example-md` to print a starting block for your `AGENTS.md`/`CLAUDE.md`. It covers the session-start command, when to mark an issue `in_progress`, when to ask before creating an issue, and the approval gate before closing one:

```bash
dcat example-md >> AGENTS.md
```

This is only a starting point - it's up to you to decide how dogcat fits best in your workflow!

`dcat prime` mainly describes how to use the dcat CLI, not how your workflow should be.  
`dcat prime --opinionated` prints the opinionated workflow guide: it adds rules for creating, updating and
committing issues.

You can run `diff <(dcat prime) <(dcat prime --opinionated)` to see the differences.

### Command cheat sheet

| Command | Action |
| --- | --- |
| **Global** | |
| `dcat -C /path/to/repo list` | Run as if dcat started in another directory (must come before the subcommand) |
| **Creating** | |
| `dcat create "My first bug" -t bug -p 0` | Create a bug issue, with priority 0 |
| `dcat c b 0 "My first bug"` | Same as above, using `dcat c` shorthands for type and priority |
| `dcat create "Turn off the lights" --manual` | Create a manual issue (needs a person for at least one step) |
| **Viewing** | |
| `dcat list` | List issues (closed, deleted and snoozed ones are hidden) |
| `dcat list --tree` | List issues as a parent-child tree |
| `dcat show $id` | Show full details about an issue |
| `dcat show $id1 $id2` | Show several issues, with a separator line between them (JSONL with `--json`) |
| `dcat show $id --include-history` | Show an issue with its full history appended |
| `dcat show $id --archived` | Show an issue also if `dcat archive` moved it, and list archived children |
| `dcat search "login"` | Search issues across all fields |
| `dcat search "bug" --type bug` | Search with type filter |
| `dcat search "login" --archived` | Search archived issues too |
| `dcat labels` | List all labels with counts |
| **Visualizing** | |
| `dcat graph` | Show all dependencies and parent-child relationships as a text diagram |
| `dcat graph $id` | Show the subgraph reachable from an issue |
| **Filtering** | |
| `dcat ready` | List issues that are ready to work on (not blocked by a dependency) |
| `dcat blocked` | List issues blocked by a dependency |
| `dcat in-progress` | List issues currently in progress |
| `dcat in-review` | List issues currently in review |
| `dcat pr` | List issues in progress and in review |
| `dcat manual` | List issues marked as manual |
| `dcat recently-added` | List recently added issues |
| `dcat recently-closed` | List recently closed issues |
| **Updating** | |
| `dcat update $id --status in_progress` | Update an issue's status |
| `dcat close $id --reason "Fixed the bug"` | Close an issue with reason |
| `dcat reopen $id` | Reopen a closed issue |
| `dcat delete $id` | Delete an issue (no command restores it) |
| `dcat create "Title" --branch main` | Commit the issue onto another local branch without checking it out (works on every mutating command; nothing is pushed) |
| **TUI** | |
| `dcat tui` | Launch the interactive TUI dashboard |
| `dcat new` | Open the TUI editor to create a new issue |
| `dcat edit [$id]` | Open the TUI editor to edit an issue |
| **Web** | |
| `dcat web` | Show and change the issues in a web page, until Ctrl+C |
| `dcat web --depth 2` | Show every repo in this folder and up to 2 levels below it |
| **Recap** | |
| `dcat wrapped` | Show a recap of your last 12 months of issues, in this repo or in every repo up to 3 levels below this folder |
| `dcat wrapped --everyone --hide-repos` | Count the issues of all people, and hide the repo names for a screenshot |
| **Git & maintenance** | |
| `dcat git setup` | Install the JSONL merge driver for git |
| `dcat git check` | Check that the merge driver is installed in this clone |
| `dcat repair-jsonl` | Move malformed lines out of `issues.jsonl` |
| `dcat history` | Show issue history |
| `dcat diff` | Show uncommitted issue changes |
| `dcat stage $id` | Stage one issue's records for `git commit`, leaving other issues' uncommitted writes in the working tree |
| `dcat doctor` | Run health checks on issue data |
| `dcat archive` | Archive closed issues to reduce startup load |
| `dcat prune` | Permanently remove deleted issues |
| `dcat config` | Manage dogcat configuration |
| `dcat stream` | Stream issue changes in real-time (JSONL) |

### Web page

`dcat web` shows your issues in the browser: a board, lists, a graph of the dependencies in a repo, search and the open issue beside them. Changes appear while the page is open, and Cmd+K or Ctrl+K finds a page, a repo or an issue. The title, status, priority and type of the open issue can be changed. Run it in a repo and open the address that it prints:

```bash
dcat web
# http://127.0.0.1:48042
```

It runs until Ctrl+C. There are three ways to choose the repos:

1. **One repo:** run `dcat web` in the repo, or in a folder inside it.

2. **A folder of repos:** `dcat web --depth 2` shows every repo in the current folder and up to 2 levels below it. Add `--exclude archive` to leave out a folder; it can be repeated.

3. **A file:** `dcat web` reads `dogcatweb.toml` from the current folder. Without one there, and outside a repo, it reads `~/.config/dogcat/dogcatweb.toml`:

   ```toml
   [[folder]]
   path = "~/src"
   depth = 2
   exclude = ["archive"]

   [[folder]]
   path = "~/work/billing"
   ```

Choose another address with `--host` and `--port`, with `DCAT_WEB_HOST` and `DCAT_WEB_PORT`, or with `host` and `port` at the top of the file. A port in use is an error.

There is no login. With the default address, only programs on your own machine can read the issues. With another `--host`, everybody who can connect to that address can read them, and only your own machine can change them. `--allow-edit 100.64.0.0/10` also lets the clients in that network change issues. The server answers requests for an IP address, `localhost` and the `--host` address, and refuses other host names. To open it by a machine name, add the name: `dcat web --host 192.0.2.10 --allow-host laptop.example`.

See [docs/web-ui.md](docs/web-ui.md#using-it) for every option and every key in the file.

### Git Workflows: Merges and Concurrent Edits

dcat has a custom merge driver (`dcat git setup` installs it) that resolves most JSONL conflicts automatically. The driver merges the file record by record, with one rule for each record type:

- **Issues**: the record with the higher status rank is kept; between statuses of the same rank, last-writer-wins (LWW) by `updated_at`. Status rank is `draft` < the active statuses (`open`, `in_progress`, `in_review`, `blocked`, `deferred`) < `closed` < `tombstone`; the record with the higher rank is kept regardless of timestamp, so a close or delete on one branch is never reverted by a later edit that left the issue open elsewhere. If only one branch changed the issue, its record is kept, and a reopen is kept over the close that it undid. Within one rank the **entire** record with the later `updated_at` is kept, except that the comments of both branches are merged — concurrent edits to different fields on the same issue may result in data loss. For example, if branch A edits the title and branch B edits the priority (with a later timestamp) and both leave the issue open, B's entire record is kept and A's title edit is lost.

- **Dependencies & Links**: Three-way merge with add/remove semantics. A dependency or link deleted on one side stays deleted when the other side did not change it.

- **Events**: The union of both sides' records, deduplicated by identity.

**Detecting concurrent edits:** After a merge, run `dcat doctor --post-merge` to list the issues that both branches edited. The output shows which fields were affected and their values on each branch. It also lists the issues that the merge took out because one branch had archived, pruned or moved them. If the merge dropped an edit you want, set the field again with `dcat update`. To avoid this, coordinate edits across branches.

See [docs/merge-coverage.md](docs/merge-coverage.md) for the claim-to-test matrix and the known limitations.

## Screenshots

Table view (`dcat list --table`):  
![Table View](static/dcat-list_table.png)

Tree view (`dcat list --tree`):  
![Tree View](static/dcat-list_tree.png)

List view (`dcat list`):  
![List View](static/dcat-list.png)

Ready issues (`dcat ready`):  
![Ready issues](static/dcat-ready.png)

Issue details (`dcat show $id`):  
![Issue Details](static/dcat-show-issueid.png)

TUI editor for a new issue (`dcat new`):  
![New issue](static/dcat-new.png)

Picker for the issue to open in the TUI editor (`dcat edit`):  
![Select issue to edit](static/dcat-edit.png)

TUI editor for one issue (`dcat edit $id`):  
![Edit issue](static/dcat-edit-id.png)

Web page with the board (`dcat web`):  
![Board in the web page](static/dcat-web-board.png)

Web page with the issue list:  
![Issue list in the web page](static/dcat-web-list.png)

List issues in progress:  
![Issues in progress](static/dcat-in-progress.png)

List issues in review:  
![Issues in review](static/dcat-in-review.png)

## Tips & tricks

Personally, I use these aliases:

```bash
alias dcl="dcat list --tree"
alias dct="dcat list --table"

alias dcn="dcat new"
alias dce="dcat edit"
```

## FAQ

**What's a dogcat?**  
¯\_(ツ)_/¯ Some cats are dog-like, and some dogs are cat-like.

**Why Python?**  
I wanted to use [Textual](https://textual.textualize.io/), which is awesome for making TUIs with. It's also the language I am the most familiar with.

## Development

`dogcat` is now in a state where it can be dogfooded. Included is the issues.jsonl file containing the current issues.
