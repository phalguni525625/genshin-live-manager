from app.core import diagnostics


def test_obs_path_found():
    # OBS was installed in Phase 0 on this machine
    assert diagnostics.obs_path() is not None


def test_ffmpeg_found():
    assert diagnostics.ffmpeg_path() is not None


def test_recording_dir_writable():
    info = diagnostics.recording_dir_info()
    assert info["exists"] and info["writable"]
    assert info["free_gb"] > 0


def test_full_report_shape():
    r = diagnostics.full_report()
    for key in ("obs_installed", "ffmpeg", "recording", "overlay_preview", "scene_collection"):
        assert key in r
    assert r["overlay_preview"] and r["scene_collection"]