"""Material 3 / Leanback design tokens for ABean MediaOS."""

from __future__ import annotations

# Surfaces (near-black tonal elevation — no photo backgrounds)
BG = "#0F0F12"
BG_ELEVATED = "#1B1B1F"
BG_CONTAINER = "#232329"
BG_FOCUS_FILL = "#2C2C34"
FG = "#E8EAED"
FG_DIM = "#9AA0A6"
FG_MUTED = "#5F6368"
ACCENT = "#8AB4F8"  # Material blue accent for progress / badges
FOCUS_BORDER = "#F1F3F4"
DANGER = "#F28B82"
OK = "#81C995"
CLOCK_DIM = "#3A3D4A"
CLOCK_DATE = "#2A2D36"

RADIUS = 14
RADIUS_SM = 10
FOCUS_WIDTH = 3
FOCUS_SCALE = 1.10
TRANSITION_MS = 180
SCREENSAVER_IDLE_SEC = 180
OVERSCAN_PCT = 0.05
BODY_PX = 24
TITLE_PX = 32
HERO_TITLE_PX = 48

# Card geometry @ 1280x720
LANDSCAPE_W = 280
LANDSCAPE_H = 158  # ~16:9
POSTER_W = 160
POSTER_H = 240  # 2:3
APP_TILE = 132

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
  /* Opaque so Gtk.Stack crossfade never shows the previous screen through */
  background-color: {BG};
}}
.abean-status {{
  background-color: transparent;
  min-height: 48px;
}}
.abean-status-clock {{
  font-family: 'Roboto', 'Noto Sans', sans-serif;
  font-size: 20px;
  font-weight: 500;
  color: @abean_fg_dim;
}}
.abean-row-title {{
  font-size: 28px;
  font-weight: 500;
  color: @abean_fg;
  margin-bottom: 10px;
}}
.abean-hero-title {{
  font-size: {HERO_TITLE_PX}px;
  font-weight: 500;
  color: @abean_fg;
}}
.abean-hero-meta {{
  font-size: {BODY_PX}px;
  color: @abean_fg_dim;
}}
.abean-hero-desc {{
  font-size: 22px;
  color: @abean_fg_dim;
}}
.abean-headline {{
  font-size: {TITLE_PX}px;
  font-weight: 500;
  color: @abean_fg;
}}
.abean-body {{
  font-size: {BODY_PX}px;
  color: @abean_fg_dim;
}}
.abean-caption {{
  font-size: 18px;
  color: @abean_fg_muted;
}}
.abean-card-label {{
  font-size: 20px;
  font-weight: 500;
  color: @abean_fg;
}}
.abean-card-sub {{
  font-size: 16px;
  color: @abean_fg_dim;
}}
.abean-badge {{
  font-size: 12px;
  font-weight: 700;
  color: @abean_fg;
  background-color: alpha(@abean_bg, 0.72);
  border-radius: 6px;
  padding: 2px 6px;
}}
.abean-cta {{
  background-color: @abean_fg;
  color: @abean_bg;
  border-radius: {RADIUS_SM}px;
  padding: 12px 28px;
  font-size: 22px;
  font-weight: 500;
}}
.abean-cta.focused, .abean-cta:focus {{
  background-color: lighter(@abean_fg);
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
  font-size: 20px;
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
