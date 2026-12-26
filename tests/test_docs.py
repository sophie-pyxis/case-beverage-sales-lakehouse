"""Prove that the documentation says what the code does.

What it does: measures again, draws again, and compares with the committed files.
Who calls it: pytest, on every push.
What it returns: nothing; a failed assertion means that `make demo` or `make docs` was forgotten.

    demo.study()    == docs/results.json == README tables, in both languages
    build_docs      == docs/img/*.svg and the two pages
    simulator.js    == the real pipeline, moment by moment
"""

# The results are plain JSON.
import json

# Patterns find links and table rows.
import re

# which() tells whether Node is installed.
import shutil

# Node runs as a separate program.
import subprocess

# Paths work the same on all systems.
from pathlib import Path

# Any is the honest type of a parsed file.
from typing import Any

# pytest gives parameters and skips.
import pytest

# The builder of figures and page.
import build_docs

# The languages of the page.
import words

# The error of the gate.
from beverage_lakehouse.audit import AuditError

# The study and the two kinds of reader.
from beverage_lakehouse.demo import WatchedLake, careful, direct, study

# Writes a landing folder.
from beverage_lakehouse.generate import write_batch

# The code that the simulator imitates.
from beverage_lakehouse.pipeline import load

# The questions list tells which files a document must mention.
from beverage_lakehouse.store import Lake

# The building blocks of the tests.
from scenes import DAY1, DAY2, ingest, many

# Every path starts at the repository.
ROOT = Path(__file__).resolve().parents[1]
# The numbers that every computer must repeat.
RESULTS = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
# The numbers of one computer.
TIMINGS = json.loads((ROOT / "docs" / "timings.json").read_text(encoding="utf-8"))


# A number that nobody can repeat is only a claim.
def test_the_results_can_be_measured_again(tmp_path: Path) -> None:
    """A new run of the study gives the committed numbers."""
    # The way through JSON turns pairs into lists, as in the file.
    assert json.loads(json.dumps(study(tmp_path))) == RESULTS


# The README is read more often than the results file.
@pytest.mark.parametrize(("name", "swap"), [("README.md", ""), ("README.pt-BR.md", ",.")])
def test_the_readme_shows_the_measured_numbers(name: str, swap: str) -> None:
    """Every number of the results table comes from the measured files, in both languages."""
    # The table stands between two marks that a reader of the page does not see.
    table = (ROOT / name).read_text(encoding="utf-8").split("<!-- results -->")[1]
    # The second column of each row; the first two rows are the header and its line.
    shown = [line.split("|")[2].strip() for line in table.strip().splitlines()[2:]]
    # Shorter names for the lines below.
    first, second, alarm = RESULTS["first"], RESULTS["second"], RESULTS["broken"]["after_alarm"]
    # The faults that were put in on purpose.
    truth, race = RESULTS["truth"], TIMINGS["race"]
    # The size of the north, from the message of the audit.
    north = RESULTS["broken"]["refusal"].split(" of ")[1].split()[0]
    # Four numbers inside one sentence of the audit.
    counted = first["details"]["every row has exactly one destination"]
    # Mixed reads and all reads, for each kind of reader.
    mixed = [f"{race[kind]['mixed']} / {race[kind]['reads']}" for kind in ("careful", "direct")]
    # The three sizes of the measurement.
    small, middle, large = TIMINGS["volume"]
    # The same order as in the table.
    expected = [
        # The accounting of the first batch.
        "{} = {} + {} + {}".format(*re.findall(r"[\d,]+", counted)),
        # The total that three tables share.
        f"{float(first['totals']['fact']):,.2f}",
        # What the careful reader sees after the alarm.
        f"{float(alarm['careful']['fact']):,.2f}",
        # What the direct reader sees after the alarm.
        f"{float(alarm['direct']['fact']):,.2f}",
        # The broken batch as a whole and in the north.
        f"{truth['broken']['invalid']} / {truth['broken']['rows']:,}; {truth['broken']['invalid']} / {north}",
        # The total after the repair.
        f"{float(second['totals']['fact']):,.2f}",
        # Months that a report must correct; July is new and not corrected.
        str(sum(before != "0.00" for _, before, _, _ in RESULTS["restated"])),
        # Mixed reads with and without the release.
        "; ".join(mixed),
        # Seconds of the three sizes.
        f"{small['load_s']} s; {middle['load_s']} s; {large['load_s']} s",
    ]
    # Brazilian readers expect the two separators the other way round.
    table_of_signs = str.maketrans(",.", ".,") if swap else {}
    # Text and not numbers, because the reader sees text.
    assert shown == [value.translate(table_of_signs) for value in expected]


# A figure from last month may show a rule that no longer exists.
@pytest.mark.parametrize("code", words.LANGUAGES)
def test_figures_and_page_are_up_to_date(code: str) -> None:
    """Drawing again gives the committed files, and every text has a translation."""
    # The main folder of the site.
    folder = ROOT / "docs"
    # The committed files, read before the build writes the figures again.
    before = {file: file.read_text(encoding="utf-8") for file in [*folder.rglob("*.svg"), *folder.rglob("*.html")]}
    # Everything inside the block uses this language.
    with words.language(code):
        # Every figure and the page, compared as text.
        for file, text in build_docs.build().items():
            # The name helps to find the stale one.
            assert before[file] == text, file.name
    # A half-translated page would confuse more than an English one.
    assert words.missing == []


# A page that needs a server elsewhere stops working when that server does.
def test_the_page_loads_nothing_from_outside() -> None:
    """Links may leave the page; scripts, styles, pictures and fonts may not."""
    # Both pages and all figures.
    files = [file for kind in ("*.html", "*.svg") for file in (ROOT / "docs").rglob(kind)]
    # Ways in which a browser loads something.
    loading = re.compile(r"""(?:\ssrc=["']|<link[^>]*href=["']|url\(|@import\s+["'])https?:""")
    # One pattern for all of them.
    assert not [file.name for file in files if loading.search(file.read_text(encoding="utf-8"))]


# Two elements with one name make a script write into the wrong place.
def test_no_name_is_used_twice_on_the_page() -> None:
    """Every id of the page is unique, across template, figures and simulator."""
    # Both pages have the same structure, so one is enough.
    names = re.findall(r'\sid="([^"]+)"', (ROOT / "docs" / "index.html").read_text(encoding="utf-8"))
    # A set removes repeated names.
    assert len(names) == len(set(names))


# A broken link in a study guide ends the study.
def test_links_between_documents_work() -> None:
    """Every relative link leads to a file."""
    # Both versions of all documents.
    for document in [*ROOT.glob("README*.md"), *(ROOT / "docs").rglob("*.md")]:
        # The part in round brackets, without an anchor.
        for target in re.findall(r"\]\(([^)#]+)\)", document.read_text(encoding="utf-8")):
            # Addresses on the web are not checked here, because tests run without a network.
            if not target.startswith("http"):
                # The link starts at the folder of the document.
                assert (document.parent / target).exists(), f"{document}: {target}"


# A document that exists in one language only breaks the promise of the switch.
def test_every_document_exists_in_both_languages() -> None:
    """Each English document has a Portuguese one with the same name."""
    # The folder of the translations.
    second = ROOT / "docs" / "pt-BR"
    # All English documents.
    english = {file.relative_to(ROOT / "docs") for file in (ROOT / "docs").rglob("*.md") if second not in file.parents}
    # Same names below the other folder.
    assert english == {file.relative_to(second) for file in second.rglob("*.md")}


# Settings of the simulator; each case ends in a different way.
CASES = [
    # Everything is fine, and June changes.
    {"duplicates": 10, "missing": 5, "north": True, "returns": 5, "late": 8, "crash": False},
    # The north is over its limit, the batch is not.
    {"duplicates": 10, "missing": 12, "north": True, "returns": 5, "late": 8, "crash": False},
    # The same number of faults in the south passes.
    {"duplicates": 0, "missing": 12, "north": False, "returns": 0, "late": 0, "crash": False},
    # The whole batch is over its limit.
    {"duplicates": 50, "missing": 50, "north": False, "returns": 50, "late": 50, "crash": False},
    # Exactly on the limit of the group, which is still allowed.
    {"duplicates": 0, "missing": 10, "north": True, "returns": 0, "late": 0, "crash": False},
    # The job dies after the sales table.
    {"duplicates": 3, "missing": 2, "north": True, "returns": 1, "late": 4, "crash": True},
]


# The file that the simulator describes.
def _batch(case: dict[str, Any]) -> list[list[str]]:
    """Return the 1,000 new sales of the simulator with the chosen faults."""
    # The two regions of the simulator.
    north = many(100, 1_000, region="north", sale_date=DAY2)
    # Nine times as many.
    south = many(900, 2_000, sale_date=DAY2)
    # The region that loses its amounts.
    broken = north if case["north"] else south
    # From the end, so no row has two faults.
    for row in broken[len(broken) - case["missing"] :]:
        # An empty amount.
        row[7] = ""
    # From the beginning of the south.
    for row in south[: case["returns"]]:
        # Goods that came back.
        row[7] = "-10.00"
    # Copies of rows without another fault.
    copies = [list(row) for row in south[100 : 100 + case["duplicates"]]]
    # Sales of June that arrive in July.
    late = many(case["late"], 9_000, sale_date="2025-06-15")
    # One file with everything, as the source would send it.
    return [*north, *south, *copies, *late]


# The page repeats the rules in another language, so it needs a proof.
@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed; it is needed only for this test")
@pytest.mark.parametrize("case", CASES)
def test_the_simulator_equals_the_real_pipeline(lake: Lake, tmp_path: Path, case: dict[str, Any]) -> None:
    """Both readers see the same totals in the simulator and in a real load, at every moment."""
    # The file of the page itself, not a copy.
    source = (ROOT / "docs" / "site" / "simulator.js").read_text(encoding="utf-8")
    # Text goes in through the standard input, so no quoting is needed.
    program = f"{source}\nconsole.log(JSON.stringify(simulate({json.dumps(case)})))"
    # Node prints one line of JSON.
    ran = subprocess.run(["node", "-"], input=program, capture_output=True, encoding="utf-8", check=True)
    # What the page would show.
    page = json.loads(ran.stdout)
    # Yesterday's release: 100 sales of June.
    ingest(lake, DAY1, many(100, sale_date="2025-06-10"))
    # What both readers see before the load.
    moments = [(direct(lake), careful(lake))]

    # Called after each write of the real load.
    def look(name: str) -> None:
        """Note the moments that the simulator shows."""
        # Only these two writes change a report.
        if name in ("fct_sales", "agg_sales_month"):
            # Both readers at the same moment.
            moments.append((direct(lake), careful(lake)))
        # The crash comes right after the sales table.
        if case["crash"] and name == "fct_sales":
            # The kind of error that no code expects.
            raise OSError("the job died")

    # The file of today.
    write_batch(tmp_path / "today", _batch(case))
    # The load may publish, be refused or die.
    try:
        # The real pipeline, watched.
        load(WatchedLake(lake.root, after=look), DAY2, tmp_path / "today")
        # Reached only after the publication.
        published = True
    # Both ends leave the old release in place.
    except (AuditError, OSError):
        # No new release.
        published = False
    # After a crash the later moments show the same state as the moment of the crash.
    while len(moments) < 4:
        # What both readers see now.
        moments.append((direct(lake), careful(lake)))
    # The verdict is the same.
    assert page["published"] == published
    # Each of the four moments.
    for number, (folders, release) in enumerate(moments):
        # Each kind of reader.
        for kind, real in (("direct", folders), ("careful", release)):
            # Whole numbers in the page, cents in the lake.
            shown = {name: f"{page[kind][number][name]:.2f}" for name in ("fact", "summary")}
            # The message tells which moment differs.
            assert shown == real, f"{kind} reader at moment {number}"
