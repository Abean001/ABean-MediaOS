"""Phase-later screens with full branding and TV focus (stubs)."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from abean_mediaos.ui.widgets import FocusTile, Watermark


class PlaceholderScreen(Gtk.Box):
    def __init__(self, title: str, body: str, on_back) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        self.on_back = on_back
        self.set_margin_top(48)
        self.set_margin_start(56)
        self.set_margin_end(56)
        self.set_margin_bottom(36)

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        lab = Gtk.Label(label=title)
        lab.get_style_context().add_class("abean-headline")
        lab.set_halign(Gtk.Align.START)
        head.pack_start(lab, True, True, 0)
        head.pack_end(Watermark(), False, False, 0)
        self.pack_start(head, False, False, 0)

        desc = Gtk.Label(label=body)
        desc.get_style_context().add_class("abean-body")
        desc.set_halign(Gtk.Align.START)
        desc.set_line_wrap(True)
        self.pack_start(desc, False, False, 0)

        self.back = FocusTile("Back to Home", "Return to launcher")
        self.back.connect("activated", lambda *_: self.on_back())
        self.pack_start(self.back, False, False, 12)

    def focus_default(self) -> None:
        self.back.grab_focus()
