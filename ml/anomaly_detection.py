"""Isolation Forest anomaly detection on daily rate movements."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from ml.features import InsufficientDataError, to_series

MIN_ANOMALY_POINTS = 60


@dataclass
class AnomalyResult:
    table: pd.DataFrame     # date, rate, change_pct, score (lower = more unusual)
    total_points: int
    contamination: float


def detect_anomalies(history: list[tuple[str, float]], contamination: float = 0.02) -> AnomalyResult:
    s = to_series(history)
    if len(s) < MIN_ANOMALY_POINTS:
        raise InsufficientDataError(f"Need at least {MIN_ANOMALY_POINTS} observations; got {len(s)}.")
    ret = np.log(s).diff()
    X = pd.DataFrame({
        "ret": ret,
        "ret_abs_z": (ret - ret.rolling(30, min_periods=10).mean()) / ret.rolling(30, min_periods=10).std(),
        "dev_ma": s / s.rolling(20, min_periods=10).mean() - 1,
    }).replace([np.inf, -np.inf], np.nan).dropna()
    if len(X) < 40:
        raise InsufficientDataError("Not enough usable rows for anomaly detection.")
    Xs = StandardScaler().fit_transform(X)
    model = IsolationForest(n_estimators=300, contamination=contamination, random_state=42)
    flags = model.fit_predict(Xs)           # unsupervised, descriptive: fitted on the whole window
    scores = model.score_samples(Xs)
    out = pd.DataFrame({"date": X.index[flags == -1], "rate": s.loc[X.index[flags == -1]].to_numpy(),
                        "change_pct": (np.exp(X["ret"][flags == -1]) - 1).to_numpy() * 100,
                        "score": scores[flags == -1]}).sort_values("score").reset_index(drop=True)
    return AnomalyResult(out, len(X), contamination)
