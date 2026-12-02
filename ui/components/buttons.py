"""Custom buttons, toggle, segmented control and the animated swap button."""
from __future__ import annotations

import math
import tkinter as tk

from PIL import Image, ImageDraw, ImageTk

from ui.components.common import C, F, hex_rgb, mix, parent_bg, render_round

STYLES = {  # (top, bottom, hover_top, hover_bottom, text, border)
    "primary": ("#8b5cf6", "#6d3fe0", "#a07bff", "#7c4df0", "#ffffff", (170, 140, 255)),
    "cyan": ("#22d3ee", "#0ea5c6", "#4de0f5", "#22b8d8", "#06222b", (150, 240, 255)),
    "ghost": ("#2a2766", "#211f55", "#37338a", "#2b2870", "#ffffff", (88, 84, 160)),
    "danger": ("#f43f5e", "#cf2c4a", "#ff5c77", "#e0405b", "#ffffff", (255, 150, 165)),
}


class GlassButton(tk.Canvas):
    """Rounded gradient button with eased hover animation."""

    def __init__(self, parent, text="", command=None, style="primary", width=140, height=40,
                 font_size=11, radius=14, bg=None):
        super().__init__(parent, width=width, height=height, bg=bg or parent_bg(parent),
                         highlightthickness=0, bd=0, cursor="hand2")
        self.text, self.command, self.style = text, command, style
        self.w, self.h, self.radius, self.font_size = width, height, radius, font_size
        self.enabled, self._frames, self._pos, self._target, self._job = True, [], 0, 0, None
        self._render()
        self.bind("<Enter>", lambda e: self._animate(1))
        self.bind("<Leave>", lambda e: self._animate(0))
        self.bind("<ButtonRelease-1>", self._click)

    def _render(self):
        top, bot, htop, hbot, self.fg, border = STYLES[self.style]
        bg = self.cget("bg")
        a = render_round(self.w, self.h, self.radius, hex_rgb(top), border=None, bg=bg, fill_bottom=hex_rgb(bot))
        b = render_round(self.w, self.h, self.radius, hex_rgb(htop), border=border, bg=bg, fill_bottom=hex_rgb(hbot))
        self._frames = [ImageTk.PhotoImage(Image.blend(a, b, t / 4)) for t in range(5)]
        self.delete("all")
        self._img = self.create_image(0, 0, anchor="nw", image=self._frames[self._pos])
        self._txt = self.create_text(self.w / 2, self.h / 2, text=self.text, fill=self.fg, font=F(self.font_size, True))

    def _animate(self, target):
        if not self.enabled:
            return
        self._target = target * 4
        if self._job is None:
            self._step()

    def _step(self):
        if self._pos == self._target:
            self._job = None
            return
        self._pos += 1 if self._target > self._pos else -1
        self.itemconfigure(self._img, image=self._frames[self._pos])
        self._job = self.after(18, self._step)

    def _click(self, e):
        if self.enabled and self.command and 0 <= e.x <= self.w and 0 <= e.y <= self.h:
            self.command()

    def set_text(self, text):
        self.text = text
        self.itemconfigure(self._txt, text=text)

    def set_enabled(self, enabled: bool):
        self.enabled = enabled
        self.itemconfigure(self._txt, fill=self.fg if enabled else C["dim"])
        self.configure(cursor="hand2" if enabled else "arrow")


def draw_swap_frame(s: int, angle: float, bg_rgb) -> Image.Image:
    """One frame of the swap icon: two circular arrows rotated by `angle` degrees."""
    k = 4
    img = Image.new("RGBA", (s * k, s * k), tuple(bg_rgb) + (255,))
    d = ImageDraw.Draw(img)
    d.ellipse((2 * k, 2 * k, (s - 2) * k, (s - 2) * k), fill=hex_rgb("#7c3aed") + (255,), outline=(205, 185, 255, 255), width=k)
    cx = cy = s * k / 2
    r = s * k * 0.23
    for base in (0, 180):
        a0 = math.radians(angle + base - 70)
        a1 = math.radians(angle + base + 70)
        pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / 24), cy + r * math.sin(a0 + (a1 - a0) * i / 24)) for i in range(25)]
        d.line(pts, fill="white", width=int(2.4 * k), joint="curve")
        px, py = pts[-1]
        tx, ty = -math.sin(a1), math.cos(a1)          # tangent (direction of travel)
        nx, ny = math.cos(a1), math.sin(a1)           # normal
        h, w = 5.5 * k, 4.2 * k
        d.polygon([(px + tx * h, py + ty * h), (px + nx * w, py + ny * w), (px - nx * w, py - ny * w)], fill="white")
    return img.convert("RGB").resize((s, s), Image.LANCZOS)


class SwapButton(tk.Canvas):
    """Round swap button; the arrows spin 180 degrees when clicked."""

    FRAMES = 10

    def __init__(self, parent, command=None, size=52, bg=None):
        super().__init__(parent, width=size, height=size, bg=bg or parent_bg(parent), highlightthickness=0,
                         bd=0, cursor="hand2")
        self.command, self.size, self._busy, self._hover = command, size, False, False
        self._frames = [self._frame(i * 180 / self.FRAMES) for i in range(self.FRAMES + 1)]
        self._item = self.create_image(0, 0, anchor="nw", image=self._frames[0])
        self.bind("<ButtonRelease-1>", lambda e: self.spin())

    def _frame(self, angle):
        return ImageTk.PhotoImage(draw_swap_frame(self.size, angle, hex_rgb(self.cget("bg"))))

    def spin(self):
        if self._busy:
            return
        self._busy = True
        if self.command:
            self.command()
        self._advance(0)

    def _advance(self, i):
        self.itemconfigure(self._item, image=self._frames[i])
        if i < self.FRAMES:
            self.after(22, lambda: self._advance(i + 1))
        else:
            self.itemconfigure(self._item, image=self._frames[0])
            self._busy = False


class Toggle(tk.Canvas):
    """On/off switch with sliding knob."""

    def __init__(self, parent, value=False, command=None, bg=None):
        super().__init__(parent, width=48, height=26, bg=bg or parent_bg(parent), highlightthickness=0, bd=0, cursor="hand2")
        self.value, self.command = bool(value), command
        self._x = 1.0 if self.value else 0.0
        self._draw()
        self.bind("<ButtonRelease-1>", lambda e: self.toggle())

    def get(self) -> bool:
        return self.value

    def set(self, value: bool):
        self.value, self._x = bool(value), (1.0 if value else 0.0)
        self._draw()

    def toggle(self):
        self.value = not self.value
        self._slide()
        if self.command:
            self.command(self.value)

    def _slide(self):
        goal = 1.0 if self.value else 0.0
        if abs(self._x - goal) < 0.05:
            self._x = goal
        else:
            self._x += 0.2 if goal > self._x else -0.2
            self.after(15, self._slide)
        self._draw()

    def _draw(self):
        self.delete("all")
        col = mix(C["border"], C["accent"], self._x)
        r = 13
        self.create_oval(1, 1, 2 * r, 2 * r, fill=col, outline="")
        self.create_oval(48 - 2 * r, 1, 47, 2 * r, fill=col, outline="")
        self.create_rectangle(r, 1, 48 - r, 2 * r, fill=col, outline="")
        kx = 4 + self._x * 22
        self.create_oval(kx, 4, kx + 18, 22, fill="white", outline="")


class Segmented(tk.Frame):
    """Pill-style segmented selector."""

    def __init__(self, parent, options, command=None, selected=None, bg=None):
        super().__init__(parent, bg=bg or parent_bg(parent))
        self.command, self.options, self.value = command, list(options), selected or options[0]
        self._labels = {}
        for opt in self.options:
            lb = tk.Label(self, text=opt, font=F(10, True), padx=14, pady=7, cursor="hand2", fg=C["muted"], bg=C["glass_lo"])
            lb.pack(side="left", padx=(0, 2))
            lb.bind("<Button-1>", lambda e, o=opt: self.select(o))
            lb.bind("<Enter>", lambda e, o=opt: self._hover(o, True))
            lb.bind("<Leave>", lambda e, o=opt: self._hover(o, False))
            self._labels[opt] = lb
        self._paint()

    def _hover(self, opt, on):
        if opt != self.value:
            self._labels[opt].configure(bg=C["glass_hi"] if on else C["glass_lo"])

    def _paint(self):
        for o, lb in self._labels.items():
            on = o == self.value
            lb.configure(bg=C["accent"] if on else C["glass_lo"], fg="white" if on else C["muted"])

    def select(self, opt, fire=True):
        self.value = opt
        self._paint()
        if fire and self.command:
            self.command(opt)

    def get(self):
        return self.value
