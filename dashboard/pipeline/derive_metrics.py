from __future__ import annotations

from dataclasses import dataclass

import polars as pl

from dashboard.config import USEFUL_OVERLAY_INDICATORS
from dashboard.pipeline.trade_classifier import classify_trades
from dashboard.types import BacktestRun


@dataclass(frozen=True)
class ProductDataset:
    activities: pl.DataFrame
    book_levels: pl.DataFrame
    trades: pl.DataFrame
    positions: pl.DataFrame
    pnl: pl.DataFrame
    logs: pl.DataFrame
    overlays: pl.DataFrame


def list_products(run: BacktestRun) -> list[str]:
    return sorted(run.activities["product"].unique().to_list())


def _book_levels(activities: pl.DataFrame) -> pl.DataFrame:
    frames: list[pl.DataFrame] = []
    for side in ("bid", "ask"):
        for level in (1, 2, 3):
            price_col = f"{side}_price_{level}"
            volume_col = f"{side}_volume_{level}"
            if price_col not in activities.columns or volume_col not in activities.columns:
                continue
            frame = activities.select(
                "timestamp",
                "product",
                pl.lit(side).alias("side"),
                pl.lit(level).alias("level"),
                pl.col(price_col).cast(pl.Float64).alias("price"),
                pl.col(volume_col).cast(pl.Float64).alias("volume"),
            )
            frames.append(frame)
    if not frames:
        return pl.DataFrame(schema={"timestamp": pl.Int64, "product": pl.String, "side": pl.String, "level": pl.Int64, "price": pl.Float64, "volume": pl.Float64})
    return pl.concat(frames).drop_nulls("price")


def _positions_for_product(run: BacktestRun, product: str, timestamps: pl.Series) -> pl.DataFrame:
    if run.positions.is_empty():
        return pl.DataFrame({"timestamp": timestamps, "position": [0] * len(timestamps)})

    base = pl.DataFrame({"timestamp": timestamps})
    pos = (
        run.positions.filter(pl.col("product") == product)
        .sort("timestamp")
        .group_by("timestamp")
        .agg(pl.last("position").alias("position"))
    )
    return (
        base.join(pos, on="timestamp", how="left")
        .with_columns(pl.col("position").fill_null(strategy="forward").fill_null(0))
    )


def _overlay_series(run: BacktestRun, product: str, activities: pl.DataFrame) -> pl.DataFrame:
    b1p = pl.col("bid_price_1").cast(pl.Float64)
    b2p = pl.col("bid_price_2").cast(pl.Float64)
    b3p = pl.col("bid_price_3").cast(pl.Float64)
    b1v = pl.col("bid_volume_1").cast(pl.Float64).fill_null(-1.0)
    b2v = pl.col("bid_volume_2").cast(pl.Float64).fill_null(-1.0)
    b3v = pl.col("bid_volume_3").cast(pl.Float64).fill_null(-1.0)

    a1p = pl.col("ask_price_1").cast(pl.Float64)
    a2p = pl.col("ask_price_2").cast(pl.Float64)
    a3p = pl.col("ask_price_3").cast(pl.Float64)
    a1v = pl.col("ask_volume_1").cast(pl.Float64).fill_null(-1.0)
    a2v = pl.col("ask_volume_2").cast(pl.Float64).fill_null(-1.0)
    a3v = pl.col("ask_volume_3").cast(pl.Float64).fill_null(-1.0)

    derived = (
        activities.select("timestamp", "product", pl.col("mid_price").alias("value"))
        .with_columns(pl.lit("mid_price").alias("indicator"), pl.lit("derived").alias("source"))
        .select("timestamp", "product", "indicator", "value", "source")
    )

    best_bid = (
        activities.select("timestamp", "product", pl.col("bid_price_1").cast(pl.Float64).alias("value"))
        .with_columns(pl.lit("best_bid").alias("indicator"), pl.lit("derived").alias("source"))
        .select("timestamp", "product", "indicator", "value", "source")
    )
    best_ask = (
        activities.select("timestamp", "product", pl.col("ask_price_1").cast(pl.Float64).alias("value"))
        .with_columns(pl.lit("best_ask").alias("indicator"), pl.lit("derived").alias("source"))
        .select("timestamp", "product", "indicator", "value", "source")
    )

    wall_bid = (
        activities.select(
            "timestamp",
            "product",
            pl.when((b1v >= b2v) & (b1v >= b3v))
            .then(b1p)
            .when((b2v >= b1v) & (b2v >= b3v))
            .then(b2p)
            .otherwise(b3p)
            .alias("value"),
        )
        .with_columns(pl.lit("wall_bid").alias("indicator"), pl.lit("derived").alias("source"))
        .select("timestamp", "product", "indicator", "value", "source")
    )

    wall_ask = (
        activities.select(
            "timestamp",
            "product",
            pl.when((a1v >= a2v) & (a1v >= a3v))
            .then(a1p)
            .when((a2v >= a1v) & (a2v >= a3v))
            .then(a2p)
            .otherwise(a3p)
            .alias("value"),
        )
        .with_columns(pl.lit("wall_ask").alias("indicator"), pl.lit("derived").alias("source"))
        .select("timestamp", "product", "indicator", "value", "source")
    )

    wall_mid = (
        wall_bid.select("timestamp", "product", pl.col("value").alias("wall_bid"))
        .join(
            wall_ask.select("timestamp", "product", pl.col("value").alias("wall_ask")),
            on=["timestamp", "product"],
            how="inner",
        )
        .with_columns(((pl.col("wall_bid") + pl.col("wall_ask")) / 2.0).alias("value"))
        .with_columns(pl.lit("wall_mid").alias("indicator"), pl.lit("derived").alias("source"))
        .select("timestamp", "product", "indicator", "value", "source")
    )

    user_points = (
        run.indicator_points.filter((pl.col("product") == product) & (pl.col("indicator") != "fair_value"))
        .select("timestamp", "product", "indicator", "value", "source")
    )
    overlays = pl.concat([derived, best_bid, best_ask, wall_bid, wall_ask, wall_mid, user_points], how="vertical_relaxed")
    return (
        overlays.drop_nulls("value")
        .filter(pl.col("indicator").is_in(list(USEFUL_OVERLAY_INDICATORS)))
        .sort(["indicator", "timestamp"])
    )


def build_product_dataset(run: BacktestRun, product: str) -> ProductDataset:
    activities = run.activities.filter(pl.col("product") == product).sort("timestamp")
    trades = classify_trades(run.trades).filter(pl.col("symbol") == product).sort("timestamp")
    timestamps = activities["timestamp"]
    positions = _positions_for_product(run, product, timestamps)
    pnl = activities.select("timestamp", pl.col("profit_and_loss").alias("pnl"))
    logs = run.parsed_algo_logs.sort("timestamp")
    overlays = _overlay_series(run, product, activities)
    return ProductDataset(
        activities=activities,
        book_levels=_book_levels(activities),
        trades=trades,
        positions=positions,
        pnl=pnl,
        logs=logs,
        overlays=overlays,
    )
