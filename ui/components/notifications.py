"""Toast notifications and glass confirm/error dialogs."""
from __future__ import annotations

import tkinter as tk

from ui.components.buttons import GlassButton
from ui.components.common import C, F

KINDS = {"info": (C["cyan"], "ℹ"), "success": (C["green"], "✓"), "error": (C["red"], "✕"), "warning": (C["amber"], "!")}


class ToastManager:
    """Stacked, auto-dismissing toasts anchored to the bottom-right of the window."""

    def __init__(self, root: tk.Misc):
        self.root, self.toasts = root, []

    def show(self, message: str, kind: str = "info", ms: int = 3800) -> None:
        color, icon = KINDS.get(kind, KINDS["info"])
        frame = tk.Frame(self.root, bg=C["glass_hi"], highlightbackground=color, highlightthickness=1)
        tk.Frame(frame, bg=color, width=5).pack(side="left", fill="y")
        tk.Label(frame, text=icon, font=F(14, True), fg=color, bg=C["glass_hi"], padx=10).pack(side="left")
        tk.Label(frame, text=message, font=F(10), fg=C["text"], bg=C["glass_hi"], wraplength=330, justify="left",
                 anchor="w", pady=12, padx=(0), ).pack(side="left", fill="x", padx=(0, 14))
        close = tk.Label(frame, text="×", font=F(14), fg=C["muted"], bg=C["glass_hi"], cursor="hand2", padx=8)
        close.pack(side="right")
        close.bind("<Button-1>", lambda e: self._dismiss(frame))
        self.toasts.append(frame)
        if len(self.toasts) > 4:
            self._dismiss(self.toasts[0])
        self._layout(slide=frame)
        self.root.after(ms, lambda: self._dismiss(frame))

    def _layout(self, slide=None):
        y = 24
        for t in reversed(self.toasts):
            t.update_idletasks()
            t.place(relx=1.0, rely=1.0, anchor="se", x=-24, y=-y)
            t.lift()
            y += t.winfo_reqheight() + 10
        if slide is not None:
            self._slide(slide, 40)

    def _slide(self, frame, offset):
        if frame not in self.toasts:
            return
        frame.place_configure(x=-24 + offset)
        if offset > 0:
            self.root.after(14, lambda: self._slide(frame, max(0, offset - 8)))

    def _dismiss(self, frame):
        if frame in self.toasts:
            self.toasts.remove(frame)
            frame.destroy()
            self._layout()


class _Dialog(tk.Toplevel):
    def __init__(self, parent, title, message, confirm_text, cancel_text, danger):
        super().__init__(parent)
        self.result = False
        self.withdraw()
        self.overrideredirect(True)
        self.configure(bg=C["accent"])
        box = tk.Frame(self, bg=C["glass"], padx=26, pady=22)
        box.pack(padx=1, pady=1)
        tk.Label(box, text=title, font=F(15, True), fg=C["text"], bg=C["glass"]).pack(anchor="w")
        tk.Label(box, text=message, font=F(10), fg=C["muted"], bg=C["glass"], wraplength=380, justify="left").pack(anchor="w", pady=(10, 20))
        row = tk.Frame(box, bg=C["glass"])
        row.pack(anchor="e")
        if cancel_text:
            GlassButton(row, cancel_text, lambda: self._done(False), "ghost", 110, 38).pack(side="left", padx=(0, 10))
        GlassButton(row, confirm_text, lambda: self._done(True), "danger" if danger else "primary", 120, 38).pack(side="left")
        self.bind("<Escape>", lambda e: self._done(False))
        self.update_idletasks()
        top = parent.winfo_toplevel()
        x = top.winfo_rootx() + (top.winfo_width() - self.winfo_reqwidth()) // 2
        y = top.winfo_rooty() + (top.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.deiconify()
        self.transient(top)
        self.grab_set()
        self.focus_force()

    def _done(self, value):
        self.result = value
        self.grab_release()
        self.destroy()


def ask_confirm(parent, title, message, confirm_text="Confirm", danger=False) -> bool:
    dlg = _Dialog(parent, title, message, confirm_text, "Cancel", danger)
    parent.wait_window(dlg)
    return dlg.result


def show_error(parent, title, message) -> None:
    dlg = _Dialog(parent, title, message, "OK", "", False)
    parent.wait_window(dlg)
