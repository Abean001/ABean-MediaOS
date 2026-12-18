"""HTTP mock Jellyfin — aiohttp app with fault injection."""

from __future__ import annotations

import argparse
import asyncio
import logging
import mimetypes
import time
from pathlib import Path
from typing import Any

from aiohttp import web

from mock_jellyfin.data import (
    ACCESS_TOKEN,
    STATE,
    USER_ID,
    all_items,
    auth_quick,
    connect_quick,
    initiate_quick_connect,
    public_info,
    resume_items,
    views,
)

log = logging.getLogger("mock_jellyfin")
MEDIA_DIR = Path(__file__).resolve().parent / "media"


def _check_auth(request: web.Request) -> None:
    if STATE.fault in {"auth_deny", "network_outage"}:
        raise web.HTTPUnauthorized(text="Unauthorized")
    token = request.headers.get("X-Emby-Token") or request.query.get("api_key")
    # Allow unauthenticated public endpoints
    if request.path.startswith("/System/Info/Public"):
        return
    if request.path.startswith("/QuickConnect/"):
        return
    if not token or token != ACCESS_TOKEN:
        # Still allow AuthenticateWithQuickConnect without prior token
        if request.path.endswith("/AuthenticateWithQuickConnect"):
            return
        raise web.HTTPUnauthorized(text="Invalid token")


async def _maybe_fault(request: web.Request) -> None:
    fault = STATE.fault
    if fault == "network_outage":
        raise web.HTTPServiceUnavailable(text="network outage simulated")
    if fault == "auth_deny" and not request.path.startswith("/mock/"):
        raise web.HTTPUnauthorized(text="auth denied (simulated)")
    if fault == "timeout":
        await asyncio.sleep(30)
    if fault == "server_error" and request.path not in {
        "/System/Info/Public",
        "/mock/fault",
        "/mock/reset",
    }:
        raise web.HTTPInternalServerError(text="simulated 500")


async def handle_public_info(_: web.Request) -> web.Response:
    return web.json_response(public_info())


async def handle_qc_initiate(_: web.Request) -> web.Response:
    return web.json_response(initiate_quick_connect())


async def handle_qc_connect(request: web.Request) -> web.Response:
    secret = request.query.get("secret", "")
    return web.json_response(connect_quick(secret))


async def handle_qc_auth(request: web.Request) -> web.Response:
    body = await request.json()
    try:
        data = auth_quick(body.get("Secret", ""))
    except PermissionError as exc:
        raise web.HTTPUnauthorized(text=str(exc)) from exc
    return web.json_response(data)


async def handle_user(request: web.Request) -> web.Response:
    _check_auth(request)
    return web.json_response({"Id": USER_ID, "Name": "ABean"})


async def handle_views(request: web.Request) -> web.Response:
    _check_auth(request)
    return web.json_response(views())


async def handle_resume(request: web.Request) -> web.Response:
    _check_auth(request)
    return web.json_response(resume_items())


async def handle_latest(request: web.Request) -> web.Response:
    _check_auth(request)
    parent = request.query.get("ParentId")
    items = [i for i in all_items() if i.get("ParentId") == parent]
    return web.json_response(items)


async def handle_items(request: web.Request) -> web.Response:
    _check_auth(request)
    parent = request.query.get("ParentId")
    search = (request.query.get("SearchTerm") or "").lower()
    items = all_items()
    if parent:
        items = [i for i in items if i.get("ParentId") == parent]
    if search:
        items = [i for i in items if search in i.get("Name", "").lower()]
    # Only items in authorized library tree (simple filter)
    return web.json_response({"Items": items, "TotalRecordCount": len(items)})


async def handle_item(request: web.Request) -> web.Response:
    _check_auth(request)
    item_id = request.match_info["item_id"]
    for i in all_items():
        if i["Id"] == item_id:
            return web.json_response(i)
    raise web.HTTPNotFound()


async def handle_playback_info(request: web.Request) -> web.Response:
    _check_auth(request)
    item_id = request.match_info["item_id"]
    item = next((i for i in all_items() if i["Id"] == item_id), None)
    if not item:
        raise web.HTTPNotFound()
    if STATE.fault == "transcode_fail" and item.get("VideoCodec") == "hevc":
        raise web.HTTPInternalServerError(text="transcode failed")

    codec = item.get("VideoCodec", "h264")
    needs_transcode = codec == "hevc"
    source: dict[str, Any] = {
        "Id": item_id,
        "Name": item.get("Name"),
        "Container": item.get("Container", "mp4"),
        "Protocol": "Http",
        "SupportsDirectPlay": not needs_transcode,
        "SupportsDirectStream": not needs_transcode,
        "SupportsTranscoding": True,
        "Bitrate": 5_000_000,
        "MediaStreams": [
            {
                "Type": "Video",
                "Codec": codec,
                "Index": 0,
                "Width": 1280,
                "Height": 720,
            }
        ],
    }
    if needs_transcode:
        source["TranscodingUrl"] = (
            f"/Videos/{item_id}/master.m3u8?MediaSourceId={item_id}&VideoCodec=h264"
        )
        source["TranscodingSubProtocol"] = "hls"
        source["TranscodingContainer"] = "ts"
    else:
        source["DirectStreamUrl"] = (
            f"/Videos/{item_id}/stream.mp4?Static=true&mediaSourceId={item_id}"
            f"&api_key={ACCESS_TOKEN}"
        )
    return web.json_response(
        {
            "MediaSources": [source],
            "PlaySessionId": f"session-{int(time.time())}",
        }
    )


async def handle_stream(request: web.Request) -> web.StreamResponse:
    _check_auth(request)
    item_id = request.match_info["item_id"]
    item = next((i for i in all_items() if i["Id"] == item_id), None)
    if not item:
        raise web.HTTPNotFound()
    # Serve generated sample media; HEVC items still serve H.264 bytes (simulating completed transcode)
    media = MEDIA_DIR / "sample.mp4"
    if not media.exists():
        raise web.HTTPNotFound(text="sample media missing; run scripts/generate-sample-media.sh")
    resp = web.FileResponse(media)
    resp.content_type = mimetypes.guess_type(str(media))[0] or "video/mp4"
    return resp


async def handle_hls_master(request: web.Request) -> web.Response:
    """Minimal HLS playlist pointing at a single TS-like progressive MP4 for mock playback."""
    _check_auth(request)
    item_id = request.match_info["item_id"]
    # Point segment URL at the same progressive file (mpv can still open; tests check URL form)
    body = (
        "#EXTM3U\n#EXT-X-VERSION:3\n#EXT-X-TARGETDURATION:10\n"
        f"#EXTINF:10.0,\n/Videos/{item_id}/stream.mp4?Static=true&mediaSourceId={item_id}\n"
        "#EXT-X-ENDLIST\n"
    )
    return web.Response(text=body, content_type="application/vnd.apple.mpegurl")


async def handle_set_fault(request: web.Request) -> web.Response:
    body = await request.json()
    STATE.fault = body.get("fault")
    if "authorized_libraries" in body:
        STATE.authorized_libraries = list(body["authorized_libraries"])
    log.info("fault set to %s", STATE.fault)
    return web.json_response({"fault": STATE.fault})


async def handle_reset(_: web.Request) -> web.Response:
    STATE.reset()
    return web.json_response({"ok": True})


@web.middleware
async def fault_middleware(request: web.Request, handler):
    if not request.path.startswith("/mock/"):
        await _maybe_fault(request)
    return await handler(request)


def create_app() -> web.Application:
    app = web.Application(middlewares=[fault_middleware])
    app.router.add_get("/System/Info/Public", handle_public_info)
    app.router.add_get("/QuickConnect/Initiate", handle_qc_initiate)
    app.router.add_get("/QuickConnect/Connect", handle_qc_connect)
    app.router.add_post("/Users/AuthenticateWithQuickConnect", handle_qc_auth)
    app.router.add_get("/Users/{user_id}", handle_user)
    app.router.add_get("/Users/{user_id}/Views", handle_views)
    app.router.add_get("/Users/{user_id}/Items/Resume", handle_resume)
    app.router.add_get("/Users/{user_id}/Items/Latest", handle_latest)
    app.router.add_get("/Users/{user_id}/Items", handle_items)
    app.router.add_get("/Users/{user_id}/Items/{item_id}", handle_item)
    app.router.add_post("/Items/{item_id}/PlaybackInfo", handle_playback_info)
    app.router.add_get("/Videos/{item_id}/stream.mp4", handle_stream)
    app.router.add_get("/Videos/{item_id}/stream.{ext}", handle_stream)
    app.router.add_get("/Videos/{item_id}/master.m3u8", handle_hls_master)
    async def handle_logout(_: web.Request) -> web.Response:
        return web.json_response({})

    app.router.add_post("/Sessions/Logout", handle_logout)
    app.router.add_post("/mock/fault", handle_set_fault)
    app.router.add_post("/mock/reset", handle_reset)
    return app


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="ABean mock Jellyfin server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8096)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    web.run_app(create_app(), host=args.host, port=args.port, print=lambda *a: None)
    # run_app blocks; message for clarity when imported
    log.info("Mock Jellyfin listening on http://%s:%s", args.host, args.port)


if __name__ == "__main__":
    main()
