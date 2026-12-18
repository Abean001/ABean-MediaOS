"""Original subtle navigation sounds."""

from __future__ import annotations

import logging
import subprocess
import wave
from pathlib import Path

log = logging.getLogger(__name__)

_ASSET_DIR = Path(__file__).resolve().parents[3] / "assets" / "sounds"


def asset_dir() -> Path:
    # Prefer packaged assets next to repo root, then XDG
    candidates = [
        Path(__file__).resolve().parents[3] / "assets" / "sounds",
        Path(__file__).resolve().parents[2] / "assets" / "sounds",
    ]
    for c in candidates:
        if c.is_dir():
            return c
    return _ASSET_DIR


def _write_tone(path: Path, freq: float, ms: int, volume: float = 0.18) -> None:
    import math
    import struct

    rate = 22050
    n = int(rate * ms / 1000)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            # Soft attack/decay envelope
            env = min(1.0, i / 80.0) * min(1.0, (n - i) / 120.0)
            sample = volume * env * math.sin(2 * math.pi * freq * (i / rate))
            frames += struct.pack("<h", int(sample * 32767))
        w.writeframes(frames)


def ensure_sounds() -> dict[str, Path]:
    d = asset_dir()
    d.mkdir(parents=True, exist_ok=True)
    files = {
        "move": d / "nav_move.wav",
        "select": d / "nav_select.wav",
        "back": d / "nav_back.wav",
    }
    specs = {
        "move": (420.0, 45),
        "select": (660.0, 70),
        "back": (320.0, 60),
    }
    for key, path in files.items():
        if not path.exists():
            freq, ms = specs[key]
            _write_tone(path, freq, ms)
    return files


class SoundEngine:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.files = ensure_sounds()

    def play(self, name: str) -> None:
        if not self.enabled:
            return
        path = self.files.get(name)
        if not path or not path.exists():
            return
        try:
            subprocess.Popen(
                ["aplay", "-q", str(path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            # Headless / no ALSA — silent OK
            log.debug("aplay unavailable; skip sound %s", name)
