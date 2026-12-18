"""Jellyfin REST client (mock-compatible + real server)."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

import requests

from abean_mediaos import __version__
from abean_mediaos.config import load_secrets, save_secrets

log = logging.getLogger(__name__)


@dataclass
class QuickConnectState:
    secret: str
    code: str
    authenticated: bool = False


class JellyfinError(Exception):
    pass


class JellyfinClient:
    def __init__(
        self,
        server_url: str,
        device_name: str = "ABean MediaOS",
        session: requests.Session | None = None,
        timeout: float = 10.0,
    ) -> None:
        self.server_url = server_url.rstrip("/") + "/"
        self.device_name = device_name
        self.device_id = self._device_id()
        self.timeout = timeout
        self.session = session or requests.Session()
        self.access_token: str | None = None
        self.user_id: str | None = None
        secrets = load_secrets()
        if secrets.get("server_url") == self.server_url.rstrip("/"):
            self.access_token = secrets.get("access_token")
            self.user_id = secrets.get("user_id")

    def _device_id(self) -> str:
        secrets = load_secrets()
        if secrets.get("device_id"):
            return str(secrets["device_id"])
        did = uuid.uuid4().hex
        secrets["device_id"] = did
        save_secrets(secrets)
        return did

    def _headers(self) -> dict[str, str]:
        auth = (
            f'MediaBrowser Client="ABean MediaOS", Device="{self.device_name}", '
            f'DeviceId="{self.device_id}", Version="{__version__}"'
        )
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Emby-Authorization": auth,
        }
        if self.access_token:
            headers["X-Emby-Token"] = self.access_token
        return headers

    def _url(self, path: str) -> str:
        return urljoin(self.server_url, path.lstrip("/"))

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("headers", self._headers())
        try:
            resp = self.session.request(method, self._url(path), **kwargs)
        except requests.RequestException as exc:
            raise JellyfinError(f"Network error: {exc}") from exc
        if resp.status_code >= 400:
            raise JellyfinError(f"HTTP {resp.status_code}: {resp.text[:200]}")
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    def ping(self) -> dict[str, Any]:
        return self._request("GET", "/System/Info/Public")

    def start_quick_connect(self) -> QuickConnectState:
        data = self._request("GET", "/QuickConnect/Initiate")
        return QuickConnectState(secret=data["Secret"], code=data["Code"])

    def poll_quick_connect(self, secret: str) -> QuickConnectState:
        data = self._request("GET", f"/QuickConnect/Connect?secret={secret}")
        state = QuickConnectState(
            secret=secret,
            code=data.get("Code", ""),
            authenticated=bool(data.get("Authenticated")),
        )
        return state

    def authenticate_quick_connect(self, secret: str) -> dict[str, Any]:
        data = self._request(
            "POST",
            "/Users/AuthenticateWithQuickConnect",
            json={"Secret": secret},
        )
        self.access_token = data["AccessToken"]
        self.user_id = data["User"]["Id"]
        secrets = load_secrets()
        secrets.update(
            {
                "server_url": self.server_url.rstrip("/"),
                "access_token": self.access_token,
                "user_id": self.user_id,
                "user_name": data["User"].get("Name"),
            }
        )
        save_secrets(secrets)
        return data

    def is_authenticated(self) -> bool:
        if not self.access_token or not self.user_id:
            return False
        try:
            self._request("GET", f"/Users/{self.user_id}")
            return True
        except JellyfinError:
            return False

    def logout(self) -> None:
        try:
            if self.access_token:
                self._request("POST", "/Sessions/Logout")
        except JellyfinError:
            pass
        self.access_token = None
        self.user_id = None
        secrets = load_secrets()
        for k in ("access_token", "user_id", "user_name"):
            secrets.pop(k, None)
        save_secrets(secrets)

    def libraries(self) -> list[dict[str, Any]]:
        data = self._request("GET", f"/Users/{self.user_id}/Views")
        return list(data.get("Items", []))

    def resume_items(self, limit: int = 20) -> list[dict[str, Any]]:
        data = self._request(
            "GET",
            f"/Users/{self.user_id}/Items/Resume",
            params={"Limit": limit, "MediaTypes": "Video"},
        )
        return list(data.get("Items", []))

    def latest(self, parent_id: str, limit: int = 24) -> list[dict[str, Any]]:
        data = self._request(
            "GET",
            f"/Users/{self.user_id}/Items/Latest",
            params={"ParentId": parent_id, "Limit": limit},
        )
        if isinstance(data, list):
            return data
        return list(data.get("Items", []))

    def items(
        self,
        parent_id: str | None = None,
        search: str | None = None,
        limit: int = 50,
        recursive: bool = True,
        include_types: str = "Movie,Series,Audio,Video",
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "Limit": limit,
            "Recursive": str(recursive).lower(),
            "IncludeItemTypes": include_types,
            "Fields": "Overview,MediaSources,Path",
            "SortBy": "SortName",
            "SortOrder": "Ascending",
        }
        if parent_id:
            params["ParentId"] = parent_id
        if search:
            params["SearchTerm"] = search
        data = self._request("GET", f"/Users/{self.user_id}/Items", params=params)
        return list(data.get("Items", []))

    def item(self, item_id: str) -> dict[str, Any]:
        return self._request("GET", f"/Users/{self.user_id}/Items/{item_id}")

    def playback_info(
        self,
        item_id: str,
        max_bitrate: int = 20_000_000,
        force_transcode_hevc: bool = True,
    ) -> dict[str, Any]:
        profile = self._device_profile(force_transcode_hevc)
        body = {
            "DeviceProfile": profile,
            "MaxStreamingBitrate": max_bitrate,
            "AutoOpenLiveStream": True,
        }
        return self._request(
            "POST",
            f"/Items/{item_id}/PlaybackInfo",
            params={"UserId": self.user_id},
            json=body,
        )

    def stream_url_from_playback(self, playback: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        sources = playback.get("MediaSources") or []
        if not sources:
            raise JellyfinError("No media sources")
        source = sources[0]
        if source.get("TranscodingUrl"):
            url = urljoin(self.server_url, source["TranscodingUrl"].lstrip("/"))
            return url, source
        # Direct stream
        item_id = source.get("Id") or playback.get("MediaSources", [{}])[0].get("Id")
        # Prefer container stream path when present
        if source.get("DirectStreamUrl"):
            url = urljoin(self.server_url, source["DirectStreamUrl"].lstrip("/"))
            return url, source
        # Fallback Videos endpoint
        media_id = source.get("Id")
        container = (source.get("Container") or "mp4").split(",")[0]
        url = self._url(
            f"/Videos/{media_id}/stream.{container}?Static=true&mediaSourceId={media_id}"
            f"&api_key={self.access_token}"
        )
        return url, source

    def artwork_url(self, item_id: str, image_type: str = "Primary", max_width: int = 400) -> str:
        return self._url(
            f"/Items/{item_id}/Images/{image_type}?maxWidth={max_width}&quality=80"
        )

    @staticmethod
    def _device_profile(force_transcode_hevc: bool) -> dict[str, Any]:
        """Pi-friendly profile: prefer H.264 direct; transcode HEVC/AV1."""
        direct_video = ["h264"]
        if not force_transcode_hevc:
            direct_video.append("hevc")
        return {
            "Name": "ABean MediaOS Pi",
            "MaxStreamingBitrate": 20_000_000,
            "MaxStaticBitrate": 20_000_000,
            "DirectPlayProfiles": [
                {
                    "Container": "mp4,mkv,avi,mov,ts",
                    "Type": "Video",
                    "VideoCodec": ",".join(direct_video),
                    "AudioCodec": "aac,mp3,ac3,eac3,opus,flac",
                },
                {
                    "Container": "mp3,flac,aac",
                    "Type": "Audio",
                },
            ],
            "TranscodingProfiles": [
                {
                    "Container": "ts",
                    "Type": "Video",
                    "VideoCodec": "h264",
                    "AudioCodec": "aac",
                    "Protocol": "hls",
                    "Context": "Streaming",
                }
            ],
            "CodecProfiles": [
                {
                    "Type": "Video",
                    "Codec": "h264",
                    "Conditions": [
                        {
                            "Condition": "LessThanEqual",
                            "Property": "VideoBitDepth",
                            "Value": "8",
                        }
                    ],
                }
            ],
            "SubtitleProfiles": [
                {"Format": "srt", "Method": "External"},
                {"Format": "vtt", "Method": "External"},
            ],
        }
