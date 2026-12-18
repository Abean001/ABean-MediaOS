#!/usr/bin/env bash
# Run mock Jellyfin + MediaOS launcher under Xvfb (or $DISPLAY).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT/src:$ROOT${PYTHONPATH:+:$PYTHONPATH}"
export XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$ROOT/.dev-xdg/config}"
export XDG_DATA_HOME="${XDG_DATA_HOME:-$ROOT/.dev-xdg/data}"
export XDG_CACHE_HOME="${XDG_CACHE_HOME:-$ROOT/.dev-xdg/cache}"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME"

bash "$ROOT/scripts/generate-sample-media.sh"
python3 -m pip install -e ".[mock,dev]" -q

rm -f "$XDG_DATA_HOME/abean-mediaos/secrets/jellyfin.json"

python3 -m mock_jellyfin.server --host 127.0.0.1 --port 8096 &
MOCK_PID=$!
cleanup() { kill "$MOCK_PID" 2>/dev/null || true; }
trap cleanup EXIT
for i in 1 2 3 4 5 6 7 8 9 10; do
  if curl -sf http://127.0.0.1:8096/System/Info/Public >/dev/null; then
    break
  fi
  sleep 0.3
done

ARGS=(--mock)
if [[ "${FULLSCREEN:-0}" != "1" ]]; then
  ARGS+=(--windowed)
fi

if [[ -z "${DISPLAY:-}" ]]; then
  xvfb-run -a -s "-screen 0 1280x720x24" python3 -m abean_mediaos.main "${ARGS[@]}" "$@"
else
  python3 -m abean_mediaos.main "${ARGS[@]}" "$@"
fi
