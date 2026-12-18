# ABean MediaOS v1.0

Lightweight TV media operating environment for **Raspberry Pi 3B+** (1 GB RAM): fullscreen launcher, Jellyfin client, mpv playback — no traditional desktop, no Electron.

**Status:** Phase 1 in active development (launcher + Jellyfin + mock server). Final SD image waits until physical Pi validation passes.

## Features (Phase 1)

- Near-black TV UI with ABean MediaOS branding and D-pad focus
- Jellyfin Quick Connect, libraries, continue watching, search
- mpv playback with HW-decode logging; HEVC → request server H.264 transcode
- Mock Jellyfin for isolated development (auth, libraries, streams, faults)
- Screensaver (Eastern Time, DST-aware), crash logging, &lt;300 MB idle RAM target
- Single-command installer for a **separate** Pi OS Lite SD card (LibreELEC untouched)

## Quick start (development)

```bash
./scripts/run-dev.sh
```

Tests:

```bash
python3 -m pip install -e ".[mock,dev]"
bash scripts/generate-sample-media.sh
pytest -q
```

## Install on Pi

See [docs/INSTALL.md](docs/INSTALL.md). Rollback: [docs/ROLLBACK.md](docs/ROLLBACK.md).

Default Jellyfin URL: `http://192.168.1.2:8096` (configurable; never hard-coded passwords).

## Design

See [docs/superpowers/specs/2026-12-17-abean-mediaos-phase1-design.md](docs/superpowers/specs/2026-12-17-abean-mediaos-phase1-design.md).

## Icons

UI icons are from [Flaticon](https://www.flaticon.com) (see `assets/icons/ATTRIBUTION.md`). Dark mode only.

## License

MIT
