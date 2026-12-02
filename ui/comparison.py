"""Currency Comparison page: one base vs many targets."""
from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta

import config
from core.analytics import rank_by
from core.converter import format_rate
from ui.base_page import Page, fill_table, make_table
from ui.components.buttons import GlassButton, Segmented
from ui.components.charts import ChartPanel
from ui.components.common import C, Spinner, make_label
from ui.components.dropdown import CurrencyDropdown

DEFAULTS = ["EUR", "GBP", "INR", "JPY", "CAD", "AUD", "CHF", "BDT"]
SORTS = ["Rate ↓", "Rate ↑", "30d change ↓", "Code A–Z"]


class ComparisonPage(Page):
    key, title = "comparison", "Currency Comparison"
    subtitle = "Compare one base currency against many targets"

    def build(self):
        self.targets = list(DEFAULTS)
        self.rows = []
        top = self.card(radius=24)
        top.pack(fill="x", padx=6, pady=6)
        r = tk.Frame(top.body, bg=C["glass"])
        r.pack(fill="x")
        make_label(r, "Base", 9, True, C["muted"]).pack(side="left", padx=(0, 8))
        self.base = CurrencyDropdown(r, self.app.currencies, "USD", width=250)
        self.base.pack(side="left")
        make_label(r, "Add target", 9, True, C["muted"]).pack(side="left", padx=(24, 8))
        self.adder = CurrencyDropdown(r, self.app.currencies, "EUR", width=230, command=self.add_target)
        self.adder.pack(side="left")
        self.spinner = Spinner(r, 24)
        self.spinner.pack(side="right", padx=8)
        GlassButton(r, "Compare", lambda: self.load(False), "primary", 110, 40).pack(side="right")
        self.chips = tk.Frame(top.body, bg=C["glass"])
        self.chips.pack(fill="x", pady=(14, 0))
        r2 = tk.Frame(top.body, bg=C["glass"])
        r2.pack(fill="x", pady=(14, 0))
        make_label(r2, "Sort", 9, True, C["muted"]).pack(side="left", padx=(0, 8))
        self.sort = Segmented(r2, SORTS, lambda v: self._render(), SORTS[0])
        self.sort.pack(side="left")

        tc = self.card(radius=24)
        tc.pack(fill="x", padx=6, pady=6)
        make_label(tc.body, "Ranking", 13, True).pack(anchor="w", pady=(0, 8))
        wrap, self.tree = make_table(tc.body, [("rank", "#", 50, "center"), ("code", "Currency", 90, "center"),
                                                ("name", "Name", 260, "w"), ("rate", "Rate", 150, "e"),
                                                ("chg", "30-day move", 130, "e"), ("date", "Rate date", 110, "center")], 9)
        wrap.pack(fill="x")
        row = tk.Frame(self.body, bg=C["bg"])
        row.pack(fill="x")
        row.grid_columnconfigure((0, 1), weight=1, uniform="c")
        a, b = self.card(row, radius=24), self.card(row, radius=24)
        a.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        b.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        self.rate_chart = ChartPanel(a.body, (4.4, 3.2), "Exchange rates (log scale)")
        self.rate_chart.pack(fill="x"); self.rate_chart.canvas.get_tk_widget().configure(height=300)
        self.move_chart = ChartPanel(b.body, (4.4, 3.2), "30-day percentage movement")
        self.move_chart.pack(fill="x"); self.move_chart.canvas.get_tk_widget().configure(height=300)
        self.rate_chart.message("Press Compare to load rates.")
        self.move_chart.message("Press Compare to load rates.")
        self._chips()

    def _chips(self):
        for w in self.chips.winfo_children():
            w.destroy()
        for c in self.targets:
            chip = tk.Frame(self.chips, bg=C["glass_hi"], padx=10, pady=4)
            chip.pack(side="left", padx=(0, 6), pady=3)
            make_label(chip, c, 10, True).pack(side="left")
            x = tk.Label(chip, text="✕", font=("Segoe UI", 9), fg=C["muted"], bg=C["glass_hi"], cursor="hand2")
            x.pack(side="left", padx=(8, 0))
            x.bind("<Button-1>", lambda e, code=c: self.remove_target(code))

    def add_target(self, code):
        if code == self.base.get():
            self.app.toast("The base currency cannot be a target.", "warning")
        elif code not in self.targets:
            self.targets.append(code)
            self._chips()

    def remove_target(self, code):
        self.targets.remove(code)
        self._chips()

    def on_show(self, **_):
        if not self.rows:
            self.base.set(self.app.db.get_setting("default_from"))
            self.targets = [t for t in DEFAULTS if t != self.base.get()]
            self._chips()
            self.load(False)

    def load(self, force):
        base = self.base.get()
        targets = [t for t in self.targets if t != base]
        if not targets:
            self.app.toast("Add at least one target currency.", "warning")
            return
        past = (date.today() - timedelta(days=30)).isoformat()
        self.spinner.start()

        def work():
            now, d, stale = self.app.api.get_rates(base, targets, force=force)
            try:
                then, _, _ = self.app.api.get_rates(base, targets, on_date=past, force=force)
            except Exception:
                then = {}
            return now, d, then
        self.app.run_async(work, lambda r: self._loaded(base, *r), self._fail)

    def _fail(self, exc):
        self.spinner.stop()
        self.app.toast(str(exc), "error")

    def _loaded(self, base, now, rdate, then):
        self.spinner.stop()
        m = self.app.currencies
        self.rows = []
        for q, r in now.items():
            chg = (float(r / then[q]) - 1) * 100 if q in then else None
            self.rows.append({"code": q, "name": m.name(q), "rate": float(r), "rate_text": format_rate(r),
                              "chg": chg, "date": rdate})
        self.base_code = base
        self._render()

    def _render(self):
        if not self.rows:
            return
        mode = self.sort.get()
        if mode == "Rate ↓":
            rows = rank_by(self.rows, "rate", True)
        elif mode == "Rate ↑":
            rows = rank_by(self.rows, "rate", False)
        elif mode == "30d change ↓":
            rows = rank_by(self.rows, "chg", True)
        else:
            rows = rank_by(self.rows, "code", False)
        fill_table(self.tree, [(r["rank"], r["code"], r["name"], r["rate_text"],
                                f"{r['chg']:+.2f}%" if r["chg"] is not None else "n/a", r["date"]) for r in rows])
        codes = [r["code"] for r in rows]
        self.rate_chart.bars(codes, [r["rate"] for r in rows], [C["accent"]] * len(rows), log=True, fmt="{:,.3g}")
        self.rate_chart.ax.set_title(f"1 {self.base_code} in each currency (log scale)", fontsize=10, loc="left",
                                     pad=10, fontweight="bold", color="white")
        moves = [(r["code"], r["chg"]) for r in rows if r["chg"] is not None]
        if moves:
            self.move_chart.bars([m[0] for m in moves], [m[1] for m in moves],
                                 [C["green"] if m[1] >= 0 else C["red"] for m in moves], fmt="{:+.1f}%")
            self.move_chart.ax.axhline(0, color=C["border"], linewidth=0.8)
            self.move_chart.ax.set_title(f"{self.base_code}: 30-day movement vs each currency", fontsize=10, loc="left",
                                         pad=10, fontweight="bold", color="white")
            self.move_chart.draw()
        else:
            self.move_chart.message("30-day comparison data unavailable.")
        self.rate_chart.draw()

    def refresh(self, force=True):
        self.load(True)
