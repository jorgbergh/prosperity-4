from __future__ import annotations

import polars as pl
import plotly.graph_objects as go


def build_pnl_figure(pnl: pl.DataFrame, selected_timestamp: int | None) -> go.Figure:
    fig = go.Figure(
        data=[
            go.Scattergl(
                x=pnl["timestamp"].to_list() if pnl.height else [],
                y=pnl["pnl"].to_list() if pnl.height else [],
                mode="lines",
                name="PnL",
                line={"color": "#111827", "width": 1.8},
            )
        ]
    )
    if selected_timestamp is not None:
        fig.add_vline(x=selected_timestamp, line_width=1, line_dash="dot", line_color="#111827")
    fig.update_layout(
        template="plotly_white",
        title="PnL",
        xaxis_title="Timestamp",
        yaxis_title="PnL",
        margin={"l": 40, "r": 20, "t": 40, "b": 40},
        uirevision="keep-zoom",
    )
    return fig


def build_position_figure(positions: pl.DataFrame, selected_timestamp: int | None) -> go.Figure:
    fig = go.Figure(
        data=[
            go.Scattergl(
                x=positions["timestamp"].to_list() if positions.height else [],
                y=positions["position"].to_list() if positions.height else [],
                mode="lines",
                name="Position",
                line={"color": "#7c3aed", "width": 1.8},
            )
        ]
    )
    if selected_timestamp is not None:
        fig.add_vline(x=selected_timestamp, line_width=1, line_dash="dot", line_color="#111827")
    fig.update_layout(
        template="plotly_white",
        title="Position",
        xaxis_title="Timestamp",
        yaxis_title="Position",
        margin={"l": 40, "r": 20, "t": 40, "b": 40},
        uirevision="keep-zoom",
    )
    return fig
