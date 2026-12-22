# Releasing

Releasing is the user's call. Read this before running anything in it.

## `just release-prep` is irreversible past the PR merge

`just release-prep <version>` runs the lint and test suites, adds the version heading to
`CHANGELOG.md`, resets an existing `release/v<version>` branch to `main` when `main` has new commits
and then pushes it with `--force-with-lease`, pushes a `vX.Y.Z-rc.N` tag that triggers
`.github/workflows/release.yml`, and opens a pull request. A branch counts as existing even when it
is only on the remote: the script fetches it, because creating it again from `main` would make it
diverge from the remote branch, and the push would be rejected as non-fast-forward.

The script pushes the tag only after the branch push succeeds; if the branch push is rejected, it
deletes the local tag and stops. Both are there because one `push --tags` published `v0.14.2-rc.2`
on a commit that was not reachable from any branch (dogcat-43d6).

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

`publish.yml` and `ci.yml` both run `just lint-all`, and each sets up its own toolchain — uv, Python,
pnpm and the node deps. A step added to one has to be added to the other, or the failure appears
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

It runs three times, and the placements are deliberate. `ci.yml` runs it on every pull request, which
is where a loosened include-list should be caught. `publish.yml` runs it **before** the tag push,
because that push is the first irreversible step, and a check that failed after it would leave the
tag `vX.Y.Z` on origin with no release. `publish-pypi` runs it once more against its own build, which
is the only check of the exact files uploaded to PyPI.

## Homebrew formula

`publish.yml` and `release.yml` rewrite the `url` and `sha256` fields in `Formula/dogcat.rb` and
`Formula/dogcatwindowbed.rb` in the tap repo and push the commit, so version bumps need no hand
edit and a manual one gets overwritten by the next release.

Hand edits cover only structural changes: a new runtime dependency, a changed entry point, or a
changed command structure. Wait for user confirmation before making one, and tell the user when a
CLI change requires it.

The formula is in a separate repo. Confirm the path before editing rather than assuming a
sibling checkout exists — more than one nearby directory can look like the tap.
