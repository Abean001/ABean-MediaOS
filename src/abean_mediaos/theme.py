"""Google TV–inspired dark Material tokens for ABean MediaOS (dark mode only)."""

from __future__ import annotations

# Google TV dark surfaces — pure dark, no light theme
BG = "#000000"
BG_ELEVATED = "#121212"
BG_CONTAINER = "#1E1E1E"
BG_FOCUS_FILL = "#2A2A2A"
FG = "#FFFFFF"
FG_DIM = "#B3B3B3"
FG_MUTED = "#80868B"
ACCENT = "#8AB4F8"
FOCUS_BORDER = "#FFFFFF"
DANGER = "#F28B82"
OK = "#81C995"
CLOCK_DIM = "#3A3D4A"
CLOCK_DATE = "#2A2D36"

RADIUS = 16
RADIUS_SM = 12
FOCUS_WIDTH = 3
FOCUS_SCALE = 1.12
TRANSITION_MS = 180
SCREENSAVER_IDLE_SEC = 180
OVERSCAN_PCT = 0.05
BODY_PX = 24
TITLE_PX = 32
HERO_TITLE_PX = 52

LANDSCAPE_W = 300
LANDSCAPE_H = 168
POSTER_W = 152
POSTER_H = 228
APP_TILE = 120

CSS = f"""
@define-color abean_bg {BG};
@define-color abean_surface {BG_ELEVATED};
@define-color abean_container {BG_CONTAINER};
@define-color abean_fg {FG};
@define-color abean_fg_dim {FG_DIM};
@define-color abean_fg_muted {FG_MUTED};
@define-color abean_accent {ACCENT};
@define-color abean_focus {FOCUS_BORDER};

window, .abean-root, .abean-screen {{
  background-color: @abean_bg;
  color: @abean_fg;
  font-family: 'Roboto', 'Noto Sans', sans-serif;
  font-size: {BODY_PX}px;
}}
.abean-screen {{
  background-color: {BG};
}}
.abean-status {{
  background-color: transparent;
  min-height: 52px;
}}
.abean-status-clock {{
  font-family: 'Roboto', 'Noto Sans', sans-serif;
  font-size: 18px;
  font-weight: 400;
  color: @abean_fg_dim;
}}
.abean-row-title {{
  font-size: 22px;
  font-weight: 500;
  color: @abean_fg_dim;
  margin-bottom: 8px;
}}
.abean-hero-title {{
  font-size: {HERO_TITLE_PX}px;
  font-weight: 400;
  color: @abean_fg;
}}
.abean-hero-meta {{
  font-size: 20px;
  color: @abean_fg_dim;
}}
.abean-hero-desc {{
  font-size: 18px;
  color: @abean_fg_muted;
}}
.abean-headline {{
  font-size: {TITLE_PX}px;
  font-weight: 400;
  color: @abean_fg;
}}
.abean-body {{
  font-size: {BODY_PX}px;
  color: @abean_fg_dim;
}}
.abean-caption {{
  font-size: 16px;
  color: @abean_fg_muted;
}}
.abean-cta {{
  background-color: @abean_fg;
  color: #000000;
  border-radius: 24px;
  padding: 12px 28px;
  font-size: 18px;
  font-weight: 500;
}}
.abean-cta.focused, .abean-cta:focus {{
  background-color: #FFFFFF;
  border: {FOCUS_WIDTH}px solid @abean_focus;
}}
.abean-settings-cat {{
  background-color: transparent;
  border-radius: {RADIUS_SM}px;
  padding: 16px 20px;
  font-size: {BODY_PX}px;
  color: @abean_fg_dim;
}}
.abean-settings-cat.focused, .abean-settings-cat:focus {{
  background-color: @abean_container;
  color: @abean_fg;
}}
.abean-settings-row {{
  background-color: transparent;
  border-radius: {RADIUS_SM}px;
  padding: 18px 22px;
  min-height: 64px;
}}
.abean-settings-row.focused, .abean-settings-row:focus {{
  background-color: @abean_container;
}}
entry.abean-search {{
  background-color: @abean_surface;
  color: @abean_fg;
  border: 1px solid transparent;
  border-radius: 24px;
  padding: 10px 18px;
  font-size: 18px;
  min-width: 56px;
}}
entry.abean-search:focus {{
  border: {FOCUS_WIDTH}px solid @abean_focus;
  background-color: @abean_container;
  min-width: 420px;
}}
.abean-clock {{
  font-family: 'Roboto', 'Noto Sans', sans-serif;
  font-weight: 200;
  font-size: 96px;
  color: {CLOCK_DIM};
}}
.abean-clock-date {{
  font-family: 'Roboto', 'Noto Sans', sans-serif;
  font-weight: 300;
  font-size: 22px;
  color: {CLOCK_DATE};
}}
scrollbar, scrollbar * {{
  background-color: transparent;
  min-width: 0;
  opacity: 0;
}}
"""
