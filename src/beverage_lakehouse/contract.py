"""Read the contract file and refuse one that the code would not obey completely.

What it does: turns contracts/sales.yml into typed values and checks every name and every choice.
Who calls it: pipeline.load() at the start of each load, and the tests.
What it returns: a `Contract`; a wrong file raises `ContractError` before any data is touched.

    sales.yml -> load() -> check names, types and choices -> Contract -> rules.py and audit.py
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# re guards the column names, because they are placed inside SQL text.
import re

# Frozen records keep a rule from changing in the middle of a load.
from dataclasses import dataclass, fields

# YAML turns an unquoted day into this type, so no parsing is needed here.
from datetime import date

# Path finds the contract beside this file, also after a normal install.
from pathlib import Path

# Any is the honest type of a parsed file before it is checked.
from typing import Any

# YAML allows comments, so the business can read the reason beside each rule.
import yaml

# The file travels inside the package; the old location outside src was lost by a normal install.
DEFAULT = Path(__file__).with_name("contracts") / "sales.yml"

# Each type has a strict pattern, because a cast alone would turn "2025" into 1 January 2025.
TYPES: dict[str, str] = {
    # Any text, also with a line break inside, which (?s) allows; empty text was removed before.
    "string": "(?s).+",
    # A full ISO 8601 date; a year or a month alone is not a day.
    "date": "[0-9]{4}-[0-9]{2}-[0-9]{2}",
    # At most two decimals: rounding a third one would change money in silence.
    "decimal(18,2)": "-?[0-9]{1,16}([.][0-9]{1,2})?",
}
# The only choices that the code knows how to carry out.
CHOICES: dict[str, set[str]] = {
    # A negative amount is a return or a fault.
    "negative_amount": {"return", "quarantine"},
    # A channel without reference data is kept as unknown or set aside.
    "unknown_channel": {"keep", "quarantine"},
    # Two versions in one file: refuse both, or trust the order of the file.
    "conflicting_copies": {"quarantine", "keep_first"},
}


# A named error lets the caller tell a bad contract from bad data.
class ContractError(ValueError):
    """The contract file asks for something the code cannot do."""


# The numbers of the release gate, with the same names as in the file.
@dataclass(frozen=True)
class Thresholds:
    """Limits that decide between publishing and stopping."""

    # Highest share of refused rows in the new batch.
    max_quarantine_ratio: float
    # Highest share inside one group of that batch.
    max_quarantine_ratio_per_group: float
    # Column that forms the groups.
    group_by: str
    # Groups under this size are not judged.
    min_group_rows: int
    # Sales before this day are typing mistakes.
    first_sale_date: date


# Everything the load needs to know about the feed.
@dataclass(frozen=True)
class Contract:
    """The checked content of the contract file."""

    # Name of the feed, for messages.
    dataset: str
    # Team that must hear about a refused batch.
    owner: str
    # Column that identifies a sale.
    key: str
    # Column name to type, in the order of the file.
    columns: dict[str, str]
    # Columns that may not be empty.
    required: frozenset[str]
    # Business choices, already checked against CHOICES.
    rules: dict[str, str]
    # Limits of the release gate.
    thresholds: Thresholds


# Problems are collected, so the owner of the file fixes them in one go.
def _problems(data: dict[str, Any]) -> list[str]:
    """Return every reason why the file cannot be obeyed."""
    # A missing section gives an empty one here, and a clear message below.
    columns, rules, limits = (data.get(name) or {} for name in ("columns", "rules", "thresholds"))
    # Names become part of SQL, so only plain identifiers may pass.
    found = [f"column name {name!r}" for name in columns if not re.fullmatch("[a-z][a-z0-9_]*", name)]
    # An unknown type has no pattern, so its values could not be checked.
    found += [f"type of {name}" for name, spec in columns.items() if spec.get("type") not in TYPES]
    # A rule that is missing, unknown or misspelt must never be ignored in silence.
    found += [f"rule {name!r}" for name in CHOICES.keys() ^ rules.keys()]
    # Only rules that exist on both sides can have a wrong choice.
    known = CHOICES.keys() & rules.keys()
    # The choice itself must be one that the code carries out.
    found += [f"choice {rules[name]!r} for {name}" for name in known if rules[name] not in CHOICES[name]]
    # The same idea for the limits: exactly the names that the gate reads.
    found += [f"threshold {name!r}" for name in {field.name for field in fields(Thresholds)} ^ limits.keys()]
    # The key and the group must exist, or the SQL would fail far from the cause.
    found += [f"column {name!r}" for name in (data.get("key"), limits.get("group_by")) if name not in columns]
    # A stable order makes the message the same on every run.
    return sorted(found)


# The only way to get a Contract, so no code can skip the checks.
def load(path: Path = DEFAULT) -> Contract:
    """Read and check a contract file."""
    # safe_load builds plain values only; the full loader could run code from the file.
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    # All problems together, or none.
    if problems := _problems(data):
        # The path tells which file to open.
        raise ContractError(f"{path.name}: cannot obey " + ", ".join(problems))
    # Columns keep the order of the file, because the header is compared with it.
    columns = data["columns"]
    # Hand over typed values; nothing after this point reads raw YAML.
    return Contract(
        # Used in the messages of the gate.
        dataset=data["dataset"],
        # A refused batch names the team that can repair it.
        owner=data["owner"],
        # Used to find copies of a sale.
        key=data["key"],
        # The strict pattern is looked up by type name.
        columns={name: spec["type"] for name, spec in columns.items()},
        # A set answers the question "may this be empty?" at once.
        required=frozenset(name for name, spec in columns.items() if spec.get("required")),
        # Already checked against the known choices.
        rules=dict(data["rules"]),
        # The names in the file and in the class are the same, by the check above.
        thresholds=Thresholds(**data["thresholds"]),
    )
