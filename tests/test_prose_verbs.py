"""Fail on figurative verbs in prose; the rule is "Writing prose" in AGENTS.md.

prose_guard.py is a copy and is not edited here. prose_guard.toml is this repo's.
"""

import subprocess
import sys
from pathlib import Path


def test_prose_has_no_figurative_verbs() -> None:
    """Report every hit at once, and every allowlist entry that matches nothing."""
    guard = Path(__file__).with_name("prose_guard.py")
    result = subprocess.run(
        [sys.executable, str(guard)], capture_output=True, text=True, check=False
    )

    assert result.returncode == 0, f"\n{result.stdout}{result.stderr}"
