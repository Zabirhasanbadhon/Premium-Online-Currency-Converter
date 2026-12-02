"""Exchange Rate Analytics page."""
from __future__ import annotations

import tkinter as tk
from datetime import date, datetime

import config
from core.analytics import compute_stats, date_range_for_days
from core.converter import format_rate
from decimal import Decimal
from ui.base_page import Page
from ui.components.buttons import GlassButton, Segmented
from ui.components.charts import ChartPanel
from ui.components.common import C, Spinner, make_label
from ui.components.dropdown import CurrencyDropdown
from ui.components.inputs import GlassEntry

RANGES = list(config.RANGE_DAYS) + ["Custom"]


class AnalyticsPage(Page):
    key, title = "analytics", "Exchange Rate Analytics"
    subtitle = "Historical reference rates, statistics and trend"

    def build(self):
        self._init = False
        top = self.card(radius=24)
        top.pack(fill="x", padx=6, pady=6)
        row = tk.Frame(top.body, bg=C["glass"])
        row.pack(fill="x")
        self.base = CurrencyDropdown(row, self.app.currencies, "USD", width=250)
        self.base.pack(side="left")
        make_label(row, "→", 16, True, C["muted"]).pack(side="left", padx=12)
        self.quote = CurrencyDropdown(row, self.app.currencies, "BDT", width=250)
        self.quote.pack(side="left")
        self.spinner = Spinner(row, 24)
        self.spinner.pack(side="right", padx=8)
        GlassButton(row, "Load", self.load, "primary", 90, 40).pack(side="right")
        r2 = tk.Frame(top.body, bg=C["glass"])
        r2.pack(fill="x", pady=(14, 0))
        self.seg = Segmented(r2, RANGES, self._range_changed, "30 Days")
        self.seg.pack(side="left")
        self.custom = tk.Frame(r2, bg=C["glass"])
        make_label(self.custom, "From", 9, color=C["muted"]).pack(side="left", padx=(16, 4))
        self.d0 = GlassEntry(self.custom, 12, 10)
        self.d0.pack(side="left")
        make_label(self.custom, "To", 9, color=C["muted"]).pack(side="left", padx=(10, 4))
        self.d1 = GlassEntry(self.custom, 12, 10)
        self.d1.pack(side="left")
        make_label(self.custom, "YYYY-MM-DD", 8, color=C["dim"]).pack(side="left", padx=8)
        self.d1.set(date.today().isoformat())
        self.d0.set(date_range_for_days(30)[0])

        tiles = tk.Frame(self.body, bg=C["bg"])
        tiles.pack(fill="x")
        self.t = {}
        for i, (name, color) in enumerate([("Highest", C["green"]), ("Lowest", C["red"]), ("Average", C["cyan"]),
                                           ("Change", C["amber"]), ("Trend", C["accent"])]):
            card, lb = self.stat_tile(tiles, name, "—", color)
            card.grid(row=0, column=i, sticky="nsew", padx=6, pady=6)
            tiles.grid_columnconfigure(i, weight=1, uniform="a")
            self.t[name] = lb
        cc = self.card(radius=24)
        cc.pack(fill="x", padx=6, pady=6)
        self.chart = ChartPanel(cc.body, (9, 4), "Rate history")
        self.chart.pack(fill="x")
        self.chart.canvas.get_tk_widget().configure(height=380)
        self.chart.message("Choose a pair and a period, then press Load.")
        self.note = make_label(cc.body, "Green dot = highest, red dot = lowest, dashed line = average. " + "Reference rates only.",
                               8, color=C["dim"])
        self.note.pack(anchor="w", pady=(6, 0))

    def _range_changed(self, value):
        if value == "Custom":
            self.custom.pack(side="left")
        else:
            self.custom.pack_forget()
            self.load()

    def on_show(self, base=None, quote=None, **_):
        if base:
            self.base.set(base)
        if quote:
            self.quote.set(quote)
        if not self._init:
            self._init = True
            self.base.set(self.app.db.get_setting("default_from"))
            self.quote.set(self.app.db.get_setting("default_to"))
            self.load()

    def load(self, force=False):
        b, q, rng = self.base.get(), self.quote.get(), self.seg.get()
        if b == q:
            self.app.toast("Choose two different currencies.", "warning")
            return
        if rng == "Custom":
            start, end = self.d0.get().strip(), self.d1.get().strip()
        else:
            start, end = date_range_for_days(config.RANGE_DAYS[rng])
        self.spinner.start()

        def work():
            series = self.app.api.get_history(b, q, start, end, force=force)
            return series, compute_stats(series)
        self.app.run_async(work, lambda r: self._show(b, q, rng, *r), self._fail)

    def _fail(self, exc):
        self.spinner.stop()
        self.chart.message(str(exc))
        for lb in self.t.values():
            lb.configure(text="—")
        self.app.toast(str(exc), "error")

    def _show(self, b, q, rng, series, s):
        self.spinner.stop()
        self.t["Highest"].configure(text=f"{s.high:,.4f}")
        self.t["Lowest"].configure(text=f"{s.low:,.4f}")
        self.t["Average"].configure(text=f"{s.average:,.4f}")
        self.t["Change"].configure(text=f"{s.pct_change:+.2f}%", fg=C["green"] if s.pct_change >= 0 else C["red"])
        arrow = {"Rising": "▲ Rising", "Falling": "▼ Falling", "Stable": "■ Stable"}[s.trend]
        self.t["Trend"].configure(text=arrow)
        self.chart.line(series)
        self.chart.ax.set_title(f"{b} / {q}  -  {rng}  ({s.points} points; high {s.high_date}, low {s.low_date})",
                                fontsize=10, loc="left", pad=10, fontweight="bold", color="white")
        self.chart.draw()

    def refresh(self, force=True):
        self.load(force=True)
