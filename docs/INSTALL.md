# Installing ABean MediaOS v1.0

## Preserve LibreELEC

Install on a **separate microSD card**. Your LibreELEC card is never modified.

| Card | Role |
|------|------|
| LibreELEC SD | Leave it alone — production media center |
| Fresh Pi OS Lite SD | ABean MediaOS |

**Rollback:** power off → remove MediaOS card → insert LibreELEC → power on. See [ROLLBACK.md](ROLLBACK.md).

## What you need

- Raspberry Pi 3B+ (1 GB RAM)
- Spare microSD (8 GB+)
- Computer to flash the image
- Network that can reach Jellyfin at `http://192.168.1.2:8096` (or your URL)
- HDMI display; remote / keyboard as available

## Step 1 — Flash Raspberry Pi OS Lite (32-bit)

1. Download **Raspberry Pi Imager**: https://www.raspberrypi.com/software/
2. Choose **Raspberry Pi OS (other)** → **Raspberry Pi OS Lite (32-bit)**
3. Write it to the **spare** SD card (not your LibreELEC card)
4. In Imager settings (gear icon), enable:
   - SSH
   - Wi‑Fi (or use Ethernet)
   - Set a username/password you know (e.g. `pi`)
5. Eject, insert into the Pi, power on

## Step 2 — Single-command install

SSH into the Pi (or use a keyboard on the console):

```bash
curl -fsSL https://raw.githubusercontent.com/Abean001/ABean-MediaOS/cursor/leanback-ui-redesign-7ff3/scripts/install.sh | sudo bash
```

Optional overrides:

```bash
curl -fsSL https://raw.githubusercontent.com/Abean001/ABean-MediaOS/cursor/leanback-ui-redesign-7ff3/scripts/install.sh \
  | sudo ABEAN_SERVER_URL=http://192.168.1.2:8096 bash
```

## Step 3 — Reboot

```bash
sudo reboot
```

The `abean` user auto-logs in on tty1 and starts the fullscreen launcher.

## After install

1. Open **Jellyfin** → complete Quick Connect on your phone against the LAN server  
2. Play an H.264 title; try an HEVC title (should request server H.264 transcode)  
3. Logs: `/home/abean/.local/share/abean-mediaos/logs/mediaos.log`  
4. SSH still works for recovery

### Manual launch (if UI fails)

```bash
sudo -u abean -H bash -lc 'export DISPLAY=:0; abean-mediaos --windowed'
```

## Verify script

```bash
sudo /opt/abean-mediaos/scripts/verify-install.sh
```
