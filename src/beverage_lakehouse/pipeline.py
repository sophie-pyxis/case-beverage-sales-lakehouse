"""Load one batch: write everything out of sight, audit it, and publish it in one step.

What it does: runs landing -> bronze -> silver -> gold -> audit -> release for one batch.
Who calls it: the command line, the demo and the tests.
What it returns: an `Outcome` with the new release; any error leaves readers on the old release.

    begin() -> read_landing() -> write_bronze() -> build_silver() -> build_gold()
                                                                          |
               readers see the new release <- publish() <- audit <- 12 new versions
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The csv module counts the lines independently of the database.
import csv

# The outcome is a record, not something to change.
from dataclasses import dataclass

# A batch is named by its day, and the name must sort like the day.
from datetime import date

# Path finds the SQL files and the landing folder on every system.
from pathlib import Path

# The engine that runs the SQL.
import duckdb

# The gate between writing and publishing.
from . import audit

# The contract is read again on each load, so a change needs no new release of the code.
from .contract import Contract

# Renamed, because this module has its own load().
from .contract import load as load_contract

# The pointer that readers follow.
from .release import Release, begin, publish

# The contract as SQL.
from .rules import judge_sql

# Where the tables are.
from .store import TABLES, Lake

# Transformations are files, so they can be read and reviewed as SQL.
SQL = Path(__file__).with_name("sql")
# The reference file is small and has no rules of its own beyond the header.
CHANNEL_COLUMNS = ["channel", "channel_group"]


# A named error separates "the file is wrong" from "the data is wrong".
class SourceError(ValueError):
    """The batch name or a landing file cannot be used at all."""


# What the caller wants to print or to test.
@dataclass(frozen=True)
class Outcome:
    """A published release and the checks that allowed it."""

    # The release that readers see now.
    release: Release
    # Every check with its numbers.
    checks: list[audit.Check]


# "2025-9-30" sorts after "2025-10-01", so an old batch would beat a new one.
def check_batch_id(batch_id: str) -> None:
    """Refuse a batch name that is not a full ISO date."""
    # Three kinds of wrong text end in the same message.
    try:
        # Writing the date again catches short forms that Python also accepts.
        valid = date.fromisoformat(batch_id).isoformat() == batch_id
    # Not a date at all.
    except ValueError:
        # Handled together with the short forms.
        valid = False
    # The name also becomes part of a path and of a Delta condition, so nothing else may pass.
    if not valid:
        # Show the expected form.
        raise SourceError(f"batch {batch_id!r}: use a full date such as 2025-07-01")


# Everything stays text here; judging the values is the work of silver.
def read_landing(db: duckdb.DuckDBPyConnection, path: Path, columns: list[str], table: str, batch_id: str) -> int:
    """Load one CSV file into a DuckDB table and return its line count, made without DuckDB."""
    # A missing file is the most common fault of a feed.
    if not path.is_file():
        # The full path helps more than the name.
        raise SourceError(f"{path}: the file is not there")
    # utf-8-sig also accepts the invisible mark that Excel writes at the start.
    with path.open(newline="", encoding="utf-8-sig") as handle:
        # The csv module understands quotes, so a line break inside a value is not a new line.
        lines = csv.reader(handle)
        # The first line must be the header.
        header = next(lines, [])
        # A renamed or moved column would put values in the wrong place without any error.
        if header != columns:
            # Both lists are shown, because the difference is often one letter.
            raise SourceError(f"{path.name}: the header is {header}, but the contract says {columns}")
        # Blank lines hold no sale; DuckDB skips them as well.
        count = sum(1 for line in lines if line)
    # The types are fixed to text, so DuckDB does not guess from the first rows.
    shape = ", ".join(f"'{name}': 'varchar'" for name in columns)
    # One thread keeps the order of the file, and the line number depends on it.
    options = f"header=true, auto_detect=false, delim=',', quote='\"', escape='\"', parallel=false, columns={{{shape}}}"
    # A line with too few or too many values cannot be trusted at all.
    try:
        # Batch and line number identify every row from here to the last table.
        db.execute(
            # The path and the batch are bound values, so a quote in a folder name is harmless.
            f"create table {table} as select *, ? as batch_id, row_number() over () as _row "
            # DuckDB reads the file itself, which is far faster than Python loops.
            f"from read_csv(?, {options})",
            # In the order of the question marks.
            [batch_id, str(path)],
        )
    # DuckDB names the line and the column in its message.
    except duckdb.Error as error:
        # The load stops before anything is written.
        raise SourceError(f"{path.name}: {error}") from error
    # The audit compares this number with the rows in storage.
    return count


# Bronze must hold the released batches plus this one, and nothing from a refused load.
def write_bronze(lake: Lake, name: str, rows: duckdb.DuckDBPyRelation, batch_id: str, base: Release) -> int:
    """Replace one batch in a bronze table and return the new version."""
    # None on the first load of all.
    table = lake.open(name)
    # Nothing was ever released, so whatever is there came from refused loads.
    if table is None or name not in base.versions:
        # Without a batch the whole table is replaced.
        return lake.write(name, rows)
    # A refused load leaves a newer version than the released one.
    if table.version() != base.versions[name]:
        # Restore writes one log entry that points to the old files; it copies no data.
        table.restore(base.versions[name])
    # Only the partition of this batch changes, so a second run gives the same rows.
    return lake.write(name, rows, batch_id=batch_id, base=table)


# Delta keeps the partition names in its log, so no data file is opened here.
def released_batches(lake: Lake, base: Release) -> set[str]:
    """Return the names of the batches inside a release."""
    # The version that readers use, not the newest one.
    table = lake.open("bronze_sales", base.versions["bronze_sales"]) if base.versions else None
    # Before the first release the answer is no batch at all.
    return {part["batch_id"] for part in table.partitions()} if table else set()


# Silver is rebuilt from all of bronze, so late rows and corrections need no special path.
def build_silver(connection: duckdb.DuckDBPyConnection, contract: Contract) -> None:
    """Create the four silver tables in DuckDB."""
    # The channels come first, because a rule may look into them.
    connection.execute((SQL / "channels.sql").read_text(encoding="utf-8"))
    # Clean, type and judge every row by the contract.
    connection.execute(judge_sql(contract))
    # The third business rule is applied in SQL, where all copies are visible.
    connection.execute("set variable refuse_clash = ?", [contract.rules["conflicting_copies"] == "quarantine"])
    # Give each row its one destination.
    connection.execute((SQL / "silver.sql").read_text(encoding="utf-8"))


# The order of the steps is the design: publishing is the last one.
def load(lake: Lake, batch_id: str, landing: Path, contract: Contract | None = None) -> Outcome:
    """Load one batch from a landing folder and publish it when the audit agrees."""
    # A bad name is refused before anything is read.
    check_batch_id(batch_id)
    # Tests pass their own contract; everybody else gets the file.
    contract = contract or load_contract()
    # The release this load is built on; publishing fails if it is no longer the newest.
    base = begin(lake)
    # The version of each table as this load writes it.
    versions: dict[str, int] = {}
    # All work happens in memory; only the results go to storage.
    with duckdb.connect() as connection:
        # The sales file, with the count that the audit will need.
        landed = read_landing(connection, landing / "sales.csv", list(contract.columns), "landed_sales", batch_id)
        # The reference file; its count is not part of the sales accounting.
        read_landing(connection, landing / "channels.csv", CHANNEL_COLUMNS, "landed_channels", batch_id)
        # Both files go through the same steps.
        for name in ("sales", "channels"):
            # Write the new batch beside the released ones.
            versions[f"bronze_{name}"] = write_bronze(
                # The short name says which layer and which feed.
                lake,
                # The short name says which layer and which feed.
                f"bronze_{name}",
                # The rows of the file, still in memory.
                connection.table(f"landed_{name}"),
                # Only this partition is replaced.
                batch_id,
                # The released version is the ground to build on.
                base,
            )
            # Read back every batch, because silver is built from the whole history.
            lake.read(connection, f"bronze_{name}", versions[f"bronze_{name}"])
        # Types, rules and destinations.
        build_silver(connection, contract)
        # Star schema and summary.
        connection.execute((SQL / "gold.sql").read_text(encoding="utf-8"))
        # Ten more commits, and a reader notices none of them.
        for name in [table for table in TABLES if table not in versions]:
            # Each table gets a new version; the old one stays readable.
            versions[name] = lake.write(name, connection.table(name))
    # The batches come from the old release, not from the new tables, or the check would prove nothing.
    expected = audit.Expected(batch_id, landed, sorted({*released_batches(lake, base), batch_id}))
    # Judge what is on disk, not what was in memory.
    checks = audit.run(lake, versions, contract, expected)
    # A failed check raises here, and the pointer never moves.
    audit.enforce(checks, contract)
    # The only step that readers can see.
    return Outcome(publish(lake, base, batch_id, versions), checks)
