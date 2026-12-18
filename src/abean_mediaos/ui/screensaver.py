"""Black screensaver with dim Eastern Time clock (DST-aware)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

from abean_mediaos import theme


class Screensaver(Gtk.EventBox):
    def __init__(self, timezone: str = "America/New_York", on_exit=None) -> None:
        super().__init__()
        self.on_exit = on_exit
        self.timezone = timezone
        self.set_can_focus(True)
        self.override_background_color(Gtk.StateFlags.NORMAL, Gdk.RGBA(0, 0, 0, 1))

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.set_valign(Gtk.Align.CENTER)
        box.set_halign(Gtk.Align.CENTER)
        self.clock = Gtk.Label(label="")
        self.clock.get_style_context().add_class("abean-clock")
        self.date = Gtk.Label(label="")
        self.date.get_style_context().add_class("abean-body")
        self.date.set_opacity(0.55)
        brand = Gtk.Label(label="ABean MediaOS")
        brand.get_style_context().add_class("abean-mono")
        brand.set_opacity(0.35)
        box.pack_start(self.clock, False, False, 8)
        box.pack_start(self.date, False, False, 4)
        box.pack_start(brand, False, False, 24)
        self.add(box)

        self._tick_id = None
        self.connect("key-press-event", self._exit)
        self.connect("button-press-event", self._exit)

    def start(self) -> None:
        self._update()
        if self._tick_id is None:
            self._tick_id = GLib.timeout_add_seconds(1, self._update)
        self.grab_focus()

    def stop(self) -> None:
        if self._tick_id is not None:
            GLib.source_remove(self._tick_id)
            self._tick_id = None

    def _update(self) -> bool:
        try:
            tz = ZoneInfo(self.timezone)
        except Exception:
            tz = ZoneInfo("America/New_York")
        now = datetime.now(tz)
        hour = now.strftime("%I").lstrip("0") or "12"
        self.clock.set_text(f"{hour}:{now.strftime('%M')} {now.strftime('%p')}")
        day = str(now.day)
        self.date.set_text(f"{now.strftime('%A, %B')} {day}, {now.strftime('%Y')}")
        return True

    def _exit(self, *_args):
        if self.on_exit:
            self.on_exit()
        return True
