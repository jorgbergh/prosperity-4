from __future__ import annotations

import polars as pl


def classify_trades(trades: pl.DataFrame) -> pl.DataFrame:
    if trades.is_empty():
        return trades.with_columns(
            pl.lit("market").alias("trade_group"),
            pl.lit(False).alias("is_own_trade"),
        )

    own_expr = (pl.col("buyer") == "SUBMISSION") | (pl.col("seller") == "SUBMISSION")

    return trades.with_columns(
        own_expr.alias("is_own_trade"),
        pl.when(own_expr)
        .then(pl.lit("own"))
        .otherwise(pl.lit("market"))
        .alias("trade_group"),
        pl.col("quantity").abs().alias("abs_quantity"),
    )
