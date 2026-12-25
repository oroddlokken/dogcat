# Automatically load environment variables from a .env file.
# set dotenv-load

# list all targets
default:
    @just --list

# list all variables
var:
    @just --evaluate

# run formatters
fmt:
    uv run ruff format src tests dcat.py benchmark.py tabcomp.py
    uv run ruff check --fix --unsafe-fixes src tests dcat.py benchmark.py tabcomp.py
    just fmt-js

# oxlint --fix and oxfmt rewrite the same files, so they run one after the other.
# Run `pnpm install --frozen-lockfile` once first.
# format the browser code of dcat web
fmt-js:
    pnpm run --silent oxlint-fix
    pnpm run --silent oxfmt-fix

# run all formatters
fmt-all:
    just fmt

# lint the code
lint:
    uv run ruff format --check --diff src tests dcat.py benchmark.py tabcomp.py
    uv run ruff check src tests dcat.py benchmark.py tabcomp.py
    just lint-js

# lint and type check the browser code of dcat web
lint-js:
    pnpm run --silent oxfmt
    pnpm run --silent oxlint
    pnpm run --silent types

# lint using pyright
lint-pyright:
    PYRIGHT_PYTHON_FORCE_VERSION=latest uv run pyright src tests dcat.py benchmark.py tabcomp.py

# lint using ty
lint-ty:
    uv run ty check src tests dcat.py benchmark.py tabcomp.py

# --locked fails when pyproject.toml no longer matches uv.lock, so a stale lock is
# reported here instead of at the next `uv sync`. audit dependencies for known
# vulnerabilities (needs network)
audit:
    uv audit --preview-features audit-command --locked
    pnpm audit

# run all linters
lint-all:
    just lint
    just lint-ty
    just lint-pyright

# find dead code with vulture
vulture:
    uv run vulture src tests dcat.py benchmark.py tabcomp.py vulture_whitelist.py --ignore-decorators "@app.command,@app.callback,@*_app.command,@pytest.fixture,@on,@app.get,@app.post,@app.before_request,@app.after_request,@app.errorhandler" --ignore-names "on_modified,on_moved,on_any_event,RELATED,reload,pytestmark"

# For other repos: just web -C ~/git --depth 2
# run the web UI from this checkout, and restart it when the code changes
web *args:
    uv run python -m dogcat.web.reloader {{args}}

# scripts/compare_pages.py is a copy that is maintained elsewhere: what is specific to
# dcat web is here. --read-only, because dcat web lets every client on this machine
# edit, and a request through a panel comes from this machine.
# One panel per name in FOLDER. docs/comparing-designs.md has the method.
# show design variants of a running `just web` in numbered panels
[positional-arguments]
web-compare folder *args:
    uv run python scripts/compare_pages.py --upstream http://127.0.0.1:48042 --port 48060 --read-only "$@"

# The issues in them are invented. Needs Chromium, see docs/testing.md.
# take the screenshots in README.md again
readme-screenshots:
    uv run python scripts/readme_screenshots.py

# run tests (excludes regression tests)
test:
    uv run pytest --timeout 30 -n 8 tests --ignore=tests/test_regression.py

# run only tests affected by code changes since last run
test-changed:
    uv run pytest --testmon --timeout 60 -n 8 tests

# run regression tests only
test-regression:
    uv run pytest --timeout 60 -n 8 tests/test_regression.py

# run all tests (including regression)
test-all:
    COVERAGE_CORE=sysmon uv run pytest --timeout 60 -n 8 tests --cov-report=html --cov=src/dogcat

# run merge_driver perf budget tests (skipped unless DCAT_RUN_PERF_TESTS=1)
test-perf:
    DCAT_RUN_PERF_TESTS=1 uv run pytest --timeout 60 tests/test_merge_scale.py

# To measure a copy of a real store: just benchmark --store .dogcats
# measure load, list and compaction time
benchmark *args:
    uv run python benchmark.py {{args}}

# generate JSONL fixture for a specific tag (or all tags)
generate-fixture tag="":
    python tests/generate_fixture.py {{tag}}

# build an sdist and check it for unexpected contents and size
check-sdist:
    #!/usr/bin/env bash
    set -euo pipefail
    # Built into a temp dir rather than dist/, which contains artifacts from earlier
    # builds that would make the tarball ambiguous.
    out=$(mktemp -d)
    trap 'rm -rf "$out"' EXIT
    uv build --sdist --out-dir "$out" -q
    ./scripts/check-sdist "$out"/*.tar.gz

# show next possible versions (patch or minor bump)
next:
    #!/usr/bin/env bash
    set -euo pipefail
    LATEST=$(git tag -l 'v[0-9]*.[0-9]*.[0-9]*' | sed 's/^v//; s/-rc\..*//' | sort -t. -k1,1n -k2,2n -k3,3n -u | tail -1)
    IFS='.' read -r MAJOR MINOR PATCH <<< "$LATEST"
    RC=$(git tag -l "v${LATEST}-rc.*" | sort -V | tail -1 | sed -n 's/.*-rc\.//p')
    RELEASED=$(git tag -l "v${LATEST}" | head -1)
    if [ -n "$RC" ] && [ -z "$RELEASED" ]; then
        echo "Current: ${MAJOR}.${MINOR}.${PATCH} (rc.${RC}, unreleased)"
    elif [ -n "$RC" ]; then
        echo "Current: ${MAJOR}.${MINOR}.${PATCH}"
    else
        echo "Current: ${MAJOR}.${MINOR}.${PATCH}"
    fi
    echo "  patch: ${MAJOR}.${MINOR}.$((PATCH + 1))"
    echo "  minor: ${MAJOR}.$((MINOR + 1)).0"

# prepare a release: create RC tag, push branch, open PR
release-prep *args:
    ./scripts/release-prep {{args}}
    git fetch --all --tags --prune
    git pull origin main
    just uv-sync-reinstall

# reinstall dogcat so the editable install reports the latest tag's version
uv-sync-reinstall:
    uv sync --reinstall-package dogcat
