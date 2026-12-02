"""Custom dropdown menus (currency picker with search + generic option picker)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ui.components.common import C, F, badge_photo, parent_bg


class _Dropdown(tk.Frame):
    searchable = False
    popup_width = 0

    def __init__(self, parent, command=None, width=220, bg=None):
        super().__init__(parent, bg=C["border"], padx=1, pady=1, cursor="hand2")
        self.command, self._value, self._popup, self._imgs = command, None, None, []
        self.face = tk.Frame(self, bg=C["glass_lo"], width=width, height=44)
        self.face.pack(fill="both", expand=True)
        self.face.pack_propagate(False)
        self.icon = tk.Label(self.face, bg=C["glass_lo"], bd=0)
        self.icon.pack(side="left", padx=(10, 6))
        self.text = tk.Label(self.face, bg=C["glass_lo"], fg=C["text"], font=F(11, True), anchor="w")
        self.text.pack(side="left", fill="x", expand=True)
        self.arrow = tk.Label(self.face, text="⌄", bg=C["glass_lo"], fg=C["muted"], font=F(13, True))
        self.arrow.pack(side="right", padx=10)
        for w in (self, self.face, self.icon, self.text, self.arrow):
            w.bind("<Button-1>", lambda e: self.toggle())
            w.bind("<Enter>", lambda e: self._tint(C["glass_hi"], C["accent"]))
            w.bind("<Leave>", lambda e: self._tint(C["glass_lo"], C["border"]))

    def _tint(self, fill, border):
        for w in (self.face, self.icon, self.text, self.arrow):
            w.configure(bg=fill)
        self.configure(bg=border)

    # -- subclass API --------------------------------------------------------
    def items(self, query: str):          # -> list[(key, text, PhotoImage|None)]
        raise NotImplementedError

    def face_for(self, key):               # -> (text, PhotoImage|None)
        raise NotImplementedError

    # -- public ----------------------------------------------------------------
    def get(self):
        return self._value

    def set(self, key, fire=False):
        self._value = key
        text, img = self.face_for(key)
        self.text.configure(text=text)
        self.icon.configure(image=img or "")
        self.icon.image = img
        if fire and self.command:
            self.command(key)

    def toggle(self):
        if self._popup is not None:
            self.close()
        else:
            self.open()

    def open(self):
        top = tk.Toplevel(self)
        top.overrideredirect(True)
        top.configure(bg=C["accent"])
        width = max(self.winfo_width(), self.popup_width or 300)
        height = 340 if self.searchable else min(36 * len(self.items("")) + 14, 300)
        x, y = self.winfo_rootx(), self.winfo_rooty() + self.winfo_height() + 4
        if y + height > self.winfo_screenheight() - 40:
            y = self.winfo_rooty() - height - 4
        top.geometry(f"{width}x{height}+{x}+{y}")
        box = tk.Frame(top, bg=C["glass"])
        box.pack(fill="both", expand=True, padx=1, pady=1)
        self._query = tk.StringVar()
        if self.searchable:
            e = tk.Entry(box, textvariable=self._query, font=F(11), bg=C["glass_lo"], fg="white", insertbackground="white",
                         relief="flat", highlightthickness=0)
            e.pack(fill="x", padx=8, pady=8, ipady=7)
            e.focus_set()
            self._query.trace_add("write", lambda *a: self._fill())
            e.bind("<Down>", lambda ev: (self.tree.focus_set(), None))
            e.bind("<Return>", lambda ev: self._pick_first())
        self.tree = ttk.Treeview(box, show="tree", style="Glass.Treeview", selectmode="browse")
        self.tree.column("#0", width=width - 20)
        self.tree.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.tree.bind("<ButtonRelease-1>", self._pick)
        self.tree.bind("<Return>", self._pick)
        top.bind("<Escape>", lambda ev: self.close())
        top.bind("<FocusOut>", lambda ev: self.after(120, self._maybe_close))
        self._popup = top
        self._fill()
        top.focus_force()
        if not self.searchable:
            self.tree.focus_set()

    def _fill(self):
        self.tree.delete(*self.tree.get_children())
        self._imgs = []
        rows = self.items(self._query.get() if self.searchable else "")[:300]
        for key, text, img in rows:
            self._imgs.append(img)
            kw = {"image": img} if img else {}
            self.tree.insert("", "end", iid=str(key) if key != "" else "__all__", text="  " + text, **kw)
        cur = "__all__" if self._value == "" else self._value
        if cur is not None and self.tree.exists(str(cur)):
            self.tree.selection_set(str(cur))
            self.tree.see(str(cur))

    def _pick_first(self):
        kids = self.tree.get_children()
        if kids:
            self._choose(kids[0])

    def _pick(self, _e=None):
        sel = self.tree.selection()
        if sel:
            self._choose(sel[0])

    def _choose(self, iid):
        key = "" if iid == "__all__" else iid
        self.close()
        self.set(key, fire=True)

    def _maybe_close(self):
        if self._popup is None:
            return
        focus = self.focus_get()
        if focus is None or str(focus).find(str(self._popup)) != 0:
            self.close()

    def close(self):
        if self._popup is not None:
            try:
                self._popup.destroy()
            finally:
                self._popup = None


class CurrencyDropdown(_Dropdown):
    searchable = True
    popup_width = 360

    def __init__(self, parent, manager, initial="USD", command=None, width=240, allow_all=False, bg=None):
        self.manager, self.allow_all = manager, allow_all
        super().__init__(parent, command, width, bg)
        self.set(initial)

    def items(self, query):
        out = [("", "All currencies", None)] if (self.allow_all and not query) else []
        for c in self.manager.search(query):
            out.append((c, f"{c}   {self.manager.name(c)}", badge_photo(self.manager, c, 22)))
        return out

    def face_for(self, key):
        if not key:
            return "All currencies", None
        return f"{key}   {self.manager.name(key)}", badge_photo(self.manager, key, 26)


class OptionDropdown(_Dropdown):
    def __init__(self, parent, values, initial=None, command=None, width=180, bg=None, labels=None):
        self.values, self.labels = list(values), labels or {}
        super().__init__(parent, command, width, bg)
        self.set(initial if initial is not None else self.values[0])

    def items(self, query):
        return [(v, self.labels.get(v, str(v)), None) for v in self.values]

    def face_for(self, key):
        return self.labels.get(key, str(key)), None
