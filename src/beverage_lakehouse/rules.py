"""Turn the contract into the SQL that gives each row its reasons for refusal.

What it does: writes one statement that cleans, types and judges every row of bronze.
Who calls it: pipeline.build_silver(); the rest of silver is in sql/silver.sql.
What it returns: SQL text. This module opens no file and no database, so it is easy to test.

    Contract -> judge_sql() -> CREATE TABLE checked: raw_* text, typed columns, reasons[]
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The contract holds names that were checked, so they are safe inside SQL text.
from .contract import TYPES, Contract


# One CASE for each way a row can break the contract.
def reasons(contract: Contract) -> list[str]:
    """Return SQL expressions; each gives a reason, or NULL when the row is fine."""
    # The result keeps the order of the contract, so messages are stable.
    found: list[str] = []
    # The shape of each column comes first.
    for name, kind in contract.columns.items():
        # An empty value matters only when the contract asks for one.
        if name in contract.required:
            # "missing" is a different fault from "unreadable", and often has a different cause.
            found.append(f"case when raw_{name} is null then '{name}: missing' end")
        # Text that is present but did not become a value.
        found.append(f"case when raw_{name} is not null and {name} is null then '{name}: not a {kind}' end")
    # The first day of business closes the window on the left.
    first = contract.thresholds.first_sale_date
    # One wrong digit in a year would add thousands of empty days to the calendar.
    found.append(f"case when sale_date < date '{first}' then 'sale_date: before {first}' end")
    # A file cannot report a sale from a day after the file itself.
    found.append("case when sale_date > cast(batch_id as date) then 'sale_date: after the batch date' end")
    # The business may decide that this feed has no returns.
    if contract.rules["negative_amount"] == "quarantine":
        # The reason names the column, so the reader finds the rule in the contract.
        found.append("case when amount < 0 then 'amount: negative' end")
    # The business may prefer to stop sales of an unlisted channel.
    if contract.rules["unknown_channel"] == "quarantine":
        # EXISTS is safe when the reference holds empty values; NOT IN would refuse no row at all.
        listed = "exists (select 1 from silver_channels c where c.channel = typed.channel)"
        # A missing channel already has its own reason.
        found.append(f"case when channel is not null and not {listed} then 'channel: not in the reference data' end")
    # The caller joins these expressions into one list.
    return found


# The statement is built from the contract, so a new column needs no new code here.
def judge_sql(contract: Contract) -> str:
    """Return the statement that creates the table `checked`."""
    # Spaces around a value are noise from the export; an empty text means "no value".
    raw = ", ".join(f"nullif(trim({name}), '') as raw_{name}" for name in contract.columns)
    # The pattern runs before the cast, because a cast accepts far too much.
    typed = ", ".join(
        # try_cast still catches a date such as 2025-13-40, which has the right shape.
        f"case when regexp_full_match(raw_{name}, '{TYPES[kind]}') then try_cast(raw_{name} as {kind}) end as {name}"
        # DuckDB knows "string", "date" and "decimal(18,2)" under these same names.
        for name, kind in contract.columns.items()
    )
    # All typed values as one text: two copies are equal when these texts are equal.
    content = f"cast(row({', '.join(contract.columns)}) as varchar)"
    # Every reason is kept, so the source team fixes a row once and not three times.
    listed = f"list_filter([{', '.join(reasons(contract))}], lambda reason: reason is not null)"
    # Three steps in one statement: clean, type, judge.
    return f"""
        create temp table checked as
        with cleaned as (select batch_id, _row, {raw} from bronze_sales),
             typed as (select *, {typed} from cleaned)
        select *, {content} as content, {listed} as reasons, {contract.key} as sale_key from typed
    """
