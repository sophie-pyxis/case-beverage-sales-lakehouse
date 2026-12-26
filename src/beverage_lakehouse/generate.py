"""Write synthetic sales files with a known number of faults, so quality can be measured.

What it does: creates sales.csv and channels.csv for a first batch and for a following one.
Who calls it: `python -m beverage_lakehouse up`, the demo, the measurements and the tests.
What it returns: the count of each kind of fault, to compare with what the pipeline found.

    seed -> plain sales -> put faults on separate rows -> shuffle -> landing/<batch>/*.csv
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# The csv module writes quotes where a value needs them.
import csv

# A fixed seed gives the same file on every computer.
import random

# Dates are computed, so months have their real length.
from datetime import date, timedelta

# Paths work the same on all systems.
from pathlib import Path

# The first line must match the contract, so it is taken from there.
from .contract import load as load_contract

# Channel and group; the reference file is written from this list.
CHANNELS = [
    # Two channels for drinks taken home.
    *(("supermarket", "grocery"), ("convenience", "grocery")),
    # Two channels where people sit down.
    *(("restaurant", "on-premise"), ("bar", "on-premise")),
    # Three channels with fewer outlets, which give each region a third and a fourth group.
    *(("stadium", "leisure"), ("hotel", "leisure"), ("office", "workplace")),
]
# Code, brand, package and price factor; all names are invented.
PRODUCTS = [
    # The strongest brand, in two packages.
    *(("P100", "Aurora", "can-350ml", 1.00), ("P101", "Aurora", "bottle-600ml", 1.30)),
    # The second brand.
    *(("P200", "Brisa", "can-350ml", 0.80), ("P201", "Brisa", "bottle-2l", 1.10)),
    # The weakest brand, so question 3 has a clear answer.
    ("P300", "Cobalto", "can-350ml", 0.55),
]
# Relative size of each region; north is the smallest, so its problems are the easiest to miss.
REGIONS = {"north": 0.6, "northeast": 1.0, "midwest": 0.7, "southeast": 1.8, "south": 1.1}
# The header of the sales file.
HEADER = list(load_contract().columns)


# A row is a list of texts, exactly as in the file.
type Row = list[str]


# Both files of a batch are written together, as the source sends them.
def write_batch(landing: Path, sales: list[Row]) -> None:
    """Write sales.csv and channels.csv into a landing folder."""
    # The folder of the batch may not exist yet.
    landing.mkdir(parents=True, exist_ok=True)
    # Same steps for both files.
    for name, header, rows in (("sales", HEADER, sales), ("channels", ["channel", "channel_group"], CHANNELS)):
        # newline="" lets the csv module control the line ends on Windows.
        with (landing / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
            # Header and rows in one call.
            csv.writer(handle).writerows([header, *rows])


# One sale without faults; the order of the random calls must not change, or every total would.
def _sale(rng: random.Random, number: int, day: date, span: int) -> Row:
    """Return one plausible sale within `span` days from `day`."""
    # A product brings its brand, package and price level.
    code, brand, package, factor = rng.choice(PRODUCTS)
    # Large regions sell more often.
    region = rng.choices(list(REGIONS), list(REGIONS.values()))[0]
    # A log-normal amount: many small sales and a few large ones, as in real tills.
    amount = rng.lognormvariate(4, 0.6) * factor
    # Any day of the period.
    sold = day + timedelta(days=rng.randrange(span))
    # Any known channel.
    channel = rng.choice(CHANNELS)[0]
    # The order of the header; two decimals, as the contract asks.
    return [f"S{number:07d}", sold.isoformat(), code, brand, package, region, channel, f"{amount:.2f}"]


# The first batch holds half a year of sales.
def generate(landing: Path, rows: int = 20_000, seed: int = 42) -> dict[str, int]:
    """Write a batch with four kinds of fault and return how many of each it holds."""
    # A private generator, so other random calls cannot disturb the file.
    rng = random.Random(seed)
    # Plain sales first; faults are added after.
    sales = [_sale(rng, number, date(2025, 1, 1), 180) for number in range(rows)]
    # Half a per cent of each kind, and at least one.
    size = max(1, rows // 200)
    # Four separate groups of rows, so no row has two faults and each count is exact.
    picked = rng.sample(range(rows), size * 4)
    # The first group is returned goods.
    for i in picked[:size]:
        # A minus sign is not a fault: it lowers net sales.
        sales[i][7] = f"-{sales[i][7]}"
    # The second group uses a new channel.
    for i in picked[size : size * 2]:
        # Nobody has added this name to the reference file yet.
        sales[i][6] = "drone-delivery"
    # Half of the third group has an impossible day.
    for i in picked[size * 2 : size * 2 + size // 2]:
        # The shape is right and the value is wrong, which a simple pattern would miss.
        sales[i][1] = "2025-13-40"
    # The other half has no amount.
    for i in picked[size * 2 + size // 2 : size * 3]:
        # An empty amount must not become zero.
        sales[i][7] = ""
    # The fourth group is sent twice.
    sales.extend([list(sales[i]) for i in picked[size * 3 :]])
    # Copies must not sit next to each other, or a weak method would find them too.
    rng.shuffle(sales)
    # Both files of the batch.
    write_batch(landing, sales)
    # The truth that a test compares with the result.
    return {"rows": len(sales), "returns": size, "unknown_channel": size, "invalid": size, "duplicates": size}


# The next batch brings what breaks real pipelines: late rows, corrections and one bad region.
def generate_next(landing: Path, broken_in_north: int = 0, seed: int = 7) -> dict[str, int]:
    """Write 5,000 new sales, 300 of them late, plus 50 corrections of the first batch."""
    # Another seed, so the new sales are not a copy of the old ones.
    rng = random.Random(seed)
    # New sales of the last two days before the file.
    sales = [_sale(rng, 1_000_000 + number, date(2025, 7, 1), 2) for number in range(4_700)]
    # Late sales from April to June, months that were already reported.
    sales += [_sale(rng, 2_000_000 + number, date(2025, 4, 1), 91) for number in range(300)]
    # The amounts of a broken till system in one region only.
    north = [row for row in sales if row[5] == "north"][:broken_in_north]
    # Few rows in total, but many for that region.
    for row in north:
        # Empty, as when one field is renamed in one country office.
        row[7] = ""
    # The same identity as in the first batch, with a new amount.
    sales += [_sale(rng, number, date(2025, 5, 1), 28) for number in range(50)]
    # Both files of the batch.
    write_batch(landing, sales)
    # The truth that a test compares with the result.
    return {"rows": len(sales), "late": 300, "corrections": 50, "invalid": len(north)}
