"""Silver: typed, deduplicated sales. Rows that break the contract go to quarantine."""

from __future__ import annotations

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from .config import Lake


def latest_by_key(frame: DataFrame, key: str) -> DataFrame:
    """Keep one row per key: the newest batch wins, then a stable content hash."""
    business = [c for c in frame.columns if not c.startswith("_") and c != "batch_id"]
    content = F.sha2(F.to_json(F.struct(*business)), 256)
    order = Window.partitionBy(key).orderBy(F.col("batch_id").desc(), content)
    return frame.withColumn("_rank", F.row_number().over(order)).where("_rank = 1").drop("_rank")


def split_by_contract(raw: DataFrame, contract: dict) -> tuple[DataFrame, DataFrame]:
    """Return (valid, quarantine). Every rejected row carries all of its reasons."""
    columns = contract["columns"]
    typed = raw
    for name, spec in columns.items():
        value = F.expr(f"nullif(trim(`{name}`), '')")
        typed = typed.withColumn(f"_raw_{name}", value).withColumn(
            name, F.expr(f"try_cast(nullif(trim(`{name}`), '') as {spec['type']})")
        )
    checks = []
    for name, spec in columns.items():
        raw_value, value = F.col(f"_raw_{name}"), F.col(name)
        if spec["required"]:
            checks.append(F.when(raw_value.isNull(), F.lit(f"{name}: missing")))
        checks.append(
            F.when(raw_value.isNotNull() & value.isNull(), F.lit(f"{name}: not a {spec['type']}"))
        )
    checked = typed.withColumn("reasons", F.array_compact(F.array(*checks)))
    lineage = ["_source_file", "batch_id"]
    valid = checked.where(F.size("reasons") == 0).select(*columns, *lineage)
    rejected = checked.where(F.size("reasons") > 0).select(
        *[F.col(f"_raw_{name}").alias(name) for name in columns], "reasons", *lineage
    )
    return valid, rejected


def build(spark: SparkSession, lake: Lake, contract: dict) -> None:
    raw = spark.read.parquet(lake.table("bronze", "sales"))
    valid, rejected = split_by_contract(raw, contract)
    sales = latest_by_key(valid, contract["key"]).withColumn("is_return", F.col("amount") < 0)
    sales.write.mode("overwrite").parquet(lake.table("silver", "sales"))
    rejected.write.mode("overwrite").parquet(lake.table("silver", "sales_quarantine"))

    channels = spark.read.parquet(lake.table("bronze", "channels"))
    latest_by_key(channels, "channel").select("channel", "channel_group").write.mode(
        "overwrite"
    ).parquet(lake.table("silver", "channels"))
