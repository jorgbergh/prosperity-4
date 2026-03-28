from __future__ import annotations

from io import StringIO

import polars as pl


def parse_activities_log(activities_log: str) -> pl.DataFrame:
    csv_buffer = StringIO(activities_log)
    df = pl.read_csv(
        csv_buffer,
        separator=";",
        null_values=[""],
        infer_schema_length=1000,
    )
    return df.with_columns(
        pl.col("day").cast(pl.Int64),
        pl.col("timestamp").cast(pl.Int64),
        pl.col("mid_price").cast(pl.Float64),
        pl.col("profit_and_loss").cast(pl.Float64),
    )
