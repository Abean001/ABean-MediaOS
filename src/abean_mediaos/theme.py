"""Unified visual design tokens for ABean MediaOS."""

from __future__ import annotations

# Near-black cinema palette (avoid purple / cream / terracotta AI defaults)
BG = "#07080A"
BG_ELEVATED = "#101218"
BG_FOCUS = "#1A1D27"
FG = "#E8EAED"
FG_DIM = "#8B909A"
FG_MUTED = "#5C616B"
ACCENT = "#C6A45A"
ACCENT_DIM = "#8A7340"
DANGER = "#C45C5C"
OK = "#6FAE7A"
FOCUS_RING = "#E2C57A"
CLOCK_DIM = "#3A3F4A"

RADIUS = 6
FOCUS_WIDTH = 3
NAV_BUTTON_MIN_H = 96
NAV_BUTTON_MIN_W = 200
TRANSITION_MS = 200
SCREENSAVER_IDLE_SEC = 180

CSS = f"""
window, .abean-root {{
  background-color: {BG};
  color: {FG};
  font-family: 'Sora', 'Noto Sans', sans-serif;
  font-size: 22px;
}}
.abean-brand {{
  font-family: 'Sora', 'Noto Sans', sans-serif;
  font-weight: 700;
  font-size: 58px;
  color: {FG};
  letter-spacing: 0.5px;
}}
.abean-brand-sub {{
  font-size: 18px;
  color: {ACCENT};
  letter-spacing: 6px;
  font-weight: 500;
}}
.abean-headline {{
  font-size: 36px;
  font-weight: 600;
  color: {FG};
}}
.abean-body {{
  font-size: 22px;
  color: {FG_DIM};
}}
.abean-mono {{
  font-family: 'IBM Plex Mono', 'Noto Sans Mono', monospace;
  font-size: 15px;
  color: {FG_MUTED};
}}
.abean-tile {{
  background-color: {BG_ELEVATED};
  border-radius: {RADIUS}px;
  border: {FOCUS_WIDTH}px solid transparent;
  padding: 22px 26px;
  min-height: {NAV_BUTTON_MIN_H}px;
  min-width: {NAV_BUTTON_MIN_W}px;
}}
.abean-tile:focus, .abean-tile.focused {{
  background-color: {BG_FOCUS};
  border: {FOCUS_WIDTH}px solid {FOCUS_RING};
  color: {FG};
}}
.abean-tile-title {{
  font-size: 26px;
  font-weight: 600;
  color: {FG};
}}
.abean-tile-sub {{
  font-size: 17px;
  color: {FG_DIM};
}}
.abean-bar {{
  background-color: rgba(7, 8, 10, 0.92);
}}
.abean-clock {{
  font-family: 'Sora', 'Noto Sans', sans-serif;
  font-weight: 300;
  font-size: 104px;
  color: {CLOCK_DIM};
}}
.abean-accent {{
  color: {ACCENT};
}}
entry.abean-search {{
  background-color: {BG_ELEVATED};
  color: {FG};
  border: 1px solid #2A2E3A;
  border-radius: {RADIUS}px;
  padding: 14px 18px;
  font-size: 22px;
  caret-color: {ACCENT};
}}
entry.abean-search:focus {{
  border: {FOCUS_WIDTH}px solid {FOCUS_RING};
  background-color: {BG_FOCUS};
}}
scrollbar, scrollbar * {{
  background-color: transparent;
  min-width: 0;
  opacity: 0;
}}
"""
