"""About page."""
from __future__ import annotations

import tkinter as tk

from PIL import ImageTk

import config
from ui.base_page import Page
from ui.components.common import C, logo_image, make_label


class AboutPage(Page):
    key, title = "about", "About"
    subtitle = f"{config.APP_NAME} v{config.VERSION}"

    def build(self):
        c = self.card(radius=28, pad=28, glow=C["accent"]); c.pack(fill="x", padx=6, pady=6)
        head = tk.Frame(c.body, bg=C["glass"]); head.pack(fill="x")
        self._logo = ImageTk.PhotoImage(logo_image(96))
        tk.Label(head, image=self._logo, bg=C["glass"]).pack(side="left")
        box = tk.Frame(head, bg=C["glass"]); box.pack(side="left", padx=20)
        make_label(box, config.APP_NAME, 28, True).pack(anchor="w")
        make_label(box, "Online Currency Converter System", 12, color=C["cyan"]).pack(anchor="w")
        make_label(box, f"Version {config.VERSION}   •   Developed by {config.DEVELOPER}", 10, color=C["muted"]).pack(anchor="w", pady=(4, 0))
        make_label(c.body, "ZaBir 💲 Online Currency Converter System is a desktop currency converter with a frosted-glass interface. It converts with reference exchange "
                   "rates, stores your history locally, charts historical movements and offers optional, clearly labelled machine-learning insights.",
                   10, color=C["text"], wraplength=900, justify="left").pack(anchor="w", pady=(18, 0))
        row = tk.Frame(self.body, bg=C["bg"]); row.pack(fill="x")
        row.grid_columnconfigure((0, 1), weight=1, uniform="a")
        blocks = [
            ("Technology stack", "Python 3.10+ • Tkinter • Pillow • Requests • SQLite • Matplotlib • Pandas • NumPy • "
                                 "scikit-learn • ReportLab • OpenPyXL • Threading"),
            ("Exchange rate API", f"Frankfurter ({config.API_BASE_URL}). Free, no API key. Mid-market reference rates from central "
                                  "banks and official sources, blended across providers."),
            ("Functionality", "Converter • Multi-currency converter • Analytics • Comparison • Favorites • History with CSV / Excel / PDF "
                              "export • Rate alerts • AI insights • Offline cache fallback"),
            ("Important", config.RATE_DISCLAIMER + " Machine-learning output is experimental and never used for conversions."),
        ]
        for i, (t, body) in enumerate(blocks):
            cd = self.card(row, radius=22)
            cd.grid(row=i // 2, column=i % 2, sticky="nsew", padx=6, pady=6)
            make_label(cd.body, t, 12, True).pack(anchor="w")
            make_label(cd.body, body, 9, color=C["muted"], wraplength=420, justify="left").pack(anchor="w", pady=(6, 0))
