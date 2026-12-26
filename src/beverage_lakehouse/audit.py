"""Judge a load that is written but not yet visible; one failed check stops the release.

What it does: reads the new versions back from storage and runs sql/audit.sql on them.
Who calls it: pipeline.load(), between the last write and the publication.
What it returns: a list of `Check`; enforce() raises `AuditError` when one of them failed.

    versions -> read back -> audit.sql + dimension checks -> [Check] -> enforce() -> publish or stop
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# A verdict must not change after it was given.
from dataclasses import dataclass

# Path finds the SQL file inside the installed package.
from pathlib import Path

# The limits come from the contract, never from this file.
from .contract import Contract

# The audit reads through the same door as a reader.
from .reader import open_versions

# The store tells where the unpublished versions are.
from .store import Lake

# All checks that compare tables.
AUDIT = Path(__file__).with_name("sql") / "audit.sql"
# Each dimension and the key that the fact uses to find it.
DIMENSIONS = {
    # The calendar, joined by a whole number.
    "dim_date": "date_key",
    # Products, joined by the hash of the code.
    "dim_product": "product_key",
    # Channels, the dimension most likely to miss a new name.
    "dim_channel": "channel_key",
    # Regions, joined by the hash of the name.
    "dim_region": "region_key",
}


# A named error, so an alert can say "refused by the audit" and not "the job crashed".
class AuditError(RuntimeError):
    """The load broke a rule of the release gate; readers still see the old release."""


# One verdict with the numbers behind it.
@dataclass(frozen=True)
class Check:
    """The result of one check."""

    # What must be true, in words.
    name: str
    # The verdict.
    # False stops the release.
    passed: bool
    # The numbers, so nobody has to run the query again.
    detail: str


# The facts about the load that the database cannot know by itself.
@dataclass(frozen=True)
class Expected:
    """What the loader saw before the data entered the lake."""

    # The batch being loaded.
    batch_id: str
    # Lines of the sales file, counted with the csv module of Python.
    landed: int
    # Batches of the old release plus this one, sorted.
    batches: list[str]


# The same two questions for each dimension, so the text is built and not repeated.
def _dimension_sql(name: str, key: str) -> str:
    """Return the check for one dimension: no missing rows and no repeated keys."""
    # A sale without a dimension row would vanish from the summary.
    orphans = f"(select count(*) from fct_sales anti join {name} using ({key}))"
    # A repeated key would count a sale twice.
    repeated = f"(select count(*) - count(distinct {key}) from {name})"
    # Same three columns as in audit.sql.
    detail = f"format('sales without a row: {{:,}}, repeated keys: {{:,}}', {orphans}, {repeated})"
    # Both numbers must be zero.
    return f"select '{name} is complete and unique', {orphans} = 0 and {repeated} = 0, {detail}"


# The audit sees the stored files, because memory can be right when the disk is wrong.
def run(lake: Lake, versions: dict[str, int], contract: Contract, expected: Expected) -> list[Check]:
    """Run every check on exactly these versions."""
    # The names and the numbers of the gate.
    limits = contract.thresholds
    # Values travel as variables, so audit.sql stays a plain file.
    variables = {
        # The count made outside the database.
        "landed": expected.landed,
        # The only batches that may be inside.
        "batches": expected.batches,
        # Limit for the whole batch.
        "max_ratio": limits.max_quarantine_ratio,
        # Limit for each group.
        "max_group_ratio": limits.max_quarantine_ratio_per_group,
        # Size from which a group is judged.
        "min_group_rows": limits.min_group_rows,
    }
    # The connection holds copies, so the checks cannot change the lake.
    with open_versions(lake, versions) as connection:
        # One statement per variable.
        for name, value in variables.items():
            # The value is bound, not pasted into the text.
            connection.execute(f"set variable {name} = ?", [value])
        # An empty group name is a group too, and often the worst one.
        group = f"coalesce(nullif(trim(b.{limits.group_by}), ''), '(empty)')"
        # A row is refused when quarantine holds the same line of the same file.
        refused = "exists (select 1 from silver_quarantine q where q.batch_id = b.batch_id and q._row = b._row)"
        # Only the new batch, with the group of the contract under a fixed name.
        view = f"select {group} as judged_group, {refused} as refused from bronze_sales b where batch_id = ?"
        # A table and not a view, because a view cannot hold a bound value.
        connection.execute(f"create table new_rows as {view}", [expected.batch_id])
        # The checks that compare whole tables.
        rows = connection.execute(AUDIT.read_text(encoding="utf-8")).fetchall()
        # The checks that are the same for every dimension.
        rows += [connection.execute(_dimension_sql(*pair)).fetchall()[0] for pair in DIMENSIONS.items()]
    # NULL is not a pass: bool() turns it into a failure.
    return [Check(name, bool(passed), detail) for name, passed, detail in rows]


# The gate itself is one decision, separate from the measurements.
def enforce(checks: list[Check], contract: Contract) -> None:
    """Raise when any check failed."""
    # All failures together, so one run shows the whole problem.
    failed = [f"{check.name} ({check.detail})" for check in checks if not check.passed]
    # An empty list opens the gate.
    if failed:
        # The message names the team that owns the feed.
        raise AuditError(f"{contract.dataset} refused, tell {contract.owner}: " + "; ".join(failed))
