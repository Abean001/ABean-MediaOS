"""Lightweight Cairo icon drawings (no external SVG deps)."""

from __future__ import annotations

import math
from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

IconPainter = Callable[[object, float, float, float, float, float], None]


def _stroke(cr, r: float, g: float, b: float, a: float = 1.0, width: float = 2.5) -> None:
    cr.set_source_rgba(r, g, b, a)
    cr.set_line_width(width)
    cr.set_line_cap(1)  # ROUND
    cr.set_line_join(1)


def paint_jellyfin(cr, x, y, w, h, alpha=1.0) -> None:
    cx, cy = x + w / 2, y + h / 2
    _stroke(cr, 0.54, 0.71, 0.97, alpha, 3)
    cr.move_to(cx, y + h * 0.18)
    cr.line_to(cx, y + h * 0.82)
    cr.stroke()
    for dx in (-w * 0.18, w * 0.18):
        cr.move_to(cx + dx, y + h * 0.28)
        cr.line_to(cx + dx, y + h * 0.72)
        cr.stroke()
    cr.arc(cx, cy, min(w, h) * 0.38, 0, 2 * math.pi)
    cr.stroke()


def paint_browser(cr, x, y, w, h, alpha=1.0) -> None:
    cx, cy = x + w / 2, y + h / 2
    r = min(w, h) * 0.36
    _stroke(cr, 0.91, 0.93, 0.95, alpha, 2.5)
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    cr.stroke()
    cr.move_to(cx - r, cy)
    cr.line_to(cx + r, cy)
    cr.stroke()
    cr.move_to(cx, cy - r)
    cr.line_to(cx, cy + r)
    cr.stroke()
    cr.new_sub_path()
    cr.arc(cx, cy, r * 0.55, -0.4, math.pi + 0.4)
    cr.stroke()


def paint_youtube(cr, x, y, w, h, alpha=1.0) -> None:
    pad = min(w, h) * 0.18
    _stroke(cr, 0.95, 0.35, 0.35, alpha, 2.5)
    cr.set_source_rgba(0.95, 0.35, 0.35, alpha)
    # Rounded rect
    rw, rh = w - 2 * pad, h - 2 * pad
    rx, ry = x + pad, y + pad
    rad = 8
    cr.new_path()
    cr.arc(rx + rad, ry + rad, rad, math.pi, 1.5 * math.pi)
    cr.arc(rx + rw - rad, ry + rad, rad, 1.5 * math.pi, 2 * math.pi)
    cr.arc(rx + rw - rad, ry + rh - rad, rad, 0, 0.5 * math.pi)
    cr.arc(rx + rad, ry + rh - rad, rad, 0.5 * math.pi, math.pi)
    cr.close_path()
    cr.fill()
    cr.set_source_rgba(1, 1, 1, alpha)
    cx, cy = x + w / 2, y + h / 2
    cr.move_to(cx - 8, cy - 10)
    cr.line_to(cx + 12, cy)
    cr.line_to(cx - 8, cy + 10)
    cr.close_path()
    cr.fill()


def paint_screensaver(cr, x, y, w, h, alpha=1.0) -> None:
    cx, cy = x + w / 2, y + h / 2
    r = min(w, h) * 0.34
    _stroke(cr, 0.91, 0.93, 0.95, alpha, 2.5)
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    cr.stroke()
    cr.move_to(cx, cy)
    cr.line_to(cx, cy - r * 0.55)
    cr.stroke()
    cr.move_to(cx, cy)
    cr.line_to(cx + r * 0.45, cy + r * 0.15)
    cr.stroke()


def paint_settings(cr, x, y, w, h, alpha=1.0) -> None:
    cx, cy = x + w / 2, y + h / 2
    r = min(w, h) * 0.18
    R = min(w, h) * 0.34
    _stroke(cr, 0.91, 0.93, 0.95, alpha, 2.5)
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    cr.stroke()
    for i in range(8):
        a = i * math.pi / 4
        cr.move_to(cx + math.cos(a) * (r + 4), cy + math.sin(a) * (r + 4))
        cr.line_to(cx + math.cos(a) * R, cy + math.sin(a) * R)
        cr.stroke()


def paint_search(cr, x, y, w, h, alpha=1.0) -> None:
    cx, cy = x + w * 0.42, y + h * 0.42
    r = min(w, h) * 0.22
    _stroke(cr, 0.91, 0.93, 0.95, alpha, 2.4)
    cr.arc(cx, cy, r, 0, 2 * math.pi)
    cr.stroke()
    cr.move_to(cx + r * 0.7, cy + r * 0.7)
    cr.line_to(x + w * 0.78, y + h * 0.78)
    cr.stroke()


def paint_library(cr, x, y, w, h, alpha=1.0) -> None:
    _stroke(cr, 0.54, 0.71, 0.97, alpha, 2.5)
    pad = 10
    cr.rectangle(x + pad, y + pad + 6, w - 2 * pad, h - 2 * pad - 6)
    cr.stroke()
    cr.move_to(x + pad + 8, y + pad)
    cr.line_to(x + w - pad - 8, y + pad)
    cr.stroke()


def paint_play(cr, x, y, w, h, alpha=1.0) -> None:
    cr.set_source_rgba(0.95, 0.95, 0.96, alpha)
    cx, cy = x + w / 2, y + h / 2
    cr.move_to(cx - 6, cy - 10)
    cr.line_to(cx + 12, cy)
    cr.line_to(cx - 6, cy + 10)
    cr.close_path()
    cr.fill()


ICON_PAINTERS: dict[str, IconPainter] = {
    "jellyfin": paint_jellyfin,
    "browser": paint_browser,
    "youtube": paint_youtube,
    "screensaver": paint_screensaver,
    "settings": paint_settings,
    "search": paint_search,
    "library": paint_library,
    "play": paint_play,
}


class IconDrawing(Gtk.DrawingArea):
    def __init__(self, name: str, size: int = 48) -> None:
        super().__init__()
        self.name = name
        self.set_size_request(size, size)
        self._alpha = 1.0
        self.connect("draw", self._draw)

    def set_alpha(self, a: float) -> None:
        self._alpha = a
        self.queue_draw()

    def _draw(self, _w, cr) -> bool:
        alloc = self.get_allocation()
        painter = ICON_PAINTERS.get(self.name, paint_library)
        painter(cr, 0, 0, alloc.width, alloc.height, self._alpha)
        return False
