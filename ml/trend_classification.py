"""Classify rate movements as Rising / Falling / Stable with a Random Forest classifier."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score

from ml.features import (MIN_POINTS, InsufficientDataError, build_features, chronological_split,
                         forward_return, to_series)

LABELS = ["Falling", "Stable", "Rising"]


def _label(ret: np.ndarray, tau: float) -> np.ndarray:
    return np.where(ret > tau, 2, np.where(ret < -tau, 0, 1))


@dataclass
class TrendClassification:
    current_label: str
    horizon: int
    threshold_pct: float
    metrics: dict
    class_share: dict          # share of each class among labelled windows
    train_rows: int
    test_rows: int
    note: str = ("Class probabilities are not calibrated, so no confidence is shown. "
                 "This is an analytical aid, not financial advice.")


def classify_trend(history: list[tuple[str, float]], horizon: int = 5) -> TrendClassification:
    s = to_series(history)
    if len(s) < MIN_POINTS:
        raise InsufficientDataError(f"Need at least {MIN_POINTS} observations; got {len(s)}.")
    feats = build_features(s)
    fwd = forward_return(s, horizon)
    data = feats.join(fwd.rename("target")).dropna(subset=list(feats.columns))
    labelled = data.dropna(subset=["target"])
    if len(labelled) < 80:
        raise InsufficientDataError("Not enough usable rows after feature engineering.")
    tr, te = chronological_split(len(labelled), horizon)
    if len(tr) < 50 or len(te) < 15:
        raise InsufficientDataError("Not enough rows for a chronological train/test split.")
    X = labelled[feats.columns].to_numpy()
    y_ret = labelled["target"].to_numpy()
    # The "stable" band is derived from TRAINING returns only (no leakage).
    tau = float(0.5 * np.std(y_ret[tr]))
    y = _label(y_ret, tau)
    if len(set(y[tr])) < 2:
        raise InsufficientDataError("History shows a single regime; cannot train a classifier.")
    model = RandomForestClassifier(n_estimators=200, max_depth=6, min_samples_leaf=5,
                                   class_weight="balanced", random_state=42, n_jobs=1)
    model.fit(X[tr], y[tr])
    pred = model.predict(X[te])
    majority = np.bincount(y[tr]).argmax()
    metrics = {
        "accuracy": float(accuracy_score(y[te], pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y[te], pred)),
        "macro_f1": float(f1_score(y[te], pred, average="macro", zero_division=0)),
        "baseline_accuracy": float(accuracy_score(y[te], np.full(len(te), majority))),
    }
    # Final model uses all labelled rows; the latest feature row gives the current reading.
    model.fit(X, y)
    latest = feats.dropna().iloc[[-1]]
    current = int(model.predict(latest.to_numpy())[0])
    share = {LABELS[i]: float((y == i).mean()) for i in range(3)}
    return TrendClassification(LABELS[current], horizon, tau * 100, metrics, share, len(tr), len(te))
