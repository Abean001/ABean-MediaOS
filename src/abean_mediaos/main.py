"""ABean MediaOS entrypoint."""

from __future__ import annotations

import argparse
import logging
import os
import sys
import traceback
from pathlib import Path

from abean_mediaos.config import ensure_dirs, load_config, xdg_data_dir
from abean_mediaos.system.logging_setup import setup_logging


def _install_excepthook() -> None:
    def _hook(exc_type, exc, tb):
        log = logging.getLogger("abean_mediaos.crash")
        log.error("Unhandled exception\n%s", "".join(traceback.format_exception(exc_type, exc, tb)))
        # Write crash marker for watchdog diagnostics
        try:
            ensure_dirs()
            marker = xdg_data_dir() / "logs" / "last-crash.txt"
            marker.write_text("".join(traceback.format_exception(exc_type, exc, tb)), encoding="utf-8")
        except Exception:
            pass
        sys.__excepthook__(exc_type, exc, tb)

    sys.excepthook = _hook


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="abean-mediaos", description="ABean MediaOS launcher")
    parser.add_argument("--server", help="Jellyfin server URL override")
    parser.add_argument("--windowed", action="store_true", help="Do not start fullscreen")
    parser.add_argument("--mock", action="store_true", help="Use http://127.0.0.1:8096")
    args = parser.parse_args(argv)

    ensure_dirs()
    cfg = load_config()
    setup_logging(cfg.get("system", {}).get("log_level", "INFO"))
    _install_excepthook()

    # Bundled Sora / IBM Plex Mono via fontconfig
    fonts = Path(__file__).resolve().parents[2] / "assets" / "fonts"
    if fonts.is_dir():
        runtime_conf = Path(os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))) / "abean-mediaos" / "fonts.conf"
        runtime_conf.parent.mkdir(parents=True, exist_ok=True)
        runtime_conf.write_text(
            f"""<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <dir>{fonts}</dir>
  <alias><family>sans-serif</family>
    <prefer><family>Sora</family><family>Noto Sans</family></prefer></alias>
  <alias><family>monospace</family>
    <prefer><family>IBM Plex Mono</family><family>Noto Sans Mono</family></prefer></alias>
</fontconfig>
""",
            encoding="utf-8",
        )
        os.environ["FONTCONFIG_FILE"] = str(runtime_conf)

    server = args.server
    if args.mock:
        server = "http://127.0.0.1:8096"

    # Delay GTK import until after logging setup
    from abean_mediaos.ui.app import MediaOSApp

    app = MediaOSApp(server_url=server, fullscreen=not args.windowed)
    return app.run(None)


if __name__ == "__main__":
    raise SystemExit(main())
