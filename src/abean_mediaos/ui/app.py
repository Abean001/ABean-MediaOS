"""Main application window and navigation controller."""

from __future__ import annotations

import logging
import time
from typing import Any

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

from abean_mediaos import theme
from abean_mediaos.audio.sounds import SoundEngine
from abean_mediaos.config import load_config
from abean_mediaos.jellyfin import JellyfinClient, JellyfinError
from abean_mediaos.player import MpvPlayer
from abean_mediaos.system.memory import snapshot
from abean_mediaos.ui.canvas import Vignette
from abean_mediaos.ui.home import HomeScreen
from abean_mediaos.ui.jellyfin_view import JellyfinView
from abean_mediaos.ui.placeholders import PlaceholderScreen
from abean_mediaos.ui.screensaver import Screensaver

log = logging.getLogger(__name__)


class MediaOSApp(Gtk.Application):
    def __init__(self, server_url: str | None = None, fullscreen: bool = True) -> None:
        super().__init__(application_id="cc.abean.mediaos")
        self.cfg = load_config()
        if server_url:
            self.cfg["jellyfin"]["server_url"] = server_url
        self.fullscreen_wanted = fullscreen and self.cfg["ui"].get("start_fullscreen", True)
        self.sounds = SoundEngine(enabled=bool(self.cfg["ui"].get("sounds_enabled", True)))
        self.client = JellyfinClient(self.cfg["jellyfin"]["server_url"])
        self.player = MpvPlayer()
        self.player.on_end = lambda: GLib.idle_add(self._on_playback_ended)
        self.window: Gtk.ApplicationWindow | None = None
        self.stack: Gtk.Stack | None = None
        self.home: HomeScreen | None = None
        self.jellyfin: JellyfinView | None = None
        self.screensaver: Screensaver | None = None
        self._idle_sec = int(self.cfg["screensaver"].get("idle_seconds", 180))
        self._last_input = time.monotonic()
        self._focus_return_action = "jellyfin"
        self._playing_item: dict[str, Any] | None = None
        self._overlay: Gtk.InfoBar | None = None

    def do_activate(self) -> None:  # noqa: N802
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="ABean MediaOS")
        self.window.set_default_size(1280, 720)
        self.window.get_style_context().add_class("abean-root")

        css = Gtk.CssProvider()
        css.load_from_data(theme.CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            css,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(int(self.cfg["ui"].get("transition_ms", theme.TRANSITION_MS)))

        self.home = HomeScreen(self._on_home_action)
        self.jellyfin = JellyfinView(
            self.client,
            on_play=self._play_item,
            on_back=lambda: self._show("home", focus_home=True),
            on_status=lambda s: log.info("jellyfin: %s", s),
        )
        self.screensaver = Screensaver(
            timezone=self.cfg["screensaver"].get("timezone", "America/New_York"),
            on_exit=self._exit_screensaver,
        )
        browser = PlaceholderScreen(
            "Web Browser",
            "Fullscreen browser launches on demand and closes on exit to conserve RAM. "
            "ABean NOC shortcut and bookmarks will live here.",
            on_back=lambda: self._show("home", focus_action="browser"),
        )
        youtube = PlaceholderScreen(
            "YouTube",
            "Opens YouTube TV in the browser when active. Your YouTube library is also "
            "available through Jellyfin → YouTube Library.",
            on_back=lambda: self._show("home", focus_action="youtube"),
        )
        settings = PlaceholderScreen(
            "Settings",
            "Wi-Fi/Ethernet, display & sound, Jellyfin account, remote pairing, "
            "screensaver, system info, updates, shutdown/reboot — Phase 2.",
            on_back=lambda: self._show("home", focus_action="settings"),
        )

        self.stack.add_named(self.home, "home")
        self.stack.add_named(self.jellyfin, "jellyfin")
        self.stack.add_named(browser, "browser")
        self.stack.add_named(youtube, "youtube")
        self.stack.add_named(settings, "settings")
        self.stack.add_named(self.screensaver, "screensaver")

        overlay = Gtk.Overlay()
        overlay.add(Vignette())
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content.pack_start(self.stack, True, True, 0)
        overlay.add_overlay(content)
        self.window.add(overlay)

        self.window.connect("key-press-event", self._on_global_key)
        self.window.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK)
        self.window.connect("motion-notify-event", self._bump_idle)
        self.window.connect("button-press-event", self._bump_idle)

        self.window.show_all()
        if self.fullscreen_wanted:
            self.window.fullscreen()

        self._show("home", focus_home=True)
        mem = snapshot()
        log.info("Launcher RSS %.1f MB (idle budget 300 MB, under=%s)", mem.rss_mb, mem.under_idle_budget)
        GLib.timeout_add_seconds(15, self._idle_check)

    def _bump_idle(self, *_args):
        self._last_input = time.monotonic()
        return False

    def _idle_check(self) -> bool:
        if self.stack and self.stack.get_visible_child_name() == "screensaver":
            return True
        if self.player.is_active():
            self._last_input = time.monotonic()
            return True
        if time.monotonic() - self._last_input >= self._idle_sec:
            self._enter_screensaver()
        return True

    def _on_global_key(self, _w, event: Gdk.EventKey):
        self._last_input = time.monotonic()
        name = self.stack.get_visible_child_name() if self.stack else ""
        # Sound on arrow/OK
        if event.keyval in (
            Gdk.KEY_Left,
            Gdk.KEY_Right,
            Gdk.KEY_Up,
            Gdk.KEY_Down,
            Gdk.KEY_KP_Left,
            Gdk.KEY_KP_Right,
            Gdk.KEY_KP_Up,
            Gdk.KEY_KP_Down,
        ):
            self.sounds.play("move")
        elif event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_space):
            self.sounds.play("select")
        elif event.keyval in (Gdk.KEY_Escape, Gdk.KEY_Back, Gdk.KEY_BackSpace):
            self.sounds.play("back")
            if name == "home":
                return False
            if name == "screensaver":
                self._exit_screensaver()
                return True
            if name == "jellyfin":
                return False  # handled by view
            self._show("home", focus_home=True)
            return True
        return False

    def _on_home_action(self, action: str) -> None:
        self.sounds.play("select")
        self._focus_return_action = action
        if action == "jellyfin":
            self._show("jellyfin")
            assert self.jellyfin
            self.jellyfin.refresh()
        elif action == "screensaver":
            self._enter_screensaver()
        elif action in {"browser", "youtube", "settings"}:
            self._show(action)
            child = self.stack.get_child_by_name(action)
            if hasattr(child, "focus_default"):
                child.focus_default()
        else:
            log.warning("Unknown action %s", action)

    def _show(self, name: str, focus_home: bool = False, focus_action: str | None = None) -> None:
        assert self.stack
        if name != "screensaver" and self.screensaver:
            self.screensaver.stop()
        self.stack.set_visible_child_name(name)
        if name == "home" and self.home:
            if focus_action:
                self.home.focus_action(focus_action)
            elif focus_home:
                self.home.focus_default()
            else:
                self.home.focus_action(self._focus_return_action)

    def _enter_screensaver(self) -> None:
        assert self.screensaver and self.stack
        self.stack.set_visible_child_name("screensaver")
        self.screensaver.start()

    def _exit_screensaver(self) -> None:
        self._last_input = time.monotonic()
        self._show("home", focus_home=True)

    def _play_item(self, item: dict[str, Any]) -> None:
        assert self.jellyfin
        self.jellyfin.remember_focus_from_item(item)
        self._playing_item = item
        try:
            info = self.client.playback_info(
                item["Id"],
                max_bitrate=int(self.cfg["jellyfin"].get("max_stream_bitrate", 20_000_000)),
                force_transcode_hevc=bool(self.cfg["jellyfin"].get("prefer_transcode_hevc", True)),
            )
            url, source = self.client.stream_url_from_playback(info)
            log.info(
                "Play %s direct=%s transcode=%s codec=%s",
                item.get("Name"),
                source.get("SupportsDirectPlay"),
                bool(source.get("TranscodingUrl")),
                (source.get("MediaStreams") or [{}])[0].get("Codec"),
            )
            headers = {}
            if self.client.access_token:
                headers["X-Emby-Token"] = self.client.access_token
            self.player.play(url, title=item.get("Name"), headers=headers or None)
            hw = self.player.poll_hwdec()
            log.info("Playback started hwdec=%s", hw)
        except (JellyfinError, RuntimeError) as exc:
            log.error("Playback failed: %s", exc)
            self._toast(f"Playback failed: {exc}")
            self._on_playback_ended()

    def _on_playback_ended(self) -> bool:
        self.player.stop()
        self._playing_item = None
        self._show("jellyfin")
        if self.jellyfin:
            self.jellyfin.restore_focus()
        mem = snapshot()
        log.info("After playback RSS %.1f MB", mem.rss_mb)
        return False

    def _toast(self, message: str) -> None:
        if not self.window:
            return
        bar = Gtk.InfoBar()
        bar.set_message_type(Gtk.MessageType.WARNING)
        bar.get_content_area().add(Gtk.Label(label=message))
        bar.set_valign(Gtk.Align.START)
        bar.show_all()
        child = self.window.get_child()
        if isinstance(child, Gtk.Overlay):
            child.add_overlay(bar)

            def _remove() -> bool:
                if bar.get_parent():
                    child.remove(bar)
                return False

            GLib.timeout_add_seconds(4, _remove)
        log.warning("UI toast: %s", message)
