"""Solid / subtle flat gradient page background (no photos, no imagery)."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk


class Vignette(Gtk.DrawingArea):
    """Name kept for compatibility — draws flat Material surface gradient only."""

    def __init__(self) -> None:
        super().__init__()
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.connect("draw", self._draw)

    def _draw(self, _widget, cr) -> bool:
        alloc = self.get_allocation()
        w, h = alloc.width, alloc.height
        # #0F0F12 → slightly elevated center-top tonal wash (flat, not photographic)
        for i in range(40):
            t = i / 40
            # vertical: 0x1B1B1F at top → 0x0F0F12 at bottom
            r = 0.106 + (0.059 - 0.106) * t
            g = 0.106 + (0.059 - 0.106) * t
            b = 0.122 + (0.071 - 0.122) * t
            cr.set_source_rgb(r, g, b)
            cr.rectangle(0, h * t, w, h / 40 + 1)
            cr.fill()
        return False
