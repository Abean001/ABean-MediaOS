from abean_mediaos.config import (
    DEFAULT_CONFIG,
    deep_merge,
    load_config,
    load_secrets,
    save_secrets,
)


def test_default_server_url():
    assert DEFAULT_CONFIG["jellyfin"]["server_url"] == "http://192.168.1.2:8096"


def test_deep_merge():
    out = deep_merge(DEFAULT_CONFIG, {"jellyfin": {"server_url": "http://127.0.0.1:8096"}})
    assert out["jellyfin"]["server_url"] == "http://127.0.0.1:8096"
    assert out["screensaver"]["idle_seconds"] == 180


def test_secrets_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    save_secrets({"access_token": "secret-token", "user_id": "u1"})
    data = load_secrets()
    assert data["access_token"] == "secret-token"
    cfg = load_config()
    assert "jellyfin" in cfg
