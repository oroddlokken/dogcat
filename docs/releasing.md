# Releasing

Releasing is the user's call. Read this before running anything in it.

## `just release-prep` is irreversible past the PR merge

`just release-prep <version>` runs the lint and test suites and waits for CI on `main` at the same
time. Only when both have passed it adds the version heading to
`CHANGELOG.md`, resets an existing `release/v<version>` branch to `main` when `main` has new commits
and then pushes it with `--force-with-lease`, pushes a `vX.Y.Z-rc.N` tag that triggers
`.github/workflows/release.yml`, and opens a pull request. A branch counts as existing even when it
is only on the remote: the script fetches it, because creating it again from `main` would make it
diverge from the remote branch, and the push would be rejected as non-fast-forward.

The branch work happens in this clone. The tree has to be clean, and the script returns to the
branch or commit it started on when it ends, also after a failure. In watch mode it waits up to 150
seconds for the pull request's first check to register, because a new pull request has none yet.

The script pushes the tag only after the branch push succeeds; if the branch push is rejected, it
deletes the local tag and stops. Both are there because one `push --tags` published `v0.14.2-rc.2`
on a commit that was not reachable from any branch (dogcat-43d6).

CI on `main` is required because it runs on Linux: `v0.17.0-rc.1` was published 90 seconds before CI
failed on the same code (dogcat-1fu1). `main` must be pushed, and the release is made from the commit
`main` was on when the script started. `--skip-checks` skips the local run, not CI.
A push to `main` during the wait does not cancel that CI run, and is not part of the release.
`scripts/wait-for-main-ci` does the waiting. When only `.dogcats/` changed since the last CI run, it
uses that run, because `ci.yml` does not run for such a push.

Merging that pull request triggers `.github/workflows/publish.yml`: it tags `vX.Y.Z`, uploads the
wheel and sdist to PyPI, creates the GitHub release, and pushes a formula commit to the
`oroddlokken/homebrew-tap` repo. A PyPI version number can never be reused, so the merge cannot be
undone by reverting.

Run `just release-prep` only when the user names a version and asks for a release, and leave the
merge to the user. `just next` reports the candidate versions and changes nothing, so use it when
the user asks what would ship.

The branch name decides whether anything is published. The publish job in `publish.yml` runs only
for merged pull requests whose head branch starts with `release/v`; when the same commits reach
`main` any other way, nothing is published.

## Code that passed CI is not tested again

When every job of `ci.yml` has passed, the `marker` job saves a marker in the GitHub Actions cache.
Its key is the output of `scripts/ci-code-hash`: a hash of every tracked file except `CHANGELOG.md`
and `.dogcats/`. The release pull request changes only `CHANGELOG.md`, so its CI run, the run after
the merge and `publish.yml` find the marker of the push to `main`, and skip lint and the full test
suite (dogcat-bxpn). `tests/test_prose_verbs.py` reads `CHANGELOG.md`, so it runs in any case.

- Without a marker, everything runs. GitHub deletes a marker that no run has read for 7 days.
- "Re-run all jobs" does not look for the marker, so it runs everything. Use it when a new runner
  image could matter, or to check a test that sometimes fails. A failed rerun does not delete the
  marker.
- A run on `main` cannot read a marker that a pull request saved.

`publish.yml` and `ci.yml` both run `just lint-all`, and each sets up its own toolchain (uv,
Python, pnpm, node and the browser for the tests). A step added to one has to be added to the other, or the failure appears
only at release time, when the pull request is already merged to `main` (dogcat-11yx).

## Refresh the editable install after the release tag is pushed

The `dcat` on the maintainer's PATH is often this checkout's editable install, and hatch-vcs stamps
its version at install time. Left stale, it keeps reporting the previous dev version after
`publish.yml` tags `vX.Y.Z`, and in every repo containing records written by the released dcat it
warns that the running tool is older. `just release-prep` waits for the publish run, fetches the
tag, pulls `main`, and ends with `just uv-sync-reinstall`, which reinstalls dogcat so that hatch-vcs
computes the version again. Run that recipe by hand when the release finished outside
`release-prep`, or when the run stopped after publishing.

## `just check-sdist` checks what is uploaded to PyPI

`scripts/check-sdist` fails when the source distribution exceeds 1 MiB or contains a top-level entry
outside its allowlist. `pyproject.toml`'s `[tool.hatch.build.targets.sdist]` include-list is what
limits the tarball to `src/`, the README, the license and the files hatchling adds; the script fails
when that section is loosened, which nothing else detects until the release is already published
(dogcat-sin0). `docs/` and `CHANGELOG.md` are left out because dcat reads neither. PyPI links to them
through `[project.urls]` (dogcat-1mgw).

The entry check is needed as well as the size check. hatchling reads the root `.gitignore` alone, so a
directory a tool gitignores from inside itself is not listed by `git status` and is still included in
the sdist — `.hypothesis/` was included in 21 releases that way, and `.pytest_cache/` ignores itself in
the same way. When the script rejects a directory that belongs in the sdist, add it to the include-list
and to `ALLOWED` in the script; when it rejects a cache, gitignore it at the repo root, which is the
copy hatchling reads.

It runs three times, and the placements are deliberate. `ci.yml` runs it with lint, which
is where a loosened include-list should be caught. `publish.yml` runs it **before** the tag push,
because that push is the first irreversible step, and a check that failed after it would leave the
tag `vX.Y.Z` on origin with no release. `publish-pypi` runs it once more against its own build, which
is the only check of the exact files uploaded to PyPI.

## Homebrew formulas

`scripts/homebrew-formula.rb.in` is the source of both formulas in the `oroddlokken/homebrew-tap`
repo. Edit the template, never `Formula/dogcat.rb` or `Formula/dogcatwindowbed.rb`: each release
writes the whole file again. Homebrew users get a template change with the next release.

Both workflows run the same two scripts:

1. `scripts/homebrew-bundle <tag>` builds `dogcat-homebrew-<version>.tar.gz` with the wheel and a
   `requirements.txt` that contains the versions and hashes from `uv.lock`. It is published with the
   GitHub release and is not uploaded to PyPI.
2. `scripts/update-homebrew <tag> <tap checkout> <formula>...` downloads the bundle, checks what it
   contains and writes the formulas. It fails before it writes anything when the download is missing
   or wrong.

`release.yml` updates the edge formula, `dogcatwindowbed`, and `publish.yml` updates both.

Homebrew users get the dependency versions in `uv.lock`, and a security fix in one of them
only with a dogcat release. pip installs wheels only: before you update `uv.lock`, check that each
runtime dependency has wheels for the formula's Python version on macOS and Linux.

No workflow installs a formula. After you change the template, install it from a local tap on macOS
(`brew tap-new --no-git local/dogcattest`) and in a `homebrew/brew` container. The macOS check is
required because Homebrew rewrites library paths only there. `RELEASE_BASE_URL` makes
`update-homebrew` read the bundle from a `file://` directory.

## The tap token

`HOMEBREW_TAP_TOKEN` is a personal access token with Contents read and write on `homebrew-tap`. Both
workflows run `scripts/check-tap-token` before they publish anything, so a deleted or expired token
stops the release there. Replace it with `gh secret set HOMEBREW_TAP_TOKEN` and rerun the job.

## Rerun a failed publish

Use "Re-run failed jobs" on the publish run. The tag step accepts `vX.Y.Z` when it is already on the
merge commit, and fails when it is on another commit.
