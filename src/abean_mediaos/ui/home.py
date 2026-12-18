"""Leanback home: hero + Apps / Continue Watching / Libraries rows."""

from __future__ import annotations

from typing import Any, Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

from abean_mediaos import theme
from abean_mediaos.jellyfin import JellyfinClient, JellyfinError
from abean_mediaos.ui.widgets import (
    AppTile,
    FocusRow,
    HeroBanner,
    LandscapeCard,
    StatusBar,
    overscan_margin,
)


class HomeScreen(Gtk.Box):
    def __init__(
        self,
        on_action: Callable[[str], None],
        client: JellyfinClient | None = None,
        on_play_item: Callable[[dict[str, Any]], None] | None = None,
        on_open_search: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.on_action = on_action
        self.client = client
        self.on_play_item = on_play_item
        self.get_style_context().add_class("abean-root")
        self.get_style_context().add_class("abean-screen")
        mx, my = overscan_margin()
        self.set_margin_top(my)
        self.set_margin_bottom(my)
        self.set_margin_start(mx)
        self.set_margin_end(mx)

        self.status = StatusBar(
            on_search=on_open_search or (lambda: None),
            on_settings=lambda: self.on_action("settings"),
        )
        self.status.set_title("")
        self.pack_start(self.status, False, False, 0)

        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroll.set_overlay_scrolling(True)
        self.rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22)
        self.scroll.add(self.rows_box)
        self.pack_start(self.scroll, True, True, 0)

        self._hero_item: dict[str, Any] | None = None
        self.hero = HeroBanner(on_play=self._hero_play)
        self.hero.set_size_request(-1, 180)
        self.rows_box.pack_start(self.hero, False, False, 0)

        self.apps_row = FocusRow("Apps")
        self._app_tiles: dict[str, AppTile] = {}
        apps = [
            ("Jellyfin", "jellyfin", "jellyfin"),
            ("Web Browser", "browser", "browser"),
            ("YouTube", "youtube", "youtube"),
            ("Screensaver", "screensaver", "screensaver"),
            ("Settings", "settings", "settings"),
        ]
        for title, icon, action in apps:
            tile = AppTile(title, icon, action)
            tile.connect("activated", lambda _t, a=action: self.on_action(a))
            tile.connect("focused-item", lambda *_: self._on_row_focus(self.apps_row))
            tile.connect("key-press-event", self._vertical_nav)
            self.apps_row.add_card(tile)
            self._app_tiles[action] = tile
        self.rows_box.pack_start(self.apps_row, False, False, 0)

        self.cw_row = FocusRow("Continue Watching")
        self.rows_box.pack_start(self.cw_row, False, False, 0)

        self.lib_row = FocusRow("Libraries")
        self.rows_box.pack_start(self.lib_row, False, False, 0)

        self._rows = [self.apps_row, self.cw_row, self.lib_row]
        self._focus_action = "jellyfin"

    def refresh_content(self) -> None:
        """Load continue watching + libraries when Jellyfin client is available."""
        # Clear dynamic rows
        for child in list(self.cw_row.inner.get_children()):
            self.cw_row.inner.remove(child)
        self.cw_row.tiles.clear()
        for child in list(self.lib_row.inner.get_children()):
            self.lib_row.inner.remove(child)
        self.lib_row.tiles.clear()

        if not self.client:
            self.rows_box.show_all()
            return
        try:
            if not self.client.is_authenticated():
                st = self.client.start_quick_connect()
                self.client.poll_quick_connect(st.secret)
                self.client.authenticate_quick_connect(st.secret)
            resume = self.client.resume_items()
            libs = self.client.libraries()
        except JellyfinError:
            resume, libs = [], []

        for item in resume:
            pct = ((item.get("UserData") or {}).get("PlayedPercentage") or 0) / 100.0
            url = None
            try:
                url = self.client.artwork_url(item["Id"], max_width=560)
            except Exception:
                url = None
            card = LandscapeCard(
                title=item.get("Name", "Item"),
                subtitle="Resume" if pct else item.get("Type", ""),
                progress=pct,
                artwork_url=url,
                payload=item,
                icon_fallback="play",
            )
            card.connect("activated", lambda _c, it=item: self._play(it))
            card.connect("focused-item", lambda _c, it=item: self._set_hero(it))
            card.connect("key-press-event", self._vertical_nav)
            self.cw_row.add_card(card)

        if resume:
            self._set_hero(resume[0])
        else:
            self._set_hero(None)

        lib_icons = {
            "movies": "movie",
            "tvshows": "tv",
            "music": "music",
            "homevideos": "camera",
            "boxsets": "folder",
        }
        for lib in libs:
            ctype = str(lib.get("CollectionType") or "")
            card = LandscapeCard(
                title=lib.get("Name", "Library"),
                subtitle=ctype,
                progress=0,
                artwork_url=None,
                payload=lib,
                icon_fallback=lib_icons.get(ctype, "library"),
            )
            card.connect(
                "activated",
                lambda _c, lib=lib: self.on_action("jellyfin:" + lib.get("Id", "")),
            )
            card.connect("focused-item", lambda *_: self._on_row_focus(self.lib_row))
            card.connect("key-press-event", self._vertical_nav)
            self.lib_row.add_card(card)

        self.rows_box.show_all()

    def _set_hero(self, item: dict[str, Any] | None) -> None:
        self._hero_item = item
        if item:
            pct = (item.get("UserData") or {}).get("PlayedPercentage")
            meta = item.get("Type", "")
            if pct:
                meta = f"{meta} · {pct:.0f}% watched" if meta else f"{pct:.0f}% watched"
            self.hero.set_item(item, meta=meta, desc=item.get("Overview") or "")
        else:
            self.hero.set_item(None)
        self._on_row_focus(self.cw_row)

    def _hero_play(self) -> None:
        if self._hero_item:
            self._play(self._hero_item)

    def _play(self, item: dict[str, Any]) -> None:
        if self.on_play_item:
            self.on_play_item(item)
        else:
            self.on_action("jellyfin")

    def _vertical_nav(self, tile, event: Gdk.EventKey):
        row = None
        for r in self._rows:
            if tile in r.tiles:
                row = r
                break
        if row is None:
            return False
        idx = self._rows.index(row)
        if event.keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
            for nxt in self._rows[idx + 1 :]:
                if nxt.tiles:
                    nxt.tiles[0].grab_focus()
                    return True
            # Move into hero CTA
            return False
        if event.keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
            if idx == 0:
                self.hero.cta.grab_focus()
                return True
            for prev in reversed(self._rows[:idx]):
                if prev.tiles:
                    prev.tiles[0].grab_focus()
                    return True
        return False

    def _on_row_focus(self, row: FocusRow) -> None:
        # Keep focused row near ~60% vertical viewport
        def adjust() -> bool:
            adj = self.scroll.get_vadjustment()
            if adj is None:
                return False
            alloc = row.get_allocation()
            page = adj.get_page_size()
            target = alloc.y - page * 0.40
            adj.set_value(max(0, min(target, adj.get_upper() - page)))
            return False

        GLib.idle_add(adjust)

    def focus_default(self) -> None:
        self.focus_action("jellyfin")

    def focus_action(self, action: str) -> None:
        self._focus_action = action
        # jellyfin:lib-id deep link → open jellyfin
        if action.startswith("jellyfin"):
            tile = self._app_tiles.get("jellyfin")
        else:
            tile = self._app_tiles.get(action)
        if tile:
            tile.grab_focus()
        elif self.apps_row.tiles:
            self.apps_row.tiles[0].grab_focus()
