"""FlatIcons-backed icons for dark Google TV–style UI."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gtk

# Logical name → filename under assets/icons/
ICON_FILES = {
    "jellyfin": "media.png",
    "browser": "browser.png",
    "youtube": "youtube.png",
    "screensaver": "clock.png",
    "settings": "settings.png",
    "search": "search.png",
    "library": "library.png",
    "play": "play.png",
    "movie": "movie.png",
    "tv": "tv.png",
    "music": "music.png",
    "camera": "camera.png",
    "folder": "folder.png",
    "wifi": "wifi.png",
    "display": "display.png",
    "account": "account.png",
    "remote": "remote.png",
    "power": "power.png",
    "clock": "clock.png",
}

# Google TV–style colored app plates (dark mode)
APP_PLATE_COLORS = {
    "jellyfin": (0.00, 0.64, 0.86),   # Jellyfin blue
    "browser": (0.26, 0.52, 0.96),    # Google blue
    "youtube": (0.80, 0.12, 0.12),    # YouTube red
    "screensaver": (0.30, 0.32, 0.36),
    "settings": (0.20, 0.66, 0.33),   # Google green
}


def icons_dir() -> Path:
    candidates = [
        Path(__file__).resolve().parents[3] / "assets" / "icons",
        Path("/opt/abean-mediaos/assets/icons"),
    ]
    for c in candidates:
        if c.is_dir():
            return c
    return candidates[0]


@lru_cache(maxsize=64)
def load_icon_pixbuf(name: str, size: int = 64) -> GdkPixbuf.Pixbuf | None:
    fname = ICON_FILES.get(name, f"{name}.png")
    path = icons_dir() / fname
    if not path.exists():
        return None
    try:
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), size, size, True)
    except Exception:
        return None


def paint_icon_pixbuf(cr, pixbuf: GdkPixbuf.Pixbuf, x: float, y: float, w: float, h: float, alpha: float = 1.0) -> None:
    if pixbuf is None:
        return
    cr.save()
    scale_x = w / pixbuf.get_width()
    scale_y = h / pixbuf.get_height()
    cr.translate(x, y)
    cr.scale(scale_x, scale_y)
    cr.push_group()
    Gdk.cairo_set_source_pixbuf(cr, pixbuf, 0, 0)
    cr.paint()
    cr.pop_group_to_source()
    cr.paint_with_alpha(alpha)
    cr.restore()


class IconDrawing(Gtk.DrawingArea):
    """Status-bar / inline FlatIcons glyph."""

    def __init__(self, name: str, size: int = 28) -> None:
        super().__init__()
        self.name = name
        self._size = size
        self.set_size_request(size, size)
        self._alpha = 1.0
        self._pix = load_icon_pixbuf(name, size * 2)
        self.connect("draw", self._draw)

    def set_alpha(self, a: float) -> None:
        self._alpha = a
        self.queue_draw()

    def _draw(self, _w, cr) -> bool:
        alloc = self.get_allocation()
        if self._pix is None:
            return False
        pad = max(0, (min(alloc.width, alloc.height) - self._size) / 2)
        paint_icon_pixbuf(
            cr,
            self._pix,
            (alloc.width - self._size) / 2,
            (alloc.height - self._size) / 2,
            self._size,
            self._size,
            self._alpha,
        )
        return False


# Back-compat: old code imported ICON_PAINTERS — map to FlatIcons paint helpers
def _make_painter(name: str):
    def painter(cr, x, y, w, h, alpha=1.0):
        pix = load_icon_pixbuf(name, int(max(w, h) * 2))
        if pix:
            paint_icon_pixbuf(cr, pix, x, y, w, h, alpha)

    return painter


ICON_PAINTERS = {k: _make_painter(k) for k in ICON_FILES}
