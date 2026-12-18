"""Diagnostic logging without secrets."""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

from abean_mediaos.config import ensure_dirs, xdg_data_dir

_SECRET_RE = re.compile(
    r"(api[_-]?key|access[_-]?token|password|authorization|x-emby-token)\s*[:=]\s*\S+",
    re.I,
)


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:
            return True
        redacted = _SECRET_RE.sub(lambda m: m.group(0).split()[0] + "=<redacted>", msg)
        if redacted != msg:
            record.msg = redacted
            record.args = ()
        return True


def setup_logging(level: str = "INFO") -> Path:
    ensure_dirs()
    log_dir = xdg_data_dir() / "logs"
    log_path = log_dir / "mediaos.log"
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    fmt = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    fh = RotatingFileHandler(log_path, maxBytes=2_000_000, backupCount=5)
    fh.setFormatter(fmt)
    fh.addFilter(RedactingFilter())
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    sh.addFilter(RedactingFilter())
    root.addHandler(fh)
    root.addHandler(sh)
    logging.getLogger("abean_mediaos").info("Logging initialized path=%s", log_path)
    return log_path
