"""Configuration load/save for ABean MediaOS."""

from __future__ import annotations

import json
import os
import tempfile
from copy import deepcopy
from pathlib import Path
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "jellyfin": {
        "server_url": "http://192.168.1.2:8096",
        "device_name": "ABean MediaOS",
        "client_name": "ABean MediaOS",
        "client_version": "1.0.0",
        "prefer_transcode_hevc": True,
        "max_stream_bitrate": 20000000,
    },
    "browser": {
        "bookmarks": [
            {"title": "ABean NOC", "url": "https://noc.abean.cc"},
            {"title": "YouTube", "url": "https://www.youtube.com/tv"},
        ],
        "noc_url": "https://noc.abean.cc",
    },
    "screensaver": {
        "idle_seconds": 180,
        "timezone": "America/New_York",
        "show_seconds": False,
    },
    "ui": {
        "sounds_enabled": True,
        "transition_ms": 200,
        "start_fullscreen": True,
    },
    "system": {
        "log_level": "INFO",
        "crash_restart": True,
    },
}


def xdg_config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))
    return Path(base) / "abean-mediaos"


def xdg_data_dir() -> Path:
    base = os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))
    return Path(base) / "abean-mediaos"


def xdg_cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))
    return Path(base) / "abean-mediaos"


def config_path() -> Path:
    return xdg_config_dir() / "config.json"


def secrets_path() -> Path:
    return xdg_data_dir() / "secrets" / "jellyfin.json"


def ensure_dirs() -> None:
    for p in (
        xdg_config_dir(),
        xdg_data_dir() / "logs",
        xdg_data_dir() / "secrets",
        xdg_cache_dir() / "artwork",
        xdg_cache_dir() / "metadata",
    ):
        p.mkdir(parents=True, exist_ok=True)
    secrets_dir = xdg_data_dir() / "secrets"
    os.chmod(secrets_dir, 0o700)


def deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(base)
    for k, v in overlay.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config() -> dict[str, Any]:
    ensure_dirs()
    path = config_path()
    if not path.exists():
        save_config(DEFAULT_CONFIG)
        return deepcopy(DEFAULT_CONFIG)
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return deep_merge(DEFAULT_CONFIG, data)


def save_config(cfg: dict[str, Any]) -> None:
    ensure_dirs()
    path = config_path()
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".config.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(tmp, path)
        os.chmod(path, 0o600)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def load_secrets() -> dict[str, Any]:
    ensure_dirs()
    path = secrets_path()
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_secrets(data: dict[str, Any]) -> None:
    ensure_dirs()
    path = secrets_path()
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".secrets.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(tmp, path)
        os.chmod(path, 0o600)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def clear_secrets() -> None:
    path = secrets_path()
    if path.exists():
        path.unlink()
