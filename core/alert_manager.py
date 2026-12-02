"""Target-rate alerts: periodic evaluation and desktop notifications."""
from __future__ import annotations

import subprocess
import sys
from collections import defaultdict
from decimal import Decimal
from typing import Callable

from api.currency_api import ApiError, CurrencyAPI
from database.database import Database


def desktop_notify(title: str, message: str) -> bool:
    """Show a Windows balloon notification without extra dependencies. Returns success."""
    if sys.platform != "win32":
        return False
    esc = lambda s: s.replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Windows.Forms;"
        "$n=New-Object System.Windows.Forms.NotifyIcon;"
        "$n.Icon=[System.Drawing.SystemIcons]::Information;$n.Visible=$true;"
        f"$n.ShowBalloonTip(8000,'{esc(title)}','{esc(message)}',[System.Windows.Forms.ToolTipIcon]::Info);"
        "Start-Sleep -Seconds 9;$n.Dispose()")
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                         creationflags=0x08000000)  # CREATE_NO_WINDOW
        return True
    except OSError:
        return False


def is_triggered(rate: Decimal, target: Decimal, direction: str) -> bool:
    return rate >= target if direction == "above" else rate <= target


class AlertManager:
    def __init__(self, db: Database, api: CurrencyAPI):
        self.db, self.api = db, api

    def check_all(self, on_trigger: Callable[[dict, Decimal], None] | None = None) -> list[tuple[dict, Decimal]]:
        """Evaluate enabled alerts with one request per base currency (rates are cached)."""
        alerts = self.db.alerts(only_enabled=True)
        by_base = defaultdict(list)
        for a in alerts:
            by_base[a["base"]].append(a)
        fired = []
        for base, items in by_base.items():
            try:
                rates, _, stale = self.api.get_rates(base, [a["quote"] for a in items])
            except ApiError:
                continue
            for a in items:
                rate = rates.get(a["quote"])
                if rate is None:
                    continue
                hit = (not stale) and is_triggered(rate, Decimal(a["target"]), a["direction"])
                self.db.mark_alert(a["id"], hit)
                if hit:
                    fired.append((a, rate))
                    if on_trigger:
                        on_trigger(a, rate)
        return fired
