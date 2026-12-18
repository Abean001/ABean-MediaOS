"""Lazy-load Jellyfin artwork into an on-disk cache (never used as page backgrounds)."""

from __future__ import annotations

import hashlib
import logging
import threading
from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk", "3.0")
from gi.repository import GdkPixbuf, GLib

from abean_mediaos.config import xdg_cache_dir

log = logging.getLogger(__name__)
_LOCK = threading.Lock()
_MEMORY: dict[str, GdkPixbuf.Pixbuf] = {}


def _cache_path(url: str) -> Path:
    dig = hashlib.sha1(url.encode("utf-8")).hexdigest()
    d = xdg_cache_dir() / "artwork"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{dig}.img"


def load_pixbuf_async(url: str, max_w: int, max_h: int, on_ready) -> None:
    """Fetch URL off-thread; call on_ready(pixbuf|None) on GTK main loop."""
    key = f"{url}|{max_w}x{max_h}"
    with _LOCK:
        if key in _MEMORY:
            pix = _MEMORY[key]
            GLib.idle_add(lambda: on_ready(pix) or False)
            return

    def worker() -> None:
        path = _cache_path(url)
        try:
            if not path.exists() or path.stat().st_size < 32:
                import requests

                resp = requests.get(url, timeout=6)
                if resp.status_code >= 400 or not resp.content:
                    GLib.idle_add(lambda: on_ready(None) or False)
                    return
                path.write_bytes(resp.content)
            pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), max_w, max_h, True)
            with _LOCK:
                _MEMORY[key] = pix
            GLib.idle_add(lambda: on_ready(pix) or False)
        except Exception as exc:
            log.debug("artwork load failed: %s", exc)
            GLib.idle_add(lambda: on_ready(None) or False)

    threading.Thread(target=worker, daemon=True).start()
