"""Decide what readers see: one small table points to one version of every other table.

What it does: publishes a release in a single commit, finds the current one, and protects its files.
Who calls it: pipeline.load() publishes; reader.py and the command line look the release up.
What it returns: a `Release`; number 0 with no tables means that nothing was published yet.

    versions of 12 tables -> publish() -> one commit on `release` -> number of the release
                                 |
                                 +-- a rival published first? ReleaseConflict, and nothing changes
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# A release never changes after it was published, so the record is frozen.
from dataclasses import dataclass

# DuckDB turns the pointers into rows.
import duckdb

# Raised by Delta when two writers changed the same table.
from deltalake.exceptions import CommitFailedError

# The store knows the addresses; this module knows the meaning.
from .store import POINTER, TABLES, Lake


# A named error tells the operator to run the load again, not to repair data.
class ReleaseConflict(RuntimeError):
    """Another load published first, so this one was built on old data."""


# What a reader needs to open a consistent set of tables.
@dataclass(frozen=True)
class Release:
    """One published set of table versions."""

    # The Delta version of the pointer table, so it grows by one each time.
    number: int
    # The batch whose load created the release.
    batch_id: str
    # Table name to the version that belongs to this release.
    versions: dict[str, int]


# The columns of the pointer table; Delta refuses a later commit with other types.
COLUMNS = "table_name varchar, version bigint, batch_id varchar"


# Reading the pointer is the first step of every reader and of every load.
def current(lake: Lake, number: int | None = None) -> Release:
    """Return the newest release, or an older one by number."""
    # One snapshot of the pointer table holds all pointers, so they always match.
    table = lake.open(POINTER, number)
    # A lake without a pointer table is a lake where nobody has loaded anything.
    if table is None:
        # Number 0 is the same answer that a pointer table without a release gives.
        return Release(0, "", {})
    # A throw-away connection keeps the pointer away from the tables of the caller.
    with duckdb.connect() as connection:
        # The version is fixed here, so a new release cannot change the answer half way.
        lake.read(connection, POINTER, table.version())
        # One row per table; the first version of the pointer holds only a mark, which is no table.
        query = f"select table_name, version, batch_id from {POINTER} where version >= 0"
        # Three values per pointer.
        rows = connection.execute(query).fetchall()
    # All rows carry the same batch; before the first release there are no rows.
    return Release(table.version(), rows[0][2] if rows else "", {name: version for name, version, _ in rows})


# A load remembers this release and may publish only if it is still the newest one.
def begin(lake: Lake) -> Release:
    """Make sure that the pointer table exists, and return the release a load starts from."""
    # Delta notices a rival only when both replace the same file, so version 0 needs a row and not only columns.
    with duckdb.connect() as connection:
        # The table lives only until it is copied into the lake.
        connection.execute(f"create table pointers ({COLUMNS})")
        # Version -1 marks a row that points to nothing.
        connection.execute("insert into pointers values ('nothing published', -1, '')")
        # An existing pointer table is left as it is.
        lake.create(POINTER, connection.table("pointers"))
    # The number is what publish() compares later.
    return current(lake)


# The one moment when readers change from old to new.
def publish(lake: Lake, base: Release, batch_id: str, versions: dict[str, int]) -> Release:
    """Point readers to a new set of versions, in one commit."""
    # The table is opened as it was when the load began, not as it is now.
    table = lake.open(POINTER, base.number)
    # The pointer rows are built in memory and written once.
    with duckdb.connect() as connection:
        # The same columns as in every earlier release.
        connection.execute(f"create table pointers ({COLUMNS})")
        # One row per table of the release.
        connection.executemany("insert into pointers values (?, ?, ?)", [[n, v, batch_id] for n, v in versions.items()])
        # Delta compares the opened version with the newest one before it commits.
        try:
            # After this line every new reader gets the new release.
            number = lake.write(POINTER, connection.table("pointers"), base=table)
        # Delta refused, because another load replaced the same rows.
        except CommitFailedError as error:
            # The old release and the release of the rival both stay valid.
            raise ReleaseConflict(f"batch {batch_id}: another load published first; run the load again") from error
    # The caller prints the number, and an operator can go back to any earlier one.
    return Release(number, batch_id, versions)


# Old files cost money, but a plain VACUUM would delete files that readers still need.
def clean(lake: Lake, keep: int = 2, retention_hours: int = 168) -> int:
    """Delete files that none of the last releases uses; return how many were deleted."""
    # The newest release is always kept.
    newest = current(lake)
    # Without a release nothing is known to be safe, so nothing is deleted.
    if not newest.versions:
        # Zero files deleted.
        return 0
    # The numbers of the releases to protect; release 1 is the first with tables.
    numbers = range(max(1, newest.number - keep + 1), newest.number + 1)
    # The pointers of those releases.
    kept = [current(lake, number) for number in numbers]
    # The total goes to the operator.
    deleted = 0
    # Each table has its own versions to protect.
    for name in TABLES:
        # The newest version may belong to a failed load; it is opened only to reach the files.
        table = lake.open(name)
        # A table that was added after the last release may not exist yet.
        if table is None:
            # Go on with the other tables.
            continue
        # Failed loads leave newer versions, so "keep the newest" would protect the wrong files.
        pinned = sorted({release.versions[name] for release in kept if name in release.versions})
        # Readers that started long ago get the retention time to finish.
        files = table.vacuum(retention_hours, dry_run=False, enforce_retention_duration=False, keep_versions=pinned)
        # Count what is really gone.
        deleted += len(files)
    # Files of a refused load stay until the next load has replaced them, so zero is a normal answer.
    return deleted
