"""Prove that every row has one destination, a reason, and an independent count.

What it does: sends rows with one fault each and looks where they end.
Who calls it: pytest, on every push.
What it returns: nothing; a failed assertion stops the CI.

    file -> valid | quarantine (reasons) | duplicate (who replaced it) -> counts agree
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Copies a contract with one rule changed.
from dataclasses import replace

# Exact money.
# Totals are compared to the cent.
from decimal import Decimal

# Paths work the same on all systems.
from pathlib import Path

# The engine gives the type of the rows that a test changes on their way.
import duckdb

# pytest gives fixtures, parameters and expected errors.
import pytest

# The module whose reading step a test breaks on purpose.
from beverage_lakehouse import pipeline

# The error of the gate.
from beverage_lakehouse.audit import AuditError

# The rules that a test changes.
from beverage_lakehouse.contract import load as load_contract

# Files with a known number of faults.
from beverage_lakehouse.generate import generate

# The error for a file that cannot be used at all.
from beverage_lakehouse.pipeline import SourceError, load

# The questions of the business.
from beverage_lakehouse.reader import ask, open_release

# The lake of the fixture.
from beverage_lakehouse.store import Lake

# The building blocks of the tests.
from scenes import DAY1, DAY2, ingest, line, many, rows, total


# Quarantine of a release, with the reasons.
def _refused(lake: Lake, versions: dict[str, int]) -> list[tuple[object, ...]]:
    """Return identity and reasons of each refused row."""
    # The version that belongs to the release.
    return rows(
        # The lake of the running test.
        lake,
        # The version that belongs to the release, not the newest one.
        {"silver_quarantine": versions["silver_quarantine"]},
        # Who was refused, and why.
        "select sale_line_id, reasons from silver_quarantine",
    )


# The generator knows the truth, so the pipeline can be measured against it.
def test_every_injected_fault_is_found(lake: Lake, tmp_path: Path) -> None:
    """The three destinations hold exactly what the generator put in."""
    # 2,010 rows with ten faults of each kind.
    truth = generate(tmp_path / "landing", rows=2_000)
    # One load.
    # The lake of the running test.
    versions = load(lake, DAY1, tmp_path / "landing").release.versions
    # The three destinations and the fact table.
    names = ("silver_sales", "silver_quarantine", "silver_duplicates", "fct_sales", "dim_channel")
    # Each number is counted in its own table.
    query = """
        select (select count(*) from silver_sales), (select count(*) from silver_quarantine),
               (select count(*) from silver_duplicates), (select count(*) from silver_sales where is_return),
               (select count(*) from fct_sales join dim_channel using (channel_key) where channel_group = 'unknown')
    """
    # One row with five numbers.
    valid, refused, copies, returns, unknown = rows(lake, {name: versions[name] for name in names}, query)[0]
    # Faults and copies are exactly those of the generator.
    assert (refused, copies) == (truth["invalid"], truth["duplicates"])
    # Returns and unknown channels were kept, not dropped.
    assert (returns, unknown) == (truth["returns"], truth["unknown_channel"])
    # The rest is valid.
    assert valid == truth["rows"] - truth["invalid"] - truth["duplicates"]


# The old version computed duplicates by subtraction, so this fault was called "2 duplicates".
def test_rows_doubled_by_the_reader_stop_the_release(lake: Lake, monkeypatch: pytest.MonkeyPatch) -> None:
    """A fault between the file and bronze is noticed, although the sum of the parts still fits."""
    # The real step, still needed for its count.
    real_read = pipeline.read_landing

    # Same signature as the function it replaces.
    def doubling_read(
        # The database of the running load.
        connection: duckdb.DuckDBPyConnection,
        # The file to read.
        path: Path,
        # The names that the contract expects.
        columns: list[str],
        # Where the rows go.
        table: str,
        # The day of the batch.
        batch: str,
    ) -> int:
        """Read the file and then store its rows twice, as a retry without a check would."""
        # The count of the file is still right.
        count = real_read(connection, path, columns, table, batch)
        # The second copy gets its own line numbers, so only the count can reveal it.
        connection.execute(f"insert into {table} select * replace (_row + {count} as _row) from {table}")
        # The honest number of lines.
        return count

    # Undone by pytest after the test.
    monkeypatch.setattr(pipeline, "read_landing", doubling_read)
    # The first check compares two independent counts.
    with pytest.raises(AuditError, match="every line of the file reached bronze .2 in the file, 4 in bronze"):
        # Two sales.
        # The lake of the running test.
        ingest(lake, DAY1, many(2))


# Each fault gets its own reason, and the rest of the batch goes on.
@pytest.mark.parametrize(
    # The value that is wrong and the reason that must appear.
    ("fault", "reason"),
    # One case per line.
    [
        # Half a date became 1 January in the old version.
        ({"sale_date": "2025"}, "sale_date: not a date"),
        # A month became its first day in the old version.
        ({"sale_date": "2025-03"}, "sale_date: not a date"),
        # The shape is right, the day does not exist.
        ({"sale_date": "2025-13-40"}, "sale_date: not a date"),
        # This typing mistake created 2.5 million calendar rows in the old version.
        ({"sale_date": "9025-01-01"}, "sale_date: after the batch date"),
        # The same mistake in the other direction.
        ({"sale_date": "0205-01-01"}, "sale_date: before 2020-01-01"),
        # The old version rounded the third decimal in silence.
        ({"amount": "10.005"}, "amount: not a decimal(18,2)"),
        # The old version read this as one thousand.
        ({"amount": "1e3"}, "amount: not a decimal(18,2)"),
        # Empty is not zero.
        ({"amount": " "}, "amount: missing"),
        # A sale without a region would vanish from every regional report.
        ({"region": ""}, "region: missing"),
    ],
)
# One row is broken; the other hundred must not suffer.
def test_a_bad_value_is_refused_with_its_reason(lake: Lake, fault: dict[str, str], reason: str) -> None:
    """The value is never guessed, and the row keeps its reason."""
    # A hundred good rows keep the batch under the limit.
    versions = ingest(lake, DAY1, [*many(100), line(sale_line_id="X", **fault)]).release.versions
    # One row, one reason.
    assert _refused(lake, versions) == [("X", [reason])]


# The source team should have to repair a row only once.
def test_a_row_keeps_all_its_reasons(lake: Lake) -> None:
    """Two faults in one row give two reasons."""
    # Two wrong values in the same row.
    versions = ingest(lake, DAY1, [*many(100), line(sale_line_id="X", amount="abc", region="")]).release.versions
    # In the order of the contract.
    assert _refused(lake, versions) == [("X", ["region: missing", "amount: not a decimal(18,2)"])]


# The old version kept one of the two by the value of a hash, and called the other a duplicate.
def test_two_versions_of_a_sale_in_one_file_are_not_guessed(lake: Lake) -> None:
    """Both versions go to quarantine, because nobody can know which one is true."""
    # S0 has 10.00 and 999.00.
    outcome = ingest(lake, DAY1, [*many(200), line(sale_line_id="S0", amount="999.00")])
    # Both lines are set aside.
    assert [identity for identity, _ in _refused(lake, outcome.release.versions)] == ["S0", "S0"]
    # Neither amount is in the total.
    assert total(lake) == Decimal("1990.00")


# Different text, same meaning: this is a real duplicate.
def test_the_same_sale_written_differently_is_a_duplicate(lake: Lake) -> None:
    """Spaces and a missing zero do not make a second version."""
    # 10.00 and 10.0 are the same money.
    versions = ingest(lake, DAY1, [line(), line(amount="10.0", region=" south ")]).release.versions
    # The copy names the line that stayed.
    copies = rows(
        # Only this table is needed.
        lake,
        # The version of the release.
        {"silver_duplicates": versions["silver_duplicates"]},
        # Which line lost, which line won, and why.
        "select _row, kept_row, relation from silver_duplicates",
    )
    # The second line was replaced by the first.
    assert copies == [(2, 1, "same content")]


# Corrections are the normal way to repair a sale.
def test_a_later_batch_corrects_a_sale(lake: Lake) -> None:
    """The newest batch wins, and the old version is stored as replaced."""
    # The first version.
    ingest(lake, DAY1, many(2))
    # A new amount for S0.
    versions = ingest(lake, DAY2, [line(sale_line_id="S0", amount="7.50")]).release.versions
    # 7.50 plus the untouched 10.00.
    assert total(lake) == Decimal("17.50")
    # The old line is not lost: it says who replaced it.
    copies = rows(
        # Only this table is needed.
        lake,
        # The version of the release.
        {"silver_duplicates": versions["silver_duplicates"]},
        # The batch that lost and the batch that won.
        "select batch_id, kept_batch_id, relation from silver_duplicates",
    )
    # Day 1 was replaced by day 2.
    assert copies == [(DAY1, DAY2, "replaced by another version")]


# A broken correction must not take the good sale with it.
def test_an_unreadable_correction_keeps_the_old_sale(lake: Lake) -> None:
    """The refused row waits in quarantine while the old value stays in the total."""
    # The good version.
    ingest(lake, DAY1, many(1))
    # A hundred other sales keep the share of refused rows low.
    ingest(lake, DAY2, [*many(100, 100), line(sale_line_id="S0", amount="??")])
    # All 101 sales count.
    assert total(lake) == Decimal("1010.00")


# Batches can arrive in the wrong order after an incident.
def test_the_order_of_arrival_does_not_matter(lake: Lake, tmp_path: Path) -> None:
    """Day 2 before day 1 gives the same total as day 1 before day 2."""
    # The later batch comes first.
    ingest(lake, DAY2, [line(sale_line_id="S0", amount="7.50")])
    # The earlier batch must not undo the correction.
    ingest(lake, DAY1, many(2))
    # Same number as in the normal order.
    assert total(lake) == Decimal("17.50")


# A scheduler repeats a load when it did not hear the answer.
def test_loading_a_batch_twice_changes_no_row(lake: Lake) -> None:
    """Every table has the same rows after the second load."""
    # Copies, returns and a refused row, so all three destinations are used.
    batch = [
        # Plain sales, so the share of refused rows stays low.
        *many(100),
        # An exact copy goes to the duplicates.
        line(sale_line_id="S1"),
        # A return stays valid.
        line(sale_line_id="R", amount="-4.00"),
        # A missing amount goes to quarantine.
        line(sale_line_id="X", amount=""),
    ]
    # The same batch twice.
    first, second = ingest(lake, DAY1, batch).release, ingest(lake, DAY1, batch).release
    # Compare table by table.
    for name in first.versions:
        # Sorting removes the order, which has no meaning in a table.
        before, after = (
            # repr makes rows with lists and empty values sortable.
            sorted(map(repr, rows(lake, {name: release.versions[name]}, f"select * from {name}")))
            # Old and new version.
            for release in (first, second)
        )
        # The name shows which table changed.
        assert before == after, name


# About one per cent of all rows, but every row of one region.
def test_a_broken_region_cannot_hide_behind_the_total(lake: Lake) -> None:
    """The total is under the limit, and the batch is still refused."""
    # Sixty rows without an amount, all in the north, among 5,060.
    batch = [*many(5_000), *many(60, 9_000, region="north", amount="")]
    # The message names the region.
    with pytest.raises(AuditError, match="north: 60 of 60 rows"):
        # 1.2 % in total.
        ingest(lake, DAY1, batch)


# The old version divided by all rows ever loaded.
def test_a_broken_batch_cannot_hide_behind_the_history(lake: Lake) -> None:
    """Ten bad rows are judged against their own batch, not against a thousand old rows."""
    # A long and clean history.
    ingest(lake, DAY1, many(1_000))
    # Every row of the new batch is broken.
    with pytest.raises(AuditError, match="10 of 10 rows"):
        # Less than one per cent of the history.
        ingest(lake, DAY2, many(10, 5_000, amount="abc"))


# The old version read the section `rules` and then ignored it.
@pytest.mark.parametrize(
    # The rule, its other choice, a row that it touches, and the number of refused rows.
    ("rule", "choice", "row", "refused"),
    # One case per rule of the contract.
    [
        # Returns become faults.
        ("negative_amount", "quarantine", {"sale_line_id": "X", "amount": "-4.00"}, 1),
        # Unlisted channels become faults.
        ("unknown_channel", "quarantine", {"sale_line_id": "X", "channel": "kiosk"}, 1),
        # The first line of the file wins, so nothing is refused.
        ("conflicting_copies", "keep_first", {"sale_line_id": "S0", "amount": "999.00"}, 0),
    ],
)
# Every rule of the contract appears here, so none can be forgotten.
def test_each_rule_of_the_contract_changes_the_result(
    # A new lake.
    lake: Lake,
    # Name of the rule.
    rule: str,
    # The choice that is not the normal one.
    choice: str,
    # What is special about the row.
    row: dict[str, str],
    # Expected size of quarantine.
    refused: int,
) -> None:
    """Changing one word in the contract changes where the row ends."""
    # The normal contract.
    contract = load_contract()
    # The same contract with one other choice.
    changed = replace(contract, rules=contract.rules | {rule: choice})
    # A hundred good rows and the special one.
    versions = ingest(lake, DAY1, [*many(100), line(**row)], contract=changed).release.versions
    # The rule decided.
    assert len(_refused(lake, versions)) == refused


# Decision 0002: money must not disappear because a name is new.
def test_returns_and_unknown_channels_stay_in_the_total(lake: Lake) -> None:
    """A return lowers net sales, and a new channel appears as unknown."""
    # One sale in a channel that nobody listed, and one return.
    ingest(lake, DAY1, [line(channel="kiosk"), line(sale_line_id="S2", channel="kiosk", amount="-4.00")])
    # The question that the business asks.
    with open_release(lake) as connection:
        # First place of the only region.
        assert ask(connection, "01_top_channel_groups_by_region").fetchall() == [
            # Both rows are in one group, 10.00 minus 4.00.
            ("south", 1, "unknown", Decimal("6.00"))
        ]


# In text order September would beat October.
@pytest.mark.parametrize("name", ["2025-9-30", "20250930", "b1", "2025-07-01' or '1'='1", "../2025-07-01"])
def test_a_batch_name_must_be_a_full_date(lake: Lake, tmp_path: Path, name: str) -> None:
    """Short dates, other words and tricks are refused before anything is read."""
    # The folder does not even exist, so the name is checked first.
    with pytest.raises(SourceError, match="use a full date"):
        # Nothing is written.
        load(lake, name, tmp_path)


# A moved column would put regions into channels without any error.
@pytest.mark.parametrize(
    # The content of the file and a part of the message.
    ("content", "message"),
    # One case per kind of broken file.
    [
        # The last column has another name.
        ("sale_line_id,sale_date,product_code,brand,package,region,channel,gross\n", "the header is"),
        # Nothing at all.
        ("", "the header is"),
        # A line that was cut in the middle.
        (",".join(load_contract().columns) + "\nS1,2025-01-01,P1\n", "sales.csv"),
    ],
)
# None of these files may leave a trace in the lake.
def test_a_file_with_another_shape_is_refused(lake: Lake, tmp_path: Path, content: str, message: str) -> None:
    """The file is refused as a whole, before anything is written."""
    # Only the sales file is needed, because it is read first.
    (tmp_path / "sales.csv").write_text(content, encoding="utf-8")
    # The message names the file or shows both headers.
    with pytest.raises(SourceError, match=message):
        # Nothing reaches the lake.
        load(lake, DAY1, tmp_path)


# The most common failure of a feed is silence.
def test_a_missing_file_has_a_clear_message(lake: Lake, tmp_path: Path) -> None:
    """The message says which file is not there."""
    # An empty folder.
    with pytest.raises(SourceError, match="the file is not there"):
        # Nothing to load.
        load(lake, DAY1, tmp_path)


# A spreadsheet program adds an invisible mark and Windows line ends.
def test_a_file_saved_by_a_spreadsheet_is_read(lake: Lake, tmp_path: Path) -> None:
    """The mark at the start, a blank line and a line break inside quotes do not change the count."""
    # The value with a line break is one value, not two lines.
    text = ",".join(load_contract().columns) + '\r\nS1,2025-01-01,P1,"Aur\nora",can,south,bar,10.00\r\n\r\n'
    # utf-8-sig writes the invisible mark.
    (tmp_path / "sales.csv").write_text(text, encoding="utf-8-sig", newline="")
    # The reference file in its normal form.
    (tmp_path / "channels.csv").write_text("channel,channel_group\nbar,on-premise\n", encoding="utf-8")
    # The first check would refuse a wrong count.
    load(lake, DAY1, tmp_path)
    # One sale.
    # One sale of 10.00, in spite of four lines of text.
    assert total(lake) == Decimal("10.00")


# Two answers for one question must not be settled by luck.
def test_a_channel_with_two_groups_stops_the_release(lake: Lake, tmp_path: Path) -> None:
    """The reference file contradicts itself, so the audit refuses it."""
    # Header and one good sale.
    text = ",".join(load_contract().columns) + "\n" + ",".join(line()) + "\n"
    # The sales are fine.
    (tmp_path / "sales.csv").write_text(text, encoding="utf-8")
    # The bar is in two groups.
    (tmp_path / "channels.csv").write_text("channel,channel_group\nbar,on-premise\nbar,leisure\n", encoding="utf-8")
    # The message counts the contradictions.
    with pytest.raises(AuditError, match="channels with two groups: 1"):
        # Refused.
        # The lake of the running test.
        load(lake, DAY1, tmp_path)
