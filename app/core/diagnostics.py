"""System and integration diagnostics."""
from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

from app.core.config import BASE_DIR, get_settings

log = logging.getLogger("app.diag")


def ffmpeg_path() -> str | None:
    from shutil import which
    p = which("ffmpeg")
    if p:
        return p
    # winget shim location fallback
    import glob
    hits = glob.glob(str(Path.home() / "AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/**/ffmpeg.exe"), recursive=True)
    return hits[0] if hits else None


def obs_path() -> str | None:
    for p in (
        Path(r"C:\Program Files\obs-studio\bin\64bit\obs64.exe"),
        Path(r"C:\Program Files (x86)\obs-studio\bin\64bit\obs64.exe"),
    ):
        if p.exists():
            return str(p)
    return None


def recording_dir_info() -> dict:
    s = get_settings()
    rec = s.path(s.recording_dir)
    rec.mkdir(parents=True, exist_ok=True)
    usage = shutil.disk_usage(rec)
    return {
        "path": str(rec),
        "exists": rec.exists(),
        "writable": _writable(rec),
        "free_gb": round(usage.free / 1024 ** 3, 1),
        "low": (usage.free / 1024 ** 3) < s.min_free_disk_gb,
    }


def _writable(path: Path) -> bool:
    try:
        test = path / ".write_test"
        test.write_text("ok", encoding="utf-8")
        test.unlink()
        return True
    except Exception:
        return False


def full_report() -> dict:
    s = get_settings()
    return {
        "obs_installed": obs_path(),
        "ffmpeg": ffmpeg_path(),
        "obs_ws_configured": bool(s.obs_ws_password),
        "obs_ws_target": f"{s.obs_ws_host}:{s.obs_ws_port}",
        "youtube_client_secrets": s.path(s.google_client_secrets_file).exists(),
        "telegram_configured": bool(s.telegram_bot_token and s.telegram_allowed_user_id),
        "recording": recording_dir_info(),
        "overlay_preview": (BASE_DIR / "assets" / "overlays" / "overlay_720p_preview.png").exists(),
        "scene_collection": (BASE_DIR / "assets" / "scenes" / "genshin_live_scene_collection.json").exists(),
    }