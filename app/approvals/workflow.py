"""Approval workflow: create, expire, and verify action-specific approvals."""
from __future__ import annotations

import json
import secrets
from datetime import datetime, timedelta, timezone

from app.core import database as db
from app.core.config import get_settings


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def create_approval(
    action: str,
    target_id: str,
    payload: dict | None = None,
    requested_by: str = "system",
) -> dict:
    settings = get_settings()
    aid = secrets.token_urlsafe(9)
    created = _now()
    expires = created + timedelta(seconds=settings.approval_ttl_seconds)
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO approvals(id,action,target_id,payload,status,requested_by,created_at,expires_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (
                aid,
                action,
                target_id,
                json.dumps(payload or {}),
                "pending",
                requested_by,
                _iso(created),
                _iso(expires),
            ),
        )
    db.audit(requested_by, "approval.create", f"{action}:{target_id}:{aid}")
    return get_approval(aid)


def get_approval(aid: str) -> dict | None:
    row = db.get_conn().execute(
        "SELECT * FROM approvals WHERE id=?", (aid,)
    ).fetchone()
    return dict(row) if row else None


def is_expired(approval: dict) -> bool:
    try:
        exp = datetime.fromisoformat(approval["expires_at"])
    except (KeyError, ValueError):
        return True
    return _now() >= exp


def decide_approval(
    aid: str,
    approve: bool,
    actor_id: str,
    expected_target: str | None = None,
) -> tuple[bool, str]:
    """Approve/deny an approval. Enforces expiry, identity, and target match."""
    ap = get_approval(aid)
    if not ap:
        return False, "Approval not found."
    if ap["status"] != "pending":
        return False, f"Approval already {ap['status']}."
    if is_expired(ap):
        with db.transaction() as conn:
            conn.execute(
                "UPDATE approvals SET status='expired', decided_at=? WHERE id=?",
                (_iso(_now()), aid),
            )
        return False, "Approval expired. A fresh approval is required."
    if expected_target is not None and ap["target_id"] != expected_target:
        return False, "Approval target mismatch. This approval is for a different action."
    new_status = "approved" if approve else "denied"
    with db.transaction() as conn:
        conn.execute(
            "UPDATE approvals SET status=?, decided_at=?, requested_by=requested_by WHERE id=?",
            (new_status, _iso(_now()), aid),
        )
    db.audit(actor_id, f"approval.{new_status}", f"{ap['action']}:{ap['target_id']}:{aid}")
    return True, f"Approval {new_status}."


def pending_approvals() -> list[dict]:
    rows = db.get_conn().execute(
        "SELECT * FROM approvals WHERE status='pending' ORDER BY created_at DESC"
    ).fetchall()
    return [dict(r) for r in rows]