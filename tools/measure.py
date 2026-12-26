"""Measure time at three sizes, and count what two readers see while loads are running.

What it does: loads 20 thousand, 200 thousand and 2 million sales, and races readers against loads.
Who calls it: `python tasks.py measure`, by hand; the numbers depend on the computer.
What it returns: nothing; it writes var/timings.json, or docs/timings.json with `--save`.

    sizes -> generate -> load -> read -> seconds        loads + two readers -> mixed reads counted
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The results are a plain text file that Git can compare.
import json

# The name of the system belongs to every timing.
import platform

# sys tells whether the numbers are meant for the documents.
import sys

# The race needs two readers beside the loads.
import threading

# A clock that never jumps back.
import time

# Paths work the same on all systems.
from pathlib import Path

# Large files must not stay on the disk of the reader.
from tempfile import TemporaryDirectory

# Any is the honest type of a mixed record.
from typing import Any

# The code under measurement.
from beverage_lakehouse import generate, pipeline, reader

# The two kinds of reader, defined once in the demo.
from beverage_lakehouse.demo import careful, direct

# A lake in a temporary folder.
from beverage_lakehouse.store import Lake

# The repository is the folder above tools/.
ROOT = Path(__file__).resolve().parents[1]
# The numbers of the documents; only `--save` changes them, because README and page must follow.
SAVED = ROOT / "docs" / "timings.json"
# Everybody else gets a file that Git ignores.
SCRATCH = ROOT / "var" / "timings.json"
# The normal size, ten times as much, and a hundred times as much.
SIZES = (20_000, 200_000, 2_000_000)


# One function, so every step is timed in the same way.
def timed(work: Any) -> tuple[float, Any]:
    """Run a function and return its seconds and its result."""
    # Before.
    # perf_counter ignores changes of the system clock.
    start = time.perf_counter()
    # The work itself.
    result = work()
    # Two decimals; more would pretend a precision that is not there.
    return round(time.perf_counter() - start, 2), result


# The question is whether ten times the rows cost ten times the seconds.
def volume(folder: Path) -> list[dict[str, Any]]:
    """Load one batch of each size and time the load and a complete read."""
    # One record per size.
    found = []
    # From small to large.
    for size in SIZES:
        # Every size gets its own lake.
        lake, landing = Lake(str(folder / f"lake{size}")), folder / f"landing{size}"
        # Making the file is not part of the load.
        truth = generate.generate(landing, rows=size)
        # The default values pin the current lake and folder.
        seconds, _ = timed(lambda lake=lake, landing=landing: pipeline.load(lake, "2025-07-01", landing))
        # All six gold tables, as a report that needs everything.
        reading, _ = timed(lambda lake=lake: reader.open_release(lake).close())
        # Bytes of all files of the lake.
        size_on_disk = sum(path.stat().st_size for path in Path(lake.root).rglob("*") if path.is_file())
        # Rows of the file, not of the setting.
        found.append(
            # Megabytes are enough to compare.
            {"rows": truth["rows"], "load_s": seconds, "read_s": reading, "megabytes": round(size_on_disk / 1e6, 1)}
        )
        # Somebody is waiting.
        print(found[-1], flush=True)
    # For the results file.
    return found


# The demo looks between two writes; here the readers look whenever they want.
def race(folder: Path, loads: int = 10) -> dict[str, dict[str, int]]:
    """Count reads whose two tables disagree, for both kinds of reader."""
    # Two batches give the loads something to change.
    lake, batches = Lake(str(folder / "race")), ("2025-07-01", "2025-07-02")
    # The first batch.
    generate.generate(folder / batches[0])
    # The second one adds and corrects sales.
    generate.generate_next(folder / batches[1])
    # Both readers need a first release.
    pipeline.load(lake, batches[0], folder / batches[0])
    # Reads and mixed reads per reader.
    counts = {"direct": {"reads": 0, "mixed": 0}, "careful": {"reads": 0, "mixed": 0}}
    # Ends both loops.
    finished = threading.Event()

    # The same loop for both readers.
    def watch(name: str, look: Any) -> None:
        """Read until the loads are done, and count the disagreements."""
        # Until the last load.
        while not finished.is_set():
            # Fact and summary at this moment.
            seen = look(lake)
            # Every read counts.
            counts[name]["reads"] += 1
            # Two totals for one question are a wrong report.
            counts[name]["mixed"] += seen["fact"] != seen["summary"]

    # Two readers side by side.
    threads = [threading.Thread(target=watch, args=pair) for pair in (("direct", direct), ("careful", careful))]
    # Start both before the first load.
    for thread in threads:
        # Reads begin at once.
        thread.start()
    # A fresh lake state for every load: first without, then with the second batch.
    for number in range(loads):
        # A new batch name each time, so every load changes the totals.
        pipeline.load(lake, f"2025-08-{number + 1:02d}", folder / batches[1])
        # Going back to a smaller total also changes both tables.
        pipeline.load(lake, f"2025-08-{number + 1:02d}", folder / batches[0])
    # No more loads.
    finished.set()
    # Let both finish their last read.
    for thread in threads:
        # They end by themselves.
        thread.join()
    # For the results file.
    return counts


# By hand only: a shared computer in the CI would give meaningless seconds.
def main() -> None:
    """Measure and write the file."""
    # Everything is deleted afterwards.
    with TemporaryDirectory(ignore_cleanup_errors=True) as name:
        # Used by both measurements.
        folder = Path(name)
        # The computer is part of the result.
        result = {
            # System and processor, without the name of the machine or of the user.
            "computer": f"{platform.system()} {platform.machine()}, Python {platform.python_version()}",
            # One record per size.
            "volume": volume(folder),
            # Two counters per reader.
            "race": race(folder),
        }
    # A normal run must not make the documents wrong.
    target = SAVED if "--save" in sys.argv else SCRATCH
    # The folder var may not exist yet.
    target.parent.mkdir(exist_ok=True)
    # The same form as results.json.
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    # The person who ran it wants to see the numbers.
    print(target.read_text(encoding="utf-8"))


# Runs only as a program, never on import.
if __name__ == "__main__":
    # About a minute.
    main()
