"""Open the lake the way a report should: one release, whole and checked.

What it does: loads the tables of one release into DuckDB and answers the questions in sql/questions.
Who calls it: the command line, the demo, the tests, and any report built on this lake.
What it returns: a DuckDB connection, or the rows of an answer.

    release -> versions -> open_release() -> DuckDB with matching tables -> ask("01_...")
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Path finds the SQL files inside the installed package.
from pathlib import Path

# The engine that answers the questions.
import duckdb

# The pointer decides which versions belong together.
from .release import current

# LakeError is the common error for a lake that cannot be read.
from .store import Lake, LakeError

# The questions travel inside the package, so a normal install can answer them.
QUESTIONS = Path(__file__).with_name("sql") / "questions"
# The tables that the questions use; bronze and silver stay on disk.
GOLD = ("dim_date", "dim_product", "dim_channel", "dim_region", "fct_sales", "agg_sales_month")


# Loading named versions is shared by the reader, the audit and the demo.
def open_versions(lake: Lake, versions: dict[str, int]) -> duckdb.DuckDBPyConnection:
    """Load exactly these versions of these tables into a new DuckDB connection."""
    # In memory: nothing is written, and closing the connection frees everything.
    connection = duckdb.connect()
    # Each table is read at its own fixed version.
    for name, version in versions.items():
        # A later commit cannot change what this connection sees.
        lake.read(connection, name, version)
    # The caller closes it, usually with a `with` block.
    return connection


# The normal door to the data; opening the folders directly skips the audit.
def open_release(lake: Lake, number: int | None = None) -> duckdb.DuckDBPyConnection:
    """Load the gold tables of the current release, or of an older one."""
    # One read of the pointer fixes the whole set.
    release = current(lake, number)
    # Before the first release there is nothing honest to show.
    if not release.versions:
        # Better an error than an empty report that looks like zero sales.
        raise LakeError(f"{lake.root}: nothing was published yet")
    # Only gold, because reports have no business in the raw layers.
    return open_versions(lake, {name: release.versions[name] for name in GOLD})


# Questions are files, so an analyst can review them without reading Python.
def ask(connection: duckdb.DuckDBPyConnection, question: str) -> duckdb.DuckDBPyRelation:
    """Run one question from sql/questions against an open release."""
    # The name is a file name without its extension.
    return connection.sql((QUESTIONS / f"{question}.sql").read_text(encoding="utf-8"))
