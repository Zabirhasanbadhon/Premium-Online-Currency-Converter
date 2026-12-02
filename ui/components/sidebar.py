"""Left navigation: frosted glass canvas with icons, hover tween and active indicator."""
from __future__ import annotations

import tkinter as tk

from PIL import ImageTk

import config
from ui.components.common import C, F, glass_crop, logo_image, mix

NAV = [  # key, label, icon
    ("dashboard", "Dashboard", "⌂"), ("converter", "Currency Converter", "⇄"),
    ("analytics", "Exchange Rate Analytics", "∿"), ("comparison", "Currency Comparison", "⚖"),
    ("favorites", "Favorite Currencies", "★"), ("history", "Conversion History", "◷"),
    ("multi", "Multi-Currency Converter", "▦"), ("insights", "AI Insights", "✦"),
    ("alerts", "Rate Alerts", "♪"), ("settings", "Settings", "⚙"), ("about", "About", "ⓘ"),
]
WIDTH, ITEM_H, TOP = 258, 46, 112


class Sidebar(tk.Canvas):
    def __init__(self, parent, app, on_select):
        super().__init__(parent, width=WIDTH, bg=C["bg"], highlightthickness=0, bd=0)
        self.app, self.on_select, self.active = app, on_select, "dashboard"
        self._fills, self._photo, self._logo, self._gen = {}, None, None, {}
        self.bind("<Configure>", lambda e: self.redraw())

    def redraw(self):
        self.delete("all")
        h = max(self.winfo_height(), 300)
        bg = self.app.bg_image
        if bg is not None:
            self._photo = ImageTk.PhotoImage(glass_crop(bg, (0, 0, WIDTH, h), tint=0.06, dark=0.30))
            self.create_image(0, 0, anchor="nw", image=self._photo)
        self.create_line(WIDTH - 1, 0, WIDTH - 1, h, fill=C["border"])
        self._logo = ImageTk.PhotoImage(logo_image(46))
        self.create_image(24, 28, anchor="nw", image=self._logo)
        self.create_text(82, 40, anchor="w", text=config.APP_NAME, fill="white", font=F(18, True))
        self.create_text(82, 64, anchor="w", text="Currency Converter", fill=C["muted"], font=F(9))
        for i, (key, label, icon) in enumerate(NAV):
            y = TOP + i * ITEM_H
            tag = f"nav_{key}"
            rect = self._round(14, y, WIDTH - 14, y + ITEM_H - 6, 14, fill=self._color(key), tags=(tag, f"r_{key}"))
            self._fills[key] = rect
            if key == self.active:
                self.create_rectangle(14, y + 10, 18, y + ITEM_H - 16, fill=C["cyan"], outline="", tags=(tag,))
            self.create_text(40, y + (ITEM_H - 6) / 2, text=icon, fill=C["cyan"] if key == self.active else C["muted"],
                             font=("Segoe UI Symbol", 14), tags=(tag,))
            self.create_text(68, y + (ITEM_H - 6) / 2, anchor="w", text=label, fill="white" if key == self.active else "#d6d4f5",
                             font=F(10, key == self.active), tags=(tag,))
            self.tag_bind(tag, "<Enter>", lambda e, k=key: self._hover(k, True))
            self.tag_bind(tag, "<Leave>", lambda e, k=key: self._hover(k, False))
            self.tag_bind(tag, "<Button-1>", lambda e, k=key: self.on_select(k))
        self.create_text(WIDTH / 2, h - 22, text=f"v{config.VERSION}  •  Frankfurter reference rates", fill=C["muted"], font=F(8))

    def _color(self, key):
        return mix(C["accent"], "#1a1840", 0.55) if key == self.active else ""

    def _round(self, x1, y1, x2, y2, r, **kw):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
               x1, y1 + r, x1, y1]
        return self.create_polygon(pts, smooth=True, outline="", **kw)

    def _hover(self, key, on):
        self._gen[key] = self._gen.get(key, 0) + 1
        if key != self.active:
            self._tween(key, on, 0, self._gen[key])

    def _tween(self, key, on, step, gen):
        rect = self._fills.get(key)
        if rect is None or self._gen.get(key) != gen or key == self.active:
            return                      # stale animation or page changed: ignore
        if on:
            self.itemconfigure(rect, fill=mix("#16143a", C["glass_hi"], min(1, (step + 1) / 4)))
            if step < 3:
                self.after(20, lambda: self._tween(key, on, step + 1, gen))
        elif step >= 2:
            self.itemconfigure(rect, fill="")
        else:
            self.itemconfigure(rect, fill=mix("#16143a", C["glass_hi"], 0.4))
            self.after(20, lambda: self._tween(key, on, step + 1, gen))

    def set_active(self, key):
        self.active = key
        self.redraw()
