from __future__ import annotations

from typing import Callable

import polars as pl
from dash import Input, Output, State, callback, ctx

from dashboard.config import MAX_POINTS_FULL_RENDER
from dashboard.pipeline.derive_metrics import build_product_dataset, list_products
from dashboard.types import BacktestRun
from dashboard.ui.charts_main import build_main_figure
from dashboard.ui.charts_panels import build_pnl_figure, build_position_figure
from dashboard.ui.log_viewer import build_log_panel


def _with_normalization(
    book_levels: pl.DataFrame,
    trades: pl.DataFrame,
    overlays: pl.DataFrame,
    key: str | None,
) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    if not key or key == "none":
        return book_levels, trades, overlays

    baseline = overlays.filter(pl.col("indicator") == key).select("timestamp", pl.col("value").alias("baseline"))
    if baseline.is_empty():
        return book_levels, trades, overlays

    book_norm = (
        book_levels.join(baseline, on="timestamp", how="left")
        .with_columns((pl.col("price") - pl.col("baseline")).alias("price"))
        .drop("baseline")
    )
    trades_norm = (
        trades.join(baseline, on="timestamp", how="left")
        .with_columns((pl.col("price") - pl.col("baseline")).alias("price"))
        .drop("baseline")
    )
    overlays_norm = (
        overlays.join(baseline, on="timestamp", how="left")
        .with_columns((pl.col("value") - pl.col("baseline")).alias("value"))
        .drop("baseline")
    )
    return book_norm, trades_norm, overlays_norm


def register_callbacks(load_run: Callable[[str], BacktestRun]) -> None:
    @callback(
        Output("product", "options"),
        Output("product", "value"),
        Output("overlay-keys", "options"),
        Output("timestamp-slider", "min"),
        Output("timestamp-slider", "max"),
        Output("timestamp-slider", "value"),
        Input("log-file", "value"),
        State("product", "value"),
    )
    def update_controls_for_log(log_file: str, current_product: str):
        run = load_run(log_file)
        products = list_products(run)
        product_value = current_product if current_product in products else products[0]
        data = build_product_dataset(run, product_value)
        overlays = sorted(data.overlays["indicator"].unique().to_list()) if data.overlays.height else []
        t_min = int(data.activities["timestamp"].min()) if data.activities.height else 0
        t_max = int(data.activities["timestamp"].max()) if data.activities.height else 0
        return (
            [{"label": p, "value": p} for p in products],
            product_value,
            [{"label": o, "value": o} for o in overlays],
            t_min,
            t_max,
            t_min,
        )

    @callback(
        Output("selected-timestamp-store", "data"),
        Input("main-chart", "hoverData"),
        Input("timestamp-slider", "value"),
        State("selected-timestamp-store", "data"),
    )
    def sync_timestamp(hover_data, slider_value, current_value):
        trigger = ctx.triggered_id
        if trigger == "main-chart" and hover_data and hover_data.get("points"):
            point_x = hover_data["points"][0].get("x")
            if point_x is not None:
                return int(point_x)
        if trigger == "timestamp-slider":
            return int(slider_value) if slider_value is not None else current_value
        return current_value

    @callback(
        Output("x-range-store", "data"),
        Input("main-chart", "relayoutData"),
        State("x-range-store", "data"),
    )
    def sync_zoom_range(relayout_data, current_range):
        if not relayout_data:
            return current_range
        if "xaxis.autorange" in relayout_data:
            return None

        start = relayout_data.get("xaxis.range[0]")
        end = relayout_data.get("xaxis.range[1]")
        if start is None or end is None:
            rng = relayout_data.get("xaxis.range")
            if isinstance(rng, list) and len(rng) == 2:
                start, end = rng[0], rng[1]
        if start is None or end is None:
            return current_range
        return {"start": int(float(start)), "end": int(float(end))}

    @callback(
        Output("timestamp-slider", "value"),
        Input("selected-timestamp-store", "data"),
        State("timestamp-slider", "value"),
        State("timestamp-slider", "min"),
        State("timestamp-slider", "max"),
    )
    def sync_slider(store_value, slider_value, slider_min, slider_max):
        if store_value is None:
            return slider_value
        value = int(store_value)
        if slider_min is not None:
            value = max(int(slider_min), value)
        if slider_max is not None:
            value = min(int(slider_max), value)
        return value

    @callback(
        Output("main-chart", "figure"),
        Output("pnl-chart", "figure"),
        Output("position-chart", "figure"),
        Input("log-file", "value"),
        Input("product", "value"),
        Input("levels", "value"),
        Input("trade-groups", "value"),
        Input("trade-size", "value"),
        Input("overlay-keys", "value"),
        Input("normalize-by", "value"),
        Input("x-range-store", "data"),
    )
    def render_all(
        log_file: str,
        product: str,
        levels,
        trade_groups,
        trade_size,
        overlay_keys,
        normalize_by: str,
        x_range_data,
    ):
        run = load_run(log_file)
        dataset = build_product_dataset(run, product)

        levels_tuple = tuple(levels or [1, 2, 3])
        groups_tuple = tuple(trade_groups or ["own", "market"])
        overlay_tuple = tuple(overlay_keys or [])
        min_size, max_size = (trade_size or [0, 1000])
        x_range = None
        if isinstance(x_range_data, dict) and "start" in x_range_data and "end" in x_range_data:
            x_range = (int(x_range_data["start"]), int(x_range_data["end"]))

        book_levels, trades, overlays = _with_normalization(
            dataset.book_levels,
            dataset.trades,
            dataset.overlays,
            normalize_by if normalize_by != "none" else None,
        )
        main = build_main_figure(
            book_levels=book_levels,
            trades=trades,
            overlays=overlays,
            visible_levels=levels_tuple,
            visible_trade_groups=groups_tuple,
            min_trade_size=min_size,
            max_trade_size=max_size,
            overlay_keys=overlay_tuple,
            selected_timestamp=None,
            max_points=MAX_POINTS_FULL_RENDER,
            x_range=x_range,
        )
        pnl = build_pnl_figure(dataset.pnl, None)
        pos = build_position_figure(dataset.positions, None)
        return main, pnl, pos

    @callback(
        Output("log-viewer", "children"),
        Output("hover-info", "children"),
        Input("log-file", "value"),
        Input("product", "value"),
        Input("selected-timestamp-store", "data"),
    )
    def render_log_panel(log_file: str, product: str, selected_timestamp):
        run = load_run(log_file)
        dataset = build_product_dataset(run, product)
        logs = build_log_panel(dataset.logs, selected_timestamp)
        info = "Hover chart or move scrubber for timestamp details."
        if selected_timestamp is not None:
            ts = int(selected_timestamp)
            trade_rows = dataset.trades.filter(pl.col("timestamp") == ts)
            details = trade_rows.select("price", "quantity", "buyer", "seller").head(6).to_dicts() if trade_rows.height else []
            info = f"t={ts} | trades={trade_rows.height}"
            if details:
                detail_str = " ; ".join(
                    [f"{d['buyer']}/{d['seller']} q={d['quantity']} @ {d['price']}" for d in details]
                )
                info = f"{info} | {detail_str}"
        return logs, info
