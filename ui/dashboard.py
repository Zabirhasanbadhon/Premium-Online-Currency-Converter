"""Dashboard: live stats, popular pair rates, charts and recent activity (real API/DB data only)."""
from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta

import config
from core.analytics import date_range_for_days
from core.converter import format_rate
from ui.base_page import Page, fill_table, make_table
from ui.components.buttons import GlassButton
from ui.components.charts import ChartPanel
from ui.components.common import C, make_label, reflow
from ui.components.glass_card import GlassCard


class DashboardPage(Page):
    key, title = "dashboard", "Dashboard"
    subtitle = "Your currency activity and live reference rates"

    def build(self):
        tiles = tk.Frame(self.body, bg=C["bg"])
        tiles.pack(fill="x")
        self.tile_vals = {}
        for i, (name, color) in enumerate([("Total Conversions", C["cyan"]), ("Supported Currencies", C["accent"]),
                                           ("Favorite Currencies", C["amber"]), ("Last API Update", C["green"])]):
            card, lb = self.stat_tile(tiles, name, "—", color)
            card.grid(row=0, column=i, sticky="nsew", padx=6, pady=6)
            tiles.grid_columnconfigure(i, weight=1, uniform="t")
            self.tile_vals[name] = lb

        rc = self.card(radius=24)
        rc.pack(fill="x", padx=6, pady=6)
        head = tk.Frame(rc.body, bg=C["glass"])
        head.pack(fill="x")
        make_label(head, "Exchange Rate Overview", 13, True).pack(side="left")
        self.api_dot = make_label(head, "● Checking…", 10, True, C["amber"])
        self.api_dot.pack(side="right", padx=(12, 0))
        GlassButton(head, "⟳ Refresh", lambda: self.refresh(True), "ghost", 100, 34, 10).pack(side="right")
        self.pair_grid = tk.Frame(rc.body, bg=C["glass"])
        self.pair_grid.pack(fill="x", pady=(12, 0))
        self.pair_tiles = {}
        for b, q in config.POPULAR_PAIRS:
            t = tk.Frame(self.pair_grid, bg=C["glass_lo"], padx=14, pady=10)
            make_label(t, f"{b} / {q}", 10, True, C["muted"]).pack(anchor="w")
            val = make_label(t, "…", 16, True, C["text"]); val.pack(anchor="w")
            sub = make_label(t, "", 8, color=C["dim"]); sub.pack(anchor="w")
            self.pair_tiles[(b, q)] = (t, val, sub)
        self.pair_grid.bind("<Configure>", lambda e: reflow(self.pair_grid, [t[0] for t in self.pair_tiles.values()], 190, 10))
        make_label(rc.body, config.RATE_DISCLAIMER, 8, color=C["dim"], wraplength=900, justify="left").pack(anchor="w", pady=(10, 0))

        tc = self.card(radius=24)
        tc.pack(fill="x", padx=6, pady=6)
        self.trend = ChartPanel(tc.body, (8, 3), "USD / BDT - last 30 days")
        self.trend.pack(fill="x")
        self.trend.canvas.get_tk_widget().configure(height=260)
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x")
        row.grid_columnconfigure((0, 1), weight=1, uniform="ch")
        c1, c2 = self.card(row, radius=24), self.card(row, radius=24)
        c1.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        c2.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        self.activity = ChartPanel(c1.body, (4, 2.8), "Conversion activity (14 days)")
        self.activity.pack(fill="x"); self.activity.canvas.get_tk_widget().configure(height=230)
        self.pairs_chart = ChartPanel(c2.body, (4, 2.8), "Popular currency pairs")
        self.pairs_chart.pack(fill="x"); self.pairs_chart.canvas.get_tk_widget().configure(height=230)

        sc = self.card(radius=24)
        sc.pack(fill="x", padx=6, pady=6)
        make_label(sc.body, "Recent Conversion Statistics", 13, True).pack(anchor="w")
        self.stats_line = make_label(sc.body, "", 10, color=C["muted"], justify="left")
        self.stats_line.pack(anchor="w", pady=(6, 0))

        ac = self.card(radius=24)
        ac.pack(fill="x", padx=6, pady=(6, 20))
        make_label(ac.body, "Recent Activity", 13, True).pack(anchor="w", pady=(0, 8))
        wrap, self.tree = make_table(ac.body, [("date", "Date", 150, "w"), ("from", "From", 70, "center"),
                                                ("to", "To", 70, "center"), ("amount", "Amount", 130, "e"),
                                                ("conv", "Converted", 150, "e"), ("rate", "Rate", 120, "e")], 8)
        wrap.pack(fill="x")

    def on_show(self, **_):
        self.refresh(False)

    def refresh(self, force=True):
        self._load_db()
        pairs = list(config.POPULAR_PAIRS)
        start, end = date_range_for_days(30)

        def work():
            rates, stale, errors = self.app.api.get_pair_rates(pairs, force=force)
            try:
                hist = self.app.api.get_history("USD", "BDT", start, end, force=force)
            except Exception as exc:  # chart failure must not hide the rates
                hist = str(exc)
            return rates, stale, hist
        self.app.run_async(work, self._loaded, self._load_failed, quiet=not force)

    def _load_db(self):
        db, m = self.app.db, self.app.currencies
        stats = db.conversion_stats(14)
        self.tile_vals["Total Conversions"].configure(text=f"{stats['total']:,}")
        self.tile_vals["Supported Currencies"].configure(text=str(len(m.currencies)))
        self.tile_vals["Favorite Currencies"].configure(text=str(len(db.favorites())))
        self.tile_vals["Last API Update"].configure(text=self.app.api.last_success_text()[5:16] if self.app.api.last_success else "Never", font=("Segoe UI", 14, "bold"))
        days = [(date.today() - timedelta(days=i)).isoformat() for i in range(13, -1, -1)]
        counts = [stats["per_day"].get(d, 0) for d in days]
        if stats["total"] == 0:
            self.activity.message("No conversions yet.\nUse the converter to see activity here.")
            self.pairs_chart.message("No conversions yet.")
        else:
            self.activity.bars([d[5:] for d in days], counts, colors=[C["accent"]] * 14, fmt="{:.0f}")
            self.activity.ax.set_xticks(range(0, 14, 2))
            self.activity.ax.set_xticklabels([days[i][5:] for i in range(0, 14, 2)])
            self.pairs_chart.bars([p["pair"] for p in stats["pairs"]], [p["n"] for p in stats["pairs"]],
                                  colors=[C["cyan"]] * len(stats["pairs"]), horizontal=True, fmt="{:.0f}")
            self.pairs_chart.fig.subplots_adjust(left=0.22)
        top = stats["pairs"][0]["pair"] if stats["pairs"] else "—"
        self.stats_line.configure(text=f"Conversions today: {stats['today']}     •     Distinct pairs used: "
                                       f"{stats['distinct_pairs']}     •     Most used pair: {top}")
        rows, _ = db.query_conversions(limit=8)
        fill_table(self.tree, [(r["created_at"], r["from_currency"], r["to_currency"], r["amount"],
                                r["converted"], r["rate"][:12]) for r in rows])

    def _loaded(self, data):
        rates, stale, hist = data
        for pair, (_, val, sub) in self.pair_tiles.items():
            if pair in rates:
                r, d = rates[pair]
                val.configure(text=format_rate(r), fg=C["text"])
                sub.configure(text=f"as of {d}")
            else:
                val.configure(text="n/a", fg=C["red"]); sub.configure(text="rate unavailable")
        self.api_dot.configure(text="● Offline - cached data" if stale else "● API connected",
                               fg=C["amber"] if stale else C["green"])
        if isinstance(hist, str):
            self.trend.message(f"Trend unavailable: {hist}")
        else:
            self.trend.line(hist)
            self.trend.ax.set_title("USD / BDT - last 30 days", fontsize=10, loc="left", pad=10, fontweight="bold", color="white")
            self.trend.draw()
        self.tile_vals["Last API Update"].configure(text=self.app.api.last_success_text()[5:16])

    def _load_failed(self, exc):
        self.api_dot.configure(text="● Offline", fg=C["red"])
        for _, val, sub in self.pair_tiles.values():
            val.configure(text="—", fg=C["dim"]); sub.configure(text="offline")
        self.trend.message(f"Trend unavailable: {exc}")
