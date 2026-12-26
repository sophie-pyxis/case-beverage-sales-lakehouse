"""Run the same pipeline on emulated object storage: Amazon S3 and Azure Blob.

What it does: loads, refuses, competes and cleans on each emulator, with real network calls to 127.0.0.1.
Who calls it: pytest; the S3 case is part of the normal suite, the Azure case needs Node.
What it returns: nothing; a missing emulator skips the case and says what is missing.

    emulator -> Lake -> good load -> refused load -> rival load -> the reader is always right
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Exact money.
# Money is compared to the cent.
from decimal import Decimal

# Paths work the same on all systems.
from pathlib import Path

# pytest gives parameters, skips and expected errors.
import pytest

# The error of the gate.
from beverage_lakehouse.audit import AuditError

# Emulators by name, and the error that explains a missing one.
from beverage_lakehouse.emulators import EMULATORS, EmulatorError

# Writes the landing files; they stay in a local folder.
from beverage_lakehouse.generate import write_batch

# The code under test.
from beverage_lakehouse.pipeline import load

# The parts that depend on the storage most.
from beverage_lakehouse.release import ReleaseConflict, begin, clean, publish

# A second lake in the same bucket keeps the rivals apart from the story.
from beverage_lakehouse.store import Lake

# The building blocks of the tests.
from scenes import DAY1, DAY2, many, total, winners


# One story per emulator, because starting it takes longer than the story.
@pytest.mark.parametrize("name", sorted(EMULATORS))
def test_the_same_promises_hold_on_object_storage(name: str, tmp_path: Path) -> None:
    """Publication, refusal, rivalry and cleaning work as they do in a folder."""
    # Object storage has no rename and no lock, so nothing can be taken for granted.
    write_batch(tmp_path / DAY1, many(10))
    # A second batch without a single amount.
    write_batch(tmp_path / DAY2, many(10, 100, amount=""))
    # A missing program is a reason to skip, not to fail.
    try:
        # The emulator stops at the end of the block.
        with EMULATORS[name]() as lake:
            # The release that a slow rival remembers.
            base = begin(lake)
            # Thirteen commits over HTTP.
            load(lake, DAY1, tmp_path / DAY1)
            # The number of the reader.
            assert total(lake) == Decimal("100.00")
            # The gate works on the versions read back from the emulator.
            with pytest.raises(AuditError):
                # Refused.
                # The outcome of this load is what the next lines judge.
                load(lake, DAY2, tmp_path / DAY2)
            # Nothing changed for the reader.
            assert total(lake) == Decimal("100.00")
            # The storage itself must refuse the second writer.
            with pytest.raises(ReleaseConflict):
                # Built on the empty lake.
                publish(lake, base, DAY2, {"fct_sales": 0})
            # Three rounds with four rivals over HTTP.
            assert [winners(Lake(f"{lake.root}/rivals", lake.options)) for _ in range(3)] == [1] * 3
            # The repaired batch replaces the refused one.
            write_batch(tmp_path / DAY2, many(10, 100))
            # Release 2.
            # The outcome of this load is what the next lines judge.
            load(lake, DAY2, tmp_path / DAY2)
            # Files of release 1 and of the refused load can go.
            assert clean(lake, keep=1, retention_hours=0) >= 10
            # And the release is still whole.
            assert total(lake) == Decimal("200.00")
    # Node, the package or the port is missing.
    except EmulatorError as reason:
        # The reason appears with `pytest -rs`.
        pytest.skip(str(reason))
