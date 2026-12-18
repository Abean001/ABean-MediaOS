#!/usr/bin/env bash
# Quick post-install checks on the Pi.
set -euo pipefail

ok=0
fail=0
check() {
  local name="$1"
  shift
  if "$@"; then
    echo "OK   $name"
    ok=$((ok + 1))
  else
    echo "FAIL $name"
    fail=$((fail + 1))
  fi
}

echo "ABean MediaOS verify"
check "install tree" test -d /opt/abean-mediaos/src/abean_mediaos
check "config" test -f /home/abean/.config/abean-mediaos/config.json
check "secrets dir mode" bash -c '[[ $(stat -c %a /home/abean/.local/share/abean-mediaos/secrets) == 700 ]]'
check "python import" python3 -c "import abean_mediaos; print(abean_mediaos.__version__)"
check "gtk" python3 -c "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk"
check "mpv binary" command -v mpv >/dev/null
check "openbox" command -v openbox >/dev/null
check "autostart" test -f /home/abean/.config/openbox/autostart
check "icons" test -f /opt/abean-mediaos/assets/icons/search.png

echo
echo "Passed: $ok  Failed: $fail"
[[ "$fail" -eq 0 ]]
