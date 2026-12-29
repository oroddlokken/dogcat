# Sharing a dogcat store between multiple repos

This guide covers the two shared-store setups: a global default store set in the global config, or a per-repo `.dogcatrc`. The two can coexist. The third setup, a repo's own local `.dogcats/`, is the default and needs no configuration.

## Quick start (recommended): global config

If you want every new repo on the machine to use the same shared store automatically, set the global default store
once in the global config:

```bash
dcat config set --global default_storage /path/to/shared/.dogcats
```

After that, every repo without its own `.dogcats/` or `.dogcatrc` resolves to the shared store. Namespace is derived from the repo directory name, e.g. `~/dev/læring/` → `laering` (see [Config precedence](#config-precedence) for the exact rule). No per-repo `.dogcatrc` or `config.local.toml` needed.

The config is stored in `$XDG_CONFIG_HOME/dogcat/config.toml` (or `~/.config/dogcat/config.toml`).

**Agents:** `--global` writes to the user's home directory, not the repo, and changes which store dcat uses in every repo on the machine that has no `.dogcats/` or `.dogcatrc`. Show the user the current value with `dcat config get --global default_storage` and get confirmation before writing it. The same applies to `dcat init` and `dcat init --use-existing-folder` below: both create files in whatever directory you are standing in, so ask the user to run them rather than running them to try something out.

The `.dogcatrc` / `config.local.toml` setup below is still supported. Use it when you want a specific repo to opt into a different namespace, or to share between just a few repos rather than between all of them.

## Example layout (per-repo setup)

```
~/dev/issues/              # contains the shared store
  .dogcats/
    issues.jsonl           # single source of truth
    config.toml            # shared config (namespace = "issues")

~/dev/backend-app/
  .dogcatrc                # points to ~/dev/issues/.dogcats
  .dogcats/
    config.local.toml      # namespace = "backend"

~/dev/frontend-app/
  .dogcatrc                # points to ~/dev/issues/.dogcats
  .dogcats/
    config.local.toml      # namespace = "frontend"

~/dev/infrastructure/
  .dogcatrc                # points to ~/dev/issues/.dogcats
  .dogcats/
    config.local.toml      # namespace = "infra"
```

## Per-repo setup (manual)

### 1. Initialize the shared store

```bash
cd ~/dev/issues
dcat init --namespace issues
```

### 2. Point each repo at the shared store

In each app repo, write a `.dogcatrc` that points to the shared store:

```bash
cd ~/dev/backend-app
dcat init --use-existing-folder ~/dev/issues/.dogcats
```

This creates a `.dogcatrc` file containing the path to the shared `.dogcats` directory. Repeat for each repo.

### 3. Set per-repo namespace

Each repo gets its own namespace so issues are prefixed accordingly (e.g. `backend-a3f2`, `frontend-8kx1`):

```bash
cd ~/dev/backend-app
dcat config set namespace backend --local

cd ~/dev/frontend-app
dcat config set namespace frontend --local

cd ~/dev/infrastructure
dcat config set namespace infra --local
```

The `--local` flag saves to the local config, `config.local.toml` (inside `.dogcats/` next to your `.dogcatrc`), so each repo keeps its own defaults without affecting the others.

### 4. Filter visibility per repo (optional)

So each repo only shows its own issues by default:

```bash
cd ~/dev/backend-app
dcat config set visible_namespaces backend --local
```

For multiple namespaces, separate them with commas:

```bash
dcat config set visible_namespaces backend,shared --local
```

You can always see all issues with `--all-namespaces` or a specific namespace with `--namespace frontend`.

### 5. Add `.gitignore` entries

Add to each repo's `.gitignore`:

```
.dogcats/config.local.toml
```

Commit `.dogcatrc` so every clone resolves to the same shared store, and write a path relative to the repo — `parse_dogcatrc` resolves a relative path against the `.dogcatrc` directory, while the absolute `~/dev/...` paths shown above only work on the machine that created them. Keep `config.local.toml` out of git: it contains this checkout's namespace and visibility choices, and committing it applies one developer's choices to everyone else's checkout.

## Migrating existing repos

No command merges an existing per-repo store into a shared one. Leave existing repos on their own `.dogcats/` store: a local store takes precedence over the global default store, so they keep working unchanged while new repos add issues to the shared store. To move issues across anyway, read the old store with `dcat export` and re-create each issue in the shared store with `dcat create --namespace <ns>`. Make every write through the CLI (see AGENTS.md, "Store safety"): a hand-concatenated `issues.jsonl` can have duplicate IDs and events out of order, which the merge driver cannot resolve.

## Cross-repo issue creation

From any repo, create issues in another namespace using `--namespace`:

```bash
# Working in backend, create an issue for frontend
cd ~/dev/backend-app
dcat create --namespace frontend "Update API response parsing after endpoint change" \
  --type task --priority 2 --labels api

# Check what's pending for frontend
dcat list --namespace frontend
```

The issue gets a `frontend-xxxx` ID and shows up in the frontend repo's default view.

## Config precedence

dcat looks for the store directory in this order and uses the first match:

1. **Walk up from the cwd, checking `.dogcatrc` before `.dogcats/` at each level.** The cwd is just the first level of that walk, not a separate step: a `.dogcatrc` in the current directory takes precedence over a `.dogcats/` in the same directory. That ordering is deliberate — a repo that uses a shared store has a local `.dogcats/` containing only `config.local.toml`, so preferring the directory would make dcat use an empty store without printing an error. The walk is what makes `dcat` work from a subdirectory of a repo. It stops at `get_rc_walkup_boundary` (git toplevel, else `$HOME`) rather than at the filesystem root, and it refuses a `.dogcatrc` whose target is owned by another user. Both of those guards have an environment escape hatch — see the table below.
2. **The main worktree's `.dogcatrc`, then its `.dogcats/`**, when the cwd is inside a linked git worktree. `git rev-parse --git-common-dir` resolves the main worktree root, and the first of the two that is present there is used, in the same order as on the walk. A worktree therefore needs no copy of an uncommitted `.dogcatrc`.
3. **Global `default_storage`** from `$XDG_CONFIG_HOME/dogcat/config.toml` (default `~/.config/dogcat/config.toml`), tried only when neither of the above finds a store.

For the chosen store, config is merged in this order (a later file overrides an earlier one):

1. **Shared `config.toml`** in the shared `.dogcats/` directory
2. **Shared `config.local.toml`** in the shared `.dogcats/` directory
3. **The repo's `config.local.toml`** in `.dogcats/` next to the repo's `.dogcatrc` (when using `.dogcatrc` setup). In a linked git worktree that uses the main worktree's `.dogcatrc`, this is the file in the main worktree.

Settings in the repo's `config.local.toml` (namespace, visible_namespaces) always take precedence.

When dcat uses the global default store (no local `.dogcats/`, no `.dogcatrc`), the namespace is the slug of the git repo-root directory name when the cwd is inside a repo (so `myrepo/src/` yields `myrepo`, never `src`), or the slug of the cwd folder name when outside any repo — falling back to the shared store's `config.toml` namespace when that name isn't sluggable. In a linked git worktree the name is that of the main worktree root, so `myrepo/.worktrees/feature-x/` also yields `myrepo`. Repos that reach the same store through a `.dogcatrc` — or the store's own home directory — do *not* count as using the global default store: they use the normal config chain above. dcat prints a one-time notice on stderr whenever the global default store is used, so a command that writes to the shared store this way always names that store.

The global config accepts `visible_namespaces` and the global-only `default_storage`, `my_identities` and `pre_write_hook`. See [write hooks](write-hooks.md) for the security and scope of `pre_write_hook`. `dcat config set --global` rejects other keys.

`my_identities` is a list of your other git emails and usernames. dcat records each change under the git `user.email` of that moment, or the machine username, so one person can appear under several names. The current one always counts as you and need not be listed:

```bash
dcat config set --global my_identities me@work.example,me@home.example,me
```

## Agent sessions

While `dcat web --agents claude-code` runs, dcat records which agent session set an issue to `in_progress`, in the repos that it shows. There is no other setting. An issue that an agent starts while `dcat web` is not running has no link, until the agent sets the status again.

The server says which stores it shows in a file in the cache folder (`$XDG_CACHE_HOME/dogcat`, or `~/.cache/dogcat`). It refreshes the file at least every 15 seconds, and dcat commands ignore one that is older than a minute.

The session ID is read from the environment of the shell that runs `dcat create` or `dcat update`. Claude Code is supported through `CLAUDE_CODE_SESSION_ID`. Vibe sets no session ID, only `VIBE_SESSION=1`, so for Vibe the link is to the live session whose working folder is the repo, read from `$VIBE_HOME/logs/session`. A command that is not run by an agent records nothing, and neither does one with `--branch`.

The links are in `.agent_links`, in the folder of `issues.jsonl`, so repos that share a store share the file too. It is never committed: `dcat init` adds it to `.gitignore`, and in a repo without that line dcat adds it to `.git/info/exclude`. If git still does not ignore the file, or the exclude file cannot be written, dcat prints a warning and records nothing.

A link is removed when a command, the TUI or `dcat web` gives the issue another status or deletes it, and at the next write after 30 days. Setting `in_progress` in the TUI or in `dcat web` records nothing, because a person does that, even when an agent's shell started the program. `src/dogcat/agent_links.py` reads and writes the file.

## Environment overrides

Four variables change store behaviour with nothing in `config.toml` to show for it. The first two are escape hatches: they disable a security check, so set them per-command rather than in a shell profile.

| Env var | Default | Effect |
| --- | --- | --- |
| `DCAT_UNSAFE_CROSS_USER=1` | unset | Accept a `.dogcatrc` whose target is owned by another user. Intended for shared CI, where the ownership check does not tell you anything useful. |
| `DCAT_RC_WALKUP_UNRESTRICTED=1` | unset | Drop the `get_rc_walkup_boundary` limit and walk to the filesystem root, so any ancestor `.dogcatrc` — including a planted `/tmp/.dogcatrc` — can change which store dcat uses. |
| `DCAT_LOCK_TIMEOUT_SECS` | `30` | How long a write waits for the advisory lock. Raise it for a store on slow shared storage. |
| `DCAT_GIT_TIMEOUT_SECS` | `10` | Per-`git`-subprocess timeout. Raise it when a stalled NFS `$HOME` or credential helper makes git calls hang. |
