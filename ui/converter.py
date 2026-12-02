"""Currency Converter page: the centrepiece glass card."""
from __future__ import annotations

import tkinter as tk
from decimal import Decimal

import config
from api.currency_api import ApiError
from core.converter import ConversionResult, ValidationError, format_money, format_rate
from ui.base_page import Page
from ui.components.buttons import GlassButton, SwapButton
from ui.components.common import C, F, Spinner, badge_photo, make_label
from ui.components.dropdown import CurrencyDropdown
from ui.components.inputs import GlassEntry


class ConverterPage(Page):
    key, title = "converter", "Currency Converter"
    subtitle = "Convert with reference exchange rates from Frankfurter"

    def build(self):
        self._init, self._busy, self.result = False, False, None
        m = self.app.currencies
        outer = tk.Frame(self.body, bg=C["bg"])
        outer.pack(fill="x", padx=30, pady=(6, 0))
        card = self.card(outer, radius=30, pad=26, glow=C["accent"])
        card.pack(fill="x")
        b = card.body

        make_label(b, "AMOUNT", 9, True, C["muted"]).pack(anchor="w")
        self.amount = GlassEntry(b, width=18, font_size=24)
        self.amount.pack(fill="x", pady=(6, 18))
        self.amount.bind_return(self.convert)

        row = tk.Frame(b, bg=C["glass"])
        row.pack(fill="x")
        row.grid_columnconfigure(0, weight=1, uniform="c")
        row.grid_columnconfigure(2, weight=1, uniform="c")
        self.src_info, self.dst_info = {}, {}
        self.src = self._side(row, 0, "FROM", self.src_info)
        SwapButton(row, self.swap).grid(row=0, column=1, padx=18, pady=(18, 0))
        self.dst = self._side(row, 2, "TO", self.dst_info)

        btns = tk.Frame(b, bg=C["glass"])
        btns.pack(fill="x", pady=(22, 6))
        self.convert_btn = GlassButton(btns, "Convert", self.convert, "primary", 130, 44, 12)
        self.convert_btn.pack(side="left")
        GlassButton(btns, "⟳  Refresh rate", self.refresh_rate, "ghost", 140, 44, 10).pack(side="left", padx=8)
        GlassButton(btns, "⧉  Copy result", self.copy_result, "ghost", 140, 44, 10).pack(side="left")
        GlassButton(btns, "Clear", self.clear, "ghost", 90, 44, 10).pack(side="left", padx=8)
        self.spinner = Spinner(btns, 26)
        self.spinner.pack(side="left", padx=10)

        self.panel = tk.Frame(b, bg=C["glass_lo"], padx=22, pady=18)
        self.panel.pack(fill="x", pady=(14, 8))
        self.big = make_label(self.panel, "—", 30, True, C["cyan"])
        self.big.pack(anchor="w")
        self.calc = make_label(self.panel, "Enter an amount and press Convert.", 11, color=C["text"])
        self.calc.pack(anchor="w", pady=(6, 0))
        self.rate_lbl = make_label(self.panel, "", 10, color=C["muted"]); self.rate_lbl.pack(anchor="w", pady=(10, 0))
        self.upd_lbl = make_label(self.panel, "", 10, color=C["muted"]); self.upd_lbl.pack(anchor="w")
        self.pair_lbl = make_label(self.panel, "", 10, color=C["muted"]); self.pair_lbl.pack(anchor="w")
        self.status_lbl = make_label(self.panel, "", 10, True, C["green"]); self.status_lbl.pack(anchor="w", pady=(8, 0))
        self.err_row = tk.Frame(self.panel, bg=C["glass_lo"])
        self.err_lbl = make_label(self.err_row, "", 10, True, C["red"], wraplength=560, justify="left")
        self.err_lbl.pack(side="left")
        GlassButton(self.err_row, "Retry", self.convert, "danger", 80, 32, 10).pack(side="left", padx=12)
        make_label(b, config.RATE_DISCLAIMER, 8, color=C["dim"], wraplength=760, justify="left").pack(anchor="w", pady=(6, 0))

    def _side(self, parent, col, title, info):
        box = tk.Frame(parent, bg=C["glass"])
        box.grid(row=0, column=col, sticky="nsew")
        make_label(box, title, 9, True, C["muted"]).pack(anchor="w")
        dd = CurrencyDropdown(box, self.app.currencies, "USD", command=lambda c: self._update_info(),
                              width=300)
        dd.pack(fill="x", pady=(6, 8))
        info["badge"] = tk.Label(box, bg=C["glass"])
        info["line"] = make_label(box, "", 10, color=C["muted"], justify="left", anchor="w")
        info["line"].pack(anchor="w")
        return dd

    def _update_info(self):
        m = self.app.currencies
        for dd, info in ((self.src, self.src_info), (self.dst, self.dst_info)):
            c = dd.get()
            info["line"].configure(text=f"Code {c}   •   Symbol {m.symbol(c)}   •   {m.name(c)}")

    def on_show(self, base=None, quote=None, amount=None, **_):
        if not self._init:
            s = self.app.db
            self.amount.set(s.get_setting("default_amount"))
            self.src.set(s.get_setting("default_from"))
            self.dst.set(s.get_setting("default_to"))
            self._init = True
        if base:
            self.src.set(base)
        if quote:
            self.dst.set(quote)
        if amount:
            self.amount.set(amount)
        self._update_info()

    # -- actions ------------------------------------------------------------
    def swap(self):
        a, b = self.src.get(), self.dst.get()
        self.src.set(b)
        self.dst.set(a)
        self._update_info()
        if self.result is not None:
            self.after(260, lambda: self._run(force=False, save=False))

    def convert(self):
        self._run(force=False, save=True)

    def refresh_rate(self):
        self._run(force=True, save=False)

    def _run(self, force, save):
        if self._busy:
            return
        text, base, quote = self.amount.get(), self.src.get(), self.dst.get()
        try:
            from core.converter import parse_amount
            parse_amount(text)
        except ValidationError as exc:
            self._show_error(str(exc))
            return
        self._busy = True
        self._show_error("")
        self.spinner.start()
        self.convert_btn.set_enabled(False)
        self.app.run_async(lambda: self.app.converter.convert(text, base, quote, force=force, save=save),
                           self._done, self._failed)

    def _finish(self):
        self._busy = False
        self.spinner.stop()
        self.convert_btn.set_enabled(True)

    def _failed(self, exc):
        self._finish()
        self._show_error(str(exc) or "Conversion failed.")

    def _done(self, res: ConversionResult):
        self._finish()
        self.result = res
        self.big.configure(text=f"{format_money(res.converted, res.places)} {res.quote}")
        self.calc.configure(text=res.calculation)
        self.rate_lbl.configure(text=f"Applied rate:  1 {res.base} = {format_rate(res.rate)} {res.quote}")
        self.upd_lbl.configure(text=f"Rate date: {res.rate_date}     •     Retrieved: {res.fetched_text}")
        self.pair_lbl.configure(text=f"Source: {res.base}  →  Target: {res.quote}")
        if res.stale:
            self.status_lbl.configure(text="⚠ Offline: showing the last saved rate", fg=C["amber"])
        elif res.from_cache:
            self.status_lbl.configure(text="● Cached rate (refreshed every 5 minutes)", fg=C["cyan"])
        else:
            self.status_lbl.configure(text="● Fresh rate from API", fg=C["green"])

    def _show_error(self, msg):
        if msg:
            self.err_lbl.configure(text=msg)
            self.err_row.pack(anchor="w", pady=(10, 0))
        else:
            self.err_row.pack_forget()

    def copy_result(self):
        if not self.result:
            self.app.toast("Nothing to copy yet - run a conversion first.", "warning")
            return
        r = self.result
        text = f"{format_money(r.amount, 2)} {r.base} = {format_money(r.converted, r.places)} {r.quote}"
        self.clipboard_clear()
        self.clipboard_append(text)
        self.app.toast("Result copied to clipboard", "success")

    def clear(self):
        self.amount.set("")
        self.result = None
        self.big.configure(text="—")
        self.calc.configure(text="Enter an amount and press Convert.")
        for lb in (self.rate_lbl, self.upd_lbl, self.pair_lbl, self.status_lbl):
            lb.configure(text="")
        self._show_error("")
        self.amount.focus()

    def refresh(self, force=True):
        if self.result is not None:
            self.refresh_rate()
