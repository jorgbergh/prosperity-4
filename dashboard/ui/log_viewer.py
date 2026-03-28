from __future__ import annotations

import json

import polars as pl
from dash import html


def build_log_panel(log_rows: pl.DataFrame, timestamp: int | None) -> html.Div:
    if log_rows.is_empty():
        return html.Div("No algorithm logs available.")

    if timestamp is None:
        row = log_rows.tail(1)
    else:
        row = log_rows.filter(pl.col("timestamp") == timestamp)
        if row.is_empty():
            row = log_rows.filter(pl.col("timestamp") <= timestamp).tail(1)

    if row.is_empty():
        return html.Div("No log entry found for selected timestamp.")

    entry = row.to_dicts()[0]
    trader_data = entry.get("trader_data") or ""
    logger_text = entry.get("logger_text") or ""
    raw = entry.get("raw_lambda_log") or ""
    formatted = {
        "timestamp": entry.get("timestamp"),
        "trader_data": trader_data,
        "logger_text": logger_text,
        "raw_preview": raw[:1200],
    }
    return html.Pre(json.dumps(formatted, indent=2), style={"whiteSpace": "pre-wrap", "fontSize": "12px"})
