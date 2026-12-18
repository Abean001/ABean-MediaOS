import threading
import time

import pytest
import requests
from aiohttp import web

from mock_jellyfin.data import STATE
from mock_jellyfin.server import create_app
from abean_mediaos.jellyfin import JellyfinClient, JellyfinError


@pytest.fixture()
def mock_server():
    STATE.reset()
    app = create_app()
    runner = web.AppRunner(app)
    # Use asyncio loop in thread
    import asyncio

    loop = asyncio.new_event_loop()
    port_holder = {}

    def run():
        asyncio.set_event_loop(loop)
        loop.run_until_complete(runner.setup())
        site = web.TCPSite(runner, "127.0.0.1", 0)
        loop.run_until_complete(site.start())
        # discover port
        sockets = site._server.sockets  # noqa: SLF001
        port_holder["port"] = sockets[0].getsockname()[1]
        loop.run_forever()

    t = threading.Thread(target=run, daemon=True)
    t.start()
    for _ in range(50):
        if "port" in port_holder:
            break
        time.sleep(0.05)
    port = port_holder["port"]
    yield f"http://127.0.0.1:{port}"
    loop.call_soon_threadsafe(loop.stop)
    time.sleep(0.1)


def _auth_client(base: str, monkeypatch, tmp_path) -> JellyfinClient:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    c = JellyfinClient(base)
    st = c.start_quick_connect()
    c.poll_quick_connect(st.secret)
    c.authenticate_quick_connect(st.secret)
    return c


def test_public_info(mock_server):
    r = requests.get(f"{mock_server}/System/Info/Public", timeout=5)
    assert r.status_code == 200
    assert "Mock" in r.json()["ServerName"]


def test_quick_connect_and_libraries(mock_server, monkeypatch, tmp_path):
    c = _auth_client(mock_server, monkeypatch, tmp_path)
    libs = c.libraries()
    names = {x["Name"] for x in libs}
    assert "Movies" in names
    assert "YouTube Library" in names
    resume = c.resume_items()
    assert any(i["Name"] == "Dawn Chorus" for i in resume)


def test_hevc_requests_transcode(mock_server, monkeypatch, tmp_path):
    c = _auth_client(mock_server, monkeypatch, tmp_path)
    info = c.playback_info("movie-hevc-sample")
    url, source = c.stream_url_from_playback(info)
    assert source.get("TranscodingUrl")
    assert "master.m3u8" in url or "h264" in url


def test_h264_direct(mock_server, monkeypatch, tmp_path):
    c = _auth_client(mock_server, monkeypatch, tmp_path)
    info = c.playback_info("movie-big-buck")
    url, source = c.stream_url_from_playback(info)
    assert source.get("DirectStreamUrl")
    assert "stream" in url


def test_fault_empty_libraries(mock_server, monkeypatch, tmp_path):
    requests.post(f"{mock_server}/mock/fault", json={"fault": "empty_libraries"}, timeout=5)
    c = _auth_client(mock_server, monkeypatch, tmp_path)
    assert c.libraries() == []


def test_fault_auth_deny(mock_server, monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    requests.post(f"{mock_server}/mock/fault", json={"fault": "auth_deny"}, timeout=5)
    c = JellyfinClient(mock_server)
    with pytest.raises(JellyfinError):
        c.start_quick_connect()


def test_fault_transcode_fail(mock_server, monkeypatch, tmp_path):
    c = _auth_client(mock_server, monkeypatch, tmp_path)
    requests.post(f"{mock_server}/mock/fault", json={"fault": "transcode_fail"}, timeout=5)
    with pytest.raises(JellyfinError):
        c.playback_info("movie-hevc-sample")


def test_fault_server_error(mock_server, monkeypatch, tmp_path):
    c = _auth_client(mock_server, monkeypatch, tmp_path)
    requests.post(f"{mock_server}/mock/fault", json={"fault": "server_error"}, timeout=5)
    with pytest.raises(JellyfinError):
        c.libraries()
