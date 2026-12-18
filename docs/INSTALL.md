# Installing ABean MediaOS v1.0

## Important: preserve LibreELEC

ABean MediaOS is installed on a **separate microSD card**. Your LibreELEC card is never modified.

| Card | Role |
|------|------|
| LibreELEC SD | Untouched production media center |
| Fresh Pi OS Lite SD | ABean MediaOS |

**Rollback:** power off the Pi, remove the MediaOS card, insert LibreELEC, power on. See [ROLLBACK.md](ROLLBACK.md).

## Requirements

- Raspberry Pi 3B+ (1 GB RAM)
- Fresh **Raspberry Pi OS Lite (32-bit)** flashed to a spare SD card
- Network reachability to your Jellyfin server (`http://192.168.1.2:8096` by default)
- HDMI display; remote / CEC / keyboard / mouse as available

## Single-command install

On the Pi (booted into the fresh Lite card), as a user with sudo:

```bash
curl -fsSL https://raw.githubusercontent.com/Abean001/ABean-MediaOS/main/scripts/install.sh | sudo bash
```

Or from a local clone:

```bash
sudo ./scripts/install.sh
```

Optional environment variables:

```bash
sudo ABEAN_SERVER_URL=http://192.168.1.2:8096 ABEAN_USER=abean ./scripts/install.sh
```

Reboot. The launcher starts fullscreen under Openbox.

## After install

1. Open **Jellyfin** and complete Quick Connect on your phone/TV against your LAN server.
2. Confirm playback of an H.264 title.
3. For HEVC titles, confirm the server offers H.264 transcoding (Pi requests this via device profile).
4. Check logs: `~/.local/share/abean-mediaos/logs/mediaos.log`
5. Confirm idle RSS stays near the 300 MB budget (diagnostics also log RSS).

## SSH recovery

The installer does **not** disable SSH. If the UI fails, SSH in and inspect logs or run:

```bash
abean-mediaos --windowed
```

## Not included yet

A fully baked downloadable `.img` is deferred until Phase 1 passes physical Pi validation (navigation, playback, remotes, RAM, HW decode).
