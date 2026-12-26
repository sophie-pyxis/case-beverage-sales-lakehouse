"""Gold: star schema and one monthly summary."""

from __future__ import annotations

from pyspark.sql import Column, DataFrame, SparkSession
from pyspark.sql import functions as F

from .config import Lake

UNKNOWN = "unknown"


def key(*columns: str) -> Column:
    """Deterministic surrogate key: the same business key gives the same value on every run."""
    return F.sha2(F.to_json(F.array(*[F.col(c) for c in columns])), 256)


def dim_date(sales: DataFrame) -> DataFrame:
    limits = sales.select(F.min("sale_date").alias("a"), F.max("sale_date").alias("b"))
    days = limits.select(F.explode(F.sequence("a", "b")).alias("sale_date"))
    return days.select(
        F.date_format("sale_date", "yyyyMMdd").cast("int").alias("date_key"),
        "sale_date",
        F.year("sale_date").alias("year"),
        F.month("sale_date").alias("month"),
        F.date_format("sale_date", "yyyy-MM").alias("year_month"),
    )


def dim_product(sales: DataFrame) -> DataFrame:
    latest = F.max_by(F.struct("brand", "package"), F.struct("batch_id", "sale_date", "brand"))
    grouped = sales.groupBy("product_code").agg(latest.alias("p"))
    return grouped.select(
        key("product_code").alias("product_key"), "product_code", "p.brand", "p.package"
    )


def dim_channel(sales: DataFrame, channels: DataFrame) -> DataFrame:
    """Every channel seen in sales is here. The ones without reference data get 'unknown'."""
    seen = sales.select("channel").union(channels.select("channel")).distinct()
    joined = seen.join(channels, "channel", "left")
    return joined.select(
        key("channel").alias("channel_key"),
        "channel",
        F.coalesce("channel_group", F.lit(UNKNOWN)).alias("channel_group"),
    )


def dim_region(sales: DataFrame) -> DataFrame:
    return sales.select("region").distinct().select(key("region").alias("region_key"), "region")


def fct_sales(sales: DataFrame) -> DataFrame:
    return sales.select(
        "sale_line_id",
        F.date_format("sale_date", "yyyyMMdd").cast("int").alias("date_key"),
        key("product_code").alias("product_key"),
        key("channel").alias("channel_key"),
        key("region").alias("region_key"),
        "amount",
        "is_return",
        "batch_id",
    )


def agg_sales_month(tables: dict[str, DataFrame]) -> DataFrame:
    return (
        tables["fct_sales"]
        .join(tables["dim_date"], "date_key")
        .join(tables["dim_product"], "product_key")
        .join(tables["dim_channel"], "channel_key")
        .join(tables["dim_region"], "region_key")
        .groupBy("year_month", "region", "channel_group", "brand")
        .agg(F.sum("amount").alias("net_sales"), F.count("*").alias("sale_lines"))
    )


def build(spark: SparkSession, lake: Lake) -> None:
    sales = spark.read.parquet(lake.table("silver", "sales"))
    channels = spark.read.parquet(lake.table("silver", "channels"))
    tables = {
        "dim_date": dim_date(sales),
        "dim_product": dim_product(sales),
        "dim_channel": dim_channel(sales, channels),
        "dim_region": dim_region(sales),
        "fct_sales": fct_sales(sales),
    }
    tables["agg_sales_month"] = agg_sales_month(tables)
    for name, frame in tables.items():
        frame.write.mode("overwrite").parquet(lake.table("gold", name))
