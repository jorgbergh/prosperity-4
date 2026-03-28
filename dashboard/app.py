from __future__ import annotations

import argparse
from pathlib import Path
import sys

from dash import Dash

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from dashboard.config import BACKTESTS_DIR
from dashboard.pipeline.cache import load_run as load_run_cached
from dashboard.pipeline.derive_metrics import build_product_dataset, list_products
from dashboard.types import BacktestRun
from dashboard.ui.callbacks_sync import register_callbacks
from dashboard.ui.layout import build_layout


def _discover_logs(backtests_dir: Path) -> list[Path]:
    return sorted(backtests_dir.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)


def _build_app(initial_log: str, logs: list[Path]) -> Dash:
    loaded_runs: dict[str, BacktestRun] = {}

    def get_run(log_path: str) -> BacktestRun:
        if log_path not in loaded_runs:
            loaded_runs[log_path] = load_run_cached(Path(log_path))
        return loaded_runs[log_path]

    run = get_run(initial_log)
    products = list_products(run)
    first_product = products[0]
    dataset = build_product_dataset(run, first_product)
    t_min = int(dataset.activities["timestamp"].min()) if dataset.activities.height else 0
    t_max = int(dataset.activities["timestamp"].max()) if dataset.activities.height else 0
    overlays = sorted(dataset.overlays["indicator"].unique().to_list()) if dataset.overlays.height else []

    app = Dash(__name__)
    app.layout = build_layout(
        log_options=[{"label": p.name, "value": str(p)} for p in logs],
        product_options=[{"label": p, "value": p} for p in products],
        overlay_options=[{"label": x, "value": x} for x in overlays],
        selected_log=initial_log,
        selected_product=first_product,
        t_min=t_min,
        t_max=t_max,
    )
    register_callbacks(get_run)
    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local Prosperity 4 dashboard.")
    parser.add_argument("--log", type=str, help="Path to a log file. Defaults to latest in backtests/.")
    parser.add_argument("--host", type=str, default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8050)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    logs = _discover_logs(BACKTESTS_DIR)
    if not logs:
        raise FileNotFoundError("No .log files found in backtests/. Run the backtester first.")
    selected = str(Path(args.log).resolve()) if args.log else str(logs[0].resolve())
    if not Path(selected).exists():
        raise FileNotFoundError(f"Log file not found: {selected}")

    app = _build_app(initial_log=selected, logs=logs)
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
