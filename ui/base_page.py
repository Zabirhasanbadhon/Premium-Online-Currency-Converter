"""Base class for every page: scrollable body, shared helpers."""
from __future__ import annotations

import tkinter as tk

from ui.components.common import C, F, ScrollFrame, make_label
from ui.components.glass_card import GlassCard


class Page(tk.Frame):
    key = ""
    title = ""
    subtitle = ""

    def __init__(self, parent, app):
        super().__init__(parent, bg=C["bg"])
        self.app = app
        self.scroll = ScrollFrame(self)
        self.scroll.pack(fill="both", expand=True)
        self.body = self.scroll.inner
        self.body.configure(padx=26, pady=16)
        self.build()

    # hooks ---------------------------------------------------------------
    def build(self) -> None:
        raise NotImplementedError

    def on_show(self, **kwargs) -> None:
        """Called each time the page is navigated to."""

    def refresh(self, force: bool = True) -> None:
        self.on_show()

    # helpers -------------------------------------------------------------
    def card(self, parent=None, **kw) -> GlassCard:
        return GlassCard(parent or self.body, **kw)

    def section_title(self, parent, text, subtitle=""):
        make_label(parent, text, 13, True).pack(anchor="w")
        if subtitle:
            make_label(parent, subtitle, 9, color=C["muted"]).pack(anchor="w", pady=(2, 0))

    def stat_tile(self, parent, title, value="—", color=None):
        card = GlassCard(parent, radius=18, pad=12)
        make_label(card.body, title, 9, color=C["muted"]).pack(anchor="w")
        lb = make_label(card.body, value, 17, True, color=color or C["text"])
        lb.pack(anchor="w", pady=(4, 0))
        return card, lb

    def fail(self, exc: Exception) -> None:
        self.app.toast(str(exc) or exc.__class__.__name__, "error")


def make_table(parent, columns, height=10):
    """Styled Treeview + slim scrollbar. columns: [(id, heading, width, anchor)]."""
    from tkinter import ttk
    wrap = tk.Frame(parent, bg=C["glass"])
    tree = ttk.Treeview(wrap, columns=[c[0] for c in columns], show="headings", height=height,
                        style="Glass.Treeview", selectmode="extended")
    for cid, head, width, anchor in columns:
        tree.heading(cid, text=head)
        tree.column(cid, width=width, anchor=anchor, stretch=True)
    bar = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview, style="Glass.Vertical.TScrollbar")
    tree.configure(yscrollcommand=bar.set)
    tree.pack(side="left", fill="both", expand=True)
    bar.pack(side="right", fill="y")
    tree.tag_configure("odd", background="#1e1c48")
    tree.tag_configure("even", background=C["glass_lo"])
    return wrap, tree


def fill_table(tree, rows, iids=None):
    tree.delete(*tree.get_children())
    for i, row in enumerate(rows):
        kw = {"iid": str(iids[i])} if iids else {}
        tree.insert("", "end", values=row, tags=("odd" if i % 2 else "even",), **kw)
