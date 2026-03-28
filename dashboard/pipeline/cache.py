from __future__ import annotations

import hashlib
import pickle
from pathlib import Path

from dashboard.config import CACHE_DIR
from dashboard.parser.backtest_log_parser import parse_backtest_log
from dashboard.types import BacktestRun


def _cache_key(path: Path) -> str:
    stat = path.stat()
    raw = f"{path.resolve()}:{stat.st_size}:{stat.st_mtime_ns}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _cache_path(path: Path) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{_cache_key(path)}.pkl"


def load_run(path: Path) -> BacktestRun:
    cache_file = _cache_path(path)
    if cache_file.exists():
        with cache_file.open("rb") as fh:
            return pickle.load(fh)
    run = parse_backtest_log(path)
    with cache_file.open("wb") as fh:
        pickle.dump(run, fh)
    return run
