#!/usr/bin/env bash
# Generate tiny H.264 sample clips for mock Jellyfin streaming.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/mock_jellyfin/media"
mkdir -p "$OUT"
if [[ ! -f "$OUT/sample.mp4" ]]; then
  ffmpeg -y -f lavfi -i "color=c=black:s=1280x720:d=6" \
    -f lavfi -i "sine=frequency=440:duration=6" \
    -c:v libx264 -pix_fmt yuv420p -t 6 -c:a aac -shortest \
    "$OUT/sample.mp4" </dev/null
fi
# Placeholders referenced by catalog (same bytes)
cp -f "$OUT/sample.mp4" "$OUT/big_buck_bunny.mp4"
cp -f "$OUT/sample.mp4" "$OUT/hevc_demo.mkv"
# Tiny silent mp3 for music item
if [[ ! -f "$OUT/soft_focus.mp3" ]]; then
  ffmpeg -y -f lavfi -i "sine=frequency=220:duration=3" -c:a libmp3lame "$OUT/soft_focus.mp3" </dev/null
fi
echo "Sample media ready in $OUT"
