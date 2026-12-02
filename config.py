"""Central configuration for GlassFX: paths, API settings, theme colours, defaults."""
from __future__ import annotations

from pathlib import Path

APP_NAME = "ZaBir HaSan"
APP_FULL_NAME = "GlassFX 💲 Online Currency Converter System"
VERSION = "1.0.0"
DEVELOPER = "ZaBir HaSan"  # edit to show your own name on the About page

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
BACKGROUNDS_DIR = ASSETS_DIR / "backgrounds"
ICONS_DIR = ASSETS_DIR / "icons"
FLAGS_DIR = ASSETS_DIR / "flags"
DATA_DIR = BASE_DIR / "data"
EXPORT_DIR = BASE_DIR / "exports"
DB_PATH = DATA_DIR / "glassfx.db"

# --- API (Frankfurter v2, no key required) --------------------------------
API_BASE_URL = "https://api.frankfurter.dev/v2"
API_TIMEOUT = (5, 12)          # (connect, read) seconds
API_RETRIES = 2                # extra attempts for transient failures
CURRENCIES_TTL = 24 * 3600     # supported-currency list
RATE_TTL = 5 * 60              # latest rates
HISTORY_TTL = 60 * 60          # historical series that include today
HISTORY_PAST_TTL = 7 * 24 * 3600  # series that end in the past never change much

RATE_DISCLAIMER = (
    "Reference mid-market rates from Frankfurter (central banks and official sources). "
    "They may differ from bank, card and money-transfer provider rates and are not "
    "guaranteed transaction rates."
)

POPULAR_PAIRS = [("USD", "BDT"), ("EUR", "BDT"), ("GBP", "BDT"),
                 ("USD", "EUR"), ("USD", "INR"), ("USD", "JPY")]
DEFAULT_MULTI_TARGETS = ["BDT", "EUR", "GBP", "INR", "JPY", "CAD", "AUD", "CHF"]

# Only used to populate dropdowns when the currency list cannot be fetched and
# nothing is cached yet.  These are codes and names only, never rates.
FALLBACK_CURRENCIES = {
    "USD": "United States Dollar", "EUR": "Euro", "GBP": "British Pound",
    "BDT": "Bangladeshi Taka", "INR": "Indian Rupee", "JPY": "Japanese Yen",
    "CAD": "Canadian Dollar", "AUD": "Australian Dollar", "CHF": "Swiss Franc",
    "CNY": "Chinese Yuan", "SGD": "Singapore Dollar", "AED": "UAE Dirham",
}

DEFAULT_SETTINGS = {
    "default_from": "USD", "default_to": "BDT", "default_amount": "100",
    "decimals": "2", "accent": "#8b5cf6", "background": "Aurora",
    "background_image": "", "font_scale": "Medium", "auto_refresh_minutes": "5",
    "alerts_enabled": "1", "desktop_notifications": "1", "alert_interval_minutes": "15",
    "multi_targets": ",".join(DEFAULT_MULTI_TARGETS),
}

RANGE_DAYS = {"7 Days": 7, "30 Days": 30, "90 Days": 90, "6 Months": 182, "1 Year": 365}

# --- Theme ------------------------------------------------------------------
C = {
    "bg": "#0b0a22", "glass": "#1a1840", "glass_hi": "#262360", "glass_lo": "#141233",
    "border": "#3b3877", "text": "#ffffff", "muted": "#a9a7d6", "dim": "#6d6aa3",
    "accent": "#8b5cf6", "cyan": "#22d3ee", "green": "#34d399", "red": "#fb7185",
    "amber": "#fbbf24", "navy": "#0a1030", "purple": "#2a0f4d", "midnight": "#10113d",
}
BACKGROUND_STYLES = {
    "Aurora": ("#0a1030", "#2a0f4d", "#7c3aed", "#06b6d4"),
    "Midnight": ("#050816", "#0b1a40", "#2563eb", "#22d3ee"),
    "Violet Nebula": ("#12062e", "#3b0f6b", "#a855f7", "#ec4899"),
}
ACCENTS = ["#8b5cf6", "#22d3ee", "#34d399", "#f472b6", "#fbbf24", "#60a5fa"]
FONT_CANDIDATES = ("Inter", "Poppins", "Segoe UI")
FONT_SCALES = {"Small": 0.9, "Medium": 1.0, "Large": 1.15}


def ensure_dirs() -> None:
    for d in (ASSETS_DIR, BACKGROUNDS_DIR, ICONS_DIR, FLAGS_DIR, DATA_DIR,
              EXPORT_DIR / "csv", EXPORT_DIR / "excel", EXPORT_DIR / "pdf"):
        d.mkdir(parents=True, exist_ok=True)
