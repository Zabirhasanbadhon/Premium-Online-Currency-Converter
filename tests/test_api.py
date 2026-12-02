import requests
import pytest

import config
from api.api_cache import ApiCache
from api.currency_api import (ApiTimeout, CurrencyAPI, InvalidCurrencyError, MissingDataError, NetworkError)
from database.database import Database


class Resp:
    def __init__(self, status=200, data=None):
        self.status_code, self._d = status, data

    def json(self):
        if self._d is None:
            raise ValueError
        return self._d


class Sess:
    def __init__(self, *responses):
        self.responses, self.calls, self.headers = list(responses), 0, {}

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        r = self.responses[min(self.calls - 1, len(self.responses) - 1)]
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    monkeypatch.setattr("api.currency_api.time.sleep", lambda s: None)


_n = [0]


def make(tmp_path, *responses):
    _n[0] += 1   # separate database per client so cached entries never leak between cases
    db = Database(tmp_path / f"t{_n[0]}.db")
    return CurrencyAPI(ApiCache(db), Sess(*responses))


def test_rate_and_cache(tmp_path):
    api = make(tmp_path, Resp(200, {"date": "2026-01-02", "base": "USD", "quote": "BDT", "rate": 121.5}))
    r1 = api.get_rate("usd", "bdt")
    r2 = api.get_rate("USD", "BDT")
    assert str(r1.rate) == "121.5" and r2.from_cache and api.session.calls == 1
    assert api.status == "online"


def test_offline_falls_back_to_stale_cache(tmp_path):
    api = make(tmp_path, Resp(200, {"date": "d", "base": "USD", "quote": "EUR", "rate": 0.9}),
               requests.exceptions.ConnectionError())
    api.get_rate("USD", "EUR")
    r = api.get_rate("USD", "EUR", force=True)
    assert r.stale and api.status == "offline"


def test_errors(tmp_path):
    with pytest.raises(NetworkError):
        make(tmp_path, requests.exceptions.ConnectionError()).get_rate("USD", "EUR")
    with pytest.raises(ApiTimeout):
        make(tmp_path, requests.exceptions.Timeout()).get_rate("USD", "EUR")
    with pytest.raises(InvalidCurrencyError):
        make(tmp_path, Resp(404, {"message": "not found"})).get_rate("USD", "XXX")


def test_rates_and_history_parsing(tmp_path):
    recs = [{"date": "2026-01-01", "base": "USD", "quote": "EUR", "rate": 0.9},
            {"date": "2026-01-01", "base": "USD", "quote": "BDT", "rate": 120}]
    api = make(tmp_path, Resp(200, recs))
    rates, d, stale = api.get_rates("USD", ["EUR", "BDT", "USD"])
    assert set(rates) == {"EUR", "BDT"} and d == "2026-01-01" and not stale
    hist = [{"date": "2026-01-02", "base": "USD", "quote": "EUR", "rate": 0.91},
            {"date": "2026-01-01", "base": "USD", "quote": "EUR", "rate": 0.9}]
    api = make(tmp_path, Resp(200, hist))
    assert [d for d, _ in api.get_history("USD", "EUR", "2026-01-01", "2026-01-02")] == ["2026-01-01", "2026-01-02"]
    with pytest.raises(MissingDataError):
        make(tmp_path, Resp(200, [])).get_history("USD", "EUR", "2026-01-01", "2026-01-02")
    with pytest.raises(InvalidCurrencyError):
        api.get_history("USD", "EUR", "2026-02-01", "2026-01-01")


def test_currencies(tmp_path):
    api = make(tmp_path, Resp(200, [{"iso_code": "USD", "name": "US Dollar", "symbol": "$", "type": "currency"},
                                    {"iso_code": "XAU", "name": "Gold", "type": "metal"}]))
    cur = api.get_currencies()
    assert list(cur) == ["USD"] and cur["USD"]["symbol"] == "$"
