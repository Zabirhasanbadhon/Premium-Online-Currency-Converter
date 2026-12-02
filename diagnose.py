"""Builds every page in a real Tk window and prints a layout report (no clicking needed).

    python diagnose.py

Send the printed text (also saved to data/diagnose.txt) if a page looks empty."""
import sys
import traceback

import tkinter as tk

import config
from main import GlassFXApp, ErrorPage


def describe(w, depth=0, lines=None, limit=2):
    lines = lines if lines is not None else []
    if depth <= limit:
        lines.append("  " * depth + f"{w.winfo_class()} {w.winfo_width()}x{w.winfo_height()} mapped={w.winfo_ismapped()}")
        for c in w.winfo_children()[:6]:
            describe(c, depth + 1, lines, limit)
    return lines


def main():
    out = [f"Python {sys.version.split()[0]}  Tk {tk.TkVersion}  platform {sys.platform}"]
    app = GlassFXApp()
    app.update()
    out.append(f"window {app.winfo_width()}x{app.winfo_height()}  content {app.content.winfo_width()}x{app.content.winfo_height()}")
    for key in app.classes:
        try:
            app.navigate(key)
            app.update()
            page = app.pages[key]
            out.append(f"\n== {key}: {type(page).__name__} {page.winfo_width()}x{page.winfo_height()} mapped={page.winfo_ismapped()}")
            if isinstance(page, ErrorPage):
                out.append("   BUILD FAILED - see data/glassfx.log")
                continue
            inner = page.scroll.inner
            out.append(f"   body children={len(inner.winfo_children())} body size={inner.winfo_width()}x{inner.winfo_height()} "
                       f"req={inner.winfo_reqwidth()}x{inner.winfo_reqheight()}")
            for line in describe(inner, 0, None, 1)[:8]:
                out.append("   " + line)
        except Exception:
            out.append(f"\n== {key}: EXCEPTION\n" + traceback.format_exc())
    text = "\n".join(out)
    print(text)
    config.ensure_dirs()
    (config.DATA_DIR / "diagnose.txt").write_text(text, encoding="utf-8")
    app.shutdown()


if __name__ == "__main__":
    main()
