"""Decimal-safe conversion logic. Always uses API rates, never ML output."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from api.currency_api import CurrencyAPI, RateResult
from database.database import Database, DatabaseError

MAX_AMOUNT = Decimal("1000000000000")


class ValidationError(ValueError):
    pass


def parse_amount(text: str) -> Decimal:
    """Parse user input such as '1,250.50' into a positive Decimal."""
    raw = (text or "").strip().replace(",", "").replace(" ", "")
    if not raw:
        raise ValidationError("Please enter an amount.")
    if not re.fullmatch(r"\d*\.?\d+|\d+\.", raw):
        raise ValidationError("Amount must be a plain positive number (e.g. 1250.50).")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValidationError("Amount is not a valid number.")
    if value <= 0:
        raise ValidationError("Amount must be greater than zero.")
    if value > MAX_AMOUNT:
        raise ValidationError("Amount is too large.")
    return value


def quantize(value: Decimal, places: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def format_money(value: Decimal, places: int = 2) -> str:
    return f"{quantize(value, places):,.{places}f}"


def format_rate(rate: Decimal) -> str:
    """Rates keep more precision: 6 significant decimals, trailing zeros trimmed (min 4)."""
    text = f"{rate:.6f}".rstrip("0")
    whole, _, frac = text.partition(".")
    return f"{int(whole):,}.{frac.ljust(4, '0')}"


@dataclass
class ConversionResult:
    amount: Decimal
    base: str
    quote: str
    rate: Decimal
    converted: Decimal
    places: int
    rate_date: str
    fetched_at: float
    from_cache: bool
    stale: bool

    @property
    def fetched_text(self) -> str:
        return datetime.fromtimestamp(self.fetched_at).strftime("%Y-%m-%d %H:%M:%S")

    @property
    def calculation(self) -> str:
        return (f"{format_money(self.amount, max(2, self.places))} {self.base} × {format_rate(self.rate)} = "
                f"{format_money(self.converted, self.places)} {self.quote}")


class Converter:
    def __init__(self, api: CurrencyAPI, db: Database):
        self.api, self.db = api, db

    def places(self) -> int:
        try:
            return max(0, min(8, int(self.db.get_setting("decimals", "2"))))
        except ValueError:
            return 2

    def convert(self, amount_text: str, base: str, quote: str, force=False, save=True) -> ConversionResult:
        amount = parse_amount(amount_text)
        if not base or not quote:
            raise ValidationError("Choose both currencies.")
        rr: RateResult = self.api.get_rate(base, quote, force=force)
        places = self.places()
        converted = quantize(amount * rr.rate, places)
        result = ConversionResult(amount, rr.base, rr.quote, rr.rate, converted, places,
                                  rr.date, rr.fetched_at, rr.from_cache, rr.stale)
        if save:
            try:
                self.db.add_conversion(base, quote, amount, converted, rr.rate)
            except DatabaseError:
                pass  # never lose the result because history could not be written
        return result

    @staticmethod
    def convert_many(amount: Decimal, rates: dict[str, Decimal], places: int) -> dict[str, Decimal]:
        return {q: quantize(amount * r, places) for q, r in rates.items()}
