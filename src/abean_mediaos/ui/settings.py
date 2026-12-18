"""Android TV–style settings: left categories, right detail rows."""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk

from abean_mediaos.config import load_config, save_config
from abean_mediaos.ui.widgets import StatusBar, overscan_margin

CATEGORIES = [
    ("Network", "Wi-Fi and Ethernet"),
    ("Display", "Resolution and overscan"),
    ("Sound", "Output and navigation sounds"),
    ("Accounts", "Jellyfin account"),
    ("Remote", "Remote control pairing"),
    ("Screensaver", "Idle timeout and clock"),
    ("System", "Info, updates, power"),
]


class SettingsRow(Gtk.EventBox):
    def __init__(self, title: str, value: str = "", kind: str = "chevron") -> None:
        super().__init__()
        self.set_can_focus(True)
        self.get_style_context().add_class("abean-settings-row")
        self.kind = kind
        self._on = False
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        box.set_margin_start(8)
        box.set_margin_end(8)
        t = Gtk.Label(label=title)
        t.set_halign(Gtk.Align.START)
        t.get_style_context().add_class("abean-body")
        box.pack_start(t, True, True, 0)
        trail = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.value_l = Gtk.Label(label=value)
        self.value_l.get_style_context().add_class("abean-caption")
        trail.pack_start(self.value_l, False, False, 0)
        if kind == "chevron":
            chev = Gtk.Label(label="›")
            chev.get_style_context().add_class("abean-caption")
            trail.pack_start(chev, False, False, 0)
        elif kind == "toggle":
            pass
        box.pack_end(trail, False, False, 0)
        self.add(box)
        self.connect("focus-in-event", lambda *_: (self.get_style_context().add_class("focused"), False)[1])
        self.connect("focus-out-event", lambda *_: (self.get_style_context().remove_class("focused"), False)[1])
        self.connect("key-press-event", self._key)

    def _key(self, _w, event):
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space):
            if self.kind == "toggle":
                self._on = not self._on
                self.value_l.set_text("On" if self._on else "Off")
            return True
        return False


class CategoryItem(Gtk.EventBox):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.set_can_focus(True)
        self.get_style_context().add_class("abean-settings-cat")
        self.title = title
        lab = Gtk.Label(label=title)
        lab.set_halign(Gtk.Align.START)
        lab.set_margin_start(8)
        lab.set_margin_end(8)
        lab.set_margin_top(4)
        lab.set_margin_bottom(4)
        self.add(lab)
        self.connect("focus-in-event", lambda *_: (self.get_style_context().add_class("focused"), False)[1])
        self.connect("focus-out-event", lambda *_: (self.get_style_context().remove_class("focused"), False)[1])


class SettingsScreen(Gtk.Box):
    def __init__(self, on_back: Callable[[], None], on_screensaver: Callable[[], None] | None = None) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.on_back = on_back
        self.on_screensaver = on_screensaver
        self.cfg = load_config()
        self.get_style_context().add_class("abean-screen")
        mx, my = overscan_margin()
        self.set_margin_top(my)
        self.set_margin_bottom(my)
        self.set_margin_start(mx)
        self.set_margin_end(mx)

        self.status = StatusBar(on_settings=None)
        self.status.set_title("Settings")
        self.pack_start(self.status, False, False, 0)

        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=24)
        self.pack_start(body, True, True, 0)

        self.cat_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.cat_box.set_size_request(280, -1)
        self.detail = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        body.pack_start(self.cat_box, False, False, 0)
        body.pack_start(self.detail, True, True, 0)

        self.categories: list[CategoryItem] = []
        for name, _desc in CATEGORIES:
            item = CategoryItem(name)
            item.connect("focus-in-event", lambda _w, _e, n=name: (self._show_category(n), False)[1])
            item.connect("key-press-event", self._cat_nav)
            self.cat_box.pack_start(item, False, False, 0)
            self.categories.append(item)

        self._rows: list[SettingsRow] = []
        self._show_category("Network")
        self.connect("key-press-event", self._on_key)

    def focus_default(self) -> None:
        if self.categories:
            self.categories[0].grab_focus()

    def _clear_detail(self) -> None:
        for c in list(self.detail.get_children()):
            self.detail.remove(c)
        self._rows.clear()

    def _add_row(self, title: str, value: str = "", kind: str = "chevron") -> SettingsRow:
        row = SettingsRow(title, value, kind=kind)
        row.connect("key-press-event", self._row_nav)
        self.detail.pack_start(row, False, False, 0)
        self._rows.append(row)
        return row

    def _show_category(self, name: str) -> None:
        self._clear_detail()
        hdr = Gtk.Label(label=name)
        hdr.set_halign(Gtk.Align.START)
        hdr.get_style_context().add_class("abean-headline")
        self.detail.pack_start(hdr, False, False, 8)

        if name == "Network":
            self._add_row("Wi-Fi", "Configured on system", "chevron")
            self._add_row("Ethernet", "DHCP", "chevron")
        elif name == "Display":
            self._add_row("Resolution", "1280 × 720", "radio")
            self._add_row("Overscan safe margins", "5%", "chevron")
        elif name == "Sound":
            row = self._add_row(
                "Navigation sounds",
                "On" if self.cfg["ui"].get("sounds_enabled", True) else "Off",
                "toggle",
            )
            row._on = bool(self.cfg["ui"].get("sounds_enabled", True))
        elif name == "Accounts":
            self._add_row("Jellyfin server", self.cfg["jellyfin"]["server_url"], "chevron")
            self._add_row("Sign out", "", "chevron")
        elif name == "Remote":
            self._add_row("HDMI-CEC", "System default", "chevron")
            self._add_row("Pair Bluetooth remote", "", "chevron")
        elif name == "Screensaver":
            self._add_row("Idle timeout", f"{self.cfg['screensaver'].get('idle_seconds', 180)}s", "chevron")
            self._add_row("Timezone", self.cfg["screensaver"].get("timezone", "America/New_York"), "chevron")
            start = self._add_row("Start screensaver now", "", "chevron")
            start.connect(
                "key-press-event",
                lambda _w, e: (self.on_screensaver and self.on_screensaver(), True)[1]
                if e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter)
                else False,
            )
        elif name == "System":
            self._add_row("ABean MediaOS", "v1.0", "chevron")
            self._add_row("Check for updates", "", "chevron")
            self._add_row("Reboot", "", "chevron")
            self._add_row("Shutdown", "", "chevron")

        self.detail.show_all()

    def _cat_nav(self, item: CategoryItem, event: Gdk.EventKey):
        idx = self.categories.index(item)
        if event.keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
            self.categories[(idx + 1) % len(self.categories)].grab_focus()
            return True
        if event.keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
            self.categories[(idx - 1) % len(self.categories)].grab_focus()
            return True
        if event.keyval in (Gdk.KEY_Right, Gdk.KEY_KP_Right, Gdk.KEY_Return):
            if self._rows:
                self._rows[0].grab_focus()
            return True
        return False

    def _row_nav(self, row: SettingsRow, event: Gdk.EventKey):
        if not self._rows:
            return False
        idx = self._rows.index(row)
        if event.keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
            self._rows[(idx + 1) % len(self._rows)].grab_focus()
            return True
        if event.keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
            self._rows[(idx - 1) % len(self._rows)].grab_focus()
            return True
        if event.keyval in (Gdk.KEY_Left, Gdk.KEY_KP_Left):
            # Return to matching category
            for c in self.categories:
                if c.get_style_context().has_class("focused") or True:
                    pass
            # Focus last selected category by title in status — use first focused cat
            for c in self.categories:
                if self.detail.get_children() and isinstance(self.detail.get_children()[0], Gtk.Label):
                    if c.title == self.detail.get_children()[0].get_text():
                        c.grab_focus()
                        return True
            if self.categories:
                self.categories[0].grab_focus()
            return True
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_space) and row.kind == "toggle":
            from gi.repository import GLib

            def save() -> bool:
                self.cfg["ui"]["sounds_enabled"] = bool(row._on)
                save_config(self.cfg)
                return False

            GLib.idle_add(save)
        return False

    def _on_key(self, _w, event) -> bool:
        if event.keyval in (Gdk.KEY_Escape, Gdk.KEY_Back, Gdk.KEY_BackSpace):
            self.on_back()
            return True
        return False
