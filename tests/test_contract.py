"""Prove that a contract is obeyed completely or refused, never read halfway.

What it does: writes contracts with one mistake each and expects a clear refusal.
Who calls it: pytest, on every push.
What it returns: nothing; a failed assertion stops the CI.

    good contract + one mistake -> load() -> ContractError that names the mistake
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Paths work the same on all systems.
from pathlib import Path

# pytest gives parameters and expected errors.
import pytest

# The code under test and the file that ships with it.
from beverage_lakehouse.contract import DEFAULT, ContractError, load


# A rule that is ignored in silence was a defect of the old version.
@pytest.mark.parametrize(
    # Text in the file, its replacement, and a part of the message.
    ("old", "new", "message"),
    # One mistake per case.
    [
        # A choice that no code carries out.
        ("negative_amount: return", "negative_amount: refund", "choice 'refund' for negative_amount"),
        # A misspelt rule: the old name is missing and the new one is unknown.
        ("unknown_channel: keep", "unknown_chanel: keep", "rule 'unknown_chanel', rule 'unknown_channel'"),
        # A misspelt limit would leave the gate open.
        ("max_quarantine_ratio: 0.02", "max_ratio: 0.02", "threshold 'max_ratio'"),
        # A type without a pattern cannot be checked.
        ("type: date,", "type: datetime,", "type of sale_date"),
        # The group must be a column.
        ("group_by: region", "group_by: country", "column 'country'"),
        # A column name becomes part of SQL.
        ("  brand: {", '  "brand; drop table x": {', "column name 'brand; drop table x'"),
    ],
)
# Each case is one typing mistake that a person could make.
def test_a_contract_that_cannot_be_obeyed_is_refused(tmp_path: Path, old: str, new: str, message: str) -> None:
    """The message names the mistake, so the owner can repair the file."""
    # The real contract with one change.
    text = DEFAULT.read_text(encoding="utf-8")
    # A case that changes nothing would prove nothing.
    assert old in text
    # The broken copy.
    path = tmp_path / "sales.yml"
    # Only the first match, which is the rule and not a comment.
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    # The refusal comes before any data is read.
    with pytest.raises(ContractError) as refusal:
        # The normal way to read a contract.
        load(path)
    # Plain search, because the message holds quotes and dots.
    assert message in str(refusal.value)


# The shipped file is the most used contract of all.
def test_the_shipped_contract_is_valid() -> None:
    """The default contract loads, with its key among its columns."""
    # No path means the file inside the package.
    contract = load()
    # The key is required, or a sale could have no identity.
    assert contract.key in contract.required
