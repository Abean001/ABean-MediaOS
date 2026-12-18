# Testing ABean MediaOS

## Development simulation (this repo)

```bash
# Unit + integration (mock Jellyfin faults included)
python3 -m pip install -e ".[mock,dev]"
bash scripts/generate-sample-media.sh
pytest -q

# Interactive launcher + mock server
./scripts/run-dev.sh

# Screenshots of major screens
./scripts/take-screenshots.sh
```

Mock fault injection (while mock server runs):

```bash
curl -X POST http://127.0.0.1:8096/mock/fault -H 'Content-Type: application/json' -d '{"fault":"transcode_fail"}'
curl -X POST http://127.0.0.1:8096/mock/reset
```

Faults: `auth_deny`, `empty_libraries`, `server_error`, `timeout`, `transcode_fail`, `network_outage`.

## Physical Pi checklist (Phase 1 gate)

- [ ] Home navigation responsive with remote / CEC / keyboard
- [ ] Jellyfin Quick Connect against LAN server
- [ ] H.264 playback smooth at 720p or 1080p
- [ ] HEVC title triggers server-side H.264 transcode
- [ ] Exiting playback restores prior focus
- [ ] Screensaver after 3 minutes; any input exits
- [ ] Idle RAM under ~300 MB (launcher + X + Openbox)
- [ ] `hwdec-current` logged as active hardware decoder when supported
- [ ] Crash recovery restarts launcher; logs in `~/.local/share/abean-mediaos/logs/`

## Security checks

- [ ] Secrets file mode `0600`
- [ ] No passwords in git or logs
- [ ] Production Jellyfin not exposed publicly by this project
