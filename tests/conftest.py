"""Shared setup: no test can reach a real cloud account, and every test gets its own lake.

What it does: hides real credentials before any library is imported, then offers fixtures.
Who calls it: pytest, automatically, before it opens the first test file.
What it returns: fixtures; the isolation itself is proven in test_isolation.py.

    pytest -> conftest.py -> isolate() -> test files are imported -> lake fixture per test
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Paths work the same on all systems.
from pathlib import Path

# pytest gives the fixtures.
import pytest

# Only the emulator module is loaded here; it imports the cloud libraries later, inside its functions.
from beverage_lakehouse.emulators import isolate

# The lake needs no cloud library for a local folder.
from beverage_lakehouse.store import Lake

# This runs at import time on purpose: a fixture would run after the test files were imported.
isolate()


# A new folder per test, so no test depends on another one.
@pytest.fixture
def lake(tmp_path: Path) -> Lake:
    """Return an empty lake in a temporary folder."""
    # Nothing is created until the first load.
    return Lake(str(tmp_path / "lake"))
