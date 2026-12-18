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
        # Google TV dark: near-black with a faint elevated band at the top
        for i in range(40):
            t = i / 40
            # #121212 → #000000
            v = 0.071 * (1.0 - t)
            cr.set_source_rgb(v, v, v)
            cr.rectangle(0, h * t, w, h / 40 + 1)
            cr.fill()
        return False
