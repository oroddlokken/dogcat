# Testing

Read this before writing or debugging a test. `AGENTS.md` contains the day-to-day commands; this
file contains what those commands do not tell you.

## Isolation is autouse, and a test can escape it

`tests/conftest.py` is the only conftest. Three autouse fixtures isolate every test:
`_isolate_cwd` chdirs to `tmp_path`, `_isolate_xdg_cache` and `_isolate_global_config` redirect
`XDG_CACHE_HOME` and `XDG_CONFIG_HOME`. The search for a store and its config walks *up* from the
cwd, so a test that chdirs back into the checkout, or shells out with `cwd=` pointing at the repo
root, escapes the isolation and writes to this repo's real `.dogcats/`. Conftest's own docstring
records what happens without the guards: failures in bulk, and writes into the live
`config.local.toml`.

Pass an explicit `--dogcats-dir` (see `tests/cli_test_helpers.py`) or take the `git_repo` /
`temp_dogcats_dir` fixtures rather than relying on the cwd.

## Running one test

No `just` recipe accepts a pytest node ID. Run pytest directly:

```bash
uv run pytest tests/test_merge_driver.py::TestMergeJSONL::test_deps_union
uv run pytest tests/test_merge_driver.py
```

Most tests are methods on a `Test*` class, so a bare `file.py::test_name` node id fails to collect.
Get the real id with `uv run pytest --collect-only -q <file>`.

## Where local runs diverge from CI

CI runs `uv run pytest --timeout 30 -n 8 -m "not browser" tests` on Python 3.11 and 3.14, and the
tests marked `browser` in two jobs of their own on 3.14 (`.github/workflows/ci.yml`). It runs neither
for code that already passed, see `docs/releasing.md`. Three gaps follow:

- `just test-all` uses `--timeout 60` plus coverage, so a test taking between 30 and 60 seconds
  passes locally and fails CI. Run the CI line directly to reproduce.
- `just test` passes `--ignore=tests/test_regression.py`, and CI runs those tests. Use `just test-all`
  before committing code. When a schema change breaks a fixture, regenerate it with
  `just generate-fixture <tag>` rather than editing the fixture by hand.
- No interpreter is pinned, so the local `.venv` is whatever uv resolved and a green local run
  proves neither CI leg. For a version-sensitive change run `uv run --python 3.11 pytest -n 8 tests`.

`just test-changed` selects tests through pytest-testmon, which consults `.testmondata`, a gitignored
SQLite cache of per-test file dependencies. A fresh clone runs the whole suite once to build it.
Because testmon deselects, a green `test-changed` means nothing it *chose* to run failed — it is not
a green suite.

There is no coverage threshold and CI measures no coverage, so the HTML report from `just test-all`
is advisory. "Tested" here means an assertion that reads state back from disk after a CLI mutation;
`tests/cli_test_helpers.py` documents the convention.

The timing budgets in `tests/test_merge_scale.py` are no-ops unless `DCAT_RUN_PERF_TESTS=1`, because
runner speed varies several-fold. Run them with `just test-perf` when touching `merge_driver.py`;
CI never does, so a green pipeline does not rule out a perf regression.

`tests/test_command_costs.py` does run in CI: it counts the store loads, issue objects, fsyncs and git
processes of common commands. For timings, `just benchmark` measures generated stores, and
`just benchmark --store PATH` a copy of a real one.

## What `tests/conftest.py` does for speed

- `CliRunner.invoke` gets a command tree that is built once per app and process. A test that adds a
  command to an app after its first `invoke` does not get the new command.
- `TEXTUAL_ANIMATIONS` is `none`, unless it is already set.
- `git_repo` is a copy of one repository per worker, so its first commit has the same hash in every
  test of that worker.

## TUI tests

TUI tests drive the real Textual app rather than mocking it:

```python
async with app.run_test(size=(cols, rows)) as pilot:
    await pilot.press("j")
    await pilot.pause()
```

`asyncio_mode = "strict"`, so every async test needs an explicit `@pytest.mark.asyncio` or pytest fails
it with "async def functions are not natively supported". Build storage as
`MagicMock(spec=JSONLStorage)` so a renamed storage method fails the test instead of passing, and point
`storage.dogcats_dir` at a real directory — the namespace lookup falls back to defaults on a missing
path without erroring. Layout tests need a `size=` that straddles `SPLIT_PANE_MIN_COLS` /
`SPLIT_PANE_MIN_ROWS`. See `tests/test_tui_split_pane.py` and `tests/test_tui_dashboard.py`.

Writes to the store run in a Textual thread worker, so a test that asserts on the result has to wait
for the worker rather than for a repaint. Use `wait_for_workers(app)` from `tests/tui_test_helpers.py`;
`pilot.pause()` alone returns before the write is finished. Wrap it in `asyncio.wait_for` whenever
the test holds the advisory lock, since an unbounded wait hangs the suite instead of failing it.
`tests/test_tui_concurrency.py` holds the advisory lock from the test process to prove the app keeps
handling keystrokes while a save waits.

## Browser tests of `dcat web`

`tests/test_web_browser.py` and other tests marked `browser` open the pages in Chromium with
Playwright. Flask's test client covers what the server answers; use a browser only for focus,
scrolling, folding, the address and other behaviour of JavaScript and CSS. Install once per clone,
and again when `uv.lock` has a new Playwright:

```bash
uv run playwright install chromium
pnpm install --frozen-lockfile        # axe-core, for the accessibility checks
```

Without them the tests are skipped, with the command to run. When the variable `CI` is set they fail
instead, so CI never skips them. CI runs them on one Python version,
in two jobs: `--shard 1/2` keeps every second test, and `--shard 2/2` the others.

```bash
uv run pytest tests/test_web_browser.py::test_escape_or_a_click_closes_the_menu
DCAT_TEST_VISIBLE=1 uv run pytest tests/test_web_browser.py::test_escape_or_a_click_closes_the_menu
DCAT_TEST_BROWSER=firefox uv run pytest -m browser     # or webkit; not run in CI
uv run pytest -m "not browser" -n 8 tests
```

`DCAT_TEST_VISIBLE` shows the window and makes each step slower.

To add a test, put `pytestmark = pytest.mark.browser` in the file and take these fixtures from
`tests/conftest.py`:

- `page` is a new Playwright page, 1440 pixels wide, without cookies. An uncaught JavaScript error
  or an error in the console fails the test.
- `several_repos` and `single_repo` are the addresses of two running servers. Both show the stores
  that `make_stores` in `tests/web_test_helpers.py` writes. All tests in a process share them, so do
  not write to them. A test that changes a store makes its own with `StoreFile`, and serves it with
  `running(Stores(...))`.

Wait with `expect(...)`, never with a fixed time. Call `check_accessibility(page)` from
`test_web_browser.py` for each new kind of page, in light and dark mode. Use invented names and
texts: dogcat is public.

`web_browser` has module scope and not session scope, because Playwright's event loop makes the
asyncio tests of the TUI fail in the same process.

## Write hook example

Run `uv run pytest tests/test_write_hook_example.py` to test the standalone example hook. It uses stdin and does not require a configured hook or Gitleaks. See [write hooks](write-hooks.md) for the payload contract.
