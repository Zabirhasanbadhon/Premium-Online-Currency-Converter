"""Favorite currency pairs with live rates."""
from __future__ import annotations

import tkinter as tk

from core.converter import format_rate
from database.database import DatabaseError
from ui.base_page import Page
from ui.components.buttons import GlassButton
from ui.components.common import C, Spinner, make_label, reflow
from ui.components.dropdown import CurrencyDropdown


class FavoritesPage(Page):
    key, title = "favorites", "Favorite Currencies"
    subtitle = "Pairs you track, saved permanently"

    def build(self):
        self.rates, self.cards = {}, []
        top = self.card(radius=24)
        top.pack(fill="x", padx=6, pady=6)
        r = tk.Frame(top.body, bg=C["glass"])
        r.pack(fill="x")
        self.base = CurrencyDropdown(r, self.app.currencies, "USD", width=250)
        self.base.pack(side="left")
        make_label(r, "→", 16, True, C["muted"]).pack(side="left", padx=12)
        self.quote = CurrencyDropdown(r, self.app.currencies, "BDT", width=250)
        self.quote.pack(side="left")
        GlassButton(r, "★  Add pair", self.add, "primary", 120, 40).pack(side="left", padx=14)
        self.spinner = Spinner(r, 24)
        self.spinner.pack(side="right", padx=8)
        GlassButton(r, "⟳ Refresh rates", lambda: self.load(True), "ghost", 140, 40, 10).pack(side="right")
        self.grid = tk.Frame(self.body, bg=C["bg"])
        self.grid.pack(fill="x", pady=6)
        self.grid.bind("<Configure>", lambda e: reflow(self.grid, self.cards, 320, 12))
        self.empty = make_label(self.body, "No favorites yet. Add a pair above.", 11, color=C["muted"])

    def on_show(self, **_):
        self.draw()
        self.load(False)

    def add(self):
        try:
            added = self.app.db.add_favorite(self.base.get(), self.quote.get())
        except DatabaseError as exc:
            self.app.toast(str(exc), "warning")
            return
        self.app.toast("Pair added to favorites" if added else "That pair is already a favorite",
                       "success" if added else "info")
        self.draw()
        self.load(False)

    def remove(self, b, q):
        self.app.db.remove_favorite(b, q)
        self.draw()

    def draw(self):
        for c in self.cards:
            c.destroy()
        self.cards = []
        favs = self.app.db.favorites()
        if not favs:
            self.empty.pack(pady=30)
        else:
            self.empty.pack_forget()
        for f in favs:
            b, q = f["base"], f["quote"]
            card = self.card(self.grid, radius=22, pad=16)
            self.cards.append(card)
            head = tk.Frame(card.body, bg=C["glass"])
            head.pack(fill="x")
            make_label(head, f"{b} / {q}", 15, True).pack(side="left")
            x = tk.Label(head, text="✕", fg=C["muted"], bg=C["glass"], cursor="hand2", font=("Segoe UI", 11))
            x.pack(side="right")
            x.bind("<Button-1>", lambda e, b=b, q=q: self.remove(b, q))
            make_label(card.body, self.app.currencies.name(b) + " → " + self.app.currencies.name(q), 8,
                       color=C["dim"], wraplength=280, justify="left").pack(anchor="w")
            val = make_label(card.body, "…", 20, True, C["cyan"])
            val.pack(anchor="w", pady=(10, 0))
            sub = make_label(card.body, "", 8, color=C["muted"])
            sub.pack(anchor="w")
            card.val, card.sub = val, sub
            card.pair = (b, q)
            btns = tk.Frame(card.body, bg=C["glass"])
            btns.pack(fill="x", pady=(10, 0))
            GlassButton(btns, "Open in converter", lambda b=b, q=q: self.app.navigate("converter", base=b, quote=q),
                        "primary", 170, 34, 9).pack(side="left")
        reflow(self.grid, self.cards, 320, 12)
        self._paint()

    def load(self, force):
        pairs = [(f["base"], f["quote"]) for f in self.app.db.favorites()]
        if not pairs:
            return
        self.spinner.start()
        self.app.run_async(lambda: self.app.api.get_pair_rates(pairs, force=force),
                           self._loaded, self._fail, quiet=not force)

    def _fail(self, exc):
        self.spinner.stop()
        for c in self.cards:
            c.val.configure(text="offline", fg=C["red"])

    def _loaded(self, data):
        self.spinner.stop()
        self.rates = data[0]
        self._paint()

    def _paint(self):
        for c in self.cards:
            hit = self.rates.get(c.pair)
            if hit:
                c.val.configure(text=f"1 = {format_rate(hit[0])} {c.pair[1]}", fg=C["cyan"])
                c.sub.configure(text=f"Rate date {hit[1]}")
            else:
                c.val.configure(text="…", fg=C["dim"])

    def refresh(self, force=True):
        self.load(True)
