"""Statistics over historical rate series."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

import numpy as np


@dataclass
class SeriesStats:
    points: int
    high: float
    high_date: str
    low: float
    low_date: str
    average: float
    first: float
    last: float
    pct_change: float
    trend: str            # Rising | Falling | Stable


def compute_stats(series: list[tuple[str, float]], stable_band: float = 0.5) -> SeriesStats:
    """series: [(YYYY-MM-DD, rate)]. Trend uses the regression slope over the period,
    expressed as total % change; within +/- stable_band % it is labelled Stable."""
    if len(series) < 2:
        raise ValueError("At least two data points are needed.")
    dates = [d for d, _ in series]
    vals = np.array([v for _, v in series], dtype=float)
    hi, lo = int(vals.argmax()), int(vals.argmin())
    x = np.arange(len(vals))
    slope = np.polyfit(x, vals, 1)[0]
    fitted_change = slope * (len(vals) - 1) / vals.mean() * 100
    trend = "Stable" if abs(fitted_change) < stable_band else ("Rising" if fitted_change > 0 else "Falling")
    return SeriesStats(len(vals), float(vals[hi]), dates[hi], float(vals[lo]), dates[lo], float(vals.mean()),
                       float(vals[0]), float(vals[-1]), float((vals[-1] / vals[0] - 1) * 100), trend)


def date_range_for_days(days: int, today: Optional[date] = None) -> tuple[str, str]:
    today = today or date.today()
    return (today - timedelta(days=days)).isoformat(), today.isoformat()


def rank_by(rows: list[dict], key: str, descending=True) -> list[dict]:
    """Return rows sorted by key with a 1-based 'rank' field added."""
    out = sorted(rows, key=lambda r: (r.get(key) is None, r.get(key)), reverse=descending)
    if descending:  # keep None values last when reversed
        out = [r for r in out if r.get(key) is not None] + [r for r in out if r.get(key) is None]
    for i, r in enumerate(out, 1):
        r["rank"] = i
    return out
