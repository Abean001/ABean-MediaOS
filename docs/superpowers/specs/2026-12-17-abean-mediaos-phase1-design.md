# ABean MediaOS v1.0 — Phase 1 Design

**Status:** Approved for implementation (Approach A)  
**Date:** 2026-12-17 (America/New_York)

## Goal

Ship a Raspberry Pi 3B+-oriented media OS shell: fullscreen TV launcher + Jellyfin browsing/playback, simulated first in a cloud/dev environment, then installed onto a **separate SD card** so LibreELEC stays untouched.

Phase 1 is complete only after physical Pi testing confirms: responsive navigation, reliable Jellyfin playback, working remotes, and acceptable RAM usage.

## Non-goals (Phase 1)

- Final production SD image baking (deferred until Phase 1 is reliable on hardware)
- Full Settings / Browser / YouTube feature depth (stubs + navigation hooks only)
- Modifying or publicly exposing the production Jellyfin server at `192.168.1.2:8096`

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Openbox (kiosk) + ABean MediaOS launcher (Python/GTK3) │
│  ┌──────────┐ ┌────────────┐ ┌──────────┐ ┌──────────┐  │
│  │ Home     │ │ Jellyfin   │ │ Player   │ │ Screen-  │  │
│  │ shell    │ │ browser    │ │ (mpv)    │ │ saver    │  │
│  └──────────┘ └─────┬──────┘ └────┬─────┘ └──────────┘  │
│                     │             │                      │
│              JellyfinClient   MpvPlayer                  │
└─────────────────────┼─────────────┼──────────────────────┘
                      │             │
         ┌────────────▼──┐    ┌─────▼──────┐
         │ Mock or real  │    │ HW decode  │
         │ Jellyfin API  │    │ (Pi V4L2)  │
         └───────────────┘    └────────────┘
```

- **Launcher:** Python 3 + GTK3 custom-drawn widgets (not stock desktop controls)
- **Session:** Raspberry Pi OS Lite + X11 + Openbox, autostart fullscreen
- **Playback:** mpv (`python-mpv` / IPC); request server H.264 transcode for HEVC/incompatible
- **Auth:** Jellyfin Quick Connect; tokens stored mode `0600` under XDG data dir
- **Process model:** only one of {browser, player} active; browser not in Phase 1 hot path
- **Recovery:** systemd user/system unit with Restart=on-failure; structured logs

## Design language

- Near-black canvas (`#07080A`), elevated panels `#101218`
- Accent: muted gold `#C6A45A` (brand signal, not purple/cream/terracotta clusters)
- Typography: bundled **Sora** (UI) + **IBM Plex Mono** (diagnostics)
- TV focus: large hit targets (≥96px tall), visible focus ring, D-pad navigation
- Branding: “ABean MediaOS” hero-level on home; watermark on secondary screens
- Motion: 180–220ms opacity/slide transitions; subtle nav ticks (original short WAV)

## Mock Jellyfin

Local HTTP service implementing subset of Jellyfin REST used by the client:

- Quick Connect simulate + token issue
- Library discovery with permission sets
- Continue Watching / search / playback info
- Direct stream + forced transcode paths
- Fault injection: auth deny, empty libraries, 5xx, network timeout, transcode failure

## Security

- Non-root `abean` user on device
- No hard-coded passwords; configurable server URL (default `http://192.168.1.2:8096`)
- No public admin ports opened by installer
- SSH left as-is on Pi OS
- Secrets never logged

## Performance budget

- Idle launcher target: **&lt; 300 MB** RSS combined (X + Openbox + launcher)
- Artwork lazy-load + on-disk metadata/image cache
- 720p/1080p H.264 preferred; verify HW decode on Pi (`hwdec` status logged)

## Install / rollback

- Single-command installer against a fresh Pi OS Lite SD (separate from LibreELEC card)
- Rollback: power off, reinsert LibreELEC SD, boot — documented in `docs/ROLLBACK.md`

## Success criteria (Phase 1)

1. Dev simulation: home → Jellyfin → play → exit restores focus; mock fault paths covered by tests
2. Screenshots of major screens reviewed before locking visuals
3. Pi physical: responsive D-pad nav, reliable playback, remote input, RAM under budget, HW decode verified when available
