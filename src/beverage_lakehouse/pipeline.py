"""Run the lakehouse end to end: landing -> bronze -> silver -> gold -> checks."""

from __future__ import annotations

import argparse
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession

from . import bronze, gold, quality, silver
from .config import REPO_ROOT, Lake, load_contract, spark_session
from .generate import generate

GOLD_TABLES = [*quality.DIMENSIONS, "fct_sales", "agg_sales_month"]


def run(spark: SparkSession, lake: Lake, batch_id: str) -> list[quality.Check]:
    contract = load_contract()
    bronze.ingest(spark, lake, batch_id, contract)
    silver.build(spark, lake, contract)
    gold.build(spark, lake)
    checks = quality.run_checks(spark, lake, contract)
    quality.enforce(checks)
    return checks


def answer(spark: SparkSession, lake: Lake, name: str) -> DataFrame:
    """Run one business question from the sql/ folder against the gold layer."""
    for table in GOLD_TABLES:
        spark.read.parquet(lake.table("gold", table)).createOrReplaceTempView(table)
    return spark.sql((REPO_ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("lake"))
    parser.add_argument("--batch-id", default="2025-07-01")
    parser.add_argument("--generate", action="store_true", help="write a synthetic batch first")
    args = parser.parse_args()

    lake = Lake(args.root.resolve())
    if args.generate:
        print("Synthetic batch:", generate(lake.landing(args.batch_id)))
    spark = spark_session()
    spark.sparkContext.setLogLevel("ERROR")
    for check in run(spark, lake, args.batch_id):
        print(f"[ok] {check.name}: {check.detail}")
    for path in sorted((REPO_ROOT / "sql").glob("*.sql")):
        print(f"\n{path.stem}")
        answer(spark, lake, path.stem).show(15, truncate=False)
    spark.stop()


if __name__ == "__main__":
    main()
