"""Settings: general, appearance, API, notifications (persisted in SQLite)."""
from __future__ import annotations

import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import filedialog

import config
from ui.base_page import Page
from ui.components.buttons import GlassButton, Toggle
from ui.components.common import C, make_label
from ui.components.dropdown import CurrencyDropdown, OptionDropdown
from ui.components.inputs import GlassEntry
from ui.components.notifications import ask_confirm

REFRESH = {"0": "Off", "1": "Every 1 minute", "5": "Every 5 minutes", "15": "Every 15 minutes", "30": "Every 30 minutes"}
ALERT_INT = {"5": "Every 5 minutes", "15": "Every 15 minutes", "30": "Every 30 minutes", "60": "Every hour"}


class SettingsPage(Page):
    key, title = "settings", "Settings"
    subtitle = "Personalise GlassFX"

    def _row(self, parent, label, widget_factory, hint=""):
        r = tk.Frame(parent, bg=C["glass"]); r.pack(fill="x", pady=7)
        left = tk.Frame(r, bg=C["glass"]); left.pack(side="left")
        make_label(left, label, 10, True).pack(anchor="w")
        if hint:
            make_label(left, hint, 8, color=C["dim"]).pack(anchor="w")
        w = widget_factory(r)
        w.pack(side="right")
        return w

    def build(self):
        db, m = self.app.db, self.app.currencies
        s = db.all_settings()
        self.accent = s["accent"]
        g = self.card(radius=24); g.pack(fill="x", padx=6, pady=6)
        make_label(g.body, "General", 13, True).pack(anchor="w", pady=(0, 4))
        self.d_from = self._row(g.body, "Default source currency", lambda p: CurrencyDropdown(p, m, s["default_from"], width=300))
        self.d_to = self._row(g.body, "Default target currency", lambda p: CurrencyDropdown(p, m, s["default_to"], width=300))
        self.d_amount = self._row(g.body, "Default amount", lambda p: GlassEntry(p, 14, 11, justify="right"))
        self.d_amount.set(s["default_amount"])
        self.d_dec = self._row(g.body, "Decimal precision", lambda p: OptionDropdown(p, [str(i) for i in range(0, 9)], s["decimals"], None, 120), "Places shown for converted amounts")

        a = self.card(radius=24); a.pack(fill="x", padx=6, pady=6)
        make_label(a.body, "Appearance", 13, True).pack(anchor="w", pady=(0, 4))
        make_label(a.body, "Dark glass theme is always on.", 9, color=C["muted"]).pack(anchor="w")
        sw = self._row(a.body, "Accent colour", lambda p: tk.Frame(p, bg=C["glass"]), "Applied after restart")
        self.swatches = {}
        for col in config.ACCENTS:
            b = tk.Label(sw, width=3, height=1, bg=col, cursor="hand2", bd=2, relief="solid" if col == self.accent else "flat")
            b.pack(side="left", padx=4)
            b.bind("<Button-1>", lambda e, c=col: self._pick(c))
            self.swatches[col] = b
        self.bg_style = self._row(a.body, "Background", lambda p: OptionDropdown(p, list(config.BACKGROUND_STYLES) + ["Custom"], s["background"], None, 200), "Applied immediately on Save")
        self.bg_img = self._row(a.body, "Custom background image", lambda p: GlassButton(p, "Choose image…", self._choose_img, "ghost", 150, 36, 10))
        self.bg_path = s["background_image"]
        self.bg_lbl = make_label(a.body, self.bg_path or "No image selected", 8, color=C["dim"]); self.bg_lbl.pack(anchor="e")
        self.font = self._row(a.body, "Font size", lambda p: OptionDropdown(p, list(config.FONT_SCALES), s["font_scale"], None, 160), "Applied after restart")

        n = self.card(radius=24); n.pack(fill="x", padx=6, pady=6)
        make_label(n.body, "API", 13, True).pack(anchor="w", pady=(0, 4))
        self.refresh_dd = self._row(n.body, "Auto-refresh interval", lambda p: OptionDropdown(p, list(REFRESH), s["auto_refresh_minutes"], None, 220, labels=REFRESH), "Refreshes the open page")
        self.api_lbl = make_label(n.body, "", 9, color=C["muted"], justify="left"); self.api_lbl.pack(anchor="w", pady=(6, 0))
        self.cache_lbl = make_label(n.body, "", 9, color=C["muted"], justify="left"); self.cache_lbl.pack(anchor="w")
        r = tk.Frame(n.body, bg=C["glass"]); r.pack(fill="x", pady=(10, 0))
        GlassButton(r, "Test connection / refresh", self.manual_refresh, "cyan", 210, 38, 10).pack(side="left")
        GlassButton(r, "Clear cache", self.clear_cache, "ghost", 120, 38, 10).pack(side="left", padx=8)

        nt = self.card(radius=24); nt.pack(fill="x", padx=6, pady=6)
        make_label(nt.body, "Notifications", 13, True).pack(anchor="w", pady=(0, 4))
        self.t_alerts = self._row(nt.body, "Enable rate alerts", lambda p: Toggle(p, s["alerts_enabled"] == "1"))
        self.t_desktop = self._row(nt.body, "Desktop notifications", lambda p: Toggle(p, s["desktop_notifications"] == "1"), "Windows balloon notification")
        self.alert_int = self._row(nt.body, "Alert check interval", lambda p: OptionDropdown(p, list(ALERT_INT), s["alert_interval_minutes"], None, 200, labels=ALERT_INT))

        bar = tk.Frame(self.body, bg=C["bg"]); bar.pack(fill="x", padx=6, pady=(8, 24))
        GlassButton(bar, "Save settings", self.save, "primary", 150, 44, 12).pack(side="left")
        GlassButton(bar, "Restart app", self.restart, "ghost", 130, 44, 10).pack(side="left", padx=10)

    def on_show(self, **_):
        self._status()

    def _status(self):
        api = self.app.api
        self.api_lbl.configure(text=f"Status: {api.status.upper()}     •     Last successful request: {api.last_success_text()}")
        info = self.app.cache.info()
        last = datetime.fromtimestamp(info["last"]).strftime("%Y-%m-%d %H:%M:%S") if info["last"] else "—"
        self.cache_lbl.configure(text=f"Cache: {info['entries']} entries, {info['bytes'] / 1024:.1f} KB     •     Last stored: {last}")

    def _pick(self, col):
        self.accent = col
        for c, b in self.swatches.items():
            b.configure(relief="solid" if c == col else "flat")

    def _choose_img(self):
        p = filedialog.askopenfilename(parent=self, filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp")])
        if p:
            self.bg_path = p
            self.bg_lbl.configure(text=p)
            self.bg_style.set("Custom")

    def save(self):
        from core.converter import ValidationError, parse_amount
        try:
            parse_amount(self.d_amount.get())
        except ValidationError as exc:
            self.app.toast(f"Default amount: {exc}", "warning")
            return
        if self.d_from.get() == self.d_to.get():
            self.app.toast("Default source and target should differ.", "warning")
            return
        if self.bg_style.get() == "Custom" and not self.bg_path:
            self.app.toast("Choose an image for the custom background.", "warning")
            return
        vals = {"default_from": self.d_from.get(), "default_to": self.d_to.get(), "default_amount": self.d_amount.get().strip(),
                "decimals": self.d_dec.get(), "accent": self.accent, "background": self.bg_style.get(),
                "background_image": self.bg_path, "font_scale": self.font.get(),
                "auto_refresh_minutes": self.refresh_dd.get(), "alerts_enabled": "1" if self.t_alerts.get() else "0",
                "desktop_notifications": "1" if self.t_desktop.get() else "0", "alert_interval_minutes": self.alert_int.get()}
        for k, v in vals.items():
            self.app.db.set_setting(k, v)
        self.app.apply_background()
        self.app.toast("Settings saved. Accent colour and font size apply after restart.", "success", 5000)

    def manual_refresh(self):
        def ok(_):
            self._status()
            self.app.toast("API reachable - rates refreshed.", "success")
        self.app.run_async(lambda: self.app.api.get_rate("EUR", "USD", force=True), ok, lambda e: (self._status(), self.app.toast(str(e), "error")))

    def clear_cache(self):
        if ask_confirm(self, "Clear cache?", "Saved rates will be removed; offline mode will have nothing to fall back on until new rates are fetched.", "Clear"):
            self.app.cache.clear()
            self._status()
            self.app.toast("Cache cleared", "success")

    def restart(self):
        if ask_confirm(self, "Restart GlassFX?", "The application will close and reopen."):
            self.app.shutdown()
            os.execv(sys.executable, [sys.executable] + sys.argv)
