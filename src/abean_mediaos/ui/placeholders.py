"""Lightweight stub screens with Leanback chrome (browser / youtube)."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from abean_mediaos.ui.widgets import AppTile, StatusBar, overscan_margin


class PlaceholderScreen(Gtk.Box):
    def __init__(self, title: str, body: str, on_back, icon: str = "browser") -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        self.on_back = on_back
        self.get_style_context().add_class("abean-screen")
        mx, my = overscan_margin()
        self.set_margin_top(my)
        self.set_margin_bottom(my)
        self.set_margin_start(mx)
        self.set_margin_end(mx)

        self.status = StatusBar()
        self.status.set_title(title)
        self.pack_start(self.status, False, False, 0)

        desc = Gtk.Label(label=body)
        desc.get_style_context().add_class("abean-body")
        desc.set_halign(Gtk.Align.START)
        desc.set_line_wrap(True)
        desc.set_max_width_chars(70)
        self.pack_start(desc, False, False, 12)

        self.back = AppTile("Back to Home", icon, "back")
        self.back.connect("activated", lambda *_: self.on_back())
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        row.pack_start(self.back, False, False, 0)
        self.pack_start(row, False, False, 12)

    def focus_default(self) -> None:
        self.back.grab_focus()
