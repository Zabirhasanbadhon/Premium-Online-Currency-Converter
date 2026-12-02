"""Currency catalogue, symbols and Pillow-generated currency badges."""
from __future__ import annotations

import hashlib
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

def _fallback_font(size: int):
    """Scalable default font when no TrueType font from the usual list is installed."""
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


import config
from api.currency_api import ApiError, CurrencyAPI


class CurrencyManager:
    def __init__(self, api: CurrencyAPI):
        self.api = api
        self.currencies: dict[str, dict] = {c: {"name": n, "symbol": c, "type": "currency"}
                                            for c, n in config.FALLBACK_CURRENCIES.items()}
        self.loaded_from_api = False
        self._badges: dict[tuple[str, int], Image.Image] = {}

    def load(self, force=False) -> bool:
        """Load the currency list (cache-first). Returns True when API data was used."""
        try:
            self.currencies = self.api.get_currencies(force=force)
            self.loaded_from_api = True
        except ApiError:
            self.loaded_from_api = False
        return self.loaded_from_api

    def load_cached(self) -> bool:
        """Instant, network-free load from the SQLite cache (used at startup)."""
        hit = self.api.cache.get("currencies")
        if not hit:
            return False
        out = {str(i.get("iso_code", "")).upper(): {"name": i.get("name", ""), "symbol": i.get("symbol") or "",
                                                       "type": "currency"}
               for i in hit[0] if i.get("type", "currency") == "currency" and i.get("iso_code")}
        if out:
            self.currencies = out
            return True
        return False

    def codes(self) -> list[str]:
        return sorted(self.currencies)

    def name(self, code: str) -> str:
        return self.currencies.get(code, {}).get("name", code)

    def symbol(self, code: str) -> str:
        return self.currencies.get(code, {}).get("symbol", code) or code

    def label(self, code: str) -> str:
        return f"{code} — {self.name(code)}"

    def search(self, text: str) -> list[str]:
        t = text.strip().lower()
        if not t:
            return self.codes()
        hits = [c for c in self.codes() if t in c.lower() or t in self.name(c).lower()]
        return sorted(hits, key=lambda c: (not c.lower().startswith(t), c))

    def is_valid(self, code: str) -> bool:
        return code in self.currencies

    def badge(self, code: str, size: int = 32) -> Image.Image:
        """Round badge for a currency. A PNG named assets/flags/<CODE>.png is used when present."""
        key = (code, size)
        if key in self._badges:
            return self._badges[key]
        custom = config.FLAGS_DIR / f"{code}.png"
        if custom.exists():
            try:
                img = Image.open(custom).convert("RGBA").resize((size, size), Image.LANCZOS)
                self._badges[key] = self._circle(img)
                return self._badges[key]
            except OSError:
                pass
        self._badges[key] = self._generate(code, size)
        return self._badges[key]

    @staticmethod
    def _circle(img: Image.Image) -> Image.Image:
        s = img.size[0]
        mask = Image.new("L", (s * 4, s * 4), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, s * 4 - 1, s * 4 - 1), fill=255)
        mask = mask.resize((s, s), Image.LANCZOS)
        out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        out.paste(img, (0, 0), mask)
        return out

    @staticmethod
    def _generate(code: str, size: int) -> Image.Image:
        h = hashlib.md5(code.encode()).digest()
        c1 = (60 + h[0] % 150, 60 + h[1] % 150, 140 + h[2] % 110)
        c2 = (80 + h[3] % 150, 40 + h[4] % 120, 160 + h[5] % 90)
        s = size * 4
        grad = Image.new("RGB", (s, s))
        px = grad.load()
        for y in range(s):
            for x in range(s):
                t = (x + y) / (2 * s)
                px[x, y] = tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))
        img = grad.convert("RGBA")
        d = ImageDraw.Draw(img)
        d.ellipse((s * 0.06, s * 0.06, s * 0.94, s * 0.94), outline=(255, 255, 255, 110), width=max(2, s // 28))
        font = None
        for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
            try:
                font = ImageFont.truetype(name, int(s * (0.34 if len(code) == 3 else 0.28)))
                break
            except OSError:
                continue
        font = font or _fallback_font(int(s * 0.34))
        d.text((s / 2, s / 2), code[:3], fill="white", font=font, anchor="mm")
        img = img.resize((size, size), Image.LANCZOS)
        return CurrencyManager._circle(img)
