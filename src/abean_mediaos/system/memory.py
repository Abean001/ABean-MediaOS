"""RAM usage helpers for the 300 MB idle budget."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class MemorySnapshot:
    rss_bytes: int
    rss_mb: float

    @property
    def under_idle_budget(self) -> bool:
        return self.rss_mb < 300.0


def process_rss_bytes(pid: int | None = None) -> int:
    pid = pid or os.getpid()
    try:
        with open(f"/proc/{pid}/status", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    parts = line.split()
                    return int(parts[1]) * 1024
    except OSError:
        return 0
    return 0


def snapshot() -> MemorySnapshot:
    rss = process_rss_bytes()
    return MemorySnapshot(rss_bytes=rss, rss_mb=rss / (1024 * 1024))
