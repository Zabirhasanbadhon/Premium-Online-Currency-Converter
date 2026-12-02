"""Shared UI helpers: fonts, Pillow rendering (gradients, glass panels), scrolling, spinner."""
from __future__ import annotations

import math
import tkinter as tk
from tkinter import font as tkfont
from typing import Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk

def _fallback_font(size: int):
    """Scalable default font when no TrueType font from the usual list is installed."""
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


import config

C = config.C
_font = {"family": "Segoe UI", "scale": 1.0}


def init_fonts(root: tk.Misc, scale_name: str = "Medium") -> str:
    """Pick the first installed font from Inter / Poppins / Segoe UI."""
    installed = set(tkfont.families(root))
    for fam in config.FONT_CANDIDATES:
        if fam in installed:
            _font["family"] = fam
            break
    else:
        _font["family"] = "Segoe UI" if "Segoe UI" in installed else "Helvetica"
    _font["scale"] = config.FONT_SCALES.get(scale_name, 1.0)
    return _font["family"]


def F(size: int = 11, bold: bool = False) -> tuple:
    return (_font["family"], max(7, round(size * _font["scale"])), "bold" if bold else "normal")


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_hex(rgb) -> str:
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in rgb)


def mix(c1: str, c2: str, t: float) -> str:
    a, b = hex_rgb(c1), hex_rgb(c2)
    return rgb_hex([a[i] * (1 - t) + b[i] * t for i in range(3)])


def parent_bg(widget: tk.Misc, default: str = C["bg"]) -> str:
    try:
        return widget.cget("bg")
    except tk.TclError:
        return default


# --- Pillow rendering ---------------------------------------------------------
def make_background(w: int, h: int, style: str = "Aurora", custom_path: str = "") -> Image.Image:
    """Dark gradient background with soft glows; or a user image darkened for readability."""
    w, h = max(w, 200), max(h, 200)
    if style == "Custom" and custom_path:
        try:
            img = Image.open(custom_path).convert("RGB")
            scale = max(w / img.width, h / img.height)
            img = img.resize((int(img.width * scale) + 1, int(img.height * scale) + 1), Image.LANCZOS)
            img = img.crop(((img.width - w) // 2, (img.height - h) // 2, (img.width - w) // 2 + w, (img.height - h) // 2 + h))
            return Image.blend(img, Image.new("RGB", (w, h), hex_rgb(C["bg"])), 0.72)
        except OSError:
            pass
    navy, purple, glow1, glow2 = config.BACKGROUND_STYLES.get(style, config.BACKGROUND_STYLES["Aurora"])
    sw, sh = w // 3, h // 3
    yy, xx = np.mgrid[0:sh, 0:sw]
    t = (xx / sw * 0.45 + yy / sh * 0.55)[..., None]
    a, b, mid = np.array(hex_rgb(navy)), np.array(hex_rgb(purple)), np.array(hex_rgb(C["midnight"]))
    base = np.where(t < 0.5, a + (mid - a) * (t / 0.5), mid + (b - mid) * ((t - 0.5) / 0.5))
    img = Image.fromarray(base.astype("uint8"), "RGB")
    glow = Image.new("RGB", (sw, sh), (0, 0, 0))
    d = ImageDraw.Draw(glow)
    d.ellipse((sw * 0.55, -sh * 0.35, sw * 1.2, sh * 0.5), fill=hex_rgb(glow1))
    d.ellipse((-sw * 0.25, sh * 0.6, sw * 0.4, sh * 1.3), fill=hex_rgb(glow2))
    glow = glow.filter(ImageFilter.GaussianBlur(max(sw // 6, 4)))
    img = Image.blend(img, Image.fromarray(np.clip(np.array(img) + np.array(glow) * 0.55, 0, 255).astype("uint8")), 1.0)
    return img.resize((w, h), Image.BICUBIC)


def glass_crop(bg: Image.Image, box: tuple[int, int, int, int], tint: float = 0.07, dark: float = 0.38) -> Image.Image:
    """Frosted-glass slice of the window background: blur + darken + white tint + hairline border."""
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(bg.width, max(x1, x0 + 1)), min(bg.height, max(y1, y0 + 1))
    crop = bg.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(14))
    crop = Image.blend(crop, Image.new("RGB", crop.size, (6, 5, 24)), dark)
    crop = Image.blend(crop, Image.new("RGB", crop.size, (255, 255, 255)), tint)
    ImageDraw.Draw(crop).rectangle((0, 0, crop.width - 1, crop.height - 1), outline=(255, 255, 255, 0))
    return crop


def render_round(w: int, h: int, radius: int, fill, border=None, bg: str = C["bg"], shadow: int = 0,
                 glow: Optional[str] = None, fill_bottom=None) -> Image.Image:
    """Anti-aliased rounded rectangle (3x supersampled). fill/fill_bottom are RGB tuples (gradient)."""
    k = 3
    m = shadow
    W, H = (w + 2 * m) * k, (h + 2 * m) * k
    base = Image.new("RGB", (W, H), hex_rgb(bg))
    if shadow:
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).rounded_rectangle((m * k, m * k + 3 * k, (m + w) * k, (m + h) * k + 3 * k), radius * k, fill=120)
        sh = sh.filter(ImageFilter.GaussianBlur(m * k / 2.2))
        base = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), base, sh)
    if glow:
        gl = Image.new("L", (W, H), 0)
        ImageDraw.Draw(gl).rounded_rectangle((m * k, m * k, (m + w) * k, (m + h) * k), radius * k, outline=255, width=2 * k)
        gl = gl.filter(ImageFilter.GaussianBlur(4 * k))
        base = Image.composite(Image.new("RGB", (W, H), hex_rgb(glow)), base, gl.point(lambda v: int(v * 0.55)))
    body = Image.new("RGB", (w * k, h * k))
    top, bot = np.array(fill, float), np.array(fill_bottom or fill, float)
    ramp = np.linspace(0, 1, h * k)[:, None, None]
    arr = (top + (bot - top) * ramp) * np.ones((1, w * k, 1))
    body = Image.fromarray(arr.astype("uint8"), "RGB")
    mask = Image.new("L", (w * k, h * k), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius * k, fill=255)
    base.paste(body, (m * k, m * k), mask)
    if border:
        ImageDraw.Draw(base).rounded_rectangle((m * k, m * k, (m + w) * k - 1, (m + h) * k - 1), radius * k,
                                               outline=border, width=k)
    return base.resize((w + 2 * m, h + 2 * m), Image.LANCZOS)


_slice_cache: dict = {}


def render_panel_fast(w: int, h: int, radius: int, fill, border=None, bg: str = C["bg"], shadow: int = 0,
                      glow: Optional[str] = None) -> Image.Image:
    """Same look as render_round for solid panels, but composed from a small pre-rendered
    tile (corners + 1px edge strips), so any size renders in a few milliseconds."""
    t = radius + shadow + 2
    W, H = w + 2 * shadow, h + 2 * shadow          # output includes the shadow margin, like render_round
    if W < 2 * t + 2 or H < 2 * t + 2:
        return render_round(w, h, radius, fill, border=border, bg=bg, shadow=shadow, glow=glow)
    key = (radius, tuple(fill), border, bg, shadow, glow)
    if key not in _slice_cache:
        side = 2 * radius + 8
        _slice_cache[key] = render_round(side, side, radius, fill, border=border, bg=bg, shadow=shadow, glow=glow)
    tile = _slice_cache[key]
    tw = tile.width
    out = Image.new("RGB", (W, H))
    out.paste(tile.crop((0, 0, t, t)), (0, 0))
    out.paste(tile.crop((tw - t, 0, tw, t)), (W - t, 0))
    out.paste(tile.crop((0, tw - t, t, tw)), (0, H - t))
    out.paste(tile.crop((tw - t, tw - t, tw, tw)), (W - t, H - t))
    iw, ih = W - 2 * t, H - 2 * t
    out.paste(tile.crop((t, 0, t + 1, t)).resize((iw, t), Image.NEAREST), (t, 0))
    out.paste(tile.crop((t, tw - t, t + 1, tw)).resize((iw, t), Image.NEAREST), (t, H - t))
    out.paste(tile.crop((0, t, t, t + 1)).resize((t, ih), Image.NEAREST), (0, t))
    out.paste(tile.crop((tw - t, t, tw, t + 1)).resize((t, ih), Image.NEAREST), (W - t, t))
    out.paste(tile.crop((t, t, t + 1, t + 1)).resize((iw, ih), Image.NEAREST), (t, t))
    return out


def logo_image(size: int = 128) -> Image.Image:
    """GlassFX logo: gradient rounded tile with a glass coin and a 'G'."""
    k = 4
    s = size * k
    tile = Image.new("RGB", (s, s))
    arr = np.zeros((s, s, 3))
    a, b = np.array(hex_rgb("#7c3aed")), np.array(hex_rgb("#06b6d4"))
    t = (np.add.outer(np.arange(s), np.arange(s)) / (2 * s))[..., None]
    tile = Image.fromarray((a + (b - a) * t).astype("uint8"), "RGB").convert("RGBA")
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, s - 1, s - 1), int(s * 0.24), fill=255)
    d = ImageDraw.Draw(tile, "RGBA")
    d.ellipse((s * 0.18, s * 0.18, s * 0.82, s * 0.82), fill=(255, 255, 255, 55), outline=(255, 255, 255, 190), width=k * 2)
    font = None
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(name, int(s * 0.42))
            break
        except OSError:
            continue
    d.text((s / 2, s / 2), "G", fill="white", font=font or _fallback_font(int(s * 0.34)), anchor="mm")
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(tile, (0, 0), mask)
    return out.resize((size, size), Image.LANCZOS)


_photo_cache: dict = {}


def badge_photo(manager, code: str, size: int = 28) -> ImageTk.PhotoImage:
    key = (code, size)
    if key not in _photo_cache:
        _photo_cache[key] = ImageTk.PhotoImage(manager.badge(code, size))
    return _photo_cache[key]


# --- widgets -----------------------------------------------------------------
def make_label(parent, text="", size=11, bold=False, color=None, bg=None, **kw) -> tk.Label:
    return tk.Label(parent, text=text, font=F(size, bold), fg=color or C["text"],
                    bg=bg or parent_bg(parent), **kw)


class GlassScrollbar(tk.Canvas):
    """Slim rounded scrollbar drawn on a canvas."""

    def __init__(self, parent, command, **kw):
        super().__init__(parent, width=10, bg=C["bg"], highlightthickness=0, bd=0, **kw)
        self.command, self.lo, self.hi, self._drag = command, 0.0, 1.0, None
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._move)

    def set(self, lo, hi):
        self.lo, self.hi = float(lo), float(hi)
        self._draw()

    def _draw(self):
        self.delete("all")
        h = self.winfo_height()
        if self.hi - self.lo >= 0.999 or h < 10:
            return
        y0, y1 = self.lo * h + 2, self.hi * h - 2
        r = 4
        self.create_polygon(2, y0 + r, 2 + r, y0, 8 - r, y0, 8, y0 + r, 8, y1 - r, 8 - r, y1, 2 + r, y1, 2, y1 - r,
                            smooth=True, fill=C["border"], outline="")

    def _press(self, e):
        h = max(1, self.winfo_height())
        if self.lo * h <= e.y <= self.hi * h:
            self._drag = e.y / h - self.lo
        else:
            self._drag = (self.hi - self.lo) / 2
            self._move(e)

    def _move(self, e):
        if self._drag is not None:
            self.command("moveto", max(0.0, min(1.0, e.y / max(1, self.winfo_height()) - self._drag)))


class ScrollFrame(tk.Frame):
    """Vertically scrollable container; put children in .inner."""

    def __init__(self, parent, bg=C["bg"]):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.bar = GlassScrollbar(self, self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.bar.pack(side="right", fill="y", padx=(0, 3), pady=4)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window(0, 0, anchor="nw", window=self.inner)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.bind("<Enter>", self._bind_wheel)
        self.bind("<Leave>", self._unbind_wheel)

    def _bind_wheel(self, _e=None):
        self.bind_all("<MouseWheel>", self._wheel)
        self.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-3, "units"))
        self.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(3, "units"))

    def _unbind_wheel(self, _e=None):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.unbind_all(seq)

    def _wheel(self, e):
        if self.inner.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-e.delta / 120) * 3 or (-3 if e.delta > 0 else 3), "units")

    def scroll_top(self):
        self.canvas.yview_moveto(0)


class Spinner(tk.Canvas):
    """Animated loading arc."""

    def __init__(self, parent, size=22, color=C["cyan"], bg=None):
        super().__init__(parent, width=size, height=size, bg=bg or parent_bg(parent), highlightthickness=0, bd=0)
        self.size, self.color, self._angle, self._job = size, color, 0, None

    def start(self):
        if self._job is None:
            self._tick()

    def _tick(self):
        self.delete("all")
        p = 3
        self.create_oval(p, p, self.size - p, self.size - p, outline=C["border"], width=2)
        self.create_arc(p, p, self.size - p, self.size - p, start=self._angle, extent=100, style="arc",
                        outline=self.color, width=3)
        self._angle = (self._angle - 18) % 360
        self._job = self.after(40, self._tick)

    def stop(self):
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        self.delete("all")


def reflow(container: tk.Misc, widgets: list, min_width: int = 300, gap: int = 12) -> None:
    """Lay widgets into as many equal columns as fit in container's width."""
    width = max(container.winfo_width(), min_width)
    cols = max(1, width // (min_width + gap))
    for w in widgets:
        w.grid_forget()
    for c in range(12):
        container.grid_columnconfigure(c, weight=1 if c < cols else 0, uniform="flow" if c < cols else "")
    for i, w in enumerate(widgets):
        w.grid(row=i // cols, column=i % cols, sticky="nsew", padx=gap // 2, pady=gap // 2)
