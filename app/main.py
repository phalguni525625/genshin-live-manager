"""Genshin Live Manager - local FastAPI application.

Binds to localhost only. Provides dashboard, health, and control endpoints.
Public livestream actions are gated behind explicit approvals.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core import database as db
from app.core.config import BASE_DIR, get_settings
from app.core.logging import setup_logging
import logging

log = logging.getLogger("app.main")

app = FastAPI(title="Genshin Live Manager", version="0.1.0")


@app.on_event("startup")
def _startup() -> None:
    setup_logging()
    db.init_db()
    log.info("Genshin Live Manager starting up.")


@app.get("/api/health")
def health() -> dict:
    s = get_settings()
    rec = s.path(s.recording_dir)
    free_gb = _free_gb(rec)
    return {
        "status": "ok",
        "obs_configured": bool(s.obs_ws_password),
        "youtube_authorized": s.path(s.google_client_secrets_file).exists(),
        "telegram_enabled": bool(s.telegram_bot_token and s.telegram_allowed_user_id),
        "recording_dir": str(rec),
        "recording_dir_exists": rec.exists(),
        "free_disk_gb": free_gb,
        "low_disk": free_gb is not None and free_gb < s.min_free_disk_gb,
        "donation_panel_enabled": s.donation_panel_enabled,
    }


def _free_gb(path: Path) -> float | None:
    try:
        target = path if path.exists() else path.drive + "\\"
        usage = shutil.disk_usage(target)
        return round(usage.free / (1024 ** 3), 1)
    except Exception:
        return None


@app.get("/api/status")
def status() -> dict:
    conn = db.get_conn()
    live = conn.execute(
        "SELECT COUNT(*) c FROM broadcasts WHERE status='live'"
    ).fetchone()["c"]
    recording = conn.execute(
        "SELECT COUNT(*) c FROM recordings WHERE status='recording'"
    ).fetchone()["c"]
    return {
        "live_broadcasts": live,
        "active_recordings": recording,
        "pending_approvals": len(__import__("app.approvals.workflow", fromlist=["pending_approvals"]).pending_approvals()),
    }


@app.get("/api/broadcasts")
def broadcasts() -> list[dict]:
    rows = db.get_conn().execute(
        "SELECT id,title,privacy,status,youtube_broadcast_id,created_at FROM broadcasts ORDER BY created_at DESC LIMIT 50"
    ).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/approvals")
def approvals() -> list[dict]:
    from app.approvals.workflow import pending_approvals
    return pending_approvals()


@app.get("/api/overlay")
def overlay() -> dict:
    from app.core.overlay import load_overlay, is_public_ready
    cfg = load_overlay()
    ready, problems = is_public_ready(cfg)
    return {"config": cfg, "public_ready": ready, "problems": problems}


@app.post("/api/prepare")
def prepare(payload: dict) -> dict:
    from app.approvals.flow import prepare as _prepare
    return _prepare(
        payload.get("title", "Genshin Impact Stream"),
        payload.get("description", ""),
        payload.get("privacy", "private"),
        payload.get("scheduled_start"),
    )


@app.get("/api/preview")
def preview() -> dict:
    from app.approvals.flow import preview as _preview
    return _preview()


@app.post("/api/approve/{approval_id}")
def approve(approval_id: str, payload: dict | None = None) -> dict:
    from app.approvals import workflow
    payload = payload or {}
    ok, msg = workflow.decide_approval(
        approval_id, True, payload.get("actor", "dashboard"),
        expected_target=payload.get("target"),
    )
    return {"ok": ok, "message": msg}


@app.get("/api/report/{broadcast_id}")
def report(broadcast_id: str) -> dict:
    from app.analytics.report import build_report
    return build_report(broadcast_id)


@app.get("/api/diagnostics")
def diagnostics() -> dict:
    from app.core.diagnostics import full_report
    return full_report()


@app.get("/", response_class=HTMLResponse)
def dashboard() -> HTMLResponse:
    html = (BASE_DIR / "web" / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(html)


# Mount static assets (overlay preview etc.)
_static = BASE_DIR / "web" / "static"
_static.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(_static)), name="static")