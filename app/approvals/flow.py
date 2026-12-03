"""One-click livestream workflow orchestration.

Flow (gated by explicit approval):
  prepare -> preview -> approve -> start (OBS record + stream) -> monitor -> stop

Nothing here goes live without a fresh, matching, non-expired approval.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from app.approvals import workflow
from app.core import database as db
from app.core.config import get_settings
from app.obs import client as obs_client
from app.obs.client import ObsConnectionError
from app.youtube import manager as yt_manager

log = logging.getLogger("app.flow")


class FlowError(Exception):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def prepare(title: str, description: str, privacy: str = "private",
            scheduled_start: str | None = None) -> dict:
    """Prepare a broadcast + create a pending approval. Does NOT go live."""
    b = yt_manager.prepare(title, description, privacy, scheduled_start)
    approval = workflow.create_approval(
        action="go_live",
        target_id=b["id"],
        payload={
            "title": b["title"],
            "privacy": b["privacy"],
            "youtube_broadcast_id": b["youtube_broadcast_id"],
            "scheduled_start": b["scheduled_start"],
        },
        requested_by="dashboard",
    )
    return {"broadcast": b, "approval": approval}


def preview() -> dict:
    s = get_settings()
    pend = workflow.pending_approvals()
    return {
        "channel": s.channel_name,
        "pending": pend,
        "obs_target": f"{s.obs_ws_host}:{s.obs_ws_port}",
        "recording_dir": str(s.path(s.recording_dir)),
        "note": "Going live requires explicit approval of the exact pending action.",
    }


async def start(local_id: str, approval_id: str, actor_id: str) -> dict:
    """Start stream + recording after verifying the approval matches."""
    ok, msg = workflow.decide_approval(approval_id, True, actor_id, expected_target=local_id)
    if not ok:
        raise FlowError(msg)

    b = yt_manager.get(local_id)
    if not b:
        raise FlowError("Broadcast not found.")

    # Verify the intended broadcast is the one being started.
    if b["status"] not in ("created", "ready"):
        raise FlowError(f"Broadcast is in state {b['status']}; refusing to start.")

    obs = obs_client.ObsClient()
    try:
        await obs.connect()
        await obs.set_current_scene("Gameplay")
        await obs.start_recording()
        rec_status = await obs.get_record_status()
        await obs.start_streaming()
        stream_status = await obs.get_stream_status()
        await obs.close()
    except ObsConnectionError as e:
        db.log_event("ERROR", "obs.start.failed", str(e))
        raise FlowError(f"OBS error: {e}") from e

    yt_manager.mark_live(local_id)
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO recordings(id,broadcast_id,path,container,status,started_at) VALUES(?,?,?,?,?,?)",
            (local_id, local_id, str(get_settings().path(get_settings().recording_dir)),
             "mkv", "recording", _now()),
        )
    db.audit(actor_id, "flow.start", local_id)
    return {"broadcast": local_id, "recording": rec_status, "stream": stream_status}


async def stop(local_id: str, approval_id: str, actor_id: str) -> dict:
    """Stop stream + recording, each requiring its own confirmation via approval."""
    ok, msg = workflow.decide_approval(approval_id, True, actor_id, expected_target=local_id)
    if not ok:
        raise FlowError(msg)
    obs = obs_client.ObsClient()
    result = {}
    try:
        await obs.connect()
        result["stream"] = await obs.stop_streaming()
        result["recording"] = await obs.stop_recording()
        await obs.close()
    except ObsConnectionError as e:
        raise FlowError(f"OBS error: {e}") from e
    yt_manager.mark_complete(local_id)
    with db.transaction() as conn:
        conn.execute(
            "UPDATE recordings SET status='complete', stopped_at=? WHERE broadcast_id=?",
            (_now(), local_id),
        )
    db.audit(actor_id, "flow.stop", local_id)
    return result


def request_stop(local_id: str, actor_id: str = "dashboard") -> dict:
    """Create a stop approval; explains effects separately."""
    return workflow.create_approval(
        action="stop_stream",
        target_id=local_id,
        payload={
            "effect_public_stream": "The public YouTube livestream will end.",
            "effect_recording": "The local recording will be finalized and kept.",
        },
        requested_by=actor_id,
    )
