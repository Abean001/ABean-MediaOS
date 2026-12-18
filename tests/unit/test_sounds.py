from abean_mediaos.audio.sounds import ensure_sounds


def test_ensure_sounds(tmp_path, monkeypatch):
    # generate into repo assets; just ensure files exist after call
    files = ensure_sounds()
    assert files["move"].exists()
    assert files["select"].exists()
    assert files["back"].exists()
    assert files["move"].stat().st_size > 100
