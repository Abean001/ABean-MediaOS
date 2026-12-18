"""mpv playback backend with HW-decode status reporting."""

from __future__ import annotations

import logging
import shutil
import threading
from dataclasses import dataclass, field
from typing import Any, Callable

log = logging.getLogger(__name__)


@dataclass
class PlaybackStatus:
    playing: bool = False
    path_or_url: str | None = None
    hwdec_active: str | None = None
    pause: bool = False
    position: float = 0.0
    duration: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict)


class MpvPlayer:
    """Thin wrapper; uses python-mpv when available, else mpv CLI IPC fallback."""

    def __init__(self, wid: int | None = None) -> None:
        self.wid = wid
        self._mpv = None
        self._proc = None
        self.status = PlaybackStatus()
        self.on_end: Callable[[], None] | None = None
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return shutil.which("mpv") is not None

    def _create_mpv(self):
        try:
            import mpv  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError("python-mpv not available") from exc
        kwargs: dict[str, Any] = {
            "input_default_bindings": True,
            "input_vo_keyboard": True,
            "osc": True,
            "keep_open": "yes",
            "hwdec": "auto-safe",
            "vo": "gpu,x11,xv",
            "force_window": "yes",
            "title": "ABean MediaOS Player",
        }
        if self.wid:
            kwargs["wid"] = str(self.wid)
        player = mpv.MPV(**kwargs)

        @player.event_callback("end-file")
        def _on_end(event):  # noqa: ANN001
            reason = getattr(getattr(event, "data", None), "reason", None)
            log.info("mpv end-file reason=%s", reason)
            self.status.playing = False
            if self.on_end:
                self.on_end()

        return player

    def play(self, url: str, title: str | None = None, headers: dict[str, str] | None = None) -> None:
        with self._lock:
            self.stop()
            if not self.available:
                raise RuntimeError("mpv binary not found")
            self._mpv = self._create_mpv()
            if title:
                self._mpv["force-media-title"] = title
            # http headers for jellyfin token if needed
            if headers:
                header_str = ",".join(f"{k}: {v}" for k, v in headers.items())
                self._mpv["http-header-fields"] = header_str
            log.info("Playing %s", url.split("?")[0])
            self._mpv.play(url)
            self.status = PlaybackStatus(playing=True, path_or_url=url)
            try:
                self.status.hwdec_active = str(self._mpv["hwdec-current"])
            except Exception:
                self.status.hwdec_active = None
            log.info("hwdec-current=%s", self.status.hwdec_active)

    def pause_toggle(self) -> None:
        if not self._mpv:
            return
        self._mpv.pause = not self._mpv.pause
        self.status.pause = bool(self._mpv.pause)

    def stop(self) -> None:
        if self._mpv is not None:
            try:
                self._mpv.terminate()
            except Exception:
                pass
            self._mpv = None
        self.status.playing = False

    def poll_hwdec(self) -> str | None:
        if not self._mpv:
            return None
        try:
            val = str(self._mpv["hwdec-current"])
            self.status.hwdec_active = val
            return val
        except Exception:
            return None

    def is_active(self) -> bool:
        return bool(self.status.playing and self._mpv is not None)
