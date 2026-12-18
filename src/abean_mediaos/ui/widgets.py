"""TV-remote friendly custom widgets (not stock desktop controls)."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GObject, Gtk, Pango

from abean_mediaos import theme


class FocusTile(Gtk.EventBox):
    """Large selectable tile designed for D-pad focus."""

    __gsignals__ = {
        "activated": (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self, title: str, subtitle: str = "", icon_text: str = "") -> None:
        super().__init__()
        self.set_can_focus(True)
        self.get_style_context().add_class("abean-tile")
        self._title = title
        self._box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._box.set_margin_top(20)
        self._box.set_margin_bottom(20)
        self._box.set_margin_start(24)
        self._box.set_margin_end(24)
        if icon_text:
            ic = Gtk.Label(label=icon_text)
            ic.get_style_context().add_class("abean-accent")
            ic.set_halign(Gtk.Align.START)
            self._box.pack_start(ic, False, False, 0)
        t = Gtk.Label(label=title)
        t.set_halign(Gtk.Align.START)
        t.get_style_context().add_class("abean-tile-title")
        t.set_ellipsize(Pango.EllipsizeMode.END)
        self._box.pack_start(t, False, False, 0)
        if subtitle:
            s = Gtk.Label(label=subtitle)
            s.set_halign(Gtk.Align.START)
            s.get_style_context().add_class("abean-tile-sub")
            s.set_ellipsize(Pango.EllipsizeMode.END)
            self._box.pack_start(s, False, False, 0)
        self.add(self._box)
        self.connect("key-press-event", self._on_key)
        self.connect("button-press-event", self._on_click)
        self.connect("focus-in-event", self._on_focus_in)
        self.connect("focus-out-event", self._on_focus_out)

    @property
    def title(self) -> str:
        return self._title

    def _on_focus_in(self, *_args):
        self.get_style_context().add_class("focused")
        return False

    def _on_focus_out(self, *_args):
        self.get_style_context().remove_class("focused")
        return False

    def _on_key(self, _w, event: Gdk.EventKey):
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space, Gdk.KEY_Select):
            self.emit("activated")
            return True
        return False

    def _on_click(self, _w, event: Gdk.EventButton):
        if event.button == 1:
            self.grab_focus()
            self.emit("activated")
            return True
        return False


class FocusRow(Gtk.Box):
    """Horizontal row that moves focus left/right among tiles."""

    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        self.tiles: list[FocusTile] = []

    def add_tile(self, tile: FocusTile) -> FocusTile:
        self.tiles.append(tile)
        self.pack_start(tile, False, False, 0)
        tile.connect("key-press-event", self._nav)
        return tile

    def _nav(self, tile: FocusTile, event: Gdk.EventKey):
        if not self.tiles:
            return False
        idx = self.tiles.index(tile)
        if event.keyval in (Gdk.KEY_Right, Gdk.KEY_KP_Right):
            self.tiles[(idx + 1) % len(self.tiles)].grab_focus()
            return True
        if event.keyval in (Gdk.KEY_Left, Gdk.KEY_KP_Left):
            self.tiles[(idx - 1) % len(self.tiles)].grab_focus()
            return True
        return False


class BrandHeader(Gtk.Box):
    def __init__(self, subtitle: str = "v1.0") -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        brand = Gtk.Label(label="ABean MediaOS")
        brand.get_style_context().add_class("abean-brand")
        brand.set_halign(Gtk.Align.START)
        sub = Gtk.Label(label=subtitle.upper())
        sub.get_style_context().add_class("abean-brand-sub")
        sub.set_halign(Gtk.Align.START)
        self.pack_start(brand, False, False, 0)
        self.pack_start(sub, False, False, 0)


class Watermark(Gtk.Label):
    def __init__(self) -> None:
        super().__init__(label="ABean MediaOS")
        self.get_style_context().add_class("abean-mono")
        self.set_halign(Gtk.Align.END)
        self.set_valign(Gtk.Align.END)
        self.set_opacity(0.45)
