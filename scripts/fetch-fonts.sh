#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/assets/fonts"
mkdir -p "$DEST"
# Google Fonts GitHub raw (OFL)
curl -fsSL -o "$DEST/Sora-Regular.ttf" \
  "https://github.com/google/fonts/raw/main/ofl/sora/Sora%5Bwght%5D.ttf" \
  || curl -fsSL -o "$DEST/Sora-Regular.ttf" \
  "https://github.com/google/fonts/raw/main/ofl/sora/static/Sora-Regular.ttf" || true
curl -fsSL -o "$DEST/IBMPlexMono-Regular.ttf" \
  "https://github.com/google/fonts/raw/main/ofl/ibmplexmono/IBMPlexMono-Regular.ttf" || true
ls -la "$DEST"
