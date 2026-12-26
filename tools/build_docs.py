"""Draw every figure and write the interactive page, in English and in Portuguese.

What it does: reads the measured results, draws docs/img/, then writes one page per language.
Who calls it: a person, through `make docs`; tests/test_docs.py calls `build` to see that nothing is stale.
What it returns: `build` returns a dictionary from path to text; `main` writes it for both languages.

    docs/results.json, docs/timings.json -> figures + page --+-> en-GB: docs/index.html,    docs/img/
                                                             +-> pt-BR: docs/pt/index.html, docs/img/pt/
"""

# fmt: off
# One drawing call stays on one line, like a row of a table, so the formatter is told to leave this file alone.

# The measured numbers are JSON files.
import json

# Decimal keeps the cents of the totals exact.
from decimal import Decimal

# Paths work the same on all systems.
from pathlib import Path

# The language of figures and page.
import words

# The drawing engine, which refuses crossings and covered text.
from figures import INK_SOFT, Figure, sequence

# The page template shared by all sections.
from page import Page, render

# The hero has a file of its own, because it is a drawing and not a diagram.
from scene import hero

# Every path starts at the repository.
ROOT = Path(__file__).resolve().parents[1]
# The page links back to the code.
REPOSITORY = "https://github.com/sophie-pyxis/case-beverage-sales-lakehouse"
# Written by the demo; the same on every computer.
RESULTS = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
# Written by hand with `make measure`; valid for one computer.
TIMINGS = json.loads((ROOT / "docs" / "timings.json").read_text(encoding="utf-8"))
# The faults that the generator put in.
TRUTH = RESULTS["truth"]
# Sizes of release 2.
ROWS = RESULTS["second"]["rows"]
# What both readers saw after the alarm.
ALARM = RESULTS["broken"]["after_alarm"]
# Rows of the broken batch, and rows refused in the north.
BATCH, REFUSED = TRUTH["broken"]["rows"], TRUTH["broken"]["invalid"]
# "north: 80 of 603 rows": the third word from the end of that part is the size of the region.
NORTH = int(RESULTS["broken"]["refusal"].split(" of ")[1].split()[0])


# Totals travel as text, so no cent is lost on the way.
def money(value: str) -> str:
    """Return a total with separators for thousands."""
    # Decimal reads the text exactly.
    return f"{Decimal(value):,}"


# The first view answers who is involved, without any technology.
def context() -> Figure:
    """Draw the people around the lake."""
    # The finding as a sentence.
    title = "Readers never touch a load; they only follow the release"
    # How to read it.
    how = "Pink is a person or a team. Mint is this project. Arrows show who gives what to whom."
    # For people who do not see the figure.
    alt = "The source team sends files, the loader publishes a release, analysts read it, the owner repairs refused rows."
    # A calm figure with four people around one box.
    f = Figure("context", title, "Context (C4 level 1)", how, alt, height=330)
    # The source team starts everything.
    f.box("source", 20, 20, 200, 74, "person", "Source team", "sends one file per day", icon="person")
    # The project is the only box in focus.
    f.box("lake", 280, 128, 200, 84, "core", "Sales lakehouse", "loads, audits, publishes", icon="layers", focus=True)
    # The readers are the reason for all of it.
    f.box("analyst", 540, 20, 200, 74, "person", "Analysts", "read the current release", icon="chart")
    # Somebody must own the rows that were refused.
    f.box("owner", 20, 246, 200, 74, "person", "Owner of the feed", "repairs refused rows", icon="shield")
    # Finance needs yesterday's number as well.
    f.box("finance", 540, 246, 200, 74, "person", "Finance", "compares two releases", icon="clock")
    # Files come in from the side.
    f.arrow("source", "lake", "file", out="right", into="top", out_at=0.5, in_at=0.25)
    # Readers get a whole release.
    f.arrow("lake", "analyst", "release", out="top", into="left", out_at=0.75)
    # Refused rows leave with their reasons.
    f.arrow("lake", "owner", "refused rows", out="left", into="top")
    # Changed months are reported, not hidden.
    f.arrow("lake", "finance", "changed months", out="right", into="top")
    # The caller writes it.
    return f


# The second view opens the box and shows what runs and what is stored.
def parts() -> Figure:
    """Draw the programs and the tables."""
    # The finding as a sentence.
    title = "The release table is the only thing that moves readers"
    # How to read it.
    how = "Violet runs, blue stores, lime checks, gold is what readers follow. Dashed lines only read."
    # For people who do not see the figure.
    alt = "Files pass the contract into bronze, silver and gold tables; the audit reads them and moves the release pointer."
    # Tall enough for four rows.
    f = Figure("parts", title, "Containers (C4 level 2)", how, alt, height=560)
    # One boundary: everything runs on the computer of the reader.
    f.frame(10, 104, 740, 330, "", "external")
    # The name of the boundary sits at the bottom, where no arrow passes.
    f.text(380, 416, "One process, one folder or bucket", 13.5, INK_SOFT, anchor="middle")
    # The files as they arrive.
    f.box("file", 40, 10, 200, 70, "source", "Landing files", "sales.csv, channels.csv", icon="file")
    # The rules come from outside the code.
    f.box("contract", 520, 10, 200, 70, "source", "Contract", "sales.yml: rules, limits", icon="file")
    # The loader runs the SQL.
    f.box("loader", 40, 150, 200, 80, "app", "Loader", "Python and DuckDB SQL", icon="code")
    # The gate before publication.
    f.box("audit", 520, 150, 200, 80, "control", "Audit", "12 checks on stored files", icon="shield", focus=True)
    # The tables of all layers.
    f.box("tables", 40, 330, 200, 84, "data", "12 Delta tables", "bronze, silver, gold; every version kept", icon="layers")
    # The pointer is small, and everything depends on it.
    f.box("release", 520, 330, 200, 84, "gold", "Release table", "one version per table", icon="key")
    # The reader stands outside the boundary.
    f.box("reader", 280, 476, 200, 74, "person", "Report", "opens one release", icon="chart")
    # Text goes in.
    f.arrow("file", "loader", "all as text")
    # Rules decide the destination of each row.
    f.arrow("contract", "loader", "rules", out="left", into="right", via=300)
    # Limits decide the verdict.
    f.arrow("contract", "audit", "limits", side="left")
    # Each write makes a new version.
    f.arrow("loader", "tables", "12 commits")
    # The audit reads what is on disk.
    f.arrow("tables", "audit", "read back", out="right", into="left", out_at=0.25, dashed=True)
    # Only a clean audit moves the pointer.
    f.arrow("audit", "release", "1 commit", side="left")
    # First the pointer, then the tables.
    f.arrow("release", "reader", "which versions", out="bottom", into="right", dashed=True)
    # The rows of exactly those versions.
    f.arrow("tables", "reader", "those versions", out="bottom", into="left", dashed=True)
    # The caller writes it.
    return f


# The question of the business: where did my rows go?
def rows() -> Figure:
    """Draw the three destinations of the first batch."""
    # The truth about the first batch.
    first = TRUTH["first"]
    # What is left when both kinds of fault are set aside; the audit counted the same number in the table.
    valid = RESULTS["first"]["details"]["one row per sale"].split()[0]
    # The finding with its number.
    title = f"All {first['rows']:,} rows have exactly one destination"
    # How to read it.
    how = "Each number is counted in its own table; none is found by subtraction."
    # For people who do not see the figure.
    alt = "Rows of the file are judged and end as valid, quarantined or duplicate; the four counts agree."
    # Vertical, one step per row.
    f = Figure("rows", title, "Data flow", how, alt, height=420)
    # Counted by the csv module.
    f.box("file", 280, 6, 200, 66, "source", f"{first['rows']:,} lines", "counted in the file", icon="file")
    # Counted again after storage.
    f.box("bronze", 280, 120, 200, 66, "data", f"{first['rows']:,} rows", "counted in bronze", icon="database")
    # The rules of the contract.
    f.box("judge", 280, 234, 200, 66, "control", "Judge each row", "contract, then copies", icon="shield")
    # Rows with a reason.
    f.box("bad", 20, 344, 210, 70, "risk", f"{first['invalid']} in quarantine", "with every reason", icon="warning")
    # Rows that count.
    f.box("good", 275, 344, 210, 70, "gold", f"{valid} valid", "one row per sale", icon="tick")
    # Copies with a pointer to the winner.
    f.box("copy", 530, 344, 210, 70, "app", f"{first['duplicates']} duplicates", "with the line that stayed", icon="layers")
    # The first independent count.
    f.arrow("file", "bronze", "must be equal")
    # Nothing is dropped on the way.
    f.arrow("bronze", "judge")
    # Refused, never deleted.
    f.arrow("judge", "bad", out="left", into="top")
    # The normal way.
    f.arrow("judge", "good")
    # Replaced by another copy.
    f.arrow("judge", "copy", out="right", into="top")
    # The caller writes it.
    return f


# The order of the steps is the design, so it gets a sequence.
def publish() -> Figure:
    """Draw one refused and one published load."""
    # The finding as a sentence.
    title = "The reader sees the new number only after the audit has agreed"
    # How to read it.
    how = "Time runs downwards. Solid lines are calls, dashed lines are answers, red is a refusal."
    # For people who do not see the figure.
    alt = "The loader writes twelve tables, the audit refuses, the reader keeps release 1; after a repair release 2 appears."
    # Fourteen rows of messages at most.
    f = Figure("publish", title, "Sequence", how, alt, height=590)
    # Five columns, from the writer to the reader.
    actors = [
        # Runs the load.
        ("loader", "Loader", "app"),
        # Holds all versions.
        ("tables", "Tables", "data"),
        # Gives the verdict.
        ("audit", "Audit", "control"),
        # Points to versions.
        ("release", "Release", "gold"),
        # Sees only what is published.
        ("reader", "Report", "person"),
    ]
    # From, to, words and style.
    steps = [
        # New files beside the old ones.
        ("loader", "tables", "12 writes", "call"),
        # The verdict needs the stored files.
        ("audit", "tables", "read back", "call"),
        # The first load is broken.
        ("audit", "loader", "refused", "fail"),
        # The report opens during all this.
        ("reader", "release", "which one?", "call"),
        # Nothing has changed for it.
        ("release", "reader", "release 1", "reply"),
        # Yesterday's total is complete and correct.
        ("reader", "reader", "old total", "gold"),
        # The repaired file comes in.
        ("loader", "tables", "12 writes", "call"),
        # The same questions again.
        ("audit", "tables", "read back", "call"),
        # All checks are true.
        ("audit", "release", "publish", "call"),
        # The next report opens.
        ("reader", "release", "which one?", "call"),
        # One commit changed the answer.
        ("release", "reader", "release 2", "reply"),
    ]
    # One function draws every sequence.
    sequence(f, actors, steps)
    # The caller writes it.
    return f


# The defect of the first version beside the new behaviour, with measured totals.
def alarm() -> Figure:
    """Compare what two reports show after the audit has refused the batch."""
    # The finding as a sentence.
    title = "Same alarm, two reports: one already shows the wrong total"
    # How to read it.
    how = "Follow each side from top to bottom. Both sides load the same broken file."
    # For people who do not see the figure.
    alt = "Publish then check leaves an incomplete total in the report; write, audit, publish keeps the last good total."
    # Two columns of three boxes.
    f = Figure("alarm", title, "Before and after", how, alt, height=400)
    # The old way.
    f.frame(10, 4, 360, 392, "Publish, then check", "risk")
    # The new way.
    f.frame(390, 4, 360, 392, "Write, audit, publish", "core")
    # Overwrites what people read.
    f.box("write1", 60, 46, 260, 70, "app", "Overwrite the tables", f"{REFUSED} sales have no amount")
    # The check comes after the damage.
    f.box("check1", 60, 164, 260, 70, "control", "Check: refused", "the alarm rings")
    # The incomplete total that people read.
    f.box("seen1", 60, 282, 260, 90, "risk", money(ALARM["direct"]["fact"]), "in the report, and incomplete", icon="warning")
    # The new way adds versions and overwrites nothing.
    f.box("write2", 440, 46, 260, 70, "app", "Add new versions", f"{REFUSED} sales have no amount")
    # The check comes in time.
    f.box("check2", 440, 164, 260, 70, "control", "Check: refused", "the alarm rings")
    # The last good number.
    f.box("seen2", 440, 282, 260, 90, "gold", money(ALARM["careful"]["fact"]), "in the report: last good release", icon="tick")
    # Same steps on the left.
    f.arrow("write1", "check1")
    # The report did not wait for this step.
    f.arrow("check1", "seen1", "too late")
    # Same steps on the right.
    f.arrow("write2", "check2")
    # The pointer stays where it is.
    f.arrow("check2", "seen2", "pointer stays")
    # The caller writes it.
    return f


# The lesson of the article: a good average can hide a broken part.
def region() -> Figure:
    """Compare the share of refused rows in the batch and in one region."""
    # Shares in per cent.
    share, north = 100 * REFUSED / BATCH, 100 * REFUSED / NORTH
    # The finding with its numbers.
    title = f"{share:.1f}% of the batch looks fine; {north:.1f}% of the north does not"
    # How to read it.
    how = "Longer bars mean more refused rows. Lime bars are the limits of the contract."
    # For people who do not see the figure.
    alt = "The batch is under its limit of 2 per cent, but the north is over its limit of 10 per cent."
    # Two pairs of bars.
    f = Figure("region", title, "Chart of results", how, alt, height=170)
    # Each result stands over its limit.
    f.bars(
        # Left edge of the labels.
        20,
        # Top of the first bar.
        14,
        # The full width of the figure.
        720,
        # Label, value, shown text and colour.
        [
            # This share passes the first limit.
            (f"Batch: {REFUSED} of {BATCH:,} rows", share, f"{share:.1f}%", "gold"),
            # The limit that the old version had.
            ("Limit for the batch", 2, "2.0%", "control"),
            # This share fails the second limit.
            (f"North: {REFUSED} of {NORTH} rows", north, f"{north:.1f}%", "risk"),
            # The limit that catches it.
            ("Limit for one region", 10, "10.0%", "control"),
        ],
        # Room for the longest label in both languages.
        label_width=230,
    )
    # The caller writes it.
    return f


# Failures are normal, so each one has a planned end.
def failures() -> Figure:
    """Draw four failures and the one way back."""
    # The finding as a sentence.
    title = "Four failures, one repair: run the load again"
    # How to read it.
    how = "Each red box is a failure that a test injects. Every path ends in the same two facts."
    # For people who do not see the figure.
    alt = "A crash, a refusal, a rival load and a repeated load all leave readers on a whole release."
    # Failures on the left, the shared end on the right.
    f = Figure("failures", title, "Failure and recovery", how, alt, height=400)
    # Tested at each of the thirteen writes.
    f.box("crash", 20, 6, 300, 76, "risk", "The job dies half way", "tested at each of the 13 writes", icon="warning")
    # The most common one.
    f.box("refused", 20, 108, 300, 76, "risk", "The audit refuses the batch", "its files stay, unused", icon="shield")
    # Two schedulers may start at the same time.
    f.box("rival", 20, 210, 300, 76, "risk", "Another load publishes first", "the storage refuses the second", icon="retry")
    # A lost answer.
    f.box("again", 20, 312, 300, 76, "risk", "The same batch comes twice", "only its partition is replaced", icon="layers")
    # The first fact.
    f.box("reader", 470, 88, 270, 90, "gold", "Readers", "keep the last whole release", icon="chart", focus=True)
    # The second fact.
    f.box("operator", 470, 236, 270, 90, "core", "Operator", "runs the load again; no repair by hand", icon="retry")
    # All failures meet in one line before the first box.
    for name in ("crash", "refused", "rival", "again"):
        # The same middle line joins them.
        f.arrow(name, "reader", out="right", into="left", via=400)
    # What comes after.
    f.arrow("reader", "operator", "then")
    # The caller writes it.
    return f


# A batch has a life, and only one of its states is visible.
def life() -> Figure:
    """Draw the states of a batch."""
    # The finding as a sentence.
    title = "Only one state of a batch is visible to readers"
    # How to read it.
    how = "Boxes are states, arrows are events. Gold is visible; everything else is hidden."
    # For people who do not see the figure.
    alt = "A batch goes from landed to written, then to refused or published; a refused batch is repaired and sent again."
    # The refused branch goes back to the start.
    f = Figure("life", title, "State", how, alt, height=430)
    # The file is there.
    f.box("landed", 60, 6, 220, 70, "source", "Landed", "a file in a folder", icon="file")
    # The versions exist.
    f.box("written", 60, 124, 220, 70, "data", "Written", "new versions, no reader", icon="database")
    # The verdict was yes.
    f.box("published", 60, 242, 220, 70, "gold", "Published", "the release points to it", icon="tick", focus=True)
    # The verdict was no.
    f.box("refused", 480, 124, 220, 70, "risk", "Refused", "waits for a repaired file", icon="warning")
    # A newer release exists.
    f.box("replaced", 60, 352, 220, 70, "external", "Replaced", "readable by its number", icon="clock")
    # The space is needed.
    f.box("deleted", 480, 352, 220, 70, "external", "Deleted", "after two newer releases", icon="layers")
    # The load begins.
    f.arrow("landed", "written", "load")
    # The gate opens.
    f.arrow("written", "published", "audit agrees")
    # The gate stays closed.
    f.arrow("written", "refused", "audit refuses", out="right", into="left", kind="risk")
    # The way back.
    f.arrow("refused", "landed", "repaired file", out="top", into="right")
    # Time goes on.
    f.arrow("published", "replaced", "next release", via=332)
    # Housekeeping removes what no release needs.
    f.arrow("replaced", "deleted", "clean", out="right", into="left")
    # The caller writes it.
    return f


# Analysts ask what they can join.
def model() -> Figure:
    """Draw the gold tables and their keys."""
    # The finding with its number.
    title = f"One fact with {ROWS['fct_sales']:,} sales answers every question"
    # How to read it.
    how = "The bold names are columns. Lines connect a key with its dimension. Sizes are from release 2."
    # For people who do not see the figure.
    alt = "The fact table of sales in the middle has keys to date, product, channel and region."
    # The fact sits in the middle.
    f = Figure("model", title, "Data model (star)", how, alt, height=450)
    # The calendar has no gaps.
    f.table("date", 10, 10, 215, "data", f"dim_date: {ROWS['dim_date']}", [("date_key", "20250701"), ("year_month", "2025-07")])
    # One row per product code.
    f.table("product", 535, 10, 215, "data", f"dim_product: {ROWS['dim_product']}", [("product_key", "hash"), ("brand", "text")])
    # The fact stands in the middle.
    f.table(
        # Name and place.
        *("fact", 260, 130, 240, "gold", f"fct_sales: {ROWS['fct_sales']:,}"),
        # Keys first, then the measure.
        [
            # The business key.
            ("sale_line_id", "unique"),
            # Four keys, one per dimension.
            *(("date_key", "calendar"), ("product_key", "hash"), ("channel_key", "hash"), ("region_key", "hash")),
            # The only measure of the fact.
            ("amount", "returns are negative"),
            # The way back to the file.
            ("batch_id", "source file"),
        ],
    )
    # The channels, with the unknown group.
    f.table("channel", 10, 350, 215, "data", f"dim_channel: {ROWS['dim_channel']}", [("channel_key", "hash"), ("channel_group", "or unknown")])
    # The fact stands in the middle.
    f.table("region", 535, 350, 215, "data", f"dim_region: {ROWS['dim_region']}", [("region_key", "hash"), ("region", "text")])
    # Each key leads to one row.
    f.arrow("fact", "date", out="left", into="bottom", out_at=0.2)
    # On the other side.
    f.arrow("fact", "product", out="right", into="bottom", out_at=0.2)
    # Under the fact.
    f.arrow("fact", "channel", out="left", into="top", out_at=0.8)
    # The last one.
    f.arrow("fact", "region", out="right", into="top", out_at=0.8)
    # The caller writes it.
    return f


# The sign that it is time to change belongs to a decision.
def volume() -> Figure:
    """Draw the load time at three sizes."""
    # Smallest, middle and largest.
    small, middle, large = TIMINGS["volume"]
    # The finding with its numbers.
    title = f"100 times the rows cost {large['load_s'] / small['load_s']:.0f} times the seconds"
    # The computer belongs to every timing.
    how = f"Seconds for one complete load, on this computer: {TIMINGS['computer']}."
    # For people who do not see the figure.
    alt = "Load time grows more slowly than the number of rows between twenty thousand and two million."
    # Three bars need little height.
    f = Figure("volume", title, "Chart of results", how, alt, height=130)
    # One bar per size, on one scale.
    f.bars(20, 14, 720, [(f"{r['rows']:,} rows", r["load_s"], f"{r['load_s']} s", "data") for r in (small, middle, large)])
    # The caller writes it.
    return f


# The choice of the engine is the most expensive one to change later.
def choose() -> Figure:
    """Draw the questions that lead to an engine."""
    # The finding as a sentence.
    title = "One computer is enough until a rebuild misses its window"
    # How to read it.
    how = "Start at the top. A blue box is a question; mint is what this project uses."
    # For people who do not see the figure.
    alt = "If a rebuild fits in its window keep DuckDB; if not, merge only changed batches; if it still does not fit, use Spark."
    # Two questions and three answers.
    f = Figure("choose", title, "Decision", how, alt, height=330)
    # The first question.
    f.box("fits", 40, 6, 300, 76, "data", "Does a full rebuild fit in its time window?", icon="clock")
    # The second question.
    f.box("merge", 40, 130, 300, 76, "data", "Does it fit when only changed batches are merged?", icon="clock")
    # The current choice.
    f.box("duck", 490, 6, 250, 76, "core", "Rebuild with DuckDB", "simple; this project", icon="tick", focus=True)
    # The next step.
    f.box("delta", 490, 130, 250, 76, "app", "Delta MERGE", "same files, more code", icon="layers")
    # The last step.
    f.box("spark", 40, 246, 300, 76, "external", "Spark on a cluster", "reads the same Delta tables", icon="cloud")
    # Most projects end here.
    f.arrow("fits", "duck", "yes", out="right", into="left")
    # The window is too short.
    f.arrow("fits", "merge", "no")
    # Fewer rows per run.
    f.arrow("merge", "delta", "yes", out="right", into="left")
    # One computer is not enough.
    f.arrow("merge", "spark", "no")
    # The caller writes it.
    return f


# The content of the page, in the order in which a reader asks.
def content() -> Page:
    """Return everything that the page shows, in English."""
    # Shorter names for the texts below.
    details, race = RESULTS["first"]["details"], TIMINGS["race"]
    # Address of a decision record on GitHub.
    records = f"{REPOSITORY}/blob/main/docs/adr"
    # One typed object; the template does the rest.
    return Page(
        # The name of the case.
        title="Beverage sales lakehouse",
        # Problem and answer.
        lead=(
            # What goes wrong.
            "A sales report is wrong most quietly when a load is half finished or when a check runs too late. "
            # What this project does.
            "Here every load is written out of sight, audited, and published in one step. "
            # The promise to the reader.
            "A reader sees the whole new release or the whole old one, and every row has one known destination."
        ),
        # The way to the code.
        repo=REPOSITORY,
        # The opening scene.
        hero="hero",
        # Headline numbers: value, meaning and source.
        numbers=[
            # The accounting comes first.
            (f"{TRUTH['first']['rows']:,}", "rows, each with exactly one destination", "docs/results.json"),
            # The proof of the pointer.
            ("13 of 13", "crash points leave readers on a whole release", "tests/test_publication.py"),
            # The race, on one computer.
            (f"{race['careful']['mixed']} of {race['careful']['reads']}", "reads through the release showed a mix of two loads", "docs/timings.json"),
            # The same race without the pointer.
            (f"{race['direct']['mixed']} of {race['direct']['reads']}", "reads of the newest files showed a mix", "docs/timings.json"),
        ],
        # Figures with the sentence that a reader should remember.
        figures=[
            # Who takes part in it.
            ("context", "People send files or read releases. Nobody reads a table while it is being written."),
            # What runs and what is stored.
            ("parts", "Twelve tables get a new version, and one more commit decides whether readers see them."),
            # When a reader sees the change.
            ("publish", "The refused load wrote all its files, and the report did not notice."),
            # Why the order of the steps matters.
            ("alarm", "The old version of this project worked like the left side: the check ran after the damage."),
            # Where the rows go.
            ("rows", "The count of the file is made outside the database, so an error inside it cannot hide."),
            # What an average hides.
            ("region", "One limit for the whole batch would have published a report without part of the north."),
            # What can go wrong.
            ("failures", "Each failure is injected by a test, and none needs a repair by hand."),
            # The life of a batch.
            ("life", "A refused batch stays outside every release until a repaired file arrives under the same name."),
            # What can be joined.
            ("model", "Channels without reference data stay visible under the group unknown."),
            # How long it takes.
            ("volume", "The full rebuild is the simplest design, and this measurement says how long it stays practical."),
            # When to change.
            ("choose", "The tables are in an open format, so the engine can change without moving the data."),
        ],
        # The files that carry the design, in reading order.
        code=[
            # The agreement comes first.
            "src/beverage_lakehouse/contracts/sales.yml",
            # The order of the steps.
            "src/beverage_lakehouse/pipeline.py",
            # The three destinations.
            "src/beverage_lakehouse/sql/silver.sql",
            # The gate decides, so it comes next.
            "src/beverage_lakehouse/sql/audit.sql",
            # The pointer closes the story.
            "src/beverage_lakehouse/release.py",
        ],
        # Tables of results.
        results=[
            # The evidence of release 1.
            ("Checks of the first release", ["Check", "Numbers"], [[name, text] for name, text in details.items()]),
            # The months that changed.
            (
                # What the table shows.
                "Months that changed in release 2, because of late sales and corrections",
                # Before and after stand side by side.
                ["Month", "Before", "After", "Difference"],
                # A special hyphen keeps year and month on one line; money gets separators.
                [[month.replace("-", "\u2011"), *(money(value) for value in values)] for month, *values in RESULTS["restated"]],
            ),
            # Seconds, with the computer in the caption.
            (
                # Without the computer a timing means nothing.
                f"Time of one load, on this computer: {TIMINGS['computer']}",
                # Units stand in the header.
                ["Rows", "Load (s)", "Read (s)", "Size (MB)"],
                # One row per size.
                [[f"{r['rows']:,}", *(str(r[key]) for key in ("load_s", "read_s", "megabytes"))] for r in TIMINGS["volume"]],
            ),
        ],
        # What a reader should not assume.
        limits=[
            # The most important one.
            "The release protects only readers who open it. Whoever opens the folder of a table sees data that no audit has approved.",
            # No cloud was used.
            "S3 and Azure Blob are emulated on this computer. Permissions, limits, latency and cost of a real cloud were not tested.",
            # The optional files.
            "The OpenTofu files were validated and never applied.",
            # The price of the simple design.
            "Silver and gold are rebuilt in memory on every load, so the history must fit on one computer.",
            # One line stops all.
            "A line with a missing or an extra comma stops the whole file. It is not sent to quarantine.",
            # History of products.
            "A product keeps only its latest description.",
        ],
        # Decisions with links to the records.
        decisions=[
            # Still valid since the first version.
            ("0001", "The contract drives the rules.", "A rule can change without a change in the code.", f"{records}/0001-contract-as-data.md"),
            # Also valid since the first version.
            ("0002", "Returns and unknown channels stay.", "Dropping them hides money.", f"{records}/0002-keep-returns-and-unknowns.md"),
            # The price of the simple design.
            ("0003", "Silver and gold are rebuilt from bronze.", "A repeated load changes nothing.", f"{records}/0003-rebuild-from-bronze.md"),
            # This record replaces number 0004.
            ("0005", "Write, audit, publish.", "A check after publication comes too late.", f"{records}/0005-write-audit-publish.md"),
            # The change of the engine.
            ("0006", "Delta Lake and DuckDB, without Java.", "The case must run anywhere in one command.", f"{records}/0006-delta-and-duckdb.md"),
            # The new accounting of the rows.
            ("0007", "Three stored destinations and independent counts.", "A subtraction always balances.", f"{records}/0007-three-destinations.md"),
            # The new limits of the gate.
            ("0008", "Quality is judged by batch and by region.", "Averages hide small groups.", f"{records}/0008-judge-batch-and-group.md"),
            # The wall against real accounts.
            ("0009", "Cloud storage is emulated on this computer.", "No account can be touched by accident.", f"{records}/0009-emulators-only.md"),
        ],
        # The question over the simulator.
        simulator_title="Break a batch and watch the report",
        # One picture from an article of the author.
        pictures=[
            # File, caption and address of the article.
            (
                # Stored in the repository, so the page needs no network.
                "img/dev/three-streams.jpeg",
                # What to look at.
                "One stream, one gate, three containers: from my article on looking at each group before trusting the total.",
                # Where it was published.
                "https://dev.to/sophie-pyxis/qualidade-de-dados-amostre-os-casos-que-o-numero-global-pode-esconder-3mpc",
            )
        ],
    )


# Figures and page of one language.
def build() -> dict[Path, str]:
    """Return the text of every figure and page in the current language."""
    # Hero first, then the reading order.
    draws = (hero, context, parts, publish, alarm, rows, region, failures, life, model, volume, choose)
    # Drawing also checks: a crossing stops the build, in both languages.
    files = {words.figures_folder() / f"{figure.name}.svg": figure.svg() for figure in (draw() for draw in draws)}
    # The page includes the figures from the disk, so they are written first.
    for file, text in files.items():
        # The folder of the second language may be new.
        file.parent.mkdir(parents=True, exist_ok=True)
        # The same line ends on every system.
        file.write_text(text, encoding="utf-8", newline="\n")
    # The page belongs to the same set of files.
    return files | {words.page_file(): render(content())}


# Writes the files; the result is committed, so GitHub can show it.
def main() -> None:
    """Write figures and page in both languages, and list what has no translation."""
    # English first, because it is the default.
    for code in words.LANGUAGES:
        # Everything inside the block uses this language.
        with words.language(code):
            # Figures were written already; the page is new here.
            for file, text in build().items():
                # The folder of the Portuguese page may be new.
                file.parent.mkdir(parents=True, exist_ok=True)
                # The same line ends on every system.
                file.write_text(text, encoding="utf-8", newline="\n")
    # An empty dictionary means that both languages are complete.
    print(json.dumps(dict.fromkeys(words.missing, ""), indent=2, ensure_ascii=False))


# Runs only as a script, never on import.
if __name__ == "__main__":
    # Hand over to the function above.
    main()
