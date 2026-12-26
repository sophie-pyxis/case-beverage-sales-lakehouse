"""Synthetic source files, with known defects so that data quality can be tested."""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

CHANNELS = [
    ("supermarket", "grocery"),
    ("convenience", "grocery"),
    ("restaurant", "on-premise"),
    ("bar", "on-premise"),
    ("stadium", "leisure"),
    ("hotel", "leisure"),
    ("office", "workplace"),
]
PRODUCTS = [
    ("P100", "Aurora", "can-350ml", 1.00),
    ("P101", "Aurora", "bottle-600ml", 1.30),
    ("P200", "Brisa", "can-350ml", 0.80),
    ("P201", "Brisa", "bottle-2l", 1.10),
    ("P300", "Cobalto", "can-350ml", 0.55),
]
REGIONS = {"north": 0.6, "northeast": 1.0, "midwest": 0.7, "southeast": 1.8, "south": 1.1}
HEADER = [
    "sale_line_id",
    "sale_date",
    "product_code",
    "brand",
    "package",
    "region",
    "channel",
    "amount",
]


def _write(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def generate(landing: Path, rows: int = 20_000, seed: int = 42) -> dict[str, int]:
    """Write one batch and return how many defects of each kind it holds."""
    rng = random.Random(seed)
    regions, weights = zip(*REGIONS.items(), strict=True)
    first_day = date(2025, 1, 1)
    sales = []
    for index in range(rows):
        code, brand, package, factor = rng.choice(PRODUCTS)
        region = rng.choices(regions, weights)[0]
        amount = rng.lognormvariate(4, 0.6) * factor
        day = first_day + timedelta(days=rng.randrange(180))
        channel = rng.choice(CHANNELS)[0]
        sales.append(
            [f"S{index:07d}", day.isoformat(), code, brand, package, region, channel]
            + [f"{amount:.2f}"]
        )

    # Defects sit on separate rows, so each count is exact.
    size = max(1, rows // 200)
    picked = rng.sample(range(rows), size * 4)
    for i in picked[:size]:
        sales[i][7] = f"-{sales[i][7]}"  # return
    for i in picked[size : size * 2]:
        sales[i][6] = "drone-delivery"  # not in the reference data
    for i in picked[size * 2 : size * 2 + size // 2]:
        sales[i][1] = "2025-13-40"  # impossible date
    for i in picked[size * 2 + size // 2 : size * 3]:
        sales[i][7] = ""  # missing amount
    duplicates = [list(sales[i]) for i in picked[size * 3 :]]
    sales.extend(duplicates)
    rng.shuffle(sales)

    _write(landing / "sales.csv", HEADER, sales)
    _write(landing / "channels.csv", ["channel", "channel_group"], [list(c) for c in CHANNELS])
    return {
        "rows": len(sales),
        "returns": size,
        "unknown_channel": size,
        "invalid": size,
        "duplicates": size,
    }
