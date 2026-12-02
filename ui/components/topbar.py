"""Top navigation bar: page title, API connection indicator, refresh button."""
from __future__ import annotations

import tkinter as tk

from PIL import ImageTk

from ui.components.buttons import GlassButton
from ui.components.common import C, F, glass_crop

STATUS = {"online": (C["green"], "API connected"), "offline": (C["red"], "Offline - using cache"),
          "unknown": (C["amber"], "Checking API…")}


class TopBar(tk.Canvas):
    HEIGHT = 76

    def __init__(self, parent, app, on_refresh):
        super().__init__(parent, height=self.HEIGHT, bg=C["bg"], highlightthickness=0, bd=0)
        self.app, self.title, self.subtitle, self.status = app, "", "", "unknown"
        self._photo = None
        self.refresh_btn = GlassButton(self, "⟳  Refresh", on_refresh, "ghost", 112, 38, 10)
        self.bind("<Configure>", lambda e: self.redraw())

    def set_title(self, title, subtitle=""):
        self.title, self.subtitle = title, subtitle
        self.redraw()

    def set_status(self, status):
        self.status = status
        self.redraw()

    def redraw(self):
        self.delete("all")
        w = max(self.winfo_width(), 400)
        x0 = 258
        if self.app.bg_image is not None:
            self._photo = ImageTk.PhotoImage(glass_crop(self.app.bg_image, (x0, 0, x0 + w, self.HEIGHT), tint=0.05, dark=0.34))
            self.create_image(0, 0, anchor="nw", image=self._photo)
        self.create_line(0, self.HEIGHT - 1, w, self.HEIGHT - 1, fill=C["border"])
        self.create_text(28, 28, anchor="w", text=self.title, fill="white", font=F(18, True))
        self.create_text(28, 54, anchor="w", text=self.subtitle, fill=C["muted"], font=F(9))
        color, text = STATUS.get(self.status, STATUS["unknown"])
        self.create_window(w - 24, self.HEIGHT / 2, anchor="e", window=self.refresh_btn)
        tx = w - 24 - 112 - 24
        self.create_text(tx, self.HEIGHT / 2, anchor="e", text=text, fill=C["text"], font=F(10, True))
        bbox = self.bbox(self.find_all()[-1])
        self.create_oval(bbox[0] - 22, self.HEIGHT / 2 - 5, bbox[0] - 12, self.HEIGHT / 2 + 5, fill=color, outline="")
        self.create_oval(bbox[0] - 26, self.HEIGHT / 2 - 9, bbox[0] - 8, self.HEIGHT / 2 + 9, outline=color)
