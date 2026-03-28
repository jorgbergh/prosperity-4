from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
BACKTESTS_DIR = REPO_ROOT / "backtests"
CACHE_DIR = REPO_ROOT / ".dashboard_cache"

BOOK_LEVELS = (1, 2, 3)
BOOK_COLORS = {
    "bid": "#2563eb",
    "ask": "#dc2626",
}
TRADE_MARKERS = {
    "own": "x",
    "market": "circle",
}

DEFAULT_TRADE_MIN_SIZE = 0
DEFAULT_TRADE_MAX_SIZE = 10_000
MAX_POINTS_FULL_RENDER = 12_000

# Keep overlays focused on the most actionable references.
USEFUL_OVERLAY_INDICATORS = {
    "mid_price",
    "wall_bid",
    "wall_ask",
    "wall_mid",
    "selected_bid_quote",
    "selected_ask_quote",
}
