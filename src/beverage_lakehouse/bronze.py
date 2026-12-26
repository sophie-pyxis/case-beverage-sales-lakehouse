"""Bronze: the source as it arrived, all text, plus lineage columns."""

from __future__ import annotations

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType

from .config import Lake


def _read_csv(spark: SparkSession, path: str, columns: list[str]) -> DataFrame:
    # enforceSchema=false makes Spark fail when the header no longer matches the contract.
    schema = StructType([StructField(name, StringType()) for name in columns])
    return spark.read.csv(path, header=True, schema=schema, enforceSchema=False)


def ingest(spark: SparkSession, lake: Lake, batch_id: str, contract: dict) -> None:
    """Load one batch. Running the same batch again replaces only its own partition."""
    sources = {
        "sales": list(contract["columns"]),
        "channels": ["channel", "channel_group"],
    }
    for name, columns in sources.items():
        path = str(lake.landing(batch_id) / f"{name}.csv")
        (
            _read_csv(spark, path, columns)
            .withColumn("_source_file", F.lit(f"{batch_id}/{name}.csv"))
            .withColumn("_ingested_at", F.current_timestamp())
            .withColumn("batch_id", F.lit(batch_id))
            .write.mode("overwrite")
            .partitionBy("batch_id")
            .parquet(lake.table("bronze", name))
        )
