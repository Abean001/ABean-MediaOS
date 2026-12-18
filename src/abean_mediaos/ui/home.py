"""Home launcher screen."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from abean_mediaos.ui.widgets import BrandHeader, FocusRow, FocusTile, Watermark


class HomeScreen(Gtk.Box):
    def __init__(self, on_action) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=28)
        self.on_action = on_action
        self.set_margin_top(48)
        self.set_margin_bottom(36)
        self.set_margin_start(56)
        self.set_margin_end(56)
        self.get_style_context().add_class("abean-root")

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        top.pack_start(BrandHeader("Home"), True, True, 0)
        top.pack_end(Watermark(), False, False, 0)
        self.pack_start(top, False, False, 0)

        hint = Gtk.Label(label="Use the remote to move. OK selects. Back returns.")
        hint.get_style_context().add_class("abean-body")
        hint.set_halign(Gtk.Align.START)
        self.pack_start(hint, False, False, 0)

        self.row = FocusRow()
        tiles = [
            ("Jellyfin", "Movies, TV, music, cameras", "JF", "jellyfin"),
            ("Web Browser", "Fullscreen bookmarks", "WB", "browser"),
            ("YouTube", "TV site + Jellyfin library", "YT", "youtube"),
            ("Screensaver", "Eastern Time clock", "SS", "screensaver"),
            ("Settings", "Network, display, account", "ST", "settings"),
        ]
        self._tiles: dict[str, FocusTile] = {}
        for title, sub, icon, action in tiles:
            tile = FocusTile(title, sub, icon)
            tile.connect("activated", lambda _t, a=action: self.on_action(a))
            self.row.add_tile(tile)
            self._tiles[action] = tile
        self.pack_start(self.row, False, False, 12)

        foot = Gtk.Label(label="Default Jellyfin · 192.168.1.2:8096 · configurable in Settings")
        foot.get_style_context().add_class("abean-mono")
        foot.set_halign(Gtk.Align.START)
        self.pack_end(foot, False, False, 0)

    def focus_default(self) -> None:
        self._tiles["jellyfin"].grab_focus()

    def focus_action(self, action: str) -> None:
        tile = self._tiles.get(action)
        if tile:
            tile.grab_focus()
        else:
            self.focus_default()
