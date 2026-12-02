"""Experimental short-horizon trend estimate using Random Forest regression.

The output is an *estimate* derived from past patterns. It is never used for
conversions and must always be labelled as experimental.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import RandomForestRegressor

from ml.features import (MIN_POINTS, InsufficientDataError, build_features, chronological_split,
                         forward_return, to_series)


@dataclass
class ForecastResult:
    horizon: int
    last_date: str
    last_rate: float
    estimated_rate: float
    estimated_change_pct: float
    metrics: dict
    beats_baseline: bool
    train_rows: int
    test_rows: int
    note: str = ("EXPERIMENTAL ESTIMATE derived from past patterns - not an API rate and not a "
                 "prediction you should rely on. Exchange rates are very hard to forecast.")


def forecast_trend(history: list[tuple[str, float]], horizon: int = 5) -> ForecastResult:
    s = to_series(history)
    if len(s) < MIN_POINTS:
        raise InsufficientDataError(f"Need at least {MIN_POINTS} observations; got {len(s)}.")
    feats = build_features(s)
    fwd = forward_return(s, horizon)
    data = feats.join(fwd.rename("target")).dropna(subset=list(feats.columns))
    labelled = data.dropna(subset=["target"])
    tr, te = chronological_split(len(labelled), horizon)
    if len(tr) < 50 or len(te) < 15:
        raise InsufficientDataError("Not enough rows for a chronological train/test split.")
    X = labelled[feats.columns].to_numpy()
    y = labelled["target"].to_numpy()
    model = RandomForestRegressor(n_estimators=250, max_depth=5, min_samples_leaf=8,
                                  random_state=42, n_jobs=1)
    model.fit(X[tr], y[tr])
    pred = model.predict(X[te])
    err = pred - y[te]
    base_err = y[te]                       # naive baseline: "no change"
    last = float(s.iloc[-1])
    metrics = {
        "mae_pct": float(np.mean(np.abs(err)) * 100),
        "rmse_pct": float(np.sqrt(np.mean(err ** 2)) * 100),
        "baseline_mae_pct": float(np.mean(np.abs(base_err)) * 100),
        "directional_accuracy": float(np.mean(np.sign(pred) == np.sign(y[te]))),
    }
    model.fit(X, y)                        # final fit on all labelled history
    latest = feats.dropna().iloc[[-1]]
    est_ret = float(model.predict(latest.to_numpy())[0])
    return ForecastResult(horizon, s.index[-1].strftime("%Y-%m-%d"), last, last * float(np.exp(est_ret)),
                          (float(np.exp(est_ret)) - 1) * 100, metrics,
                          metrics["mae_pct"] < metrics["baseline_mae_pct"], len(tr), len(te))
