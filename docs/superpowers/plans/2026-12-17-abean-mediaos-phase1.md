# ABean MediaOS Phase 1 Implementation Plan

> **For agentic workers:** Implement task-by-task. Steps use checkbox syntax.

**Goal:** Launcher + Jellyfin browse/playback with mock server, crash recovery, and Pi install script.

**Architecture:** Python/GTK3 kiosk app + mpv + mock/real Jellyfin client.

**Tech Stack:** Python 3.11+, GTK3, Openbox, mpv, aiohttp (mock), pytest, sox (sounds)

## Global Constraints

- Idle RAM &lt; 300 MB; no Electron; TV remote focus; Approach A only
- Do not expose production Jellyfin; mock for CI/dev
- Separate SD card from LibreELEC
- Tokens 0600; non-root runtime

---

### Task 1: Project scaffold + config

- [ ] Package layout, pyproject/setup, default config, theme tokens
- [ ] `scripts/run-dev.sh` under Xvfb

### Task 2: Mock Jellyfin

- [ ] Quick Connect, libraries, items, playback info, streams
- [ ] Fault injection flags
- [ ] pytest coverage

### Task 3: TV UI shell

- [ ] Custom focus widgets, home screen, branding, sounds
- [ ] Screensaver stub (3 min / manual)
- [ ] Screenshots via Xvfb

### Task 4: Jellyfin client + player

- [ ] API client, cache, mpv player, HEVC→transcode request
- [ ] Focus restore after playback

### Task 5: Recovery + installer + docs

- [ ] Logging, watchdog, install.sh, INSTALL/ROLLBACK/TESTING docs
