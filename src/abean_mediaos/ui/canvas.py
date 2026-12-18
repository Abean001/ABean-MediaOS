"""Atmospheric background (subtle vignette — not flat fill)."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk


class Vignette(Gtk.DrawingArea):
    def __init__(self) -> None:
        super().__init__()
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.connect("draw", self._draw)

    def _draw(self, _widget, cr) -> bool:
        alloc = self.get_allocation()
        w, h = alloc.width, alloc.height
        # Base near-black
        cr.set_source_rgb(0.027, 0.031, 0.039)
        cr.paint()
        # Soft radial lift toward center-top
        import math

        cx, cy = w * 0.5, h * 0.28
        radius = max(w, h) * 0.75
        for i in range(12, 0, -1):
            alpha = 0.018 * (i / 12)
            cr.set_source_rgba(0.78, 0.64, 0.35, alpha * 0.35)
            cr.arc(cx, cy, radius * (i / 12), 0, 2 * math.pi)
            cr.fill()
        # Edge vignette
        cr.rectangle(0, 0, w, h)
        cr.set_source_rgba(0, 0, 0, 0.35)
        # Approximate with four edge fades via linear patterns
        for y in range(0, int(h * 0.12)):
            a = 0.45 * (1 - y / (h * 0.12))
            cr.set_source_rgba(0, 0, 0, a)
            cr.rectangle(0, y, w, 1)
            cr.fill()
        for y in range(int(h * 0.88), h):
            a = 0.55 * ((y - h * 0.88) / (h * 0.12))
            cr.set_source_rgba(0, 0, 0, a)
            cr.rectangle(0, y, w, 1)
            cr.fill()
        return False
