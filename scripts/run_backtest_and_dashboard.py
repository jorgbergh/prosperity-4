from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def _latest_log(backtests_dir: Path) -> Path:
    logs = sorted(backtests_dir.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not logs:
        raise FileNotFoundError("No log files found in backtests/.")
    return logs[0]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Prosperity backtest then open local dashboard.")
    parser.add_argument("--algorithm", default="tutorial_round/trader.py")
    parser.add_argument("--days", default="0")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default="8050")
    parser.add_argument("--no-vis", action="store_true", help="Disable default prosperity4bt visualizer.")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    env = dict(**__import__("os").environ)
    env["PYTHONPATH"] = "tools/prosperity4bt:tools/prosperity4bt/prosperity4bt"

    cmd = ["uv", "run", "python", "-m", "prosperity4bt", args.algorithm, args.days]
    if args.no_vis:
        cmd.append("--no-vis")
    subprocess.run(cmd, cwd=root, env=env, check=True)

    log_path = _latest_log(root / "backtests")
    dash_cmd = [
        "uv",
        "run",
        "python",
        "dashboard/app.py",
        "--log",
        str(log_path),
        "--host",
        args.host,
        "--port",
        str(args.port),
    ]
    subprocess.run(dash_cmd, cwd=root, check=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}")
        sys.exit(1)
