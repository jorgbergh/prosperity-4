from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import polars as pl


@dataclass(frozen=True)
class BacktestRun:
    path: Path
    submission_id: str
    activities: pl.DataFrame
    trades: pl.DataFrame
    sandbox_logs: pl.DataFrame
    order_events: pl.DataFrame
    positions: pl.DataFrame
    observations: pl.DataFrame
    indicator_points: pl.DataFrame
    parsed_algo_logs: pl.DataFrame
    metadata: dict[str, Any]


@dataclass(frozen=True)
class DashboardSelection:
    log_path: str
    product: str
    levels: tuple[int, ...]
    trade_groups: tuple[str, ...]
    min_trade_size: int
    max_trade_size: int
    overlay_keys: tuple[str, ...]
    normalization_key: str | None
    selected_timestamp: int | None
