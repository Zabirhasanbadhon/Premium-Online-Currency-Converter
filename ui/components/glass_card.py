"""Frosted glass card: a normal Frame (auto-sized by its content) over a Pillow-rendered
rounded panel with soft shadow, glow and hairline border."""
from __future__ import annotations

import tkinter as tk

from PIL import ImageTk

from ui.components.common import C, hex_rgb, render_panel_fast

_cache: dict = {}


class GlassCard(tk.Frame):
    SHADOW = 8

    def __init__(self, parent, radius: int = 22, pad: int = 20, fill: str | None = None,
                 glow: str | None = None, bg: str | None = None, **kw):
        super().__init__(parent, bg=bg or C["bg"], **kw)
        self.fill = fill or C["glass"]
        self.radius, self.pad, self.glow = radius, pad, glow
        # Background image label is created first so every later child stacks above it.
        self._bg_label = tk.Label(self, bd=0, highlightthickness=0, bg=C["bg"])
        self._bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        self.body = tk.Frame(self, bg=self.fill)
        inset = pad + self.SHADOW
        self.body.pack(fill="both", expand=True, padx=inset, pady=inset)   # height comes from the content
        self._size = (0, 0)
        self._photo = None
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, e):
        if (e.width, e.height) == self._size or e.width < 24 or e.height < 24:
            return
        self._size = (e.width, e.height)
        m = self.SHADOW
        key = (e.width, e.height, self.radius, self.fill, self.glow)
        if key not in _cache:
            if len(_cache) > 80:
                _cache.clear()
            img = render_panel_fast(e.width - 2 * m, e.height - 2 * m, self.radius, hex_rgb(self.fill),
                                    border=(78, 74, 150), bg=C["bg"], shadow=m, glow=self.glow)
            _cache[key] = ImageTk.PhotoImage(img)
        self._photo = _cache[key]
        self._bg_label.configure(image=self._photo)
