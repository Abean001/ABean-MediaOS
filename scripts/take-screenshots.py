#!/usr/bin/env python3
"""Programmatic screenshots of Leanback UI screens under Xvfb."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)

os.environ["PYTHONPATH"] = f"{ROOT / 'src'}:{ROOT}"
os.environ["XDG_CONFIG_HOME"] = str(ROOT / ".dev-xdg" / "config")
os.environ["XDG_DATA_HOME"] = str(ROOT / ".dev-xdg" / "data")
os.environ["XDG_CACHE_HOME"] = str(ROOT / ".dev-xdg" / "cache")
for p in (os.environ["XDG_CONFIG_HOME"], os.environ["XDG_DATA_HOME"], os.environ["XDG_CACHE_HOME"]):
    Path(p).mkdir(parents=True, exist_ok=True)
secrets = Path(os.environ["XDG_DATA_HOME"]) / "abean-mediaos" / "secrets" / "jellyfin.json"
if secrets.exists():
    secrets.unlink()


def capture(name: str) -> None:
    path = OUT / f"{name}.png"
    subprocess.check_call(["scrot", "-o", str(path)])
    print("wrote", path)


def main() -> int:
    mock = subprocess.Popen(
        [sys.executable, "-m", "mock_jellyfin.server", "--host", "127.0.0.1", "--port", "8096"],
        cwd=str(ROOT),
        env={**os.environ},
    )
    try:
        for _ in range(30):
            try:
                import urllib.request

                urllib.request.urlopen("http://127.0.0.1:8096/System/Info/Public", timeout=0.3)
                break
            except Exception:
                time.sleep(0.1)

        import gi

        gi.require_version("Gtk", "3.0")
        from gi.repository import GLib, Gtk

        from abean_mediaos.ui.app import MediaOSApp

        app = MediaOSApp(server_url="http://127.0.0.1:8096", fullscreen=False)
        step = {"n": 0}

        def tick() -> bool:
            n = step["n"]
            if app.window is None:
                return True
            while Gtk.events_pending():
                Gtk.main_iteration_do(False)

            if n == 0:
                if app.home:
                    app.home.refresh_content()
                while Gtk.events_pending():
                    Gtk.main_iteration_do(False)
                time.sleep(0.4)
                capture("01-home")
                app._enter_screensaver()
            elif n == 1:
                capture("02-screensaver")
                app._exit_screensaver()
            elif n == 2:
                app._on_home_action("jellyfin")
            elif n == 3:
                time.sleep(0.5)
                capture("03-jellyfin-home")
                if app.jellyfin:
                    for t in app.jellyfin._item_tiles:
                        payload = getattr(t, "payload", {})
                        if payload.get("Name") == "Movies" or payload.get("Id") == "lib-movies":
                            t.emit("activated")
                            break
            elif n == 4:
                time.sleep(0.5)
                capture("04-jellyfin-movies")
                app._on_home_action("settings")
            elif n == 5:
                capture("05-settings")
                app._on_home_action("youtube")
            elif n == 6:
                capture("06-youtube")
                app._on_home_action("browser")
            elif n == 7:
                capture("07-browser")
                app.quit()
                return False
            step["n"] += 1
            return True

        def after_activate(_app):
            GLib.timeout_add(700, tick)

        app.connect("activate", after_activate)
        app.run([])
    finally:
        mock.terminate()
        try:
            mock.wait(timeout=3)
        except Exception:
            mock.kill()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
