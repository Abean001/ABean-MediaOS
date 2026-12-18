"""Leanback-style TV widgets with D-pad focus (scale + glow, no hover dependency)."""

from __future__ import annotations

import math
import time
from datetime import datetime
from typing import Any, Callable
from zoneinfo import ZoneInfo

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, GObject, Gtk, Pango

from abean_mediaos import theme
from abean_mediaos.ui.artwork import load_pixbuf_async
from abean_mediaos.ui.icons import APP_PLATE_COLORS, ICON_PAINTERS, IconDrawing, load_icon_pixbuf, paint_icon_pixbuf


def overscan_margin(width: int = 1280, height: int = 720) -> tuple[int, int]:
    return int(width * theme.OVERSCAN_PCT), int(height * theme.OVERSCAN_PCT)


def _hex_rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


class LeanbackCard(Gtk.EventBox):
    """Base focusable card: scale 1.0→1.10, white border, soft elevation shadow."""

    __gsignals__ = {
        "activated": (GObject.SignalFlags.RUN_FIRST, None, ()),
        "focused-item": (GObject.SignalFlags.RUN_FIRST, None, ()),
    }

    def __init__(self, base_w: int, base_h: int, title: str = "") -> None:
        super().__init__()
        self.set_can_focus(True)
        self._title = title
        self.base_w = base_w
        self.base_h = base_h
        self._scale = 1.0
        self._target = 1.0
        self._anim_id = None
        self._focused = False
        pad = int(max(base_w, base_h) * (theme.FOCUS_SCALE - 1.0) / 2) + 10
        self.set_size_request(base_w + pad * 2, base_h + pad * 2)
        self._draw = Gtk.DrawingArea()
        self._draw.connect("draw", self._on_draw)
        self.add(self._draw)
        self.connect("key-press-event", self._on_key)
        self.connect("button-press-event", self._on_click)
        self.connect("focus-in-event", self._on_focus_in)
        self.connect("focus-out-event", self._on_focus_out)

    @property
    def title(self) -> str:
        return self._title

    def _on_focus_in(self, *_a):
        self._focused = True
        self._target = theme.FOCUS_SCALE
        self._start_anim()
        self.emit("focused-item")
        return False

    def _on_focus_out(self, *_a):
        self._focused = False
        self._target = 1.0
        self._start_anim()
        return False

    def _start_anim(self) -> None:
        if self._anim_id is not None:
            return
        self._anim_id = GLib.timeout_add(16, self._tick)

    def _tick(self) -> bool:
        # ease-out toward target (~180ms)
        diff = self._target - self._scale
        if abs(diff) < 0.004:
            self._scale = self._target
            self._anim_id = None
            self._draw.queue_draw()
            return False
        self._scale += diff * 0.28
        self._draw.queue_draw()
        return True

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

    def paint_content(self, cr, x: float, y: float, w: float, h: float, focused: bool) -> None:
        """Override in subclasses."""
        br, bg, bb = _hex_rgb(theme.BG_CONTAINER)
        self._rounded_fill(cr, x, y, w, h, theme.RADIUS, br, bg, bb, 1.0)

    def _rounded_path(self, cr, x, y, w, h, r) -> None:
        r = min(r, w / 2, h / 2)
        cr.new_path()
        cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.arc(x + w - r, y + r, r, 1.5 * math.pi, 2 * math.pi)
        cr.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi)
        cr.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi)
        cr.close_path()

    def _rounded_fill(self, cr, x, y, w, h, r, R, G, B, A) -> None:
        self._rounded_path(cr, x, y, w, h, r)
        cr.set_source_rgba(R, G, B, A)
        cr.fill()

    def _on_draw(self, _w, cr) -> bool:
        alloc = self._draw.get_allocation()
        cx, cy = alloc.width / 2, alloc.height / 2
        w = self.base_w * self._scale
        h = self.base_h * self._scale
        x, y = cx - w / 2, cy - h / 2
        # Soft elevation shadow (stacked rects — no blur filter)
        if self._focused or self._scale > 1.02:
            for i in range(4, 0, -1):
                expand = i * 3.0
                self._rounded_fill(
                    cr,
                    x - expand * 0.3,
                    y + expand * 0.4,
                    w + expand * 0.6,
                    h + expand * 0.5,
                    theme.RADIUS + 2,
                    0,
                    0,
                    0,
                    0.07 * i,
                )
        dim = 1.0 if self._focused else 0.78
        cr.save()
        self.paint_content(cr, x, y, w, h, self._focused)
        cr.restore()
        if self._focused:
            fr, fg, fb = _hex_rgb(theme.FOCUS_BORDER)
            self._rounded_path(cr, x, y, w, h, theme.RADIUS)
            cr.set_source_rgba(fr, fg, fb, 0.95)
            cr.set_line_width(theme.FOCUS_WIDTH)
            cr.stroke()
            # Soft outer glow ring
            self._rounded_path(cr, x - 2, y - 2, w + 4, h + 4, theme.RADIUS + 2)
            cr.set_source_rgba(fr, fg, fb, 0.18)
            cr.set_line_width(2)
            cr.stroke()
        else:
            # apply dim overlay
            self._rounded_fill(cr, x, y, w, h, theme.RADIUS, 0.06, 0.06, 0.07, 1.0 - dim)
        return False


class AppTile(LeanbackCard):
    """Google TV–style app tile: colored rounded plate + FlatIcons glyph."""

    def __init__(self, title: str, icon_name: str, action: str) -> None:
        super().__init__(theme.APP_TILE, theme.APP_TILE + 40, title=title)
        self.action = action
        self.icon_name = icon_name
        self._pix = load_icon_pixbuf(icon_name, 128)

    def paint_content(self, cr, x, y, w, h, focused) -> None:
        plate = w * 0.92
        px = x + (w - plate) / 2
        py = y
        color = APP_PLATE_COLORS.get(self.icon_name, (0.18, 0.18, 0.20))
        # Soft plate shadow when focused
        if focused:
            self._rounded_fill(cr, px + 2, py + 4, plate, plate, theme.RADIUS, 0, 0, 0, 0.45)
        self._rounded_fill(cr, px, py, plate, plate, theme.RADIUS, *color, 1.0)
        # FlatIcons glyph
        icon_pad = plate * 0.22
        if self._pix is not None:
            paint_icon_pixbuf(
                cr,
                self._pix,
                px + icon_pad,
                py + icon_pad,
                plate - 2 * icon_pad,
                plate - 2 * icon_pad,
                1.0 if focused else 0.92,
            )
        else:
            painter = ICON_PAINTERS.get(self.icon_name)
            if painter:
                painter(cr, px + icon_pad, py + icon_pad, plate - 2 * icon_pad, plate - 2 * icon_pad, 1.0)
        # Label — Google TV brightens on focus
        cr.select_font_face("Roboto", 0, 1 if focused else 0)
        cr.set_font_size(17 if focused else 15)
        fr, fg, fb = _hex_rgb(theme.FG if focused else theme.FG_DIM)
        cr.set_source_rgba(fr, fg, fb, 1.0 if focused else 0.75)
        te = cr.text_extents(self._title)
        cr.move_to(x + (w - te.width) / 2, py + plate + 24)
        cr.show_text(self._title)


class LandscapeCard(LeanbackCard):
    """16:9 continue-watching / library row card."""

    def __init__(
        self,
        title: str,
        subtitle: str = "",
        progress: float = 0.0,
        artwork_url: str | None = None,
        payload: dict[str, Any] | None = None,
        icon_fallback: str = "library",
    ) -> None:
        super().__init__(theme.LANDSCAPE_W, theme.LANDSCAPE_H + 40, title=title)
        self.subtitle = subtitle
        self.progress = max(0.0, min(1.0, progress))
        self.payload = payload or {}
        self.icon_fallback = icon_fallback
        self._pixbuf: GdkPixbuf.Pixbuf | None = None
        if artwork_url:
            load_pixbuf_async(artwork_url, theme.LANDSCAPE_W * 2, theme.LANDSCAPE_H * 2, self._on_art)

    def _on_art(self, pix) -> None:
        self._pixbuf = pix
        self._draw.queue_draw()

    def paint_content(self, cr, x, y, w, h, focused) -> None:
        media_h = theme.LANDSCAPE_H * (w / theme.LANDSCAPE_W)
        br, bg, bb = _hex_rgb(theme.BG_CONTAINER)
        self._rounded_fill(cr, x, y, w, media_h, theme.RADIUS, br, bg, bb, 1.0)
        if self._pixbuf:
            self._paint_pixbuf(cr, x, y, w, media_h, self._pixbuf)
        else:
            # Flat gradient fallback + icon (no photos)
            for i in range(20):
                t = i / 20
                cr.set_source_rgba(0.12 + 0.05 * t, 0.14, 0.20 + 0.04 * (1 - t), 1)
                cr.rectangle(x, y + media_h * t, w, media_h / 20 + 1)
                cr.fill()
            painter = ICON_PAINTERS.get(self.icon_fallback)
            if painter:
                painter(cr, x + w * 0.3, y + media_h * 0.25, w * 0.4, media_h * 0.4, 0.7)
        # Bottom title gradient overlay
        for i in range(16):
            a = 0.55 * (i / 16)
            cr.set_source_rgba(0, 0, 0, a)
            yy = y + media_h - (16 - i) * (media_h * 0.035)
            cr.rectangle(x, yy, w, media_h * 0.035 + 1)
            cr.fill()
        cr.select_font_face("Roboto", 0, 1)
        cr.set_font_size(18)
        cr.set_source_rgba(1, 1, 1, 0.95)
        cr.move_to(x + 12, y + media_h - 28)
        cr.show_text(self._title[:28])
        if self.subtitle:
            cr.set_font_size(14)
            cr.set_source_rgba(0.7, 0.72, 0.75, 0.9)
            cr.move_to(x + 12, y + media_h - 10)
            cr.show_text(self.subtitle[:36])
        if self.progress > 0:
            ar, ag, ab = _hex_rgb(theme.ACCENT)
            bar_y = y + media_h - 4
            cr.set_source_rgba(1, 1, 1, 0.15)
            cr.rectangle(x + 8, bar_y, w - 16, 3)
            cr.fill()
            cr.set_source_rgba(ar, ag, ab, 1)
            cr.rectangle(x + 8, bar_y, (w - 16) * self.progress, 3)
            cr.fill()
        # Caption under card
        cr.set_font_size(16)
        fr, fg, fb = _hex_rgb(theme.FG if focused else theme.FG_DIM)
        cr.set_source_rgba(fr, fg, fb, 1)
        cr.move_to(x + 4, y + media_h + 22)
        cr.show_text(self._title[:32])

    def _paint_pixbuf(self, cr, x, y, w, h, pix: GdkPixbuf.Pixbuf) -> None:
        cr.save()
        self._rounded_path(cr, x, y, w, h, theme.RADIUS)
        cr.clip()
        scale = max(w / pix.get_width(), h / pix.get_height())
        dw, dh = pix.get_width() * scale, pix.get_height() * scale
        Gdk.cairo_set_source_pixbuf(cr, pix, x + (w - dw) / 2, y + (h - dh) / 2)
        cr.paint()
        cr.restore()


class PosterCard(LeanbackCard):
    """2:3 poster for library grid."""

    def __init__(
        self,
        title: str,
        year: str = "",
        codec: str = "",
        artwork_url: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(theme.POSTER_W, theme.POSTER_H + 48, title=title)
        self.year = year
        self.codec = codec
        self.payload = payload or {}
        self._pixbuf = None
        if artwork_url:
            load_pixbuf_async(artwork_url, theme.POSTER_W * 2, theme.POSTER_H * 2, self._on_art)

    def _on_art(self, pix) -> None:
        self._pixbuf = pix
        self._draw.queue_draw()

    def paint_content(self, cr, x, y, w, h, focused) -> None:
        ph = theme.POSTER_H * (w / theme.POSTER_W)
        br, bg, bb = _hex_rgb(theme.BG_CONTAINER)
        self._rounded_fill(cr, x, y, w, ph, theme.RADIUS, br, bg, bb, 1.0)
        if self._pixbuf:
            LandscapeCard._paint_pixbuf(self, cr, x, y, w, ph, self._pixbuf)
        else:
            for i in range(18):
                t = i / 18
                cr.set_source_rgba(0.14, 0.12 + 0.06 * t, 0.22, 1)
                cr.rectangle(x, y + ph * t, w, ph / 18 + 1)
                cr.fill()
            ICON_PAINTERS["play"](cr, x + w * 0.3, y + ph * 0.35, w * 0.4, ph * 0.2, 0.55)
        if self.codec:
            cr.set_source_rgba(0.06, 0.06, 0.07, 0.75)
            self._rounded_fill(cr, x + 8, y + 8, 52, 20, 6, 0.06, 0.06, 0.07, 0.75)
            cr.set_font_size(11)
            cr.set_source_rgba(1, 1, 1, 0.9)
            cr.select_font_face("Roboto", 0, 1)
            cr.move_to(x + 14, y + 22)
            cr.show_text(self.codec.upper()[:8])
        cr.select_font_face("Roboto", 0, 1)
        cr.set_font_size(16)
        fr, fg, fb = _hex_rgb(theme.FG if focused else theme.FG_DIM)
        cr.set_source_rgba(fr, fg, fb, 1)
        cr.move_to(x + 2, y + ph + 20)
        cr.show_text(self._title[:18])
        if self.year:
            cr.set_font_size(14)
            cr.set_source_rgba(*_hex_rgb(theme.FG_MUTED), 1)
            cr.move_to(x + 2, y + ph + 38)
            cr.show_text(self.year)


class FocusRow(Gtk.Box):
    """Horizontal Leanback row with D-pad left/right and scroll-into-view."""

    def __init__(self, title: str = "", spacing: int = 14) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        if title:
            lab = Gtk.Label(label=title)
            lab.set_halign(Gtk.Align.START)
            lab.get_style_context().add_class("abean-row-title")
            self.pack_start(lab, False, False, 0)
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        self.scroll.set_overlay_scrolling(True)
        self.inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing)
        self.scroll.add(self.inner)
        self.pack_start(self.scroll, False, False, 0)
        self.tiles: list[LeanbackCard] = []

    def add_card(self, card: LeanbackCard) -> LeanbackCard:
        self.tiles.append(card)
        self.inner.pack_start(card, False, False, 0)
        card.connect("key-press-event", self._nav)
        card.connect("focus-in-event", self._ensure_visible)
        return card

    def _nav(self, tile: LeanbackCard, event: Gdk.EventKey):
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

    def _ensure_visible(self, tile: LeanbackCard, *_a):
        # Scroll horizontally so focused card is in view
        adj = self.scroll.get_hadjustment()
        if adj is None:
            return False
        alloc = tile.get_allocation()
        page = adj.get_page_size()
        value = adj.get_value()
        left, right = alloc.x, alloc.x + alloc.width
        if left < value:
            adj.set_value(max(0, left - 24))
        elif right > value + page:
            adj.set_value(right - page + 24)
        return False


class CtaButton(Gtk.EventBox):
    __gsignals__ = {"activated": (GObject.SignalFlags.RUN_FIRST, None, ())}

    def __init__(self, label: str = "Resume") -> None:
        super().__init__()
        self.set_can_focus(True)
        self.get_style_context().add_class("abean-cta")
        self._lab = Gtk.Label(label=label)
        self._lab.set_margin_top(10)
        self._lab.set_margin_bottom(10)
        self._lab.set_margin_start(22)
        self._lab.set_margin_end(22)
        self.add(self._lab)
        self.connect("key-press-event", self._key)
        self.connect("button-press-event", lambda *_: (self.emit("activated"), True)[1])
        self.connect("focus-in-event", lambda *_: (self.get_style_context().add_class("focused"), False)[1])
        self.connect("focus-out-event", lambda *_: (self.get_style_context().remove_class("focused"), False)[1])

    def set_label(self, text: str) -> None:
        self._lab.set_text(text)

    def _key(self, _w, event):
        if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space):
            self.emit("activated")
            return True
        return False


class HeroBanner(Gtk.EventBox):
    """Flat dark hero (no photo backdrop) reflecting focused Continue Watching item."""

    def __init__(self, on_play: Callable[[], None] | None = None) -> None:
        super().__init__()
        self.on_play = on_play
        self.set_size_request(-1, 160)
        self._title = "ABean MediaOS"
        self._meta = "Leanback launcher"
        self._desc = "Use the remote to browse apps and your Jellyfin libraries."
        self._item: dict[str, Any] | None = None
        overlay = Gtk.Overlay()
        self._bg = Gtk.DrawingArea()
        self._bg.connect("draw", self._draw_bg)
        overlay.add(self._bg)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_valign(Gtk.Align.CENTER)
        box.set_margin_start(8)
        box.set_margin_end(8)
        self.title_l = Gtk.Label(label=self._title)
        self.title_l.set_halign(Gtk.Align.START)
        self.title_l.set_ellipsize(Pango.EllipsizeMode.END)
        self.title_l.get_style_context().add_class("abean-hero-title")
        self.meta_l = Gtk.Label(label=self._meta)
        self.meta_l.set_halign(Gtk.Align.START)
        self.meta_l.get_style_context().add_class("abean-hero-meta")
        self.desc_l = Gtk.Label(label=self._desc)
        self.desc_l.set_halign(Gtk.Align.START)
        self.desc_l.set_line_wrap(True)
        self.desc_l.set_max_width_chars(60)
        self.desc_l.get_style_context().add_class("abean-hero-desc")
        self.cta = CtaButton("Play")
        self.cta.set_halign(Gtk.Align.START)
        self.cta.connect("activated", lambda *_: self.on_play and self.on_play())
        box.pack_start(self.title_l, False, False, 0)
        box.pack_start(self.meta_l, False, False, 0)
        box.pack_start(self.desc_l, False, False, 0)
        box.pack_start(self.cta, False, False, 8)
        overlay.add_overlay(box)
        self.add(overlay)

    def _draw_bg(self, _w, cr) -> bool:
        alloc = self._bg.get_allocation()
        # Subtle flat gradient only (#1B1B1F → #0F0F12)
        for i in range(32):
            t = i / 32
            r = 0.106 + (0.059 - 0.106) * t
            g = 0.106 + (0.059 - 0.106) * t
            b = 0.122 + (0.071 - 0.122) * t
            cr.set_source_rgb(r, g, b)
            cr.rectangle(0, alloc.height * t, alloc.width, alloc.height / 32 + 1)
            cr.fill()
        return False

    def set_item(self, item: dict[str, Any] | None, meta: str = "", desc: str = "") -> None:
        self._item = item
        if not item:
            self.title_l.set_text("ABean MediaOS")
            self.meta_l.set_text("Leanback launcher")
            self.desc_l.set_text("Use the remote to browse apps and your Jellyfin libraries.")
            self.cta.set_label("Play")
            return
        name = item.get("Name") or "Untitled"
        self.title_l.set_text(name)
        self.meta_l.set_text(meta or item.get("Type", ""))
        self.desc_l.set_text(desc or item.get("Overview") or "")
        pct = (item.get("UserData") or {}).get("PlayedPercentage") or 0
        self.cta.set_label("Resume" if pct else "Play")
        self._bg.queue_draw()


class StatusBar(Gtk.Box):
    """Top bar: optional left title, search / clock / settings on the right."""

    def __init__(
        self,
        on_search: Callable[[], None] | None = None,
        on_settings: Callable[[], None] | None = None,
        timezone: str = "America/New_York",
    ) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.get_style_context().add_class("abean-status")
        self.on_search = on_search
        self.on_settings = on_settings
        self.timezone = timezone
        self.left = Gtk.Label(label="")
        self.left.set_halign(Gtk.Align.START)
        self.left.get_style_context().add_class("abean-headline")
        self.pack_start(self.left, True, True, 0)

        right = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.search_btn = self._icon_btn("search", on_search)
        self.clock = Gtk.Label(label="")
        self.clock.get_style_context().add_class("abean-status-clock")
        self.settings_btn = self._icon_btn("settings", on_settings)
        right.pack_start(self.search_btn, False, False, 0)
        right.pack_start(self.clock, False, False, 8)
        right.pack_start(self.settings_btn, False, False, 0)
        self.pack_end(right, False, False, 0)
        self._tick()
        GLib.timeout_add_seconds(30, self._tick)

    def _icon_btn(self, name: str, cb) -> Gtk.EventBox:
        box = Gtk.EventBox()
        box.set_can_focus(True)
        icon = IconDrawing(name, 28)
        icon.set_margin_top(8)
        icon.set_margin_bottom(8)
        icon.set_margin_start(10)
        icon.set_margin_end(10)
        box.add(icon)
        box.connect("button-press-event", lambda *_: (cb and cb(), True)[1])
        box.connect(
            "key-press-event",
            lambda _w, e: (cb and cb(), True)[1]
            if e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space)
            else False,
        )
        return box

    def set_title(self, text: str) -> None:
        self.left.set_text(text)

    def _tick(self) -> bool:
        try:
            tz = ZoneInfo(self.timezone)
        except Exception:
            tz = ZoneInfo("America/New_York")
        now = datetime.now(tz)
        hour = now.strftime("%I").lstrip("0") or "12"
        self.clock.set_text(f"{hour}:{now.strftime('%M')} {now.strftime('%p')}")
        return True


# Back-compat aliases used by older stubs
class FocusTile(LandscapeCard):
    def __init__(self, title: str, subtitle: str = "", icon_text: str = "") -> None:
        super().__init__(title=title, subtitle=subtitle, progress=0.0)


class BrandHeader(Gtk.Box):
    def __init__(self, subtitle: str = "v1.0") -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        brand = Gtk.Label(label="ABean MediaOS")
        brand.get_style_context().add_class("abean-hero-title")
        brand.set_halign(Gtk.Align.START)
        self.pack_start(brand, False, False, 0)


class Watermark(Gtk.Label):
    """Deprecated — kept as no-op empty label for import safety."""

    def __init__(self) -> None:
        super().__init__(label="")
        self.set_opacity(0)
