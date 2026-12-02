"""Feature engineering shared by the ML modules (uses only past data at each date)."""
from __future__ import annotations

import numpy as np
import pandas as pd

MIN_POINTS = 120   # minimum observations for any model


class InsufficientDataError(Exception):
    """Raised when there is not enough (or not varied enough) history to train."""


def to_series(history: list[tuple[str, float]]) -> pd.Series:
    s = pd.Series({pd.Timestamp(d): float(v) for d, v in history}).sort_index()
    return s[~s.index.duplicated()].astype(float)


def build_features(s: pd.Series) -> pd.DataFrame:
    """Every column at row t depends only on observations up to and including t."""
    r = np.log(s).diff()
    f = pd.DataFrame(index=s.index)
    for k in (1, 3, 5, 10, 20):
        f[f"ret_{k}"] = np.log(s).diff(k)
    for w in (5, 10, 20):
        f[f"ma_ratio_{w}"] = s / s.rolling(w).mean() - 1
    f["vol_5"] = r.rolling(5).std()
    f["vol_20"] = r.rolling(20).std()
    f["z_20"] = (s - s.rolling(20).mean()) / s.rolling(20).std()
    f["range_20"] = (s.rolling(20).max() - s.rolling(20).min()) / s.rolling(20).mean()
    return f.replace([np.inf, -np.inf], np.nan)


def forward_return(s: pd.Series, horizon: int) -> pd.Series:
    """Target: log return from t to t+horizon (NaN for the last `horizon` rows)."""
    return np.log(s).shift(-horizon) - np.log(s)


def chronological_split(n: int, horizon: int, test_frac: float = 0.25):
    """Train indices end `horizon` rows before the test block starts, so no training label
    overlaps the test period (prevents look-ahead leakage)."""
    cut = int(n * (1 - test_frac))
    train_end = max(0, cut - horizon)
    return np.arange(0, train_end), np.arange(cut, n)
