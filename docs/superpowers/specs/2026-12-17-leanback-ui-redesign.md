# Leanback UI redesign — structural notes

**Date:** 2026-12-17 (America/New_York)

## Kept

- Python 3 + GTK3 + Openbox + mpv stack
- D-pad contract: arrows move, OK selects, Back returns, `/` focuses search
- Jellyfin client, mock server, playback, crash logging, installer

## Structural changes

| Area | Change |
|------|--------|
| `theme.py` | Material 3 dark tokens + CSS `@define-color` variables; white focus border; Roboto |
| `ui/widgets.py` | Cairo `LeanbackCard` (scale 1.10 + soft shadow), `AppTile`, `LandscapeCard`, `PosterCard`, `HeroBanner`, `StatusBar`, `FocusRow` |
| `ui/home.py` | Hero + Apps / Continue Watching / Libraries rows; vertical row scroll to ~60% |
| `ui/jellyfin_view.py` | Details pane + landscape rows on root; 2:3 poster grid in libraries; expandable search |
| `ui/settings.py` | New Leanback settings (left categories / right rows) |
| `ui/screensaver.py` | Pure black; dim clock; burn-in shift every 3 minutes |
| `ui/canvas.py` | Flat tonal gradient only (no imagery) |
| `ui/icons.py` | Inline Cairo icons (no letter codes) |
| `ui/artwork.py` | Lazy artwork fetch into cache (card interiors only) |

Navigation wiring in `ui/app.py` is extended, not replaced: same stack names and action strings (`jellyfin`, `browser`, …) plus `jellyfin:<libraryId>` deep links from the home Libraries row.
