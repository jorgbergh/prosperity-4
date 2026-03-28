from __future__ import annotations

from dash import dcc, html


def build_layout(
    log_options: list[dict[str, str]],
    product_options: list[dict[str, str]],
    overlay_options: list[dict[str, str]],
    selected_log: str,
    selected_product: str,
    t_min: int,
    t_max: int,
) -> html.Div:
    return html.Div(
        [
            dcc.Store(id="selected-timestamp-store"),
            dcc.Store(id="x-range-store"),
            html.Div(
                [
                    dcc.Graph(
                        id="main-chart",
                        style={"height": "54vh", "minHeight": "360px"},
                        config={"scrollZoom": True, "displaylogo": False},
                    ),
                    dcc.Graph(
                        id="pnl-chart",
                        style={"height": "14vh", "minHeight": "120px"},
                        config={"scrollZoom": True, "displaylogo": False},
                    ),
                    dcc.Graph(
                        id="position-chart",
                        style={"height": "14vh", "minHeight": "120px"},
                        config={"scrollZoom": True, "displaylogo": False},
                    ),
                    html.Div(id="hover-info", style={"padding": "6px 8px", "fontSize": "12px"}),
                    html.Div(
                        id="log-viewer",
                        style={
                            "flex": "1",
                            "minHeight": "120px",
                            "overflowY": "auto",
                            "border": "1px solid #e5e7eb",
                            "padding": "8px",
                            "boxSizing": "border-box",
                        },
                    ),
                ],
                style={
                    "flex": "1",
                    "minWidth": "0",
                    "padding": "10px",
                    "height": "100vh",
                    "display": "flex",
                    "flexDirection": "column",
                    "overflow": "hidden",
                    "boxSizing": "border-box",
                },
            ),
            html.Div(
                [
                    html.H3("Prosperity 4 Console"),
                    html.Label("Log File"),
                    dcc.Dropdown(id="log-file", options=log_options, value=selected_log, clearable=False),
                    html.Label("Product"),
                    dcc.Dropdown(id="product", options=product_options, value=selected_product, clearable=False),
                    html.Label("Depth Levels"),
                    dcc.Checklist(
                        id="levels",
                        options=[{"label": f"L{i}", "value": i} for i in (1, 2, 3)],
                        value=[1, 2, 3],
                    ),
                    html.Label("Trade Groups"),
                    dcc.Checklist(
                        id="trade-groups",
                        options=[
                            {"label": "Own trades (known)", "value": "own"},
                            {"label": "Market trades (known)", "value": "market"},
                        ],
                        value=["own", "market"],
                    ),
                    html.Label("Trade Size Range"),
                    dcc.RangeSlider(id="trade-size", min=0, max=200, value=[0, 200], step=1),
                    html.Label("Overlay Indicators"),
                    dcc.Dropdown(id="overlay-keys", options=overlay_options, value=["mid_price"], multi=True),
                    html.Label("Normalize By"),
                    dcc.Dropdown(
                        id="normalize-by",
                        options=[{"label": "None", "value": "none"}] + overlay_options,
                        value="none",
                        clearable=False,
                    ),
                    html.Label("Timestamp Scrubber"),
                    dcc.Slider(id="timestamp-slider", min=t_min, max=t_max, step=1, value=t_min, updatemode="mouseup"),
                ],
                style={
                    "width": "320px",
                    "minWidth": "320px",
                    "maxWidth": "320px",
                    "padding": "12px",
                    "height": "100vh",
                    "overflowY": "auto",
                    "borderLeft": "1px solid #e5e7eb",
                    "boxSizing": "border-box",
                },
            ),
        ],
        style={
            "display": "flex",
            "height": "100vh",
            "width": "100%",
            "overflow": "hidden",
        },
    )
