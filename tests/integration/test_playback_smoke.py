"""Smoke: resolve stream URL from mock and open briefly with mpv."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time

import pytest
from aiohttp import web

from abean_mediaos.jellyfin import JellyfinClient
from mock_jellyfin.data import STATE
from mock_jellyfin.server import create_app


@pytest.fixture()
def mock_server():
    STATE.reset()
    app = create_app()
    runner = web.AppRunner(app)
    import asyncio

    loop = asyncio.new_event_loop()
    port_holder = {}

    def run():
        asyncio.set_event_loop(loop)
        loop.run_until_complete(runner.setup())
        site = web.TCPSite(runner, "127.0.0.1", 0)
        loop.run_until_complete(site.start())
        port_holder["port"] = site._server.sockets[0].getsockname()[1]  # noqa: SLF001
        loop.run_forever()

    t = threading.Thread(target=run, daemon=True)
    t.start()
    for _ in range(50):
        if "port" in port_holder:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port_holder['port']}"
    loop.call_soon_threadsafe(loop.stop)


@pytest.mark.skipif(shutil.which("mpv") is None, reason="mpv not installed")
def test_mpv_plays_h264_stream(mock_server, monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    c = JellyfinClient(mock_server)
    st = c.start_quick_connect()
    c.poll_quick_connect(st.secret)
    c.authenticate_quick_connect(st.secret)
    info = c.playback_info("movie-big-buck")
    url, source = c.stream_url_from_playback(info)
    assert source.get("DirectStreamUrl")
    # Decode a couple seconds headless
    proc = subprocess.run(
        [
            "mpv",
            "--ao=null",
            "--vo=null",
            "--frames=15",
            "--quiet",
            f"--http-header-fields=X-Emby-Token: {c.access_token}",
            url,
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
