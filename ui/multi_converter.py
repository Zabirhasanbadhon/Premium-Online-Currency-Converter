"""Multi-currency converter: one amount into many currencies."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from decimal import Decimal
from tkinter import filedialog

import config
from core import report_generator as rg
from core.converter import ValidationError, format_money, format_rate, parse_amount, Converter
from ui.base_page import Page
from ui.components.buttons import GlassButton
from ui.components.common import C, Spinner, badge_photo, make_label, reflow
from ui.components.dropdown import CurrencyDropdown
from ui.components.inputs import GlassEntry


class MultiConverterPage(Page):
    key, title = "multi", "Multi-Currency Converter"
    subtitle = "Convert one amount into many currencies at once"

    def build(self):
        self.targets = [c for c in self.app.db.get_setting("multi_targets").split(",") if c]
        self.results, self.cards, self._init = {}, [], False
        top = self.card(radius=24)
        top.pack(fill="x", padx=6, pady=6)
        r = tk.Frame(top.body, bg=C["glass"])
        r.pack(fill="x")
        self.amount = GlassEntry(r, 14, 18)
        self.amount.pack(side="left")
        self.amount.bind_return(self.convert)
        self.base = CurrencyDropdown(r, self.app.currencies, "USD", width=260)
        self.base.pack(side="left", padx=12)
        GlassButton(r, "Convert", self.convert, "primary", 110, 42).pack(side="left")
        self.spinner = Spinner(r, 24)
        self.spinner.pack(side="left", padx=10)
        r2 = tk.Frame(top.body, bg=C["glass"])
        r2.pack(fill="x", pady=(14, 0))
        make_label(r2, "Add currency", 9, True, C["muted"]).pack(side="left", padx=(0, 8))
        self.adder = CurrencyDropdown(r2, self.app.currencies, "EUR", width=250, command=self.add_target)
        self.adder.pack(side="left")
        GlassButton(r2, "Export Excel", lambda: self.export("xlsx"), "ghost", 120, 38, 10).pack(side="right")
        GlassButton(r2, "Export CSV", lambda: self.export("csv"), "ghost", 110, 38, 10).pack(side="right", padx=8)
        GlassButton(r2, "Copy all", self.copy_all, "cyan", 100, 38, 10).pack(side="right")
        self.grid = tk.Frame(self.body, bg=C["bg"])
        self.grid.pack(fill="x", pady=6)
        self.grid.bind("<Configure>", lambda e: reflow(self.grid, self.cards, 270, 12))
        make_label(self.body, config.RATE_DISCLAIMER, 8, color=C["dim"], wraplength=900, justify="left").pack(anchor="w", padx=10, pady=(0, 20))

    def on_show(self, **_):
        if not self._init:
            self._init = True
            self.amount.set(self.app.db.get_setting("default_amount"))
            self.base.set(self.app.db.get_setting("default_from"))
            self._cards()

    def add_target(self, code):
        if code == self.base.get():
            self.app.toast("The base currency is already the source.", "warning")
        elif code in self.targets:
            self.app.toast(f"{code} is already in the list.", "info")
        else:
            self.targets.append(code)
            self._save()
            self.convert() if self.results else self._cards()

    def remove(self, code):
        self.targets.remove(code)
        self.results.pop(code, None)
        self._save()
        self._cards()

    def _save(self):
        self.app.db.set_setting("multi_targets", ",".join(self.targets))

    def convert(self):
        try:
            amount = parse_amount(self.amount.get())
        except ValidationError as exc:
            self.app.toast(str(exc), "warning")
            return
        base = self.base.get()
        targets = [t for t in self.targets if t != base]
        if not targets:
            self.app.toast("Add at least one target currency.", "warning")
            return
        self.spinner.start()

        def work():
            rates, d, stale = self.app.api.get_rates(base, targets)
            places = self.app.converter.places()
            return amount, base, rates, d, stale, Converter.convert_many(amount, rates, places), places
        self.app.run_async(work, self._done, lambda e: (self.spinner.stop(), self.app.toast(str(e), "error")))

    def _done(self, data):
        self.spinner.stop()
        amount, base, rates, d, stale, converted, places = data
        self.meta = (amount, base, d, places)
        self.results = {q: (converted[q], rates[q]) for q in converted}
        if stale:
            self.app.toast("Offline: showing last saved rates.", "warning")
        self._cards()

    def _cards(self):
        for c in self.cards:
            c.destroy()
        self.cards = []
        m = self.app.currencies
        for code in self.targets:
            if code == self.base.get():
                continue
            card = self.card(self.grid, radius=20, pad=14)
            self.cards.append(card)
            head = tk.Frame(card.body, bg=C["glass"])
            head.pack(fill="x")
            ph = badge_photo(m, code, 30)
            lb = tk.Label(head, image=ph, bg=C["glass"]); lb.image = ph
            lb.pack(side="left")
            make_label(head, f"  {code}", 13, True).pack(side="left")
            x = tk.Label(head, text="✕", fg=C["muted"], bg=C["glass"], cursor="hand2", font=("Segoe UI", 10))
            x.pack(side="right")
            x.bind("<Button-1>", lambda e, c=code: self.remove(c))
            make_label(card.body, m.name(code), 8, color=C["dim"]).pack(anchor="w")
            if code in self.results:
                val, rate = self.results[code]
                places = self.meta[3]
                make_label(card.body, f"{m.symbol(code)} {format_money(val, places)}", 17, True, C["cyan"]).pack(anchor="w", pady=(8, 0))
                make_label(card.body, f"1 {self.meta[1]} = {format_rate(rate)} {code}", 8, color=C["muted"]).pack(anchor="w")
                GlassButton(card.body, "Copy", lambda c=code: self.copy_one(c), "ghost", 70, 28, 9).pack(anchor="w", pady=(8, 0))
            else:
                make_label(card.body, "—", 17, True, C["dim"]).pack(anchor="w", pady=(8, 0))
        reflow(self.grid, self.cards, 270, 12)

    def _line(self, code):
        val, _ = self.results[code]
        return f"{format_money(self.meta[0], 2)} {self.meta[1]} = {format_money(val, self.meta[3])} {code}"

    def copy_one(self, code):
        self.clipboard_clear(); self.clipboard_append(self._line(code))
        self.app.toast(f"Copied {code} result", "success")

    def copy_all(self):
        if not self.results:
            self.app.toast("Convert an amount first.", "warning")
            return
        self.clipboard_clear()
        self.clipboard_append("\n".join(self._line(c) for c in self.targets if c in self.results))
        self.app.toast("All results copied", "success")

    def export(self, kind):
        if not self.results:
            self.app.toast("Convert an amount first.", "warning")
            return
        amount, base, d, places = self.meta
        headers = ["Source", "Amount", "Target", "Converted", "Rate", "Rate date"]
        rows = [[base, str(amount), c, str(self.results[c][0]), str(self.results[c][1]), d]
                for c in self.targets if c in self.results]
        sub = "csv" if kind == "csv" else "excel"
        path = filedialog.asksaveasfilename(parent=self, initialdir=str(config.EXPORT_DIR / sub), defaultextension="." + kind,
                                            initialfile=f"glassfx_multi_{datetime.now():%Y%m%d_%H%M%S}.{kind}",
                                            filetypes=[("Export", "*." + kind)])
        if not path:
            return
        fn = (lambda: rg.export_csv(path, headers, rows)) if kind == "csv" else \
             (lambda: rg.export_excel(path, headers, rows, "Multi-Currency Conversion"))
        self.app.run_async(fn, lambda p: self.app.toast(f"Saved to {p}", "success", 6000),
                           lambda e: self.app.toast(f"Export failed: {e}", "error"))

    def refresh(self, force=True):
        if self.results:
            self.convert()
