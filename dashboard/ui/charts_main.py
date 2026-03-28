from __future__ import annotations

import polars as pl
import plotly.graph_objects as go

from dashboard.config import BOOK_COLORS, TRADE_MARKERS


def _sample_for_speed(df: pl.DataFrame, max_points: int) -> pl.DataFrame:
    if df.height <= max_points:
        return df
    step = max(1, df.height // max_points)
    return df[::step]


def build_main_figure(
    book_levels: pl.DataFrame,
    trades: pl.DataFrame,
    overlays: pl.DataFrame,
    visible_levels: tuple[int, ...],
    visible_trade_groups: tuple[str, ...],
    min_trade_size: int,
    max_trade_size: int,
    overlay_keys: tuple[str, ...],
    selected_timestamp: int | None,
    max_points: int,
    x_range: tuple[int, int] | None = None,
) -> go.Figure:
    fig = go.Figure()

    normalized_levels = []
    for level in visible_levels:
        try:
            normalized_levels.append(int(level))
        except (TypeError, ValueError):
            continue

    scoped_book = book_levels
    scoped_trades = trades
    scoped_overlays = overlays
    if x_range is not None:
        start, end = x_range
        scoped_book = scoped_book.filter((pl.col("timestamp") >= start) & (pl.col("timestamp") <= end))
        scoped_trades = scoped_trades.filter((pl.col("timestamp") >= start) & (pl.col("timestamp") <= end))
        scoped_overlays = scoped_overlays.filter((pl.col("timestamp") >= start) & (pl.col("timestamp") <= end))

    filtered_book = _sample_for_speed(scoped_book.filter(pl.col("level").is_in(normalized_levels)), max_points)
    for side in ("bid", "ask"):
        side_df = filtered_book.filter(pl.col("side") == side)
        color = BOOK_COLORS[side]
        for level in sorted(side_df["level"].unique().to_list()) if side_df.height else []:
            level_df = side_df.filter(pl.col("level") == level)
            fig.add_trace(
                go.Scattergl(
                    x=level_df["timestamp"].to_list(),
                    y=level_df["price"].to_list(),
                    mode="markers+lines",
                    name=f"{side.upper()} L{level}",
                    marker={"size": 4, "color": color, "symbol": "square"},
                    line={"width": 1, "color": color, "shape": "hv"},
                    opacity=0.75 if level == 1 else 0.45,
                )
            )

    if scoped_trades.height:
        filtered_trades = scoped_trades.filter(
            pl.col("trade_group").is_in(list(visible_trade_groups))
            & (pl.col("abs_quantity") >= min_trade_size)
            & (pl.col("abs_quantity") <= max_trade_size)
        )
        filtered_trades = _sample_for_speed(filtered_trades, max_points)
        for group in sorted(filtered_trades["trade_group"].unique().to_list()) if filtered_trades.height else []:
            grp = filtered_trades.filter(pl.col("trade_group") == group)
            marker_symbol = TRADE_MARKERS.get(group, "circle")
            marker_color = {
                "own": "#059669",
                "market": "#f59e0b",
            }.get(group, "#64748b")
            custom_data = (
                grp.select(
                    pl.concat_str(
                        [
                            pl.col("buyer").fill_null(""),
                            pl.lit(" / "),
                            pl.col("seller").fill_null(""),
                            pl.lit(" qty="),
                            pl.col("quantity").cast(pl.String),
                        ]
                    ).alias("label")
                )["label"].to_list()
            )
            fig.add_trace(
                go.Scattergl(
                    x=grp["timestamp"].to_list(),
                    y=grp["price"].to_list(),
                    mode="markers",
                    name=f"Trades: {group}",
                    marker={"size": 8, "symbol": marker_symbol, "color": marker_color},
                    customdata=custom_data,
                    hovertemplate="t=%{x}<br>price=%{y}<br>%{customdata}<extra></extra>",
                )
            )

    if scoped_overlays.height and overlay_keys:
        filtered_overlays = scoped_overlays.filter(pl.col("indicator").is_in(list(overlay_keys)))
        for key in sorted(filtered_overlays["indicator"].unique().to_list()) if filtered_overlays.height else []:
            ov = _sample_for_speed(filtered_overlays.filter(pl.col("indicator") == key), max_points)
            fig.add_trace(
                go.Scattergl(
                    x=ov["timestamp"].to_list(),
                    y=ov["value"].to_list(),
                    mode="lines",
                    name=f"Overlay: {key}",
                    line={"width": 1.6},
                    opacity=0.85,
                )
            )

    if selected_timestamp is not None:
        fig.add_vline(x=selected_timestamp, line_width=1, line_dash="dot", line_color="#111827")

    fig.update_layout(
        template="plotly_white",
        title="Microstructure View",
        xaxis_title="Timestamp",
        yaxis_title="Price",
        hovermode="x unified",
        legend={"orientation": "h"},
        margin={"l": 40, "r": 20, "t": 40, "b": 40},
        uirevision="keep-zoom",
    )
    return fig
