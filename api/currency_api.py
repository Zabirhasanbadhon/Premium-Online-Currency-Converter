"""Frankfurter v2 REST client with validation, retries, caching and offline fallback.

Endpoints used (https://api.frankfurter.dev/v2):
    /currencies                      supported currencies
    /rate/{base}/{quote}[?date=]     single pair (latest or dated)
    /rates?base=&quotes=[&date=]     many quotes for one base
    /rates?from=&to=&base=&quotes=   date-range history (optionally group=week|month)
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Callable, Optional

import requests

import config
from api.api_cache import ApiCache


class ApiError(Exception):
    """Base class for API problems; message is safe to show to users."""


class NetworkError(ApiError):
    pass


class ApiTimeout(ApiError):
    pass


class ApiUnavailable(ApiError):
    pass


class InvalidCurrencyError(ApiError):
    pass


class MissingDataError(ApiError):
    pass


@dataclass
class RateResult:
    base: str
    quote: str
    rate: Decimal
    date: str
    fetched_at: float
    from_cache: bool = False
    stale: bool = False


def _dec(value) -> Decimal:
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ApiError("The API returned an invalid rate value.")
    if not d.is_finite() or d <= 0:
        raise ApiError("The API returned a non-positive rate.")
    return d


class CurrencyAPI:
    def __init__(self, cache: ApiCache, session: Optional[requests.Session] = None):
        self.cache = cache
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": f"{config.APP_NAME}/{config.VERSION}"})
        self.status = "unknown"            # online | offline | unknown
        self.last_success: Optional[float] = None
        self.on_status: Optional[Callable[[str], None]] = None

    # -- low level -----------------------------------------------------------
    def _set_status(self, status: str) -> None:
        if status == "online":
            self.last_success = time.time()
        if status != self.status:
            self.status = status
            if self.on_status:
                self.on_status(status)

    def _get(self, path: str, params: Optional[dict] = None):
        url = config.API_BASE_URL + path
        last: Exception = ApiError("Unknown error")
        for attempt in range(config.API_RETRIES + 1):
            try:
                resp = self.session.get(url, params=params, timeout=config.API_TIMEOUT)
            except requests.exceptions.Timeout:
                last = ApiTimeout("The exchange-rate service took too long to respond.")
            except requests.exceptions.ConnectionError:
                last = NetworkError("No internet connection or the service cannot be reached.")
            except requests.exceptions.RequestException as exc:
                last = NetworkError(f"Network problem: {exc.__class__.__name__}")
            else:
                if resp.status_code in (404, 422):
                    self._set_status("online")
                    msg = ""
                    try:
                        msg = resp.json().get("message", "")
                    except ValueError:
                        pass
                    raise InvalidCurrencyError(msg or "Currency or date not available from the API.")
                if resp.status_code >= 500:
                    last = ApiUnavailable("The exchange-rate service is temporarily unavailable.")
                elif resp.status_code != 200:
                    raise ApiError(f"Unexpected API response (HTTP {resp.status_code}).")
                else:
                    try:
                        data = resp.json()
                    except ValueError:
                        raise ApiError("The API returned malformed data.")
                    self._set_status("online")
                    return data
            if attempt < config.API_RETRIES:
                time.sleep(0.6 * (attempt + 1))
        self._set_status("offline")
        raise last

    def _cached(self, key: str, ttl: float, fetch: Callable[[], object], force=False):
        """Return (payload, fetched_at, from_cache, stale)."""
        if not force:
            hit = self.cache.get(key, max_age=ttl)
            if hit:
                return hit[0], hit[1], True, False
        try:
            payload = fetch()
        except (NetworkError, ApiTimeout, ApiUnavailable):
            stale = self.cache.get(key)
            if stale:
                return stale[0], stale[1], True, True
            raise
        now = time.time()
        self.cache.set(key, payload)
        return payload, now, False, False

    # -- public API -----------------------------------------------------------
    def get_currencies(self, force=False) -> dict[str, dict]:
        """code -> {name, symbol, type}. Falls back to cached data when offline."""
        def fetch():
            data = self._get("/currencies")
            if not isinstance(data, list) or not data:
                raise ApiError("The API returned an unexpected currency list.")
            return data
        payload, *_ = self._cached("currencies", config.CURRENCIES_TTL, fetch, force)
        out = {}
        for item in payload:
            code = str(item.get("iso_code", "")).upper()
            if code and item.get("type", "currency") == "currency":
                out[code] = {"name": item.get("name", code), "symbol": item.get("symbol") or code,
                             "type": "currency"}
        if not out:
            raise MissingDataError("No currencies available.")
        return out

    def get_rate(self, base: str, quote: str, on_date: Optional[str] = None, force=False) -> RateResult:
        base, quote = base.upper(), quote.upper()
        if base == quote:
            return RateResult(base, quote, Decimal(1), date.today().isoformat(), time.time())
        key = f"rate:{base}:{quote}:{on_date or 'latest'}"
        ttl = config.RATE_TTL if not on_date else config.HISTORY_PAST_TTL

        def fetch():
            data = self._get(f"/rate/{base}/{quote}", {"date": on_date} if on_date else None)
            if not isinstance(data, dict) or "rate" not in data:
                raise ApiError("The API response did not contain a rate.")
            _dec(data["rate"])
            return data
        data, fetched, cached, stale = self._cached(key, ttl, fetch, force)
        return RateResult(base, quote, _dec(data["rate"]), str(data.get("date", "")), fetched, cached, stale)

    def get_rates(self, base: str, quotes: list[str], on_date: Optional[str] = None,
                  force=False) -> tuple[dict[str, Decimal], str, bool]:
        """Return ({quote: rate}, rate_date, stale) for one base and many quotes."""
        base = base.upper()
        quotes = sorted({q.upper() for q in quotes if q.upper() != base})
        if not quotes:
            return {}, date.today().isoformat(), False
        key = f"rates:{base}:{','.join(quotes)}:{on_date or 'latest'}"
        ttl = config.RATE_TTL if not on_date else config.HISTORY_PAST_TTL

        def fetch():
            params = {"base": base, "quotes": ",".join(quotes)}
            if on_date:
                params["date"] = on_date
            data = self._get("/rates", params)
            if not isinstance(data, list):
                raise ApiError("The API returned an unexpected rates response.")
            return data
        data, _, _, stale = self._cached(key, ttl, fetch, force)
        rates, rdate = {}, ""
        for rec in data:
            q = str(rec.get("quote", "")).upper()
            if q in quotes and rec.get("base", base).upper() == base:
                rates[q] = _dec(rec["rate"])
                rdate = max(rdate, str(rec.get("date", "")))
        if not rates:
            raise MissingDataError("None of the requested currencies returned a rate.")
        return rates, rdate, stale

    def get_history(self, base: str, quote: str, start: str, end: str,
                    group: Optional[str] = None, force=False) -> list[tuple[str, float]]:
        base, quote = base.upper(), quote.upper()
        try:
            d0, d1 = datetime.strptime(start, "%Y-%m-%d").date(), datetime.strptime(end, "%Y-%m-%d").date()
        except ValueError:
            raise InvalidCurrencyError("Dates must use the format YYYY-MM-DD.")
        if d0 > d1:
            raise InvalidCurrencyError("The start date must be before the end date.")
        if d1 > date.today():
            raise InvalidCurrencyError("The end date cannot be in the future.")
        if base == quote:
            raise InvalidCurrencyError("Choose two different currencies.")
        if group is None and (d1 - d0).days > 800:
            group = "week"  # keep payloads small for very long ranges
        key = f"hist:{base}:{quote}:{start}:{end}:{group or 'day'}"
        ttl = config.HISTORY_TTL if d1 >= date.today() - timedelta(days=1) else config.HISTORY_PAST_TTL

        def fetch():
            params = {"from": start, "to": end, "base": base, "quotes": quote}
            if group:
                params["group"] = group
            data = self._get("/rates", params)
            if not isinstance(data, list):
                raise ApiError("The API returned an unexpected history response.")
            return data
        data, *_ = self._cached(key, ttl, fetch, force)
        series = {}
        for rec in data:
            if str(rec.get("quote", "")).upper() == quote and "date" in rec:
                series[str(rec["date"])] = float(_dec(rec["rate"]))
        if not series:
            raise MissingDataError(f"No historical data for {base}/{quote} in this period.")
        return sorted(series.items())

    def ping(self) -> bool:
        """Cheap connectivity check used by the status indicator."""
        try:
            self.get_rate("EUR", "USD", force=True)
            return True
        except ApiError:
            return False

    def last_success_text(self) -> str:
        if not self.last_success:
            return "Never"
        return datetime.fromtimestamp(self.last_success).strftime("%Y-%m-%d %H:%M:%S")

    def get_pair_rates(self, pairs: list[tuple[str, str]], force=False):
        """Rates for many (base, quote) pairs using one request per base currency.

        Returns ({(base, quote): (Decimal rate, date)}, stale_flag, {failed_base: message})."""
        grouped: dict[str, list[str]] = {}
        for b, q in pairs:
            grouped.setdefault(b, []).append(q)
        out, stale_any, errors = {}, False, {}
        for base, quotes in grouped.items():
            try:
                rates, rdate, stale = self.get_rates(base, quotes, force=force)
            except ApiError as exc:
                errors[base] = str(exc)
                continue
            stale_any = stale_any or stale
            for q, r in rates.items():
                out[(base, q)] = (r, rdate)
        if not out and errors:
            raise ApiError(next(iter(errors.values())))
        return out, stale_any, errors
