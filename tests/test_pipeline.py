"""Each test protects one design decision. The ADR it protects is named in the docstring."""

from __future__ import annotations

import csv
from decimal import Decimal

import pytest

from beverage_lakehouse import pipeline
from beverage_lakehouse.config import Lake, spark_session
from beverage_lakehouse.generate import HEADER, generate
from beverage_lakehouse.quality import QualityError

LINE = ["S1", "2025-01-01", "P1", "Aurora", "can", "south", "bar", "10.00"]


@pytest.fixture(scope="session")
def spark():
    session = spark_session("tests")
    yield session
    session.stop()


def land(lake: Lake, batch: str, sales: list[list[str]], header: list[str] = HEADER) -> None:
    folder = lake.landing(batch)
    folder.mkdir(parents=True)
    with (folder / "sales.csv").open("w", newline="") as handle:
        csv.writer(handle).writerows([header, *sales])
    (folder / "channels.csv").write_text("channel,channel_group\nbar,on-premise\n")


def line(**changes: str) -> list[str]:
    row = dict(zip(HEADER, LINE, strict=True)) | changes
    return [row[name] for name in HEADER]


def fact(spark, lake):
    return spark.read.parquet(lake.table("gold", "fct_sales"))


def test_injected_defects_are_all_accounted_for(spark, tmp_path):
    lake = Lake(tmp_path)
    expected = generate(lake.landing("b1"), rows=2_000)
    pipeline.run(spark, lake, "b1")
    silver = spark.read.parquet(lake.table("silver", "sales"))
    quarantine = spark.read.parquet(lake.table("silver", "sales_quarantine"))
    channels = spark.read.parquet(lake.table("gold", "dim_channel"))
    unknown = channels.where("channel_group = 'unknown'")
    assert quarantine.count() == expected["invalid"]
    assert silver.count() == expected["rows"] - expected["invalid"] - expected["duplicates"]
    assert silver.where("is_return").count() == expected["returns"]
    assert fact(spark, lake).join(unknown, "channel_key").count() == expected["unknown_channel"]


def test_returns_reduce_net_sales(spark, tmp_path):
    """ADR-0002."""
    lake = Lake(tmp_path)
    land(lake, "b1", [line(), line(sale_line_id="S2", amount="-4.00")])
    pipeline.run(spark, lake, "b1")
    assert fact(spark, lake).agg({"amount": "sum"}).first()[0] == Decimal("6.00")


def test_unknown_channel_keeps_its_sales(spark, tmp_path):
    """ADR-0002."""
    lake = Lake(tmp_path)
    land(lake, "b1", [line(channel="kiosk")])
    pipeline.run(spark, lake, "b1")
    row = pipeline.answer(spark, lake, "01_top_channel_groups_by_region").first()
    assert (row.channel_group, row.net_sales) == ("unknown", Decimal("10.00"))


def test_running_a_batch_twice_changes_nothing(spark, tmp_path):
    """ADR-0003."""
    lake = Lake(tmp_path)
    land(lake, "b1", [line(), line(sale_line_id="S2")])
    pipeline.run(spark, lake, "b1")
    before = sorted(fact(spark, lake).collect())
    pipeline.run(spark, lake, "b1")
    assert sorted(fact(spark, lake).collect()) == before


def test_a_later_batch_corrects_a_sale(spark, tmp_path):
    """ADR-0003."""
    lake = Lake(tmp_path)
    land(lake, "2025-01-01", [line(), line(sale_line_id="S2")])
    land(lake, "2025-01-02", [line(amount="7.50")])
    pipeline.run(spark, lake, "2025-01-01")
    pipeline.run(spark, lake, "2025-01-02")
    amounts = {r.sale_line_id: r.amount for r in fact(spark, lake).collect()}
    assert amounts == {"S1": Decimal("7.50"), "S2": Decimal("10.00")}


def test_too_many_bad_rows_block_the_release(spark, tmp_path):
    """ADR-0004."""
    lake = Lake(tmp_path)
    land(lake, "b1", [line(), line(sale_line_id="S2", amount="abc")])
    with pytest.raises(QualityError, match="quarantine"):
        pipeline.run(spark, lake, "b1")
    reasons = spark.read.parquet(lake.table("silver", "sales_quarantine")).first().reasons
    assert reasons == ["amount: not a decimal(18,2)"]


def test_changed_source_header_stops_the_load(spark, tmp_path):
    """ADR-0004."""
    lake = Lake(tmp_path)
    renamed = [*HEADER[:-1], "gross_amount"]
    land(lake, "b1", [line()], header=renamed)
    with pytest.raises(Exception, match="(?i)header"):
        pipeline.run(spark, lake, "b1")
