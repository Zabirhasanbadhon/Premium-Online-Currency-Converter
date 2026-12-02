"""Exchange rate alerts: create, edit, delete, enable/disable, check now."""
from __future__ import annotations

import tkinter as tk

from database.database import DatabaseError
from ui.base_page import Page, fill_table, make_table
from ui.components.buttons import GlassButton
from ui.components.common import C, Spinner, make_label
from ui.components.dropdown import CurrencyDropdown, OptionDropdown
from ui.components.inputs import GlassEntry
from ui.components.notifications import ask_confirm

DIRS = {"above": "rises to / above", "below": "falls to / below"}


class AlertsPage(Page):
    key, title = "alerts", "Rate Alerts"
    subtitle = "Get notified when a pair reaches your target rate"

    def build(self):
        self.editing = None
        fc = self.card(radius=24)
        fc.pack(fill="x", padx=6, pady=6)
        self.form_title = make_label(fc.body, "New alert", 13, True)
        self.form_title.pack(anchor="w")
        r = tk.Frame(fc.body, bg=C["glass"]); r.pack(fill="x", pady=(12, 0))
        self.base = CurrencyDropdown(r, self.app.currencies, "USD", width=230); self.base.pack(side="left")
        make_label(r, "/", 16, True, C["muted"]).pack(side="left", padx=8)
        self.quote = CurrencyDropdown(r, self.app.currencies, "BDT", width=230); self.quote.pack(side="left")
        self.direction = OptionDropdown(r, ["above", "below"], "above", None, 190, labels=DIRS)
        self.direction.pack(side="left", padx=10)
        self.target = GlassEntry(r, 10, 12, justify="right"); self.target.pack(side="left")
        r2 = tk.Frame(fc.body, bg=C["glass"]); r2.pack(fill="x", pady=(12, 0))
        make_label(r2, "Note", 9, True, C["muted"]).pack(side="left", padx=(0, 8))
        self.note = GlassEntry(r2, 30, 10); self.note.pack(side="left")
        self.save_btn = GlassButton(r2, "Create alert", self.save, "primary", 130, 40, 10)
        self.save_btn.pack(side="left", padx=12)
        self.cancel_btn = GlassButton(r2, "Cancel edit", self.reset_form, "ghost", 110, 40, 10)
        make_label(fc.body, "Example: notify me when USD / BDT rises to 125.00. Alerts are checked periodically in the background; "
                   "each triggered alert switches itself off so it does not repeat.", 8, color=C["dim"],
                   wraplength=900, justify="left").pack(anchor="w", pady=(10, 0))

        tc = self.card(radius=24); tc.pack(fill="x", padx=6, pady=6)
        hd = tk.Frame(tc.body, bg=C["glass"]); hd.pack(fill="x", pady=(0, 8))
        make_label(hd, "Your alerts", 13, True).pack(side="left")
        self.spinner = Spinner(hd, 22); self.spinner.pack(side="right", padx=6)
        GlassButton(hd, "Check now", self.check_now, "cyan", 110, 34, 10).pack(side="right")
        wrap, self.tree = make_table(tc.body, [("pair", "Pair", 100, "center"), ("cond", "Condition", 150, "w"),
                                                ("target", "Target", 110, "e"), ("state", "Status", 100, "center"),
                                                ("checked", "Last checked", 150, "center"), ("fired", "Last triggered", 150, "center"),
                                                ("note", "Note", 200, "w")], 9)
        wrap.pack(fill="x")
        row = tk.Frame(tc.body, bg=C["glass"]); row.pack(fill="x", pady=(10, 0))
        GlassButton(row, "Edit", self.edit, "ghost", 80, 34, 10).pack(side="left")
        GlassButton(row, "Enable / Disable", self.toggle, "ghost", 150, 34, 10).pack(side="left", padx=8)
        GlassButton(row, "Delete", self.delete, "danger", 90, 34, 10).pack(side="left")
        self.enabled_note = make_label(self.body, "", 9, color=C["amber"]); self.enabled_note.pack(anchor="w", padx=10, pady=(0, 20))

    def on_show(self, **_):
        self.load()
        on = self.app.db.get_setting("alerts_enabled") == "1"
        self.enabled_note.configure(text="" if on else "Alert checking is switched off in Settings → Notifications.")

    def load(self):
        rows = self.app.db.alerts()
        fill_table(self.tree, [(f"{a['base']}/{a['quote']}", DIRS[a["direction"]], a["target"],
                                "Active" if a["enabled"] else "Off", (a["last_checked"] or "—").replace("T", " "),
                                (a["last_triggered"] or "—").replace("T", " "), a["note"] or "") for a in rows],
                   [a["id"] for a in rows])

    def _selected(self):
        sel = self.tree.selection()
        if len(sel) != 1:
            self.app.toast("Select exactly one alert.", "warning")
            return None
        return int(sel[0])

    def save(self):
        args = (self.base.get(), self.quote.get(), self.target.get().strip(), self.direction.get(), self.note.get())
        try:
            if self.editing:
                self.app.db.update_alert(self.editing, *args)
                self.app.db.set_alert_enabled(self.editing, True)
                msg = "Alert updated"
            else:
                self.app.db.add_alert(*args)
                msg = "Alert created"
        except DatabaseError as exc:
            self.app.toast(str(exc), "warning")
            return
        self.app.toast(msg, "success")
        self.reset_form()
        self.load()

    def reset_form(self):
        self.editing = None
        self.form_title.configure(text="New alert")
        self.save_btn.set_text("Create alert")
        self.cancel_btn.pack_forget()
        self.target.set(""); self.note.set("")

    def edit(self):
        aid = self._selected()
        if aid is None:
            return
        a = next(x for x in self.app.db.alerts() if x["id"] == aid)
        self.editing = aid
        self.base.set(a["base"]); self.quote.set(a["quote"]); self.direction.set(a["direction"])
        self.target.set(a["target"]); self.note.set(a["note"] or "")
        self.form_title.configure(text=f"Editing alert #{aid}")
        self.save_btn.set_text("Save changes")
        self.cancel_btn.pack(side="left")

    def toggle(self):
        aid = self._selected()
        if aid is None:
            return
        a = next(x for x in self.app.db.alerts() if x["id"] == aid)
        self.app.db.set_alert_enabled(aid, not a["enabled"])
        self.load()

    def delete(self):
        aid = self._selected()
        if aid is not None and ask_confirm(self, "Delete alert?", "This alert will be removed permanently.", "Delete", True):
            self.app.db.delete_alert(aid)
            self.load()

    def check_now(self):
        self.spinner.start()
        self.app.run_alert_check(done=lambda n: (self.spinner.stop(), self.load(),
                                                 self.app.toast(f"{n} alert(s) triggered" if n else "No alert reached its target yet.",
                                                                "success" if n else "info")),
                                 failed=lambda e: self.spinner.stop())

    def refresh(self, force=True):
        self.check_now()
