import numpy as np
import pytest

from ml.anomaly_detection import detect_anomalies
from ml.features import InsufficientDataError, chronological_split
from ml.trend_classification import classify_trend
from ml.trend_prediction import forecast_trend


def synthetic(n=400, jump_at=250):
    rng = np.random.default_rng(1)
    vals = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.004, n)))
    vals[jump_at] *= 1.06     # injected shock
    dates = [d.strftime("%Y-%m-%d") for d in __import__("pandas").bdate_range("2024-01-01", periods=n)]
    return list(zip(dates, vals.tolist()))


def test_split_has_gap():
    tr, te = chronological_split(100, 5)
    assert tr.max() + 5 < te.min()


def test_models_run_and_report_metrics():
    h = synthetic()
    c = classify_trend(h)
    assert c.current_label in ("Rising", "Falling", "Stable") and 0 <= c.metrics["accuracy"] <= 1
    f = forecast_trend(h)
    assert f.estimated_rate > 0 and "EXPERIMENTAL" in f.note
    a = detect_anomalies(h)
    assert len(a.table) >= 1 and (a.table["date"].astype(str).str.startswith("2024")
                                  | a.table["date"].astype(str).str.startswith("2025")).all()


def test_insufficient_data():
    for fn in (classify_trend, forecast_trend, detect_anomalies):
        with pytest.raises(InsufficientDataError):
            fn(synthetic(30, 10))
