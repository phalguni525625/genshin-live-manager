"""Broadcast lifecycle manager with duplicate-prevention guarantees."""
from __future__ import annotations

import logging
import secrets
from datetime import datetime, timezone

from app.core import database as db
from app.youtube import api

log = logging.getLogger("app.youtube.manager")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def find_by_title(title: str) -> dict | None:
    row = db.get_conn().execute(
        "SELECT * FROM broadcasts WHERE title=? ORDER BY created_at DESC LIMIT 1", (title,)
    ).fetchone()
    return dict(row) if row else None


def prepare(title: str, description: str, privacy: str = "private",
            scheduled_start: str | None = None) -> dict:
    """Create a broadcast locally + remotely, avoiding duplicates on retry.

    If a broadcast with the same title already exists and is not in a terminal
    state, it is reused rather than creating a second one.
    """
    existing = find_by_title(title)
    if existing and existing["status"] in ("created", "ready", "live"):
        log.info("Reusing existing broadcast %s for title %r", existing["id"], title)
        return existing

    if not api.is_authorized():
        raise api.YouTubeNotAuthorized("YouTube account not authorized.")

    service = api.get_service()
    remote = api.create_broadcast(service, title, description, privacy, scheduled_start)
    bid = remote["id"]
    local_id = secrets.token_urlsafe(9)
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO broadcasts(id,youtube_broadcast_id,title,description,privacy,status,scheduled_start,created_at,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (local_id, bid, title, description, privacy, "created",
             scheduled_start, _now(), _now()),
        )
    db.audit("system", "broadcast.prepare", f"{local_id}:{bid}:{title}")
    log.info("Prepared broadcast %s (yt=%s) title=%r", local_id, bid, title)
    return get(local_id)


def get(local_id: str) -> dict | None:
    row = db.get_conn().execute("SELECT * FROM broadcasts WHERE id=?", (local_id,)).fetchone()
    return dict(row) if row else None


def refresh_status(local_id: str) -> dict:
    b = get(local_id)
    if not b or not b["youtube_broadcast_id"]:
        return b or {}
    service = api.get_service()
    remote = api.get_broadcast_status(service, b["youtube_broadcast_id"])
    status = remote.get("status", {}).get("lifeCycleStatus", b["status"])
    with db.transaction() as conn:
        conn.execute(
            "UPDATE broadcasts SET status=?, updated_at=? WHERE id=?",
            (status, _now(), local_id),
        )
    return get(local_id)


def mark_live(local_id: str) -> None:
    with db.transaction() as conn:
        conn.execute(
            "UPDATE broadcasts SET status='live', updated_at=? WHERE id=?",
            (_now(), local_id),
        )
    db.log_event("INFO", "broadcast.live", local_id)


def mark_complete(local_id: str) -> None:
    with db.transaction() as conn:
        conn.execute(
            "UPDATE broadcasts SET status='complete', updated_at=? WHERE id=?",
            (_now(), local_id),
        )
    db.log_event("INFO", "broadcast.complete", local_id)