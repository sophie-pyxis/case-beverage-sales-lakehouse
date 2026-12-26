"""Paths, contract and Spark session."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml
from pyspark.sql import SparkSession

REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Lake:
    """Folder layout of the lake. One property per layer keeps paths out of the logic."""

    root: Path

    def landing(self, batch_id: str) -> Path:
        return self.root / "landing" / batch_id

    def table(self, layer: str, name: str) -> str:
        return str(self.root / layer / name)


def load_contract(path: Path = REPO_ROOT / "contracts" / "sales.yml") -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def spark_session(app_name: str = "beverage-lakehouse") -> SparkSession:
    return (
        SparkSession.builder.appName(app_name)
        .master("local[2]")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.sql.sources.partitionOverwriteMode", "dynamic")
        .config("spark.sql.sources.partitionColumnTypeInference.enabled", "false")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
