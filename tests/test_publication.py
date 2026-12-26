"""Prove that a reader sees the old release or the new one, and never something between.

What it does: breaks loads in every possible place and reads while loads are running.
Who calls it: pytest, on every push.
What it returns: nothing; a failed assertion stops the CI.

    load fails at write 1, 2, ... 13 -> the reader still sees release 1, whole
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Copies a whole lake for a comparison.
import shutil

# A thread plays the reader while the test loads.
import threading

# Copies a contract with one limit changed.
from dataclasses import replace

# Exact money.
# Totals are compared to the cent.
from decimal import Decimal

# Paths work the same on all systems.
from pathlib import Path

# pytest gives fixtures, parameters and expected errors.
import pytest

# The error of the gate.
from beverage_lakehouse.audit import AuditError

# The rules that a test may loosen.
from beverage_lakehouse.contract import load as load_contract

# The study compares two kinds of reader.
from beverage_lakehouse.demo import WatchedLake, direct

# The normal door of a report.
from beverage_lakehouse.reader import open_release, restated

# The functions that move and read the pointer.
from beverage_lakehouse.release import ReleaseConflict, begin, clean, current, publish

# The tables that a release points to.
from beverage_lakehouse.store import TABLES, Lake, LakeError

# The building blocks of the tests.
from scenes import DAY1, DAY2, ingest, line, many, rows, total, winners

# Ten good rows and ten without an amount: far over every limit.
HALF_BROKEN = [*many(10, 100), *many(10, 200, amount="")]


# The first defect of the old version: the wrong number was visible before the alarm rang.
def test_a_refused_load_changes_nothing_for_readers(lake: Lake) -> None:
    """The audit refuses the batch and the report keeps its number."""
    # Release 1 with ten sales of 10.00.
    ingest(lake, DAY1, many(10))
    # The gate must raise, with the reason in the message.
    with pytest.raises(AuditError, match="refused rows are under the limit"):
        # Half of the rows have no amount.
        ingest(lake, DAY2, HALF_BROKEN)
    # The old number is still there.
    assert total(lake) == Decimal("100.00")
    # The new files exist, so only the pointer protected the reader.
    assert direct(lake)["fact"] == "200.00"


# Twelve tables and one pointer: a crash can happen at each of the thirteen writes.
@pytest.mark.parametrize("step", range(1, len(TABLES) + 2))
def test_a_crash_at_any_write_leaves_the_old_release_whole(
    # A new lake.
    lake: Lake,
    # Number of the write that fails.
    step: int,
    # Replaces the real write and puts it back.
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Whatever write fails, both tables of the reader belong to release 1."""
    # Release 1.
    # Ten sales of 10.00 become release 1.
    ingest(lake, DAY1, many(10))
    # The real method, still needed for the writes before the crash.
    real_write = Lake.write
    # Counts the writes of the second load.
    done: list[str] = []

    # Same signature as the method it replaces.
    def failing_write(self: Lake, name: str, *arguments: object, **options: object) -> int:
        """Write until the chosen step, then fail as a full disk would."""
        # Remember which table is next.
        done.append(name)
        # The crash comes instead of the write.
        if len(done) == step:
            # The kind of error that no code expects.
            raise OSError("disk full")
        # All earlier writes are real.
        return real_write(self, name, *arguments, **options)  # type: ignore[arg-type]  # passed on unchanged

    # Undone by pytest after the test.
    monkeypatch.setattr(Lake, "write", failing_write)
    # The load must not hide the failure.
    with pytest.raises(OSError, match="disk full"):
        # Ten more sales that would double the number.
        ingest(lake, DAY2, many(10, 100))
    # The disk works again.
    monkeypatch.undo()
    # Fact and summary both come from release 1.
    with open_release(lake) as connection:
        # Two tables, one question.
        fact, summary = connection.execute(
            # Summed separately, as two reports would do.
            "select (select sum(amount) from fct_sales), (select sum(net_sales) from agg_sales_month)"
            # One row with the two totals.
        ).fetchall()[0]
    # A mixed state would give 200 and 100.
    assert (fact, summary) == (Decimal("100.00"), Decimal("100.00"))
    # Running the load again needs no repair.
    ingest(lake, DAY2, many(10, 100))
    # Now both batches count.
    assert total(lake) == Decimal("200.00")


# The comparison that explains the design: the same moment, two readers.
def test_opening_the_folders_directly_shows_half_a_load(lake: Lake) -> None:
    """Without the release, fact and summary disagree in the middle of a load."""
    # Release 1.
    # Ten sales of 10.00 become release 1.
    ingest(lake, DAY1, many(10))
    # What a direct reader sees after each write.
    seen: list[dict[str, str]] = []
    # The same folder, watched.
    watched = WatchedLake(lake.root, after=lambda name: seen.append(direct(lake)))
    # A good load, so the problem is the moment and not the data.
    ingest(watched, DAY2, many(10, 100))
    # At least once the two tables gave different totals.
    assert {"fact": "200.00", "summary": "100.00"} in seen


# A real race, not a simulated one.
def test_a_reader_during_five_loads_never_sees_a_mix(lake: Lake) -> None:
    """Every read during the loads shows one complete release."""
    # Release 1, or the first read would fail.
    ingest(lake, DAY1, many(10))
    # Tells the reader to stop.
    finished = threading.Event()
    # Pairs of totals that the reader saw.
    seen: list[tuple[Decimal, Decimal]] = []

    # Runs in its own thread.
    def read_all_the_time() -> None:
        """Open the current release again and again."""
        # Until the loads are done.
        while not finished.is_set():
            # A complete open each time, as a new report would do.
            with open_release(lake) as connection:
                # Both totals from one connection.
                seen.append(
                    # The same two numbers as in the crash test.
                    connection.execute(
                        # Any difference would prove a mix.
                        "select (select sum(amount) from fct_sales), (select sum(net_sales) from agg_sales_month)"
                        # One row with the two totals.
                    ).fetchall()[0]
                )

    # daemon: a failure in the test must not leave the thread behind.
    reader = threading.Thread(target=read_all_the_time, daemon=True)
    # From now on reads and writes overlap.
    reader.start()
    # Stop the reader even when a load fails.
    try:
        # Each load adds ten sales of 10.00.
        for day in range(2, 7):
            # A new batch per day.
            ingest(lake, f"2025-07-{day:02d}", many(10, day * 100))
    # Always runs.
    # The reader must stop in every case, or the test run would hang.
    finally:
        # The thread leaves its loop.
        finished.set()
        # Wait for the last read.
        reader.join(timeout=30)
    # An error inside the thread would have stopped the reads early.
    assert len(seen) > 5
    # Both tables always agreed.
    assert all(fact == summary for fact, summary in seen)
    # Every total is one of the six releases; nothing between them.
    assert {fact for fact, _ in seen} <= {Decimal(100 * number) for number in range(1, 7)}


# Two schedulers, or one scheduler and one impatient person.
def test_the_second_of_two_simultaneous_loads_is_refused(lake: Lake) -> None:
    """A load that began before another one published may not publish over it."""
    # Release 1.
    # Ten sales of 10.00 become release 1.
    ingest(lake, DAY1, many(10))
    # The slow load remembers release 1.
    base = begin(lake)
    # The fast load publishes release 2.
    ingest(lake, DAY2, many(10, 100))
    # The slow load would erase the batch of the fast one.
    with pytest.raises(ReleaseConflict, match="run the load again"):
        # Its tables do not matter here; the pointer alone must refuse.
        publish(lake, base, "2025-07-03", base.versions)
    # The release of the fast load survived.
    assert (current(lake).number, total(lake)) == (2, Decimal("200.00"))


# The very first load has no older release to compare with, which is a classic gap.
def test_two_first_loads_cannot_both_publish(lake: Lake) -> None:
    """The mark in version 0 of the pointer protects the first release too."""
    # Both loads begin on an empty lake.
    slow, fast = begin(lake), begin(lake)
    # One of them publishes.
    publish(lake, fast, DAY1, {"fct_sales": 0})
    # The other one must notice.
    with pytest.raises(ReleaseConflict):
        # It still believes that nothing was published.
        publish(lake, slow, DAY2, {"fct_sales": 1})
    # The first one stays.
    assert current(lake).batch_id == DAY1


# The storage itself must decide, because a check in Python leaves a gap.
def test_exactly_one_of_four_simultaneous_publications_wins(lake: Lake) -> None:
    """Ten rounds with four rivals give one winner each."""
    # One lucky round proves little, so there are ten.
    assert [winners(lake) for _ in range(10)] == [1] * 10


# A refused batch leaves rows in the newest version of bronze.
def test_a_refused_batch_does_not_slip_in_with_the_next_one(lake: Lake) -> None:
    """The next good load is built on the released data, not on the refused data."""
    # Release 1.
    # Ten sales of 10.00 become release 1.
    ingest(lake, DAY1, many(10))
    # Refused, but written.
    with pytest.raises(AuditError):
        # Ten good rows are inside the refused batch.
        ingest(lake, DAY2, HALF_BROKEN)
    # Another day arrives before the repair.
    outcome = ingest(lake, "2025-07-03", many(10, 300))
    # Only the batches of release 1 and of today.
    found = rows(
        # The lake of the running test.
        lake,
        # Bronze as the new release sees it.
        {"bronze_sales": outcome.release.versions["bronze_sales"]},
        # Each batch once.
        "select distinct batch_id from bronze_sales",
    )
    # The refused day must wait for its repair.
    assert sorted(found) == [(DAY1,), ("2025-07-03",)]


# The first load of all has no release to go back to.
def test_a_refused_first_load_leaves_an_empty_lake(lake: Lake) -> None:
    """Readers get a clear error, and the next load starts clean."""
    # Nothing was published before.
    with pytest.raises(AuditError):
        # Refused.
        # Written completely, and never published.
        ingest(lake, DAY1, HALF_BROKEN)
    # An empty answer would look like zero sales.
    with pytest.raises(LakeError, match="nothing was published"):
        # A report that starts too early.
        total(lake)
    # A good batch for another day.
    ingest(lake, DAY2, many(10))
    # None of the refused rows counts.
    assert total(lake) == Decimal("100.00")


# A repair arrives under the same batch name.
def test_a_repaired_batch_replaces_the_refused_one(lake: Lake) -> None:
    """The same batch name can be loaded again after a refusal."""
    # Release 1.
    # Ten sales of 10.00 become release 1.
    ingest(lake, DAY1, many(10))
    # The broken version of day 2.
    with pytest.raises(AuditError):
        # Refused.
        # Written completely, and never published.
        ingest(lake, DAY2, HALF_BROKEN)
    # The repaired version of day 2.
    ingest(lake, DAY2, many(20, 100))
    # Ten plus twenty sales.
    assert total(lake) == Decimal("300.00")


# A plain VACUUM keeps the newest files, which may belong to a refused load.
def test_a_plain_vacuum_breaks_the_release_and_clean_does_not(lake: Lake, tmp_path: Path) -> None:
    """After a refused load, only clean() knows which older files readers still need."""
    # Release 1.
    # Ten sales of 10.00 become release 1.
    ingest(lake, DAY1, many(10))
    # Newer files that no release uses.
    with pytest.raises(AuditError):
        # Refused.
        # Written completely, and never published.
        ingest(lake, DAY2, HALF_BROKEN)
    # Zero hours is the hardest setting; the normal one waits seven days.
    clean(lake, keep=1, retention_hours=0)
    # The release did not lose a file.
    assert total(lake) == Decimal("100.00")
    # A copy of the lake, to show what the usual command does.
    copy = Lake(str(shutil.copytree(lake.root, tmp_path / "copy")))
    # The summary that a report reads.
    summary = copy.open("agg_sales_month")
    # The table exists, because release 1 was loaded.
    assert summary is not None
    # The usual command protects only the newest version, which belongs to the refused load.
    summary.vacuum(retention_hours=0, dry_run=False, enforce_retention_duration=False)
    # The file behind release 1 is gone.
    with pytest.raises(Exception, match="(?i)not found|no such file"):
        # The report fails.
        total(copy)


# Cleaning must also free space, or nobody would run it.
def test_cleaning_deletes_what_no_release_needs(lake: Lake) -> None:
    """Files of the oldest release go when only the newest one is kept."""
    # Release 1.
    # Ten sales of 10.00 become release 1.
    ingest(lake, DAY1, many(10))
    # Release 2 replaces every table built from silver on.
    ingest(lake, DAY2, many(10, 100))
    # Ten tables are rebuilt; quarantine and duplicates are empty here, so eight files are old.
    assert clean(lake, keep=1, retention_hours=0) == 8
    # Release 2 is whole.
    assert total(lake) == Decimal("200.00")


# An empty lake has nothing that is known to be safe to delete.
def test_cleaning_an_empty_lake_deletes_nothing(lake: Lake) -> None:
    """Without a release, clean() does nothing."""
    # Zero files, and no error.
    assert clean(lake) == 0


# "What did we say last week?" is a normal question of an auditor.
def test_an_old_release_can_still_be_read(lake: Lake) -> None:
    """Release 1 gives its old number after release 2 was published."""
    # The number of last week.
    ingest(lake, DAY1, many(10))
    # The number of today.
    ingest(lake, DAY2, many(10, 100))
    # Open release 1 by its number.
    with open_release(lake, 1) as connection:
        # The old total, not the new one.
        assert connection.execute("select sum(amount) from fct_sales").fetchall() == [(Decimal("100.00"),)]


# A changed month without a notice destroys trust in every later number.
def test_late_sales_are_reported_as_a_restated_month(lake: Lake) -> None:
    """A late sale lands in its own month, and the change is visible."""
    # January was already reported.
    ingest(lake, DAY1, many(10))
    # The first release has nothing to compare with.
    assert restated(lake) == []
    # One late sale for January and one for July.
    ingest(lake, DAY2, [line(sale_line_id="L1"), line(sale_line_id="N1", sale_date=DAY2)])
    # Month, before, after, difference.
    assert restated(lake) == [
        # January grew by the late sale.
        ("2025-01", Decimal("100.00"), Decimal("110.00"), Decimal("10.00")),
        # July is new.
        ("2025-07", Decimal("0.00"), Decimal("10.00"), Decimal("10.00")),
    ]


# The gate must be a decision of the contract, not a constant in the code.
def test_the_limits_of_the_contract_decide(lake: Lake, tmp_path: Path) -> None:
    """The same broken batch passes when the business accepts it."""
    # The normal contract.
    contract = load_contract()
    # Accept anything, to show who decides.
    loose = replace(contract.thresholds, max_quarantine_ratio=1.0, max_quarantine_ratio_per_group=1.0)
    # The batch that every other test sees refused.
    ingest(lake, DAY1, HALF_BROKEN, contract=replace(contract, thresholds=loose))
    # Only the ten good rows count.
    assert total(lake) == Decimal("100.00")
