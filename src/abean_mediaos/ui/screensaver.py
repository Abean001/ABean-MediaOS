"""Night-mode screensaver: pure black, dim Eastern Time clock, burn-in shift."""

from __future__ import annotations

import random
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

        self._overlay = Gtk.Fixed()
        self.add(self._overlay)

        self._block = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.clock = Gtk.Label(label="")
        self.clock.get_style_context().add_class("abean-clock")
        self.date = Gtk.Label(label="")
        self.date.get_style_context().add_class("abean-clock-date")
        self._block.pack_start(self.clock, False, False, 0)
        self._block.pack_start(self.date, False, False, 0)
        self._overlay.put(self._block, 420, 280)

        self._tick_id = None
        self._shift_id = None
        self._fade_id = None
        self._opacity = 1.0
        self._pos = (420, 280)
        self.connect("key-press-event", self._exit)
        self.connect("button-press-event", self._exit)
        self.connect("size-allocate", self._on_alloc)

    def _on_alloc(self, _w, alloc) -> None:
        # Keep clock roughly centered with offset applied
        pass

    def start(self) -> None:
        self._update()
        if self._tick_id is None:
            self._tick_id = GLib.timeout_add_seconds(1, self._update)
        if self._shift_id is None:
            self._shift_id = GLib.timeout_add_seconds(180, self._shift_clock)
        self.grab_focus()
        self._place(*self._pos)

    def stop(self) -> None:
        for attr in ("_tick_id", "_shift_id", "_fade_id"):
            sid = getattr(self, attr)
            if sid is not None:
                GLib.source_remove(sid)
                setattr(self, attr, None)

    def _place(self, x: int, y: int) -> None:
        self._pos = (x, y)
        self._overlay.move(self._block, x, y)

    def _update(self) -> bool:
        try:
            tz = ZoneInfo(self.timezone)
        except Exception:
            tz = ZoneInfo("America/New_York")
        now = datetime.now(tz)
        hour = now.strftime("%I").lstrip("0") or "12"
        self.clock.set_text(f"{hour}:{now.strftime('%M')}")
        self.date.set_text(f"{now.strftime('%A, %B')} {now.day}, {now.strftime('%Y')}")
        return True

    def _shift_clock(self) -> bool:
        """Burn-in protection: fade, move a few pixels, fade in."""
        alloc = self.get_allocation()
        base_x = max(40, (alloc.width - 440) // 2)
        base_y = max(40, (alloc.height - 160) // 2)
        nx = base_x + random.randint(-28, 28)
        ny = base_y + random.randint(-24, 24)
        self._opacity = 1.0
        self._fade_target = (nx, ny)
        self._fading_out = True
        if self._fade_id is None:
            self._fade_id = GLib.timeout_add(40, self._fade_tick)
        return True

    def _fade_tick(self) -> bool:
        if getattr(self, "_fading_out", True):
            self._opacity -= 0.08
            self._block.set_opacity(max(0.0, self._opacity))
            if self._opacity <= 0:
                self._place(*self._fade_target)
                self._fading_out = False
            return True
        self._opacity += 0.08
        self._block.set_opacity(min(1.0, self._opacity))
        if self._opacity >= 1.0:
            self._fade_id = None
            return False
        return True

    def _exit(self, *_args):
        if self.on_exit:
            self.on_exit()
        return True
