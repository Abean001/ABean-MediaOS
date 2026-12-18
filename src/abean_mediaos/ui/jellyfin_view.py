"""Jellyfin Leanback browse: details pane + poster grid / rows."""

from __future__ import annotations

import logging
from typing import Any, Callable

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk, Pango

from abean_mediaos import theme
from abean_mediaos.jellyfin import JellyfinClient, JellyfinError
from abean_mediaos.ui.widgets import FocusRow, LandscapeCard, PosterCard, StatusBar, overscan_margin

log = logging.getLogger(__name__)


class JellyfinView(Gtk.Box):
    def __init__(
        self,
        client: JellyfinClient,
        on_play: Callable[[dict[str, Any]], None],
        on_back: Callable[[], None],
        on_status: Callable[[str], None] | None = None,
        on_settings: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.client = client
        self.on_play = on_play
        self.on_back = on_back
        self.on_status = on_status or (lambda _s: None)
        self.get_style_context().add_class("abean-screen")
        mx, my = overscan_margin()
        self.set_margin_top(my)
        self.set_margin_bottom(my)
        self.set_margin_start(mx)
        self.set_margin_end(mx)

        self._item_tiles: list = []
        self._last_focus_title: str | None = None
        self._libraries: list[dict[str, Any]] = []
        self._mode = "root"
        self._current_library: dict[str, Any] | None = None

        self.status = StatusBar(
            on_search=self.focus_search,
            on_settings=on_settings,
        )
        self.status.set_title("Jellyfin")
        self.pack_start(self.status, False, False, 0)

        # Compact search that expands on focus
        self.search_entry = Gtk.Entry()
        self.search_entry.set_placeholder_text("Search")
        self.search_entry.get_style_context().add_class("abean-search")
        self.search_entry.set_size_request(64, 44)
        self.search_entry.set_halign(Gtk.Align.START)
        self.search_entry.connect("activate", self._on_search)
        self.search_entry.connect("focus-in-event", lambda *_: self.search_entry.set_size_request(440, 44) or False)
        self.search_entry.connect("focus-out-event", lambda *_: self.search_entry.set_size_request(64, 44) or False)
        self.pack_start(self.search_entry, False, False, 0)

        # Details pane (flat dark — no backdrop image)
        self.details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.details.set_size_request(-1, 130)
        self.details_bg = Gtk.DrawingArea()
        self.details_bg.set_size_request(-1, 130)
        self.details_bg.connect("draw", self._draw_details_bg)
        details_overlay = Gtk.Overlay()
        details_overlay.add(self.details_bg)
        details_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        details_inner.set_margin_start(8)
        details_inner.set_margin_top(12)
        details_inner.set_margin_end(8)
        self.d_title = Gtk.Label(label="")
        self.d_title.set_halign(Gtk.Align.START)
        self.d_title.get_style_context().add_class("abean-headline")
        self.d_title.set_ellipsize(Pango.EllipsizeMode.END)
        self.d_meta = Gtk.Label(label="")
        self.d_meta.set_halign(Gtk.Align.START)
        self.d_meta.get_style_context().add_class("abean-body")
        self.d_desc = Gtk.Label(label="")
        self.d_desc.set_halign(Gtk.Align.START)
        self.d_desc.set_line_wrap(True)
        self.d_desc.set_max_width_chars(70)
        self.d_desc.set_ellipsize(Pango.EllipsizeMode.END)
        self.d_desc.set_lines(2)
        self.d_desc.get_style_context().add_class("abean-caption")
        details_inner.pack_start(self.d_title, False, False, 0)
        details_inner.pack_start(self.d_meta, False, False, 0)
        details_inner.pack_start(self.d_desc, False, False, 0)
        details_overlay.add_overlay(details_inner)
        self.pack_start(details_overlay, False, False, 0)

        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.scroll.add(self.list_box)
        self.pack_start(self.scroll, True, True, 0)

        self.connect("key-press-event", self._on_key)

    def _draw_details_bg(self, _w, cr) -> bool:
        alloc = self.details_bg.get_allocation()
        for i in range(24):
            t = i / 24
            r = 0.106 + (0.059 - 0.106) * t
            g = 0.106 + (0.059 - 0.106) * t
            b = 0.122 + (0.071 - 0.122) * t
            cr.set_source_rgb(r, g, b)
            cr.rectangle(0, alloc.height * t, alloc.width, alloc.height / 24 + 1)
            cr.fill()
        return False

    def focus_search(self) -> None:
        self.search_entry.grab_focus()

    def _set_status(self, text: str) -> None:
        self.on_status(text)

    def _set_details(self, item: dict[str, Any] | None) -> None:
        if not item:
            self.d_title.set_text("Jellyfin")
            self.d_meta.set_text("")
            self.d_desc.set_text("Browse libraries with the remote.")
            return
        self.d_title.set_text(item.get("Name") or "")
        bits = [item.get("Type") or ""]
        if item.get("VideoCodec"):
            bits.append(str(item["VideoCodec"]))
        if item.get("ProductionYear"):
            bits.append(str(item["ProductionYear"]))
        self.d_meta.set_text(" · ".join(b for b in bits if b))
        self.d_desc.set_text(item.get("Overview") or "")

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

    def open_library_id(self, lib_id: str) -> None:
        lib = next((x for x in self._libraries if x.get("Id") == lib_id), None)
        if lib:
            self._open_library(lib)
        else:
            self.refresh()
            lib = next((x for x in self._libraries if x.get("Id") == lib_id), None)
            if lib:
                self._open_library(lib)

    def _quick_connect(self) -> None:
        self._set_status("Starting Quick Connect…")
        state = self.client.start_quick_connect()
        polled = self.client.poll_quick_connect(state.secret)
        if not polled.authenticated:
            raise JellyfinError("Quick Connect was not approved")
        self.client.authenticate_quick_connect(state.secret)
        self._set_status("Signed in")

    def _clear_list(self) -> None:
        for child in list(self.list_box.get_children()):
            self.list_box.remove(child)
        self._item_tiles.clear()

    def _art(self, item_id: str, w: int = 320) -> str | None:
        try:
            return self.client.artwork_url(item_id, max_width=w)
        except Exception:
            return None

    def _render_root(self, resume: list[dict[str, Any]]) -> None:
        self._mode = "root"
        self._current_library = None
        self._clear_list()
        self._set_details({"Name": "Jellyfin", "Overview": f"{len(self._libraries)} libraries available."})

        if resume:
            row = FocusRow("Continue Watching")
            self.list_box.pack_start(row, False, False, 0)
            for item in resume:
                pct = ((item.get("UserData") or {}).get("PlayedPercentage") or 0) / 100.0
                card = LandscapeCard(
                    title=item.get("Name", "Item"),
                    subtitle=f"Resume · {pct*100:.0f}%" if pct else "Resume",
                    progress=pct,
                    artwork_url=self._art(item["Id"], 560),
                    payload=item,
                    icon_fallback="play",
                )
                card.connect("activated", lambda _c, it=item: self.on_play(it))
                card.connect("focused-item", lambda _c, it=item: self._focus_item(it))
                card.connect("key-press-event", self._grid_nav_proxy)
                row.add_card(card)
                self._item_tiles.append(card)

        lib_row = FocusRow("Libraries")
        self.list_box.pack_start(lib_row, False, False, 0)
        lib_icons = {
            "movies": "movie",
            "tvshows": "tv",
            "music": "music",
            "homevideos": "camera",
            "boxsets": "folder",
        }
        for lib in self._libraries:
            ctype = str(lib.get("CollectionType") or "")
            card = LandscapeCard(
                title=lib.get("Name", "Library"),
                subtitle=ctype,
                payload=lib,
                icon_fallback=lib_icons.get(ctype, "library"),
            )
            card.connect("activated", lambda _c, p=lib: self._open_library(p))
            card.connect("focused-item", lambda _c, p=lib: self._focus_item(p))
            card.connect("key-press-event", self._grid_nav_proxy)
            lib_row.add_card(card)
            self._item_tiles.append(card)

        self.list_box.show_all()
        self._set_status(f"{len(self._libraries)} libraries")
        self.restore_focus()

    def _open_library(self, lib: dict[str, Any]) -> None:
        self._mode = "library"
        self._current_library = lib
        self._clear_list()
        self.status.set_title(lib.get("Name") or "Library")
        try:
            items = self.client.items(parent_id=lib["Id"])
        except JellyfinError as exc:
            self._set_status(str(exc))
            items = []

        # Poster grid: rows of 5
        per_row = 5
        grid_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.list_box.pack_start(grid_box, False, False, 0)
        row: FocusRow | None = None
        for i, item in enumerate(items):
            if i % per_row == 0:
                row = FocusRow("")
                grid_box.pack_start(row, False, False, 0)
            assert row is not None
            year = str(item.get("ProductionYear") or "")
            codec = str(item.get("VideoCodec") or "")
            card = PosterCard(
                title=item.get("Name", "Item"),
                year=year,
                codec=codec,
                artwork_url=self._art(item["Id"], 320),
                payload=item,
            )
            card.connect("activated", lambda _c, it=item: self.on_play(it))
            card.connect("focused-item", lambda _c, it=item: self._focus_item(it))
            card.connect("key-press-event", self._poster_nav)
            row.add_card(card)
            self._item_tiles.append(card)

        self.list_box.show_all()
        self._set_status(f"{lib.get('Name')}: {len(items)} items")
        if items:
            self._focus_item(items[0])
        if self._item_tiles:
            self._item_tiles[0].grab_focus()

    def _focus_item(self, item: dict[str, Any]) -> None:
        self._last_focus_title = item.get("Name")
        self._set_details(item)

    def _on_search(self, entry: Gtk.Entry) -> None:
        term = entry.get_text().strip()
        if not term:
            self.refresh()
            return
        self._mode = "search"
        self._clear_list()
        try:
            items = self.client.items(search=term, parent_id=None)
        except JellyfinError as exc:
            self._set_status(str(exc))
            items = []
        row = FocusRow(f"Results for “{term}”")
        self.list_box.pack_start(row, False, False, 0)
        for item in items:
            card = PosterCard(
                title=item.get("Name", "Item"),
                year=str(item.get("ProductionYear") or ""),
                codec=str(item.get("VideoCodec") or ""),
                artwork_url=self._art(item["Id"]),
                payload=item,
            )
            card.connect("activated", lambda _c, it=item: self.on_play(it))
            card.connect("focused-item", lambda _c, it=item: self._focus_item(it))
            row.add_card(card)
            self._item_tiles.append(card)
        self.list_box.show_all()
        if self._item_tiles:
            self._item_tiles[0].grab_focus()

    def _grid_nav_proxy(self, tile, event):
        return False

    def _poster_nav(self, tile, event: Gdk.EventKey):
        if not self._item_tiles or tile not in self._item_tiles:
            return False
        idx = self._item_tiles.index(tile)
        per_row = 5
        if event.keyval in (Gdk.KEY_Down, Gdk.KEY_KP_Down):
            nxt = idx + per_row
            if nxt < len(self._item_tiles):
                self._item_tiles[nxt].grab_focus()
                return True
        if event.keyval in (Gdk.KEY_Up, Gdk.KEY_KP_Up):
            prv = idx - per_row
            if prv >= 0:
                self._item_tiles[prv].grab_focus()
                return True
            self.search_entry.grab_focus()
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
            self.focus_search()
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
        self._item_tiles[0].grab_focus()

    def remember_focus_from_item(self, item: dict[str, Any]) -> None:
        self._last_focus_title = item.get("Name")
