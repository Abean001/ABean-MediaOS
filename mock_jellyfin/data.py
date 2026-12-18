"""Sample catalog and mutable mock state."""

from __future__ import annotations

import copy
import time
import uuid
from dataclasses import dataclass, field
from typing import Any


def _id() -> str:
    return uuid.uuid4().hex


USER_ID = "user-abean-001"
USER_NAME = "ABean"
ACCESS_TOKEN = "mock-token-abean-mediaos"


LIBRARIES = [
    {
        "Id": "lib-movies",
        "Name": "Movies",
        "CollectionType": "movies",
        "Type": "CollectionFolder",
    },
    {
        "Id": "lib-tv",
        "Name": "TV Shows",
        "CollectionType": "tvshows",
        "Type": "CollectionFolder",
    },
    {
        "Id": "lib-music",
        "Name": "Music",
        "CollectionType": "music",
        "Type": "CollectionFolder",
    },
    {
        "Id": "lib-camera",
        "Name": "Camera Recordings",
        "CollectionType": "homevideos",
        "Type": "CollectionFolder",
    },
    {
        "Id": "lib-custom",
        "Name": "YouTube Library",
        "CollectionType": "boxsets",
        "Type": "CollectionFolder",
    },
]


ITEMS: list[dict[str, Any]] = [
    {
        "Id": "movie-big-buck",
        "Name": "Big Buck Bunny",
        "Type": "Movie",
        "ParentId": "lib-movies",
        "ProductionYear": 2008,
        "Overview": "Sample H.264 movie for direct play.",
        "RunTimeTicks": 596_000_000_0,
        "MediaType": "Video",
        "Container": "mp4",
        "VideoCodec": "h264",
        "Path": "media/big_buck_bunny.mp4",
        "UserData": {"PlaybackPositionTicks": 0, "Played": False},
    },
    {
        "Id": "movie-hevc-sample",
        "Name": "HEVC Demo (needs transcode)",
        "Type": "Movie",
        "ParentId": "lib-movies",
        "ProductionYear": 2024,
        "Overview": "Marked as HEVC to exercise server-side H.264 transcode.",
        "RunTimeTicks": 120_000_000_0,
        "MediaType": "Video",
        "Container": "mkv",
        "VideoCodec": "hevc",
        "Path": "media/hevc_demo.mkv",
        "UserData": {"PlaybackPositionTicks": 0, "Played": False},
    },
    {
        "Id": "series-nature",
        "Name": "Nature Notes",
        "Type": "Series",
        "ParentId": "lib-tv",
        "Overview": "Sample series.",
        "MediaType": "Video",
    },
    {
        "Id": "ep-nature-1",
        "Name": "Dawn Chorus",
        "Type": "Episode",
        "ParentId": "series-nature",
        "SeriesId": "series-nature",
        "IndexNumber": 1,
        "ParentIndexNumber": 1,
        "Overview": "Episode one.",
        "RunTimeTicks": 600_000_000_0,
        "MediaType": "Video",
        "Container": "mp4",
        "VideoCodec": "h264",
        "Path": "media/big_buck_bunny.mp4",
        "UserData": {
            "PlaybackPositionTicks": 90_000_000_0,
            "Played": False,
            "PlayedPercentage": 15,
        },
    },
    {
        "Id": "music-track-1",
        "Name": "Soft Focus",
        "Type": "Audio",
        "ParentId": "lib-music",
        "Artists": ["ABean Sessions"],
        "MediaType": "Audio",
        "Container": "mp3",
        "Path": "media/soft_focus.mp3",
    },
    {
        "Id": "cam-front-1",
        "Name": "Front Porch — Clip 1",
        "Type": "Video",
        "ParentId": "lib-camera",
        "Overview": "Camera recording sample.",
        "MediaType": "Video",
        "Container": "mp4",
        "VideoCodec": "h264",
        "Path": "media/big_buck_bunny.mp4",
        "UserData": {"PlaybackPositionTicks": 0, "Played": False},
    },
    {
        "Id": "yt-fav-1",
        "Name": "Saved YouTube Mix",
        "Type": "Video",
        "ParentId": "lib-custom",
        "Overview": "YouTube library via Jellyfin.",
        "MediaType": "Video",
        "Container": "mp4",
        "VideoCodec": "h264",
        "Path": "media/big_buck_bunny.mp4",
        "UserData": {"PlaybackPositionTicks": 0, "Played": False},
    },
]


@dataclass
class MockState:
    fault: str | None = None  # none|auth_deny|empty_libraries|server_error|timeout|transcode_fail|network_outage
    quick_secrets: dict[str, dict[str, Any]] = field(default_factory=dict)
    authenticated: bool = False
    authorized_libraries: list[str] = field(
        default_factory=lambda: [x["Id"] for x in LIBRARIES]
    )

    def reset(self) -> None:
        self.fault = None
        self.quick_secrets.clear()
        self.authenticated = False
        self.authorized_libraries = [x["Id"] for x in LIBRARIES]


STATE = MockState()


def public_info() -> dict[str, Any]:
    return {
        "LocalAddress": "http://127.0.0.1:8096",
        "ServerName": "ABean Mock Jellyfin",
        "Version": "10.9.0",
        "ProductName": "Jellyfin Server",
        "Id": "mock-server-001",
    }


def initiate_quick_connect() -> dict[str, Any]:
    secret = _id()
    code = f"{int(time.time()) % 10000:04d}"
    STATE.quick_secrets[secret] = {
        "Code": code,
        "Authenticated": False,
        "Created": time.time(),
    }
    # Auto-approve after first poll in mock (simulates phone approval)
    return {"Secret": secret, "Code": code}


def connect_quick(secret: str) -> dict[str, Any]:
    entry = STATE.quick_secrets.get(secret)
    if not entry:
        return {"Authenticated": False, "Code": ""}
    # Auto authenticate for developer convenience
    entry["Authenticated"] = True
    return {"Authenticated": True, "Code": entry["Code"], "Secret": secret}


def auth_quick(secret: str) -> dict[str, Any]:
    entry = STATE.quick_secrets.get(secret)
    if not entry or not entry.get("Authenticated"):
        raise PermissionError("Quick Connect not approved")
    STATE.authenticated = True
    return {
        "AccessToken": ACCESS_TOKEN,
        "User": {"Id": USER_ID, "Name": USER_NAME},
        "SessionInfo": {"DeviceName": "ABean MediaOS"},
    }


def views() -> dict[str, Any]:
    libs = [copy.deepcopy(x) for x in LIBRARIES if x["Id"] in STATE.authorized_libraries]
    if STATE.fault == "empty_libraries":
        libs = []
    return {"Items": libs, "TotalRecordCount": len(libs)}


def all_items() -> list[dict[str, Any]]:
    return [copy.deepcopy(i) for i in ITEMS]


def resume_items() -> dict[str, Any]:
    items = [
        copy.deepcopy(i)
        for i in ITEMS
        if (i.get("UserData") or {}).get("PlaybackPositionTicks", 0) > 0
    ]
    return {"Items": items, "TotalRecordCount": len(items)}
