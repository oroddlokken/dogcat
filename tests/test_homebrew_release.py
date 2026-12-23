"""Tests for the scripts that build the Homebrew bundle and write the formulas."""

import hashlib
import os
import subprocess
import tarfile
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
TAG = "v9.8.7-rc.2"
NAME = "dogcat-homebrew-9.8.7rc2"
WHEEL = "dogcat-9.8.7rc2-py3-none-any.whl"


@pytest.fixture
def tap(tmp_path: Path) -> Path:
    """Create a tap checkout with one existing formula."""
    formulas = tmp_path / "tap" / "Formula"
    formulas.mkdir(parents=True)
    (formulas / "dogcat.rb").write_text("old\n")
    return formulas.parent


def _publish(tmp_path: Path, members: list[str]) -> Path:
    """Write a release bundle with these members and return its path."""
    release = tmp_path / "releases" / TAG
    release.mkdir(parents=True)
    source = tmp_path / "source"
    source.write_text("content\n")
    bundle = release / f"{NAME}.tar.gz"
    with tarfile.open(bundle, "w:gz") as tar:
        for member in members:
            tar.add(source, f"{NAME}/{member}")
    return bundle


def _update(
    tmp_path: Path, tap: Path, *formulas: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(SCRIPTS / "update-homebrew"), TAG, str(tap), *formulas],
        env={
            **os.environ,
            "RELEASE_BASE_URL": (tmp_path / "releases").as_uri(),
            "RETRY_DELAY": "0",
        },
        capture_output=True,
        text=True,
        check=False,
    )


def test_writes_both_formulas(tmp_path: Path, tap: Path) -> None:
    """Both formulas get the bundle's URL and hash and conflict with each other."""
    bundle = _publish(tmp_path, [WHEEL, "requirements.txt"])
    result = _update(tmp_path, tap, "dogcat", "dogcatwindowbed")
    assert result.returncode == 0, result.stderr

    stable = (tap / "Formula" / "dogcat.rb").read_text()
    edge = (tap / "Formula" / "dogcatwindowbed.rb").read_text()
    for formula in (stable, edge):
        assert f'  url "{bundle.as_uri()}"\n' in formula
        digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
        assert f'  sha256 "{digest}"\n' in formula
    assert stable.startswith("class Dogcat < Formula\n")
    assert 'conflicts_with "dogcatwindowbed"' in stable
    assert edge.startswith("class Dogcatwindowbed < Formula\n")
    assert 'conflicts_with "dogcat"' in edge


@pytest.mark.parametrize(
    "members", [None, ["requirements.txt"], [WHEEL], ["dogcat-9.8.6-py3-none-any.whl"]]
)
def test_bad_bundle_leaves_tap_unchanged(
    tmp_path: Path, tap: Path, members: list[str] | None
) -> None:
    """A missing or incomplete bundle fails before a formula is written."""
    if members is not None:
        _publish(tmp_path, members)
    assert _update(tmp_path, tap, "dogcat", "dogcatwindowbed").returncode != 0
    assert (tap / "Formula" / "dogcat.rb").read_text() == "old\n"
    assert not (tap / "Formula" / "dogcatwindowbed.rb").exists()


def test_error_page_leaves_tap_unchanged(tmp_path: Path, tap: Path) -> None:
    """A download that is not a tarball fails before a formula is written."""
    _publish(tmp_path, []).write_text("Not Found")
    assert _update(tmp_path, tap, "dogcat").returncode != 0
    assert (tap / "Formula" / "dogcat.rb").read_text() == "old\n"


def test_unknown_formula_leaves_tap_unchanged(tmp_path: Path, tap: Path) -> None:
    """A misspelled formula name fails before a formula is written."""
    _publish(tmp_path, [WHEEL, "requirements.txt"])
    assert _update(tmp_path, tap, "dogcat", "dogcats").returncode != 0
    assert (tap / "Formula" / "dogcat.rb").read_text() == "old\n"


def test_bundle_needs_the_wheel_of_that_version() -> None:
    """The bundle script fails when no wheel was built for the version."""
    result = subprocess.run(
        [str(SCRIPTS / "homebrew-bundle"), TAG],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert WHEEL in result.stderr


def test_token_check_fails_without_a_token() -> None:
    """The check fails when the secret is missing, before any request."""
    result = subprocess.run(
        [str(SCRIPTS / "check-tap-token")],
        env={**os.environ, "TAP_TOKEN": ""},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "not set" in result.stderr
