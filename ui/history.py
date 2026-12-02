"""Conversion History: search, filter, sort, paginate, delete and export."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import filedialog

import config
from core import report_generator as rg
from ui.base_page import Page, fill_table, make_table
from ui.components.buttons import GlassButton
from ui.components.common import C, make_label
from ui.components.dropdown import CurrencyDropdown, OptionDropdown
from ui.components.inputs import GlassEntry
from ui.components.notifications import ask_confirm

PAGE = 25


class HistoryPage(Page):
    key, title = "history", "Conversion History"
    subtitle = "Every conversion you saved, searchable and exportable"

    def build(self):
        self.page, self.total, self.desc, self._job = 0, 0, True, None
        fc = self.card(radius=24)
        fc.pack(fill="x", padx=6, pady=6)
        r = tk.Frame(fc.body, bg=C["glass"])
        r.pack(fill="x")
        self.search = GlassEntry(r, 22, 10)
        self.search.pack(side="left")
        self.search.entry.bind("<KeyRelease>", lambda e: self._debounce())
        make_label(r, "🔍 search", 8, color=C["dim"]).pack(side="left", padx=6)
        self.cur = CurrencyDropdown(r, self.app.currencies, "", command=lambda c: self.reload(True), width=210, allow_all=True)
        self.cur.pack(side="left", padx=10)
        make_label(r, "From", 9, color=C["muted"]).pack(side="left")
        self.d0 = GlassEntry(r, 11, 10); self.d0.pack(side="left", padx=(4, 8))
        make_label(r, "To", 9, color=C["muted"]).pack(side="left")
        self.d1 = GlassEntry(r, 11, 10); self.d1.pack(side="left", padx=(4, 8))
        GlassButton(r, "Apply", lambda: self.reload(True), "primary", 80, 38, 10).pack(side="left")
        r2 = tk.Frame(fc.body, bg=C["glass"])
        r2.pack(fill="x", pady=(12, 0))
        make_label(r2, "Sort by", 9, True, C["muted"]).pack(side="left", padx=(0, 8))
        self.sort = OptionDropdown(r2, ["date", "amount", "converted", "pair", "rate"], "date",
                                   lambda v: self.reload(True), 150,
                                   labels={"date": "Date", "amount": "Amount", "converted": "Converted", "pair": "Pair", "rate": "Rate"})
        self.sort.pack(side="left")
        self.order = GlassButton(r2, "↓ Descending", self._flip, "ghost", 130, 40, 10)
        self.order.pack(side="left", padx=8)
        make_label(r2, "Dates use YYYY-MM-DD", 8, color=C["dim"]).pack(side="left", padx=10)

        tc = self.card(radius=24)
        tc.pack(fill="x", padx=6, pady=6)
        wrap, self.tree = make_table(tc.body, [("id", "ID", 60, "center"), ("date", "Date & Time", 160, "w"),
                                                ("from", "From", 70, "center"), ("to", "To", 70, "center"),
                                                ("amount", "Original amount", 150, "e"), ("conv", "Converted", 160, "e"),
                                                ("rate", "Rate", 140, "e")], 14)
        wrap.pack(fill="x")
        foot = tk.Frame(tc.body, bg=C["glass"])
        foot.pack(fill="x", pady=(10, 0))
        GlassButton(foot, "‹ Prev", lambda: self._go(-1), "ghost", 80, 34, 10).pack(side="left")
        self.pg = make_label(foot, "", 10, color=C["muted"])
        self.pg.pack(side="left", padx=12)
        GlassButton(foot, "Next ›", lambda: self._go(1), "ghost", 80, 34, 10).pack(side="left")
        GlassButton(foot, "Delete all", self.delete_all, "danger", 100, 34, 10).pack(side="right")
        GlassButton(foot, "Delete selected", self.delete_selected, "danger", 140, 34, 10).pack(side="right", padx=8)

        ec = self.card(radius=24)
        ec.pack(fill="x", padx=6, pady=(6, 20))
        er = tk.Frame(ec.body, bg=C["glass"])
        er.pack(fill="x")
        make_label(er, "Export (applies current filters)", 11, True).pack(side="left")
        GlassButton(er, "PDF report", lambda: self.export("pdf"), "cyan", 120, 38, 10).pack(side="right")
        GlassButton(er, "Excel", lambda: self.export("xlsx"), "ghost", 90, 38, 10).pack(side="right", padx=8)
        GlassButton(er, "CSV", lambda: self.export("csv"), "ghost", 80, 38, 10).pack(side="right")

    # -- querying -------------------------------------------------------------
    def _filters(self):
        out = {"search": self.search.get().strip(), "currency": self.cur.get() or "",
               "date_from": self.d0.get().strip(), "date_to": self.d1.get().strip()}
        for k in ("date_from", "date_to"):
            if out[k]:
                try:
                    datetime.strptime(out[k], "%Y-%m-%d")
                except ValueError:
                    raise ValueError("Dates must use the format YYYY-MM-DD.")
        return out

    def _debounce(self):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(300, lambda: self.reload(True))

    def _flip(self):
        self.desc = not self.desc
        self.order.set_text("↓ Descending" if self.desc else "↑ Ascending")
        self.reload(True)

    def _go(self, d):
        pages = max(1, -(-self.total // PAGE))
        self.page = max(0, min(pages - 1, self.page + d))
        self.reload()

    def on_show(self, **_):
        self.reload()

    def refresh(self, force=True):
        self.reload()

    def reload(self, reset=False):
        if reset:
            self.page = 0
        try:
            f = self._filters()
        except ValueError as exc:
            self.app.toast(str(exc), "warning")
            return
        rows, self.total = self.app.db.query_conversions(sort=self.sort.get(), descending=self.desc,
                                                         limit=PAGE, offset=self.page * PAGE, **f)
        fill_table(self.tree, [(r["id"], r["created_at"], r["from_currency"], r["to_currency"], r["amount"],
                                r["converted"], r["rate"]) for r in rows], [r["id"] for r in rows])
        pages = max(1, -(-self.total // PAGE))
        self.pg.configure(text=f"Page {self.page + 1} of {pages}   •   {self.total:,} records")

    # -- delete ---------------------------------------------------------------
    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            self.app.toast("Select one or more rows first.", "warning")
            return
        n = self.app.db.delete_conversion(int(i) for i in sel)
        self.app.toast(f"Deleted {n} record(s)", "success")
        self.reload()

    def delete_all(self):
        if self.total == 0 and not self.app.db.conversion_stats()["total"]:
            self.app.toast("History is already empty.", "info")
            return
        if ask_confirm(self, "Delete all history?", "This permanently removes every saved conversion. "
                       "This cannot be undone.", "Delete all", danger=True):
            n = self.app.db.delete_all_conversions()
            self.app.toast(f"Deleted {n} record(s)", "success")
            self.reload(True)

    # -- export ---------------------------------------------------------------
    def export(self, kind):
        try:
            f = self._filters()
        except ValueError as exc:
            self.app.toast(str(exc), "warning")
            return
        rows, _ = self.app.db.query_conversions(sort=self.sort.get(), descending=self.desc, limit=None, **f)
        if not rows:
            self.app.toast("There are no records to export.", "warning")
            return
        sub = {"csv": "csv", "xlsx": "excel", "pdf": "pdf"}[kind]
        path = filedialog.asksaveasfilename(
            parent=self, initialdir=str(config.EXPORT_DIR / sub), defaultextension="." + kind,
            initialfile=f"glassfx_history_{datetime.now():%Y%m%d_%H%M%S}.{kind}",
            filetypes=[({"csv": "CSV file", "xlsx": "Excel workbook", "pdf": "PDF report"}[kind], "*." + kind)])
        if not path:
            return

        def work():
            if kind == "csv":
                return rg.export_csv(path, rg.HISTORY_HEADERS, rg.history_rows(rows))
            if kind == "xlsx":
                return rg.export_excel(path, rg.HISTORY_HEADERS, rg.history_rows(rows), "Conversion History")
            return rg.export_pdf(path, rows)
        self.app.run_async(work, lambda p: self.app.toast(f"Saved {len(rows)} records to {p}", "success", 6000),
                           lambda e: self.app.toast(f"Export failed: {e}", "error", 6000))
