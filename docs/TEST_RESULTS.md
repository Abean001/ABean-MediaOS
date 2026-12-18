# Test results

| Suite | Environment | Result | Notes |
|-------|-------------|--------|-------|
| `pytest` unit/integration | Cloud x86_64 | **14 passed** | Mock faults + mpv H.264 smoke |
| Screenshot capture | Xvfb 1280x720 | **OK** | `screenshots/01`–`07` |
| Idle RSS | Dev launcher | **~113 MB** | Under 300 MB budget |
| Pi navigation / playback / remote / RAM / hwdec | Pi 3B+ LAN | **not run** | Required for Phase 1 complete |

Hardware image build: **blocked** until Pi checklist in `docs/TESTING.md` passes.

Last simulation run: 2026-12-17 (America/New_York).
