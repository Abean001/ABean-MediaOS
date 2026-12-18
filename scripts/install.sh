#!/usr/bin/env bash
# Single-command installer for ABean MediaOS on Raspberry Pi OS Lite (32-bit).
# Intended for a SEPARATE SD card from LibreELEC. Does not touch other cards.
set -euo pipefail

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  cat <<EOF
ABean MediaOS installer

Usage: curl -fsSL <raw-install-url> | sudo bash
   or: sudo ./scripts/install.sh

Installs onto the currently booted Raspberry Pi OS Lite system.
Keep LibreELEC on its own SD card. To roll back: power off and reinsert LibreELEC.

Environment overrides:
  ABEAN_SERVER_URL   Default Jellyfin URL (default http://192.168.1.2:8096)
  ABEAN_USER         Runtime username (default: abean)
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

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y \
  git python3 python3-pip python3-gi python3-gi-cairo gir1.2-gtk-3.0 \
  mpv python3-mpv openbox xorg xinit x11-xserver-utils \
  fonts-noto-core alsa-utils cec-utils network-manager \
  unclutter

if ! id -u "$ABEAN_USER" >/dev/null 2>&1; then
  useradd -m -s /bin/bash "$ABEAN_USER"
fi
usermod -aG video,audio,input,render "$ABEAN_USER" || true

mkdir -p "$INSTALL_ROOT"
if [[ -d "$(dirname "$0")/../src/abean_mediaos" ]]; then
  # Local checkout install
  SRC="$(cd "$(dirname "$0")/.." && pwd)"
  rsync -a --delete --exclude .dev-xdg --exclude .git "$SRC/" "$INSTALL_ROOT/"
else
  if [[ -d "$INSTALL_ROOT/.git" ]]; then
    git -C "$INSTALL_ROOT" pull --ff-only
  else
    rm -rf "$INSTALL_ROOT"
    git clone --depth 1 "$REPO_URL" "$INSTALL_ROOT"
  fi
fi

python3 -m pip install --break-system-packages -e "$INSTALL_ROOT.[mock]" 2>/dev/null \
  || python3 -m pip install -e "$INSTALL_ROOT"

install -d -o "$ABEAN_USER" -g "$ABEAN_USER" \
  "/home/$ABEAN_USER/.config/abean-mediaos" \
  "/home/$ABEAN_USER/.local/share/abean-mediaos/logs" \
  "/home/$ABEAN_USER/.local/share/abean-mediaos/secrets" \
  "/home/$ABEAN_USER/.cache/abean-mediaos"

cat > "/home/$ABEAN_USER/.config/abean-mediaos/config.json" <<EOF
{
  "jellyfin": {
    "server_url": "${ABEAN_SERVER_URL}"
  }
}
EOF
chown -R "$ABEAN_USER:$ABEAN_USER" "/home/$ABEAN_USER/.config/abean-mediaos"
chmod 600 "/home/$ABEAN_USER/.config/abean-mediaos/config.json"
chmod 700 "/home/$ABEAN_USER/.local/share/abean-mediaos/secrets"

# Openbox autostart
install -d -o "$ABEAN_USER" -g "$ABEAN_USER" "/home/$ABEAN_USER/.config/openbox"
cat > "/home/$ABEAN_USER/.config/openbox/autostart" <<EOF
unclutter -idle 2 &
abean-mediaos &
EOF
chown "$ABEAN_USER:$ABEAN_USER" "/home/$ABEAN_USER/.config/openbox/autostart"

# .xinitrc
cat > "/home/$ABEAN_USER/.xinitrc" <<'EOF'
#!/bin/sh
exec openbox-session
EOF
chown "$ABEAN_USER:$ABEAN_USER" "/home/$ABEAN_USER/.xinitrc"
chmod +x "/home/$ABEAN_USER/.xinitrc"

# Auto-login + startx on tty1
mkdir -p /etc/systemd/system/getty@tty1.service.d
cat > /etc/systemd/system/getty@tty1.service.d/autologin.conf <<EOF
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin ${ABEAN_USER} --noclear %I \$TERM
EOF

# Bash profile startx
if ! grep -q 'startx' "/home/$ABEAN_USER/.bash_profile" 2>/dev/null; then
  cat >> "/home/$ABEAN_USER/.bash_profile" <<'EOF'
if [ -z "$DISPLAY" ] && [ "$(tty)" = "/dev/tty1" ]; then
  exec startx
fi
EOF
  chown "$ABEAN_USER:$ABEAN_USER" "/home/$ABEAN_USER/.bash_profile"
fi

# Crash recovery systemd unit
cat > /etc/systemd/system/abean-mediaos.service <<EOF
[Unit]
Description=ABean MediaOS launcher (recovery helper)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=${ABEAN_USER}
Environment=DISPLAY=:0
ExecStart=/usr/local/bin/abean-mediaos
Restart=on-failure
RestartSec=3
Nice=5

[Install]
WantedBy=multi-user.target
EOF

# Prefer autostart via startx; enable recovery unit only if DISPLAY managed externally
systemctl daemon-reload

echo
echo "ABean MediaOS installed to $INSTALL_ROOT"
echo "Jellyfin default: $ABEAN_SERVER_URL"
echo "Reboot on this SD card to launch. LibreELEC SD card is untouched."
echo "Rollback: power off, insert LibreELEC card, power on. See docs/ROLLBACK.md"
