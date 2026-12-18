from abean_mediaos.system.memory import snapshot


def test_snapshot_positive():
    snap = snapshot()
    assert snap.rss_bytes > 0
    assert snap.rss_mb > 0
