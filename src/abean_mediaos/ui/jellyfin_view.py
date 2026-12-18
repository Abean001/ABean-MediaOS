"""Jellyfin browse / continue watching / search UI."""

from __future__ import annotations

import logging
from typing import Any, Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk, Pango

from abean_mediaos.jellyfin import JellyfinClient, JellyfinError
from abean_mediaos.ui.widgets import FocusRow, FocusTile, Watermark

log = logging.getLogger(__name__)


class JellyfinView(Gtk.Box):
    def __init__(
        self,
        client: JellyfinClient,
        on_play: Callable[[dict[str, Any]], None],
        on_back: Callable[[], None],
        on_status: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.client = client
        self.on_play = on_play
        self.on_back = on_back
        self.on_status = on_status or (lambda _s: None)
        self.set_margin_top(36)
        self.set_margin_bottom(28)
        self.set_margin_start(48)
        self.set_margin_end(48)
        self._item_tiles: list[FocusTile] = []
        self._last_focus_title: str | None = None
        self._libraries: list[dict[str, Any]] = []
        self._mode = "root"  # root|library|search
        self._current_library: dict[str, Any] | None = None

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        title = Gtk.Label(label="Jellyfin")
        title.get_style_context().add_class("abean-headline")
        title.set_halign(Gtk.Align.START)
        header.pack_start(title, True, True, 0)
        brand = Watermark()
        header.pack_end(brand, False, False, 0)
        self.pack_start(header, False, False, 0)

        self.status = Gtk.Label(label="")
        self.status.get_style_context().add_class("abean-body")
        self.status.set_halign(Gtk.Align.START)
        self.pack_start(self.status, False, False, 0)

        self.search_entry = Gtk.Entry()
        self.search_entry.set_placeholder_text("Search library…")
        self.search_entry.set_size_request(520, 52)
        self.search_entry.get_style_context().add_class("abean-search")
        self.search_entry.connect("activate", self._on_search)
        self.pack_start(self.search_entry, False, False, 0)

        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.scroll.add(self.list_box)
        self.pack_start(self.scroll, True, True, 0)

        help_row = Gtk.Label(label="OK play · Back home · / search focus · Left/Right move")
        help_row.get_style_context().add_class("abean-mono")
        help_row.set_halign(Gtk.Align.START)
        self.pack_end(help_row, False, False, 0)

        self.connect("key-press-event", self._on_key)

    def _set_status(self, text: str) -> None:
        self.status.set_text(text)
        self.on_status(text)

    def refresh(self) -> None:
        try:
            if not self.client.is_authenticated():
                self._quick_connect()
            self._libraries = self.client.libraries()
            resume = self.client.resume_items()
            self._render_root(resume)
        except JellyfinError as exc:
            self._set_status(f"Jellyfin error: {exc}")
            log.exception("jellyfin refresh failed")

    def _quick_connect(self) -> None:
        self._set_status("Starting Quick Connect…")
        state = self.client.start_quick_connect()
        self._set_status(f"Quick Connect code: {state.code} (auto-approved on mock)")
        # Poll once — mock auto-approves
        polled = self.client.poll_quick_connect(state.secret)
        if not polled.authenticated:
            raise JellyfinError("Quick Connect was not approved")
        self.client.authenticate_quick_connect(state.secret)
        self._set_status("Signed in")

    def _clear_list(self) -> None:
        for child in list(self.list_box.get_children()):
            self.list_box.remove(child)
        self._item_tiles.clear()

    def _add_tile(self, title: str, subtitle: str, payload: dict[str, Any], kind: str) -> FocusTile:
        tile = FocusTile(title, subtitle)
        tile._payload = payload  # type: ignore[attr-defined]
        tile._kind = kind  # type: ignore[attr-defined]

        def _act(_t, p=payload, k=kind):
            self._last_focus_title = p.get("Name") or title
            if k == "library":
                self._open_library(p)
            elif k == "item":
                self.on_play(p)
            elif k == "back":
                self.refresh()

        tile.connect("activated", _act)
        tile.connect("key-press-event", self._tile_nav)
        self.list_box.pack_start(tile, False, False, 0)
        self._item_tiles.append(tile)
        return tile

    def _render_root(self, resume: list[dict[str, Any]]) -> None:
        self._mode = "root"
        self._current_library = None
        self._clear_list()
        if resume:
            hdr = Gtk.Label(label="Continue Watching")
            hdr.get_style_context().add_class("abean-tile-title")
            hdr.set_halign(Gtk.Align.START)
            self.list_box.pack_start(hdr, False, False, 0)
            for item in resume:
                pos = (item.get("UserData") or {}).get("PlayedPercentage")
                sub = f"Resume · {pos:.0f}%" if pos else "Resume"
                self._add_tile(item.get("Name", "Item"), sub, item, "item")
        hdr2 = Gtk.Label(label="Libraries")
        hdr2.get_style_context().add_class("abean-tile-title")
        hdr2.set_halign(Gtk.Align.START)
        self.list_box.pack_start(hdr2, False, False, 8)
        row = FocusRow()
        self.list_box.pack_start(row, False, False, 0)
        for lib in self._libraries:
            ctype = lib.get("CollectionType") or lib.get("Type") or ""
            tile = FocusTile(lib.get("Name", "Library"), str(ctype))
            tile._payload = lib  # type: ignore[attr-defined]
            tile._kind = "library"  # type: ignore[attr-defined]

            def _act(_t, p=lib):
                self._last_focus_title = p.get("Name")
                self._open_library(p)

            tile.connect("activated", _act)
            tile.connect("key-press-event", self._tile_nav)
            row.add_tile(tile)
            self._item_tiles.append(tile)
        self.list_box.show_all()
        self._set_status(f"{len(self._libraries)} libraries · authorized views loaded")
        self.restore_focus()

    def _open_library(self, lib: dict[str, Any]) -> None:
        self._mode = "library"
        self._current_library = lib
        self._clear_list()
        self._add_tile("← Back to libraries", "", {}, "back")
        try:
            items = self.client.items(parent_id=lib["Id"])
        except JellyfinError as exc:
            self._set_status(str(exc))
            items = []
        for item in items:
            itype = item.get("Type", "")
            codec = item.get("VideoCodec") or ""
            sub = f"{itype}" + (f" · {codec}" if codec else "")
            self._add_tile(item.get("Name", "Item"), sub, item, "item")
        self.list_box.show_all()
        self._set_status(f"{lib.get('Name')}: {len(items)} items")
        if self._item_tiles:
            self._item_tiles[0].grab_focus()

    def _on_search(self, entry: Gtk.Entry) -> None:
        term = entry.get_text().strip()
        if not term:
            self.refresh()
            return
        self._mode = "search"
        self._clear_list()
        self._add_tile("← Clear search", "", {}, "back")
        try:
            items = self.client.items(search=term, parent_id=None)
        except JellyfinError as exc:
            self._set_status(str(exc))
            items = []
        for item in items:
            self._add_tile(item.get("Name", "Item"), item.get("Type", ""), item, "item")
        self.list_box.show_all()
        self._set_status(f"Search “{term}”: {len(items)} results")
        if self._item_tiles:
            self._item_tiles[min(1, len(self._item_tiles) - 1)].grab_focus()

    def _tile_nav(self, tile: FocusTile, event) -> bool:
        if not self._item_tiles:
            return False
        idx = self._item_tiles.index(tile)
        if event.keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
            self._item_tiles[(idx + 1) % len(self._item_tiles)].grab_focus()
            return True
        if event.keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
            self._item_tiles[(idx - 1) % len(self._item_tiles)].grab_focus()
            return True
        return False

    def _on_key(self, _w, event) -> bool:
        if event.keyval in (Gdk.KEY_Escape, Gdk.KEY_Back, Gdk.KEY_BackSpace):
            if self._mode != "root":
                self.refresh()
            else:
                self.on_back()
            return True
        if event.keyval == Gdk.KEY_slash:
            self.search_entry.grab_focus()
            return True
        return False

    def restore_focus(self) -> None:
        if not self._item_tiles:
            return
        if self._last_focus_title:
            for t in self._item_tiles:
                if t.title == self._last_focus_title:
                    t.grab_focus()
                    return
        # Prefer first playable / continue item
        self._item_tiles[0].grab_focus()

    def remember_focus_from_item(self, item: dict[str, Any]) -> None:
        self._last_focus_title = item.get("Name")
