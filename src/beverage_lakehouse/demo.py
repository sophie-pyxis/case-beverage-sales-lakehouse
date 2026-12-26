"""Run the study: one good batch, one broken batch, one repaired batch, seen by two readers.

What it does: records after every write what a careful reader and a direct reader would see.
Who calls it: `python tasks.py demo` and tests/test_docs.py, which compares the numbers again.
What it returns: a dictionary without times or paths; main() writes it to docs/results.json.

    batch 1 -> release 1 -> broken batch 2 -> refused -> repaired batch 2 -> release 2
                               |                 |
                               +-- two readers look after each write --+
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The results are a plain text file that Git can compare.
import json

# The study leaves nothing behind.
import tempfile

# The type of the function that looks at the lake.
from collections.abc import Callable

# A watched lake is a normal lake with one more field.
from dataclasses import dataclass, field

# Paths work the same on all systems.
from pathlib import Path

# Any is the honest type of a parsed result.
from typing import Any

# The engine behind the relation that is written.
import duckdb

# The type of an open table.
from deltalake import DeltaTable

# The parts under study.
from . import generate, pipeline, reader

# The broken batch must end here.
from .audit import AuditError

# The normal lake.
from .store import TABLES, Lake

# The file that README, figures and page read; it exists only in a clone of the repository.
RESULTS = Path(__file__).resolve().parents[2] / "docs" / "results.json"
# The two batches of the study.
FIRST, SECOND = "2025-07-01", "2025-07-02"
# Empty amounts in the north: a small share of the batch and a large share of the region.
BROKEN = 80


# The pipeline has no hook for the demo; the demo watches from outside.
@dataclass(frozen=True)
class WatchedLake(Lake):
    """A lake that calls a function after every write."""

    # Receives the name of the table that was just written.
    after: Callable[[str], None] = field(default=lambda name: None, repr=False)

    # Same signature as the original, so the pipeline sees no difference.
    def write(
        # The watched lake itself.
        self,
        # Short name of the table.
        name: str,
        # The new content.
        rows: duckdb.DuckDBPyRelation,
        # Only bronze gives a batch.
        batch_id: str = "",
        # The version to build on.
        base: DeltaTable | None = None,
    ) -> int:
        """Write, then look."""
        # The real write.
        version = super().write(name, rows, batch_id, base)
        # The table is on disk now, so a reader could see it.
        self.after(name)
        # Exactly what the pipeline expects.
        return version


# Two numbers show whether a report agrees with itself.
def _totals(connection: duckdb.DuckDBPyConnection) -> dict[str, str]:
    """Return net sales by the fact and by the summary, as text."""
    # The same question answered by two tables.
    query = "select (select sum(amount) from fct_sales), (select sum(net_sales) from agg_sales_month)"
    # One row with two values.
    fact, summary = connection.execute(query).fetchall()[0]
    # Text keeps the cents exact in JSON.
    return {"fact": str(fact), "summary": str(summary)}


# This is what a report does when it opens the folders and ignores the release.
def direct(lake: Lake) -> dict[str, str]:
    """Return the totals that the newest files give, audited or not."""
    # Only the two tables that the comparison needs.
    names = ("fct_sales", "agg_sales_month")
    # The newest version of each table, whoever wrote it.
    versions = {name: table.version() for name in names if (table := lake.open(name))}
    # Close the connection when the numbers are read.
    with reader.open_versions(lake, versions) as connection:
        # Same question as for the careful reader.
        return _totals(connection)


# This is what the project recommends.
def careful(lake: Lake) -> dict[str, str]:
    """Return the totals of the current release."""
    # The pointer decides which versions are read.
    with reader.open_release(lake) as connection:
        # Same question as for the direct reader.
        return _totals(connection)


# The whole study in one function, because the order is the story.
def study(folder: Path) -> dict[str, Any]:
    """Load three batches and return every number that the documents quote."""
    # What each reader saw after each write of the broken load.
    moments: list[dict[str, Any]] = []
    # The plain lake is used for the good loads.
    lake = Lake(str(folder / "lake"))

    # Called after each write of the broken load.
    def look(name: str) -> None:
        """Store what both readers see at this moment."""
        # The name of the table marks the moment.
        moments.append({"after": name, "direct": direct(lake), "careful": careful(lake)})

    # The first batch, with the truth about its faults.
    truth = generate.generate(folder / FIRST)
    # Release 1.
    # Release 1, the state that readers know.
    first = pipeline.load(lake, FIRST, folder / FIRST)
    # What readers know before anything goes wrong.
    before = careful(lake)
    # The second batch arrives broken in one region.
    broken = generate.generate_next(folder / "broken", BROKEN)
    # The load must fail; the message is part of the results.
    refusal = ""
    # Only the audit may stop it; any other error is a defect of the study.
    try:
        # The same address, now with a witness.
        pipeline.load(WatchedLake(lake.root, after=look), SECOND, folder / "broken")
    # The expected end.
    except AuditError as error:
        # The operator would see this text.
        refusal = str(error)
    # Both readers once more, after the alarm.
    alarm = {"direct": direct(lake), "careful": careful(lake)}
    # The source team repairs the file and sends it again under the same name.
    repaired = generate.generate_next(folder / "repaired")
    # Release 2.
    # Release 2, which readers see only now.
    second = pipeline.load(lake, SECOND, folder / "repaired")
    # The months that changed, compared with release 1.
    restated = reader.restated(lake)
    # The number that readers see now.
    totals = careful(lake)
    # The same load again, as a scheduler does after a lost answer.
    third = pipeline.load(lake, SECOND, folder / "repaired")
    # The details of the checks, by name.
    details = {check.name: check.detail for check in first.checks}
    # Sizes of the last release, to describe it.
    with reader.open_versions(lake, second.release.versions) as connection:
        # Count each table on its own.
        rows = {name: connection.table(name).count("*").fetchall()[0][0] for name in TABLES}
        # Copies and corrections, told apart.
        relations = connection.execute(
            # One row per kind of copy.
            "select relation, count(*) from silver_duplicates group by all order by all"
            # All rows at once, because there are at most two or three.
        ).fetchall()
    # Everything that a document may quote.
    return {
        # The faults that were put in on purpose.
        "truth": {"first": truth, "broken": broken, "repaired": repaired},
        # Release 1 and its evidence.
        "first": {"checks": len(first.checks), "details": details, "totals": before},
        # The broken load, step by step.
        "broken": {"refusal": refusal, "moments": moments, "after_alarm": alarm},
        # Release 2: sizes, totals, kinds of copies and the months that changed.
        "second": {
            # Rows per table.
            "rows": rows,
            # The number that replaced the one of release 1.
            "totals": totals,
            # Harmless copies and real corrections.
            "duplicates": dict(relations),
            # A third load of the same file must give the same numbers.
            "same_after_rerun": third.release.number == 3 and careful(lake) == totals,
        },
        # Months that a report printed before must now correct.
        "restated": [[str(value) for value in row] for row in restated],
    }


# The task `demo` calls this; it writes one file and prints it.
def main() -> None:
    """Run the study in a temporary folder and store the results."""
    # The folder disappears after the block.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        # Sorted keys keep the differences between two runs small.
        text = json.dumps(study(Path(folder)), indent=2, sort_keys=True) + "\n"
    # One line end on every system, so Windows does not change the file.
    RESULTS.write_text(text, encoding="utf-8", newline="\n")
    # The person who ran it wants to see the numbers.
    print(text)


# Runs only as a program, never on import.
if __name__ == "__main__":
    # Under a minute, without the network.
    main()
