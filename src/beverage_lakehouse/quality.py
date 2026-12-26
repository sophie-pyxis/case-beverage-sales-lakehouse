"""Release gate: the run fails when layers do not reconcile."""

from __future__ import annotations

from dataclasses import dataclass

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from .config import Lake

DIMENSIONS = {
    "dim_date": "date_key",
    "dim_product": "product_key",
    "dim_channel": "channel_key",
    "dim_region": "region_key",
}


class QualityError(RuntimeError):
    """Raised when a release check fails."""


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str


def _total(frame: DataFrame, column: str) -> object:
    return frame.agg(F.sum(column)).first()[0]


def run_checks(spark: SparkSession, lake: Lake, contract: dict) -> list[Check]:
    def read(layer: str, name: str) -> DataFrame:
        return spark.read.parquet(lake.table(layer, name))

    bronze, silver = read("bronze", "sales"), read("silver", "sales")
    quarantine = read("silver", "sales_quarantine")
    fact, summary = read("gold", "fct_sales"), read("gold", "agg_sales_month")
    business_key = contract["key"]

    raw_rows, bad_rows, rows = bronze.count(), quarantine.count(), silver.count()
    replaced = raw_rows - bad_rows - rows
    raw_keys = bronze.select(F.trim(business_key).alias("k")).distinct()
    known = silver.select(F.col(business_key).alias("k")).union(
        quarantine.select(F.col(business_key).alias("k"))
    )
    lost = raw_keys.where("k is not null and k <> ''").join(known, "k", "left_anti").count()
    ratio = bad_rows / raw_rows if raw_rows else 0.0
    limit = contract["thresholds"]["max_quarantine_ratio"]
    silver_total, fact_total = _total(silver, "amount"), _total(fact, "amount")
    summary_total = _total(summary, "net_sales")

    checks = [
        Check(
            "no sale line is lost",
            lost == 0,
            f"{raw_rows} in = {rows} valid + {bad_rows} quarantined + {replaced} duplicates",
        ),
        Check(
            "sale key is unique",
            fact.select(business_key).distinct().count() == fact.count(),
            f"{fact.count()} rows",
        ),
        Check(
            "amounts reconcile",
            silver_total == fact_total == summary_total,
            f"silver {silver_total}, fact {fact_total}, summary {summary_total}",
        ),
        Check("quarantine is under the limit", ratio <= limit, f"{ratio:.2%} of {limit:.0%}"),
    ]
    for dimension, column in DIMENSIONS.items():
        frame = read("gold", dimension)
        orphans = fact.join(frame, column, "left_anti").count()
        repeated = frame.count() - frame.select(column).distinct().count()
        checks.append(
            Check(
                f"{dimension} is complete and unique",
                orphans == 0 and repeated == 0,
                f"{orphans} orphans, {repeated} repeated keys",
            )
        )
    return checks


def enforce(checks: list[Check]) -> None:
    failed = [f"{c.name} ({c.detail})" for c in checks if not c.passed]
    if failed:
        raise QualityError("Release blocked: " + "; ".join(failed))
