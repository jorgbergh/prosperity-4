# Prosperity 4 Local Dashboard

Local analysis dashboard for `prosperity4bt` logs, inspired by the Frankfurt Hedgehogs workflow.

## What it provides now

- Main microstructure chart:
  - bid levels in blue (`L1-L3`)
  - ask levels in red (`L1-L3`)
  - own trades (`SUBMISSION`) as cross markers
  - market trades with proxy buckets (`small_taker`, `big_taker`, `informed`)
- Timestamp synchronization:
  - hover on main chart updates PnL/position vertical cursor and log panel
  - sidebar scrubber can drive the same timestamp selection
- Product-level PnL panel (`activitiesLog.profit_and_loss`)
- Product-level position panel (parsed from `lambdaLog` state position)
- Timestamp-synced log viewer (`trader_data`, logger text, lambda preview)
- Controls:
  - log file selection
  - product selection
  - depth toggles (`L1-L3`)
  - trade-group filters
  - trade-size filter
  - overlays (mid, best bid, best ask, and any structured indicators from `trader_data`)
  - normalization baseline (subtract selected indicator)

## Current flow compatibility

Your existing backtest command can remain exactly the same:

```bash
PYTHONPATH=tools/prosperity4bt:tools/prosperity4bt/prosperity4bt uv run python -m prosperity4bt tutorial_round/trader.py 0
```

Then launch dashboard on a specific log:

```bash
uv run python dashboard/app.py --log backtests/<timestamp>.log
```

Or run backtest + dashboard in one step:

```bash
uv run python scripts/run_backtest_and_dashboard.py --algorithm tutorial_round/trader.py --days 0
```

Add `--no-vis` to the helper script if you want to suppress the default browser visualizer.

## Architecture

- `dashboard/parser/`
  - `backtest_log_parser.py`: parse top-level log JSON into typed frames
  - `activity_parser.py`: parse semicolon `activitiesLog`
  - `lambda_log_parser.py`: decode `logger.flush` payload
- `dashboard/pipeline/`
  - `derive_metrics.py`: build per-product datasets (book/trades/position/pnl/overlays/logs)
  - `trade_classifier.py`: trade-group proxy classification
  - `cache.py`: file fingerprint cache in `.dashboard_cache/`
- `dashboard/ui/`
  - `layout.py`: sidebar + panel composition
  - `callbacks_sync.py`: synchronized interactions and rendering callbacks
  - `charts_main.py`, `charts_panels.py`, `log_viewer.py`: plotting and log panel
- `dashboard/app.py`: entrypoint

## Structured logging upgrade in `trader.py`

`tutorial_round/trader.py` now emits compact structured metrics in `trader_data` each timestamp:

- `fair_value`, `best_bid`, `best_ask`, `mid`
- selected market-making quotes
- `target_position`, `current_position`, capacity fields
- action tags (`TAKE_ASK`, `TAKE_BID`, `MAKE_BID`, `MAKE_ASK`)

This is backward-compatible with existing `logger.flush(...)` behavior and does not change the backtester output schema.

## Iterative strategy workflow

1. Run backtest on the latest strategy file.
2. Open the newest `.log` in dashboard.
3. Inspect:
   - microstructure around interesting timestamps
   - position and PnL transitions
   - action tags and indicator overlays
4. Adjust strategy decisions or additional indicator logging in `trader_data`.
5. Re-run and compare logs quickly by switching files in the dashboard.
