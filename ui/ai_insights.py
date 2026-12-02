"""AI Insights: trend classification, anomaly detection and experimental forecasting."""
from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta

import numpy as np

from ml.anomaly_detection import detect_anomalies
from ml.features import InsufficientDataError
from ml.trend_classification import classify_trend
from ml.trend_prediction import forecast_trend
from ui.base_page import Page, fill_table, make_table
from ui.components.buttons import GlassButton, Segmented
from ui.components.charts import ChartPanel
from ui.components.common import C, Spinner, make_label
from ui.components.dropdown import CurrencyDropdown

WINDOWS = {"1 Year": 365, "2 Years": 730, "3 Years": 1095}


class AIInsightsPage(Page):
    key, title = "insights", "AI Insights"
    subtitle = "Experimental machine-learning analysis of historical rates"

    def build(self):
        warn = self.card(radius=20, pad=14, fill="#2a2140")
        warn.pack(fill="x", padx=6, pady=6)
        make_label(warn.body, "⚠  Analytical aid only. ML output is never used for conversions and is not financial advice. "
                   "Exchange rates are very hard to forecast; every forecast below is experimental.", 9, color=C["amber"],
                   bg="#2a2140", wraplength=980, justify="left").pack(anchor="w")
        top = self.card(radius=24)
        top.pack(fill="x", padx=6, pady=6)
        r = tk.Frame(top.body, bg=C["glass"])
        r.pack(fill="x")
        self.base = CurrencyDropdown(r, self.app.currencies, "USD", width=240); self.base.pack(side="left")
        make_label(r, "→", 16, True, C["muted"]).pack(side="left", padx=10)
        self.quote = CurrencyDropdown(r, self.app.currencies, "EUR", width=240); self.quote.pack(side="left")
        self.spinner = Spinner(r, 24); self.spinner.pack(side="right", padx=8)
        GlassButton(r, "Run analysis", self.run, "primary", 140, 42).pack(side="right")
        r2 = tk.Frame(top.body, bg=C["glass"]); r2.pack(fill="x", pady=(14, 0))
        make_label(r2, "History", 9, True, C["muted"]).pack(side="left", padx=(0, 8))
        self.win = Segmented(r2, list(WINDOWS), None, "2 Years"); self.win.pack(side="left")
        make_label(r2, "Horizon (trading days)", 9, True, C["muted"]).pack(side="left", padx=(24, 8))
        self.hor = Segmented(r2, ["3", "5", "10"], None, "5"); self.hor.pack(side="left")
        self.status = make_label(top.body, "Pick a pair and press Run analysis.", 9, color=C["muted"], wraplength=980, justify="left")
        self.status.pack(anchor="w", pady=(12, 0))

        cc = self.card(radius=24); cc.pack(fill="x", padx=6, pady=6)
        self.chart = ChartPanel(cc.body, (9, 3.6), "Rate history, anomalies and experimental estimate")
        self.chart.pack(fill="x"); self.chart.canvas.get_tk_widget().configure(height=340)
        self.chart.message("Run an analysis to see results.")

        row = tk.Frame(self.body, bg=C["bg"]); row.pack(fill="x")
        row.grid_columnconfigure((0, 1), weight=1, uniform="m")
        self.c_trend, self.c_fc = self.card(row, radius=24), self.card(row, radius=24)
        self.c_trend.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        self.c_fc.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        self.trend_lbl = self._block(self.c_trend, "A. Trend classification")
        self.fc_lbl = self._block(self.c_fc, "C. Experimental trend forecast")
        ac = self.card(radius=24); ac.pack(fill="x", padx=6, pady=(6, 20))
        make_label(ac.body, "B. Anomaly detection (Isolation Forest)", 13, True).pack(anchor="w")
        self.an_lbl = make_label(ac.body, "", 9, color=C["muted"], wraplength=980, justify="left")
        self.an_lbl.pack(anchor="w", pady=(4, 8))
        wrap, self.tree = make_table(ac.body, [("date", "Date", 120, "center"), ("rate", "Rate", 140, "e"),
                                                ("chg", "Daily change", 130, "e"), ("score", "Anomaly score", 130, "e")], 6)
        wrap.pack(fill="x")

    def _block(self, card, title):
        make_label(card.body, title, 13, True).pack(anchor="w")
        lb = make_label(card.body, "—", 10, color=C["muted"], justify="left", wraplength=470, anchor="w")
        lb.pack(anchor="w", pady=(8, 0), fill="x")
        return lb

    def on_show(self, **_):
        pass

    def run(self):
        b, q = self.base.get(), self.quote.get()
        if b == q:
            self.app.toast("Choose two different currencies.", "warning")
            return
        end = date.today()
        start = (end - timedelta(days=WINDOWS[self.win.get()])).isoformat()
        h = int(self.hor.get())
        self.spinner.start()
        self.status.configure(text="Downloading history and training models…", fg=C["muted"])

        def work():
            hist = self.app.api.get_history(b, q, start, end.isoformat())
            out = {"hist": hist}
            for name, fn in (("trend", lambda: classify_trend(hist, h)), ("anom", lambda: detect_anomalies(hist)),
                             ("fc", lambda: forecast_trend(hist, h))):
                try:
                    out[name] = fn()
                except InsufficientDataError as exc:
                    out[name] = str(exc)
            return out
        self.app.run_async(work, lambda o: self._show(b, q, h, o), self._fail)

    def _fail(self, exc):
        self.spinner.stop()
        self.status.configure(text=str(exc), fg=C["red"])
        self.app.toast(str(exc), "error")

    def _show(self, b, q, h, o):
        self.spinner.stop()
        hist = o["hist"]
        self.status.configure(text=f"{b}/{q}: {len(hist)} daily observations from the API ({hist[0][0]} to {hist[-1][0]}).",
                              fg=C["muted"])
        # trend
        t = o["trend"]
        if isinstance(t, str):
            self.trend_lbl.configure(text=f"Not available: {t}", fg=C["amber"])
        else:
            m = t.metrics
            share = "   ".join(f"{k} {v * 100:.0f}%" for k, v in t.class_share.items())
            self.trend_lbl.configure(fg=C["text"], text=(
                f"Current reading:  {t.current_label.upper()}  (next ~{t.horizon} trading days)\n"
                f"'Stable' band: ±{t.threshold_pct:.2f}% (from training data only)\n"
                f"Historical mix:  {share}\n\n"
                f"Out-of-sample (chronological hold-out, {t.test_rows} rows):\n"
                f"  accuracy {m['accuracy'] * 100:.1f}%  |  balanced {m['balanced_accuracy'] * 100:.1f}%  |  macro-F1 {m['macro_f1']:.2f}\n"
                f"  majority-class baseline {m['baseline_accuracy'] * 100:.1f}%\n\n{t.note}"))
        # forecast
        f = o["fc"]
        if isinstance(f, str):
            self.fc_lbl.configure(text=f"Not available: {f}", fg=C["amber"])
        else:
            m = f.metrics
            verdict = ("Model error is lower than the naive 'no change' baseline on the hold-out period."
                       if f.beats_baseline else
                       "Model does NOT beat the naive 'no change' baseline on the hold-out period - treat the estimate as noise.")
            self.fc_lbl.configure(fg=C["text"], text=(
                f"Latest API rate ({f.last_date}):  {f.last_rate:,.4f}\n"
                f"EXPERIMENTAL estimate in {f.horizon} trading days:  {f.estimated_rate:,.4f}  ({f.estimated_change_pct:+.2f}%)\n\n"
                f"Hold-out metrics ({f.test_rows} rows, trained on {f.train_rows} earlier rows):\n"
                f"  MAE {m['mae_pct']:.2f}%  |  RMSE {m['rmse_pct']:.2f}%  |  naive MAE {m['baseline_mae_pct']:.2f}%\n"
                f"  direction hit-rate {m['directional_accuracy'] * 100:.1f}%\n{verdict}\n\n{f.note}"))
        # anomalies
        a = o["anom"]
        if isinstance(a, str):
            self.an_lbl.configure(text=f"Not available: {a}")
            fill_table(self.tree, [])
        else:
            tb = a.table
            self.an_lbl.configure(text=f"{len(tb)} unusual days flagged out of {a.total_points} "
                                       f"(expected contamination {a.contamination * 100:.0f}%). Lower score = more unusual.")
            fill_table(self.tree, [(d.strftime("%Y-%m-%d"), f"{r:,.4f}", f"{c:+.2f}%", f"{s:.3f}")
                                   for d, r, c, s in zip(tb["date"], tb["rate"], tb["change_pct"], tb["score"])])
        # chart
        ax, xs, ys = self.chart.line(hist, show_avg=False, mark_extremes=False)
        from datetime import datetime as dt
        if not isinstance(a, str) and len(a.table):
            ax.scatter([d.to_pydatetime() for d in a.table["date"]], a.table["rate"], color=C["red"], s=26, zorder=5, label="Anomaly")
        if not isinstance(f, str):
            nxt = xs[-1] + timedelta(days=int(f.horizon * 1.4))
            ax.plot([xs[-1], nxt], [ys[-1], f.estimated_rate], color=C["amber"], linestyle="--", marker="o", ms=4,
                    label="Experimental estimate")
        ax.legend(facecolor=C["glass"], edgecolor=C["border"], labelcolor=C["muted"], fontsize=8, loc="upper left")
        ax.set_title(f"{b} / {q}: API history (line), anomalies (red), experimental estimate (dashed)", fontsize=10,
                     loc="left", pad=10, fontweight="bold", color="white")
        self.chart.draw()
