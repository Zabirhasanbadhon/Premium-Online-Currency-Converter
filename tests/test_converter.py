from decimal import Decimal

import pytest

from api.api_cache import ApiCache
from api.currency_api import RateResult
from core.analytics import compute_stats
from core.converter import Converter, ValidationError, format_money, format_rate, parse_amount
from database.database import Database


class FakeAPI:
    def get_rate(self, base, quote, force=False):
        return RateResult(base.upper(), quote.upper(), Decimal("121.4567"), "2026-01-02", 1.0)


def test_parse_amount():
    assert parse_amount("1,250.50") == Decimal("1250.50")
    for bad in ("", "abc", "-5", "0", "1e5", "1.2.3", "99999999999999999"):
        with pytest.raises(ValidationError):
            parse_amount(bad)


def test_decimal_math_and_saving(tmp_path):
    db = Database(tmp_path / "t.db")
    conv = Converter(FakeAPI(), db)
    res = conv.convert("0.1", "usd", "bdt")
    assert res.converted == Decimal("12.15")          # 0.1 * 121.4567 rounded half-up, no float drift
    assert "USD" in res.calculation and "BDT" in res.calculation
    assert db.query_conversions()[1] == 1


def test_formatting():
    assert format_money(Decimal("1234567.895"), 2) == "1,234,567.90"
    assert format_rate(Decimal("121.4500")) == "121.4500"
    assert format_rate(Decimal("0.0001234567")) == "0.000123"


def test_stats():
    s = compute_stats([("2026-01-01", 100.0), ("2026-01-02", 102.0), ("2026-01-03", 105.0)])
    assert s.high == 105.0 and s.low == 100.0 and s.trend == "Rising"
    assert round(s.pct_change, 2) == 5.0
