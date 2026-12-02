"""Matplotlib charts styled for the dark glass theme, embedded in Tkinter."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime

import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from ui.components.common import C


def style_axes(ax) -> None:
    ax.set_facecolor(C["glass"])
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(C["border"])
    ax.tick_params(colors=C["muted"], labelsize=8)
    ax.grid(True, color=C["border"], alpha=0.35, linewidth=0.6)
    ax.title.set_color(C["text"])
    ax.xaxis.label.set_color(C["muted"])
    ax.yaxis.label.set_color(C["muted"])


class ChartPanel(tk.Frame):
    def __init__(self, parent, figsize=(6, 3), title=""):
        super().__init__(parent, bg=C["glass"])
        self.fig = Figure(figsize=figsize, dpi=100, facecolor=C["glass"])
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().configure(bg=C["glass"], highlightthickness=0)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.title = title
        self.ax = None
        self.reset()

    def reset(self):
        self.fig.clear()
        self.ax = self.fig.add_subplot(111)
        style_axes(self.ax)
        if self.title:
            self.ax.set_title(self.title, fontsize=10, loc="left", pad=10, fontweight="bold")
        self.fig.subplots_adjust(left=0.09, right=0.97, top=0.86, bottom=0.17)
        return self.ax

    def message(self, text: str):
        ax = self.reset()
        ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
        ax.text(0.5, 0.5, text, ha="center", va="center", color=C["muted"], fontsize=10, transform=ax.transAxes, wrap=True)
        self.canvas.draw_idle()

    def draw(self):
        self.canvas.draw_idle()

    # -- chart helpers ---------------------------------------------------------
    def line(self, series, color=None, show_avg=True, mark_extremes=True, label=None):
        ax = self.reset()
        color = color or C["accent"]
        xs = [datetime.strptime(d, "%Y-%m-%d") for d, _ in series]
        ys = [v for _, v in series]
        ax.plot(xs, ys, color=color, linewidth=1.8, label=label)
        ax.fill_between(xs, ys, min(ys), color=color, alpha=0.14)
        if show_avg:
            avg = sum(ys) / len(ys)
            ax.axhline(avg, color=C["cyan"], linestyle="--", linewidth=0.9, alpha=0.8)
        if mark_extremes:
            hi, lo = ys.index(max(ys)), ys.index(min(ys))
            ax.scatter([xs[hi]], [ys[hi]], color=C["green"], s=28, zorder=5)
            ax.scatter([xs[lo]], [ys[lo]], color=C["red"], s=28, zorder=5)
        loc = mdates.AutoDateLocator()
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
        pad = (max(ys) - min(ys)) * 0.1 or max(ys) * 0.01
        ax.set_ylim(min(ys) - pad, max(ys) + pad)
        self.draw()
        return ax, xs, ys

    def bars(self, labels, values, colors=None, horizontal=False, log=False, fmt="{:,.2f}"):
        ax = self.reset()
        colors = colors or [C["accent"]] * len(values)
        if horizontal:
            b = ax.barh(labels, values, color=colors, height=0.6)
            ax.invert_yaxis()
        else:
            b = ax.bar(labels, values, color=colors, width=0.6)
        if log:
            (ax.set_xscale if horizontal else ax.set_yscale)("log")
        for rect, v in zip(b, values):
            if horizontal:
                ax.text(rect.get_width(), rect.get_y() + rect.get_height() / 2, " " + fmt.format(v), va="center",
                        color=C["muted"], fontsize=8)
            else:
                ax.text(rect.get_x() + rect.get_width() / 2, rect.get_height(), fmt.format(v), ha="center",
                        va="bottom", color=C["muted"], fontsize=8)
        ax.grid(axis="x" if not horizontal else "y", visible=False)
        self.draw()
        return ax
