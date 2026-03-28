from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass
class LambdaDecoded:
    timestamp: int
    raw_text: str
    state: list[Any] | None
    orders: list[list[Any]]
    conversions: int | None
    trader_data: str
    logger_text: str
    trader_data_json: dict[str, Any] | None


def decode_lambda_log(timestamp: int, raw_text: str) -> LambdaDecoded:
    raw_text = raw_text or ""
    state: list[Any] | None = None
    orders: list[list[Any]] = []
    conversions: int | None = None
    trader_data = ""
    logger_text = ""
    trader_data_json: dict[str, Any] | None = None

    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError:
        payload = None

    if isinstance(payload, list) and len(payload) >= 5:
        state = payload[0] if isinstance(payload[0], list) else None
        orders = payload[1] if isinstance(payload[1], list) else []
        conversions = payload[2] if isinstance(payload[2], int) else None
        trader_data = payload[3] if isinstance(payload[3], str) else ""
        logger_text = payload[4] if isinstance(payload[4], str) else ""

        try:
            parsed = json.loads(trader_data) if trader_data else None
            if isinstance(parsed, dict):
                trader_data_json = parsed
        except json.JSONDecodeError:
            trader_data_json = None

    return LambdaDecoded(
        timestamp=timestamp,
        raw_text=raw_text,
        state=state,
        orders=orders,
        conversions=conversions,
        trader_data=trader_data,
        logger_text=logger_text,
        trader_data_json=trader_data_json,
    )
