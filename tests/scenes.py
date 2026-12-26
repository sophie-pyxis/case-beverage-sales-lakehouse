"""Small building blocks for the tests: one sale, one landing folder, one look at a table.

What it does: hides the CSV details, so a test shows only what is special about its case.
Who calls it: every test that loads data.
What it returns: rows as lists, or values read from the lake.

    line(amount="") -> land(...) -> pipeline.load() -> count() or total()
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Real threads make the rivals overlap.
from concurrent.futures import ThreadPoolExecutor

# Money is compared exactly, never as a float.
from decimal import Decimal

# Paths work the same on all systems.
from pathlib import Path

# The normal door of a report.
from beverage_lakehouse.generate import HEADER, Row, write_batch

# The code under test.
from beverage_lakehouse.pipeline import Outcome, load

# A look at any table at any version.
from beverage_lakehouse.reader import open_release, open_versions

# The pointer and its rivals.
from beverage_lakehouse.release import ReleaseConflict, begin, publish

# The lake that the fixture creates.
from beverage_lakehouse.store import Lake

# A sale without any fault; tests change one value at a time.
GOOD = dict(zip(HEADER, ["S1", "2025-01-01", "P1", "Aurora", "can", "south", "bar", "10.00"], strict=True))
# Two days in order, used by almost every test.
DAY1, DAY2 = "2025-07-01", "2025-07-02"


# One value differs, so the reader of a test sees the point at once.
def line(**changes: str) -> Row:
    """Return a good sale with some values replaced."""
    # The merge keeps the order of the header.
    return list((GOOD | changes).values())


# Limits are shares, so a test often needs a crowd of good rows.
def many(count: int, start: int = 0, **changes: str) -> list[Row]:
    """Return `count` sales with different identities and the same changes."""
    # The number makes each identity unique.
    return [line(sale_line_id=f"S{number}", **changes) for number in range(start, start + count)]


# Landing and lake sit side by side in the folder of the test.
def ingest(lake: Lake, batch_id: str, sales: list[Row], **options: object) -> Outcome:
    """Write a landing folder next to the lake and load it."""
    # One folder per batch, as in the real layout.
    landing = Path(lake.root).parent / "landing" / batch_id
    # The reference file is written as well.
    write_batch(landing, sales)
    # Options carry a contract when a test needs another one.
    return load(lake, batch_id, landing, **options)  # type: ignore[arg-type]  # only `contract` is ever passed


# The number a report would print.
def total(lake: Lake) -> Decimal:
    """Return net sales of the current release."""
    # The same path as a real reader.
    with open_release(lake) as connection:
        # The summary is what most reports use.
        value = connection.execute("select sum(net_sales) from agg_sales_month").fetchall()[0][0]
    # Always exact.
    # DuckDB gives an exact decimal, and this line tells the type checker so.
    return Decimal(value)


# Tests look into inner tables that a report never opens.
def rows(lake: Lake, versions: dict[str, int], query: str) -> list[tuple[object, ...]]:
    """Run a query on these versions of the tables."""
    # Only the named tables are loaded.
    with open_versions(lake, versions) as connection:
        # Plain tuples are easy to compare.
        return connection.execute(query).fetchall()


# A check before a write is not enough: four writers may pass the check at the same instant.
def winners(lake: Lake) -> int:
    """Let four loads publish at the same time and return how many succeed."""
    # All four start from the same release.
    base = begin(lake)

    # One of the four rivals.
    def rival(number: int) -> bool:
        """Try to publish and say whether it worked."""
        # Losing is a normal answer here.
        try:
            # Any version number will do, because only the pointer is under test.
            publish(lake, base, f"2025-08-{number:02d}", {"fct_sales": number})
        # The storage refused this one.
        except ReleaseConflict:
            # The old pointer or that of the winner stays.
            return False
        # This rival moved the pointer.
        return True

    # Four threads, so the requests really overlap.
    with ThreadPoolExecutor(4) as pool:
        # True counts as one.
        return sum(pool.map(rival, range(1, 5)))
