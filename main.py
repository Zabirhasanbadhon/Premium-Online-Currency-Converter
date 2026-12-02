"""GlassFX - Online Currency Converter System (entry point)."""
from __future__ import annotations

import ctypes
import queue
import sys
import threading
import time
import tkinter as tk
import traceback
from tkinter import ttk

from PIL import ImageTk

import config
from api.api_cache import ApiCache
from api.currency_api import ApiError, CurrencyAPI
from core.alert_manager import AlertManager, desktop_notify
from core.converter import Converter
from core.currency_manager import CurrencyManager
from database.database import Database
from ui.components.common import C, F, init_fonts, logo_image, make_background
from ui.components.notifications import ToastManager
from ui.components.sidebar import NAV, Sidebar
from ui.components.topbar import TopBar


def _page_classes() -> dict:
    from ui.about import AboutPage
    from ui.ai_insights import AIInsightsPage
    from ui.alerts import AlertsPage
    from ui.analytics import AnalyticsPage
    from ui.comparison import ComparisonPage
    from ui.converter import ConverterPage
    from ui.dashboard import DashboardPage
    from ui.favorites import FavoritesPage
    from ui.history import HistoryPage
    from ui.multi_converter import MultiConverterPage
    from ui.settings import SettingsPage
    return {"dashboard": DashboardPage, "converter": ConverterPage, "analytics": AnalyticsPage,
            "comparison": ComparisonPage, "favorites": FavoritesPage, "history": HistoryPage,
            "multi": MultiConverterPage, "insights": AIInsightsPage, "alerts": AlertsPage,
            "settings": SettingsPage, "about": AboutPage}


class _NoScroll:
    def scroll_top(self):
        pass


class ErrorPage(tk.Frame):
    """Shown instead of a blank area if a page fails to build, so the cause is visible."""
    subtitle = "This page failed to load"

    def __init__(self, parent, title: str, details: str):
        super().__init__(parent, bg=C["bg"])
        self.title, self.scroll = title, _NoScroll()
        tk.Label(self, text="This page could not be built", font=F(16, True), fg=C["red"], bg=C["bg"]).pack(anchor="w", padx=30, pady=(30, 6))
        tk.Label(self, text="Please send the text below (also saved to data/glassfx.log).", font=F(10), fg=C["muted"],
                 bg=C["bg"]).pack(anchor="w", padx=30)
        box = tk.Text(self, bg=C["glass_lo"], fg=C["text"], font=("Consolas", 9), relief="flat", wrap="word", height=22)
        box.insert("1.0", details)
        box.pack(fill="both", expand=True, padx=30, pady=16)

    def on_show(self, **_):
        pass

    def refresh(self, force=True):
        pass


class GlassFXApp(tk.Tk):
    def __init__(self):
        super().__init__()
        config.ensure_dirs()
        self.db = Database(config.DB_PATH)
        s = self.db.all_settings()
        C["accent"] = s["accent"]
        self.title(config.APP_FULL_NAME)
        self.geometry("1440x900")
        self.minsize(1100, 700)
        self.configure(bg=C["bg"])
        init_fonts(self, s["font_scale"])
        self._icon = ImageTk.PhotoImage(logo_image(128))
        self.iconphoto(True, self._icon)
        self._dark_titlebar()
        self._style()

        # services
        self.cache = ApiCache(self.db)
        self.api = CurrencyAPI(self.cache)
        self.currencies = CurrencyManager(self.api)
        self.converter = Converter(self.api, self.db)
        self.alerts = AlertManager(self.db, self.api)
        self._q: "queue.Queue" = queue.Queue()
        self.api.on_status = lambda st: self._q.put((lambda: self.topbar.set_status(st), None))

        # persistent background image (regenerated on resize / settings change)
        self.bg_image = make_background(1440, 900, s["background"], s["background_image"])
        self._bg_job = None
        self.toasts = ToastManager(self)

        self.sidebar = Sidebar(self, self, self.navigate)
        self.topbar = TopBar(self, self, self.refresh_current)
        self.content = tk.Frame(self, bg=C["bg"])
        self.sidebar.pack(side="left", fill="y")
        self.topbar.pack(side="top", fill="x")
        self.content.pack(side="top", fill="both", expand=True)

        self.classes = _page_classes()
        self.pages, self.current = {}, None
        self.currencies.load_cached()          # instant; network refresh happens in the background
        self.navigate("dashboard")
        self.bind("<Configure>", self._on_resize)
        self.protocol("WM_DELETE_WINDOW", self.shutdown)
        self.after(40, self._poll)
        self.after(200, self._background_currency_refresh)
        self._last_refresh = self._last_alert = time.time()
        self.after(8000, self.run_alert_check)
        self.after(60000, self._tick)

    # -- look & feel -------------------------------------------------------------
    def _dark_titlebar(self):
        if sys.platform != "win32":
            return
        try:  # Windows 10 1809+/11: dark native title bar
            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            for attr in (20, 19):
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(ctypes.c_int(1)), 4)
        except Exception:
            pass

    def _style(self):
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("Glass.Treeview", background=C["glass_lo"], fieldbackground=C["glass_lo"], foreground=C["text"],
                     rowheight=34, borderwidth=0, font=F(10))
        st.configure("Glass.Treeview.Heading", background=C["glass_hi"], foreground=C["muted"], relief="flat", font=F(9, True),
                     padding=(8, 8))
        st.map("Glass.Treeview", background=[("selected", C["accent"])], foreground=[("selected", "#ffffff")])
        st.map("Glass.Treeview.Heading", background=[("active", C["border"])])
        st.layout("Glass.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        st.configure("Glass.Vertical.TScrollbar", background=C["border"], troughcolor=C["glass"], bordercolor=C["glass"],
                     arrowcolor=C["glass"], lightcolor=C["border"], darkcolor=C["border"], gripcount=0)

    def apply_background(self):
        s = self.db.all_settings()
        self.bg_image = make_background(max(self.winfo_width(), 1440), max(self.winfo_height(), 900),
                                        s["background"], s["background_image"])
        self.sidebar.redraw()
        self.topbar.redraw()

    def _on_resize(self, e):
        if e.widget is self:
            if self._bg_job:
                self.after_cancel(self._bg_job)
            self._bg_job = self.after(300, self.apply_background)

    # -- navigation --------------------------------------------------------------
    def navigate(self, key: str, **kwargs):
        if key not in self.classes:
            return
        if key not in self.pages:
            try:
                self.pages[key] = self.classes[key](self.content, self)
            except Exception:
                tb = traceback.format_exc()
                self._log(tb)
                self.pages[key] = ErrorPage(self.content, self.classes[key].title or key, tb)
        page = self.pages[key]
        if self.current is not None and self.current is not page:
            self.current.pack_forget()
        self.current, self.current_key = page, key
        page.pack(fill="both", expand=True)
        self.sidebar.set_active(key)
        self.topbar.set_title(page.title, page.subtitle)
        page.scroll.scroll_top()
        try:
            page.on_show(**kwargs)
        except Exception:
            self._log(traceback.format_exc())
            self.toast("This page hit an error - details saved to data/glassfx.log", "error", 7000)

    @staticmethod
    def _log(text: str) -> None:
        print(text, file=sys.stderr)
        try:
            with open(config.DATA_DIR / "glassfx.log", "a", encoding="utf-8") as fh:
                fh.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}]\n{text}")
        except OSError:
            pass

    def refresh_current(self):
        if self.current:
            self.current.refresh(True)

    def toast(self, message, kind="info", ms=3800):
        self.toasts.show(message, kind, ms)

    # -- background work ---------------------------------------------------------
    def run_async(self, fn, ok=None, err=None, quiet=False):
        """Run fn in a worker thread; callbacks run on the Tk thread. Never blocks the UI."""
        def worker():
            try:
                res = fn()
            except ApiError as exc:
                self._q.put((self._deliver_err, (err, exc, quiet)))
            except Exception as exc:
                traceback.print_exc()
                self._q.put((self._deliver_err, (err, exc, quiet)))
            else:
                self._q.put((self._deliver_ok, (ok, res)))
        threading.Thread(target=worker, daemon=True).start()

    def _deliver_ok(self, ok, res):
        if ok:
            ok(res)

    def _deliver_err(self, err, exc, quiet):
        if err:
            err(exc)
        elif not quiet:
            self.toast(str(exc) or exc.__class__.__name__, "error")

    def _poll(self):
        try:
            while True:
                fn, args = self._q.get_nowait()
                try:
                    fn(*args) if args is not None else fn()
                except Exception:
                    traceback.print_exc()
        except queue.Empty:
            pass
        self.after(40, self._poll)

    def _background_currency_refresh(self):
        def ok(loaded):
            if loaded and self.current is not None:
                self.current.on_show() if self.current_key in ("dashboard",) else None
        self.run_async(lambda: self.currencies.load(force=False), ok, lambda e: None, quiet=True)

    def report_callback_exception(self, exc, val, tb):
        """Tk callback errors: log to data/glassfx.log, show a toast, keep running."""
        self._log("".join(traceback.format_exception(exc, val, tb)))
        try:
            self.toast(f"Unexpected error: {val}", "error", 7000)
        except Exception:
            pass

    # -- alerts & auto refresh ---------------------------------------------------
    def run_alert_check(self, done=None, failed=None):
        def work():
            fired = []
            self.alerts.check_all(lambda a, r: fired.append((a, r)))
            return fired

        def ok(fired):
            for a, r in fired:
                text = (f"{a['base']}/{a['quote']} is now {r:,.4f} - target {a['target']} "
                        f"({'above' if a['direction'] == 'above' else 'below'}) reached.")
                self.toast("Rate alert: " + text, "success", 9000)
                if self.db.get_setting("desktop_notifications") == "1":
                    desktop_notify("GlassFX rate alert", text)
            if fired and self.current_key == "alerts":
                self.pages["alerts"].load()
            if done:
                done(len(fired))
        self._last_alert = time.time()
        self.run_async(work, ok, failed or (lambda e: None), quiet=True)

    def _tick(self):
        now = time.time()
        try:
            if self.db.get_setting("alerts_enabled") == "1":
                minutes = int(self.db.get_setting("alert_interval_minutes"))
                if now - self._last_alert >= minutes * 60:
                    self.run_alert_check()
            minutes = int(self.db.get_setting("auto_refresh_minutes"))
            if minutes and now - self._last_refresh >= minutes * 60:
                self._last_refresh = now
                if self.current_key in ("dashboard", "favorites"):
                    self.current.refresh(False)
        except Exception:
            traceback.print_exc()
        self.after(60000, self._tick)

    def shutdown(self):
        try:
            self.db.close()
        finally:
            self.destroy()


def main() -> None:
    app = GlassFXApp()
    app.mainloop()


if __name__ == "__main__":
    main()
