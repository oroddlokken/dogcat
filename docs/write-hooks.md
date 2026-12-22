# Write hooks

On POSIX systems, dcat can validate pending records with an optional
`pre_write_hook`. It is off by default and accepts any command you trust.

## Gitleaks example

On macOS, install Gitleaks and enable secret scanning:

```sh
brew install gitleaks
dcat config set --global pre_write_hook 'gitleaks stdin --no-banner --redact --ignore-gitleaks-allow'
dcat config get --global pre_write_hook
```

Try a clean write and a synthetic secret in a temporary store:

```sh
(
  tmp=$(mktemp -d)
  cd "$tmp" || exit 1
  dcat init --dogcats-dir "$tmp/store" --namespace trial --no-git
  dcat create 'Clean trial issue' --dogcats-dir "$tmp/store"
  prefix=ghp_
  body=Zx81Kq0LmT4vR7nB2cYw9sHd5jFg3aPe6uQi
  dcat create 'Synthetic secret' --description "${prefix}${body}" --dogcats-dir "$tmp/store"
  echo "Exit: $?"
  rm -rf "$tmp"
)
```

The clean issue is created. The synthetic secret is rejected: the error includes
`pre_write_hook rejected the write (exit 1)` and the redacted Gitleaks finding.
Disable the hook with `dcat config unset --global pre_write_hook`.

The command is set in the global config and applies to every store. It is stored in
`$XDG_CONFIG_HOME/dogcat/config.toml`, defaulting to `~/.config/dogcat/config.toml`; repository and
local config cannot set it. It runs as a shell command, so configure only commands you trust. For
another hook, see the [acceptance-criteria example](../examples/hooks/require_acceptance.py).

## Contract and scope

dcat sends each pending batch as unmodified JSONL on stdin. A batch can
contain multiple data and event records; events can include old values, so a hook that scans for secrets may reject
the removal of one. The hook cannot transform the write. Exit 0 approves; any other exit, failure to start, invalid
global config, or 30-second timeout rejects it. The hook's stdout is discarded on every run. On rejection the error
includes the first 4 KiB of stderr and marks any truncation. The CLI, TUI and JSON error output contain that
diagnostic, with ANSI escapes and control characters removed except for newlines and tabs. A hook must not leave
background processes holding its stderr open, since dcat waits for it to close and rejects the write on timeout.
Print only what you are willing to see in a terminal or an agent's log: name the rule and the issue id, not the
record, and pass `--redact` to Gitleaks. The hook inherits the working directory and environment;
`DCAT_WRITE_TARGET` is the absolute path of the target file.

With `--branch <name>`, the command runs against a scratch copy of the other
branch's store, so `DCAT_WRITE_TARGET` points into a `dcat-branch-…` temporary
directory rather than the store in your repository. A hook that decides by path must not assume the
target is in the current repository.

A command that mutates several ids, such as `dcat close A B C`, sends them as
one batch. A rejection applies to all of them, and dcat prints no success lines.
Otherwise, approval covers a batch, not an entire command or multiple files:
earlier batches may already be written. Hooks do not scan history or cover
Git, manual edits, compaction, merge, archive, `backfill-history`, or repair.
Keep hooks fast and side-effect free; approval does not guarantee the
subsequent write succeeds.

Namespace changes (`dcat update --namespace`, and `dcat rename-namespace` for
both issues and inbox) run the hook while holding the store's advisory lock,
because the whole file is rewritten under it. Other `dcat` processes wait at
most 30 seconds for that lock (`DCAT_LOCK_TIMEOUT_SECS`), the same as the hook
timeout, so a slow hook there makes them give up. Every other write runs the hook before taking the
lock.

The global config is read strictly whenever dcat writes, hook or not. If
`~/.config/dogcat/config.toml` cannot be parsed, every write fails with an
error naming the file until it is fixed.

For exit 127, check paths, permissions and shell quoting. For a timeout or
other rejection, run the hook command directly with synthetic JSONL and check its
exit code. For invalid config, check the TOML and ensure the value is a string.
