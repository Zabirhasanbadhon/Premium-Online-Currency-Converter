"""Glass-styled text entry."""
from __future__ import annotations

import tkinter as tk

from ui.components.common import C, F, parent_bg


class GlassEntry(tk.Frame):
    """Entry with a 1px border that lights up on focus."""

    def __init__(self, parent, width=18, font_size=11, textvariable=None, justify="left", placeholder="", bg=None):
        super().__init__(parent, bg=C["border"], padx=1, pady=1)
        self.var = textvariable or tk.StringVar()
        self.entry = tk.Entry(self, textvariable=self.var, width=width, font=F(font_size), fg=C["text"],
                              bg=C["glass_lo"], insertbackground="white", relief="flat", bd=0, justify=justify,
                              highlightthickness=0, disabledbackground=C["glass_lo"], disabledforeground=C["dim"])
        self.entry.pack(fill="both", expand=True, ipady=8, ipadx=8)
        self.entry.bind("<FocusIn>", lambda e: self.configure(bg=C["accent"]))
        self.entry.bind("<FocusOut>", lambda e: self.configure(bg=C["border"]))

    def get(self) -> str:
        return self.var.get()

    def set(self, value) -> None:
        self.var.set(str(value))

    def bind_return(self, fn) -> None:
        self.entry.bind("<Return>", lambda e: fn())

    def focus(self):
        self.entry.focus_set()
