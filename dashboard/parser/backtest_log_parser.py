from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import polars as pl

from dashboard.parser.activity_parser import parse_activities_log
from dashboard.parser.lambda_log_parser import decode_lambda_log
from dashboard.types import BacktestRun


def _state_positions_rows(state: list[Any] | None, timestamp: int) -> list[dict[str, Any]]:
    if not state or len(state) < 7:
        return []
    positions = state[6]
    if not isinstance(positions, dict):
        return []
    rows: list[dict[str, Any]] = []
    for product, position in positions.items():
        try:
            rows.append({"timestamp": timestamp, "product": str(product), "position": int(position)})
        except (TypeError, ValueError):
            continue
    return rows


def _state_observation_rows(state: list[Any] | None, timestamp: int) -> list[dict[str, Any]]:
    if not state or len(state) < 8:
        return []
    observations = state[7]
    rows: list[dict[str, Any]] = []
    if not isinstance(observations, list) or len(observations) < 2:
        return rows

    plain = observations[0] if isinstance(observations[0], dict) else {}
    conv = observations[1] if isinstance(observations[1], dict) else {}

    for product, val in plain.items():
        rows.append(
            {
                "timestamp": timestamp,
                "product": str(product),
                "kind": "plain",
                "metric": "plain_value",
                "value": float(val),
            }
        )

    conv_keys = (
        "bidPrice",
        "askPrice",
        "transportFees",
        "exportTariff",
        "importTariff",
        "sugarPrice",
        "sunlightIndex",
    )
    for product, payload in conv.items():
        if not isinstance(payload, list):
            continue
        for key, value in zip(conv_keys, payload):
            rows.append(
                {
                    "timestamp": timestamp,
                    "product": str(product),
                    "kind": "conversion",
                    "metric": key,
                    "value": float(value),
                }
            )
    return rows


def _order_rows(orders: list[list[Any]], timestamp: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in orders:
        if not isinstance(item, list) or len(item) < 3:
            continue
        symbol, price, quantity = item[0], item[1], item[2]
        try:
            rows.append(
                {
                    "timestamp": timestamp,
                    "product": str(symbol),
                    "price": int(price),
                    "quantity": int(quantity),
                    "side": "buy" if int(quantity) > 0 else "sell",
                }
            )
        except (TypeError, ValueError):
            continue
    return rows


def _indicator_rows(trader_data_json: dict[str, Any], timestamp: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    metrics = trader_data_json.get("metrics")
    if not isinstance(metrics, dict):
        return rows
    for product, product_metrics in metrics.items():
        if not isinstance(product_metrics, dict):
            continue
        for key, val in product_metrics.items():
            if isinstance(val, (int, float)):
                rows.append(
                    {
                        "timestamp": timestamp,
                        "product": str(product),
                        "indicator": str(key),
                        "value": float(val),
                        "source": "trader_data",
                    }
                )
    return rows


def parse_backtest_log(path: Path) -> BacktestRun:
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    activities = parse_activities_log(raw["activitiesLog"])
    trades = pl.from_dicts(raw.get("tradeHistory", []))
    if trades.is_empty():
        trades = pl.DataFrame(
            schema={
                "timestamp": pl.Int64,
                "buyer": pl.String,
                "seller": pl.String,
                "symbol": pl.String,
                "currency": pl.String,
                "price": pl.Int64,
                "quantity": pl.Int64,
            }
        )

    logs = raw.get("logs", [])
    sandbox_rows: list[dict[str, Any]] = []
    order_rows: list[dict[str, Any]] = []
    position_rows: list[dict[str, Any]] = []
    observation_rows: list[dict[str, Any]] = []
    parsed_log_rows: list[dict[str, Any]] = []
    indicator_rows: list[dict[str, Any]] = []

    for log_row in logs:
        timestamp = int(log_row.get("timestamp", 0))
        lambda_text = str(log_row.get("lambdaLog", ""))
        sandbox_text = str(log_row.get("sandboxLog", ""))
        sandbox_rows.append(
            {
                "timestamp": timestamp,
                "lambda_log": lambda_text,
                "sandbox_log": sandbox_text,
            }
        )
        decoded = decode_lambda_log(timestamp=timestamp, raw_text=lambda_text)
        order_rows.extend(_order_rows(decoded.orders, timestamp))
        position_rows.extend(_state_positions_rows(decoded.state, timestamp))
        observation_rows.extend(_state_observation_rows(decoded.state, timestamp))
        parsed_log_rows.append(
            {
                "timestamp": timestamp,
                "trader_data": decoded.trader_data,
                "logger_text": decoded.logger_text,
                "raw_lambda_log": decoded.raw_text,
            }
        )
        if decoded.trader_data_json is not None:
            indicator_rows.extend(_indicator_rows(decoded.trader_data_json, timestamp))

    return BacktestRun(
        path=path,
        submission_id=str(raw.get("submissionId", "")),
        activities=activities,
        trades=trades,
        sandbox_logs=pl.from_dicts(sandbox_rows),
        order_events=pl.from_dicts(order_rows)
        if order_rows
        else pl.DataFrame(schema={"timestamp": pl.Int64, "product": pl.String, "price": pl.Int64, "quantity": pl.Int64, "side": pl.String}),
        positions=pl.from_dicts(position_rows)
        if position_rows
        else pl.DataFrame(schema={"timestamp": pl.Int64, "product": pl.String, "position": pl.Int64}),
        observations=pl.from_dicts(observation_rows)
        if observation_rows
        else pl.DataFrame(schema={"timestamp": pl.Int64, "product": pl.String, "kind": pl.String, "metric": pl.String, "value": pl.Float64}),
        indicator_points=pl.from_dicts(indicator_rows)
        if indicator_rows
        else pl.DataFrame(schema={"timestamp": pl.Int64, "product": pl.String, "indicator": pl.String, "value": pl.Float64, "source": pl.String}),
        parsed_algo_logs=pl.from_dicts(parsed_log_rows),
        metadata={
            "log_count": len(logs),
            "trade_count": int(trades.height),
            "activity_rows": int(activities.height),
        },
    )
