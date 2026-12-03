"""Analytics collection and post-stream reporting.

Uses only official YouTube Analytics API data. Distinguishes missing data from
zero. Never fabricates metrics.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from app.core import database as db

log = logging.getLogger("app.analytics")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_snapshot(broadcast_id: str, metrics: dict) -> None:
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO analytics_snapshots(broadcast_id,captured_at,metrics) VALUES(?,?,?)",
            (broadcast_id, _now(), json.dumps(metrics)),
        )


def latest_snapshot(broadcast_id: str) -> dict:
    row = db.get_conn().execute(
        "SELECT * FROM analytics_snapshots WHERE broadcast_id=? ORDER BY captured_at DESC LIMIT 1",
        (broadcast_id,),
    ).fetchone()
    return json.loads(row["metrics"]) if row else {}


def build_report(broadcast_id: str) -> dict:
    """Assemble a report from local data + whatever analytics exist.

    Missing metrics are reported as None (unknown), not 0.
    """
    b = db.get_conn().execute("SELECT * FROM broadcasts WHERE id=?", (broadcast_id,)).fetchone()
    rec = db.get_conn().execute(
        "SELECT * FROM recordings WHERE broadcast_id=? ORDER BY started_at DESC LIMIT 1",
        (broadcast_id,),
    ).fetchone()
    events = db.get_conn().execute(
        "SELECT level,event,detail,ts FROM stream_events ORDER BY id DESC LIMIT 50"
    ).fetchall()
    metrics = latest_snapshot(broadcast_id)
    return {
        "broadcast": dict(b) if b else None,
        "recording": dict(rec) if rec else None,
        "analytics": metrics,  # may be {} if unavailable
        "analytics_available": bool(metrics),
        "events": [dict(e) for e in events],
        "note": "Missing analytics are shown as unavailable, not zero. "
                "YouTube analytics may be delayed for a newly completed stream.",
    }


def format_report_text(report: dict) -> str:
    b = report.get("broadcast") or {}
    rec = report.get("recording") or {}
    lines = [
        f"Stream: {b.get('title','(unknown)')}",
        f"Status: {b.get('status','?')}",
        f"Recording: {rec.get('path','(none)')} ({rec.get('size_bytes','?')} bytes)",
        f"Analytics available: {'yes' if report['analytics_available'] else 'not yet'}",
    ]
    return "\n".join(lines)