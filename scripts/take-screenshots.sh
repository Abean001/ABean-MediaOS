#!/usr/bin/env bash
# Capture major UI screens via Xvfb + automated key navigation.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/screenshots"
mkdir -p "$OUT"
cd "$ROOT"
export PYTHONPATH="$ROOT/src:$ROOT"
export XDG_CONFIG_HOME="$ROOT/.dev-xdg/config"
export XDG_DATA_HOME="$ROOT/.dev-xdg/data"
export XDG_CACHE_HOME="$ROOT/.dev-xdg/cache"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME"
rm -f "$XDG_DATA_HOME/abean-mediaos/secrets/jellyfin.json"

bash "$ROOT/scripts/generate-sample-media.sh"
python3 -m pip install -e ".[mock,dev]" -q

python3 -m mock_jellyfin.server --host 127.0.0.1 --port 8096 &
MOCK_PID=$!
cleanup() {
  kill "$APP_PID" 2>/dev/null || true
  kill "$MOCK_PID" 2>/dev/null || true
  if [[ -n "${XVFB_PID:-}" ]]; then kill "$XVFB_PID" 2>/dev/null || true; fi
}
trap cleanup EXIT

for i in $(seq 1 20); do
  curl -sf http://127.0.0.1:8096/System/Info/Public >/dev/null && break
  sleep 0.2
done

export DISPLAY=:93
Xvfb :93 -screen 0 1280x720x24 &
XVFB_PID=$!
sleep 0.5

python3 -m abean_mediaos.main --mock --windowed &
APP_PID=$!
sleep 2

shot() {
  local name="$1"
  scrot -o "$OUT/$name.png"
  echo "wrote $OUT/$name.png"
}

# Home
shot "01-home"
# Move to screensaver tile and open (5th tile: jellyfin, browser, youtube, screensaver)
xdotool search --name "ABean MediaOS" windowactivate --sync
xdotool key Right Right Right Return
sleep 1
shot "02-screensaver"
xdotool key Escape
sleep 0.5
# Jellyfin
xdotool key Return
sleep 1.5
shot "03-jellyfin-home"
# Open Movies library (skip continue section tiles — Down until Libraries)
xdotool key Down Down Down Return
sleep 0.8
shot "04-jellyfin-movies"
# Settings via Escape to home then navigate
xdotool key Escape
sleep 0.4
xdotool key Escape
sleep 0.4
xdotool key Right Right Right Right Return
sleep 0.6
shot "05-settings"
xdotool key Escape
sleep 0.3
xdotool key Right Right Return
sleep 0.5
shot "06-youtube"

python3 - <<'PY'
from pathlib import Path
from PIL import Image
root = Path("screenshots")
for p in sorted(root.glob("*.png")):
    im = Image.open(p)
    print(f"{p.name}: {im.size[0]}x{im.size[1]}")
PY

echo "Screenshots complete."
