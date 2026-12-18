#!/usr/bin/env bash
# Single-command installer for ABean MediaOS on Raspberry Pi OS Lite (32-bit).
# Use a SEPARATE SD card from LibreELEC. This script only changes the booted system.
set -euo pipefail

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  cat <<EOF
ABean MediaOS installer

Usage:
  curl -fsSL https://raw.githubusercontent.com/Abean001/ABean-MediaOS/BRANCH/scripts/install.sh | sudo bash
  sudo ./scripts/install.sh

Installs onto the currently booted Raspberry Pi OS Lite system.
Keep LibreELEC on its own SD card. Rollback: power off, reinsert LibreELEC.

Environment overrides:
  ABEAN_SERVER_URL   Jellyfin URL (default http://192.168.1.2:8096)
  ABEAN_USER         Runtime username (default: abean)
  ABEAN_BRANCH       Git branch to install (default: cursor/leanback-ui-redesign-7ff3)
  ABEAN_REPO_URL     Git remote (default: https://github.com/Abean001/ABean-MediaOS.git)
EOF
  exit 0
fi

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Re-run as root: sudo $0" >&2
  exit 1
fi

ABEAN_USER="${ABEAN_USER:-abean}"
ABEAN_SERVER_URL="${ABEAN_SERVER_URL:-http://192.168.1.2:8096}"
INSTALL_ROOT="/opt/abean-mediaos"
REPO_URL="${ABEAN_REPO_URL:-https://github.com/Abean001/ABean-MediaOS.git}"
# Feature branch until Leanback UI is merged to main
ABEAN_BRANCH="${ABEAN_BRANCH:-cursor/leanback-ui-redesign-7ff3}"

export DEBIAN_FRONTEND=noninteractive

echo "==> Installing system packages…"
apt-get update -y
apt-get install -y \
  git rsync curl ca-certificates \
  python3 python3-pip python3-gi python3-gi-cairo gir1.2-gtk-3.0 \
  mpv python3-mpv \
  openbox xorg xinit x11-xserver-utils xserver-xorg-video-fbdev \
  fonts-roboto fonts-noto-core \
  alsa-utils cec-utils network-manager unclutter

if ! id -u "$ABEAN_USER" >/dev/null 2>&1; then
  useradd -m -s /bin/bash "$ABEAN_USER"
fi
usermod -aG video,audio,input,render "$ABEAN_USER" 2>/dev/null || true
# Older Pi OS may lack 'render'
usermod -aG video,audio,input "$ABEAN_USER" || true

echo "==> Installing ABean MediaOS from ${REPO_URL} @ ${ABEAN_BRANCH}…"
mkdir -p "$INSTALL_ROOT"
if [[ -d "$(dirname "$0")/../src/abean_mediaos" ]]; then
  SRC="$(cd "$(dirname "$0")/.." && pwd)"
  rsync -a --delete \
    --exclude .dev-xdg --exclude .git --exclude __pycache__ --exclude .pytest_cache \
    "$SRC/" "$INSTALL_ROOT/"
else
  if [[ -d "$INSTALL_ROOT/.git" ]]; then
    git -C "$INSTALL_ROOT" fetch --depth 1 origin "$ABEAN_BRANCH"
    git -C "$INSTALL_ROOT" checkout -B "$ABEAN_BRANCH" "FETCH_HEAD"
  else
    rm -rf "$INSTALL_ROOT"
    git clone --depth 1 --branch "$ABEAN_BRANCH" "$REPO_URL" "$INSTALL_ROOT"
  fi
fi

echo "==> Installing Python package…"
# Prefer system site (Pi OS Bookworm+)
if python3 -m pip install --help 2>/dev/null | grep -q break-system-packages; then
  python3 -m pip install --break-system-packages -e "${INSTALL_ROOT}[mock]"
else
  python3 -m pip install -e "${INSTALL_ROOT}[mock]" || python3 -m pip install -e "$INSTALL_ROOT"
fi

# Resolve launcher binary for autostart
LAUNCHER_BIN="$(command -v abean-mediaos || true)"
if [[ -z "$LAUNCHER_BIN" ]]; then
  for candidate in /usr/local/bin/abean-mediaos /home/"$ABEAN_USER"/.local/bin/abean-mediaos; do
    if [[ -x "$candidate" ]]; then
      LAUNCHER_BIN="$candidate"
      break
    fi
  done
fi
if [[ -z "$LAUNCHER_BIN" ]]; then
  LAUNCHER_BIN="/usr/bin/python3 -m abean_mediaos.main"
fi
echo "    launcher: $LAUNCHER_BIN"

install -d -o "$ABEAN_USER" -g "$ABEAN_USER" \
  "/home/$ABEAN_USER/.config/abean-mediaos" \
  "/home/$ABEAN_USER/.local/share/abean-mediaos/logs" \
  "/home/$ABEAN_USER/.local/share/abean-mediaos/secrets" \
  "/home/$ABEAN_USER/.cache/abean-mediaos"

# Preserve existing config if present
CFG="/home/$ABEAN_USER/.config/abean-mediaos/config.json"
if [[ ! -f "$CFG" ]]; then
  cat > "$CFG" <<EOF
{
  "jellyfin": {
    "server_url": "${ABEAN_SERVER_URL}"
  },
  "ui": {
    "start_fullscreen": true,
    "sounds_enabled": true
  },
  "screensaver": {
    "idle_seconds": 180,
    "timezone": "America/New_York"
  }
}
EOF
fi
chown -R "$ABEAN_USER:$ABEAN_USER" "/home/$ABEAN_USER/.config/abean-mediaos" \
  "/home/$ABEAN_USER/.local/share/abean-mediaos" \
  "/home/$ABEAN_USER/.cache/abean-mediaos"
chmod 600 "$CFG"
chmod 700 "/home/$ABEAN_USER/.local/share/abean-mediaos/secrets"

# Openbox autostart
install -d -o "$ABEAN_USER" -g "$ABEAN_USER" "/home/$ABEAN_USER/.config/openbox"
cat > "/home/$ABEAN_USER/.config/openbox/autostart" <<EOF
# ABean MediaOS kiosk session
xset s off -dpms || true
unclutter -idle 2 &
export PYTHONPATH=${INSTALL_ROOT}/src:${INSTALL_ROOT}
export FONTCONFIG_FILE=
cd ${INSTALL_ROOT}
${LAUNCHER_BIN} || python3 -m abean_mediaos.main
EOF
chown "$ABEAN_USER:$ABEAN_USER" "/home/$ABEAN_USER/.config/openbox/autostart"

cat > "/home/$ABEAN_USER/.xinitrc" <<'EOF'
#!/bin/sh
exec openbox-session
EOF
chown "$ABEAN_USER:$ABEAN_USER" "/home/$ABEAN_USER/.xinitrc"
chmod +x "/home/$ABEAN_USER/.xinitrc"

# Auto-login on tty1
mkdir -p /etc/systemd/system/getty@tty1.service.d
cat > /etc/systemd/system/getty@tty1.service.d/autologin.conf <<EOF
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin ${ABEAN_USER} --noclear %I \$TERM
EOF

# startx on tty1 login
PROFILE="/home/$ABEAN_USER/.bash_profile"
if [[ ! -f "$PROFILE" ]] || ! grep -q 'startx' "$PROFILE" 2>/dev/null; then
  cat >> "$PROFILE" <<'EOF'
if [ -z "$DISPLAY" ] && [ "$(tty)" = "/dev/tty1" ]; then
  exec startx
fi
EOF
fi
chown "$ABEAN_USER:$ABEAN_USER" "$PROFILE"

# Optional recovery unit (not enabled by default — startx owns the session)
cat > /etc/systemd/system/abean-mediaos.service <<EOF
[Unit]
Description=ABean MediaOS launcher (manual recovery)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=${ABEAN_USER}
Environment=DISPLAY=:0
Environment=PYTHONPATH=${INSTALL_ROOT}/src:${INSTALL_ROOT}
WorkingDirectory=${INSTALL_ROOT}
ExecStart=${LAUNCHER_BIN}
Restart=on-failure
RestartSec=3
Nice=5

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload

# Light GPU / memory tweaks for Pi 3B+ (safe defaults; ignore failures)
if [[ -f /boot/config.txt ]]; then
  BOOTCFG=/boot/config.txt
elif [[ -f /boot/firmware/config.txt ]]; then
  BOOTCFG=/boot/firmware/config.txt
else
  BOOTCFG=""
fi
if [[ -n "$BOOTCFG" ]]; then
  if ! grep -q 'gpu_mem=' "$BOOTCFG"; then
    echo "gpu_mem=128" >> "$BOOTCFG"
    echo "    set gpu_mem=128 in $BOOTCFG"
  fi
fi

echo
echo "============================================"
echo " ABean MediaOS installed"
echo "============================================"
echo " Path:     $INSTALL_ROOT"
echo " Branch:   $ABEAN_BRANCH"
echo " User:     $ABEAN_USER (autologin + startx)"
echo " Jellyfin: $ABEAN_SERVER_URL"
echo
echo " Next: sudo reboot"
echo " LibreELEC card was not modified."
echo " Rollback: power off → insert LibreELEC SD → power on"
echo " Docs: $INSTALL_ROOT/docs/INSTALL.md  $INSTALL_ROOT/docs/ROLLBACK.md"
echo "============================================"
