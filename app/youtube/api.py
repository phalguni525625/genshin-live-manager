"""YouTube Data API v3 integration via official google-api-python-client.

All calls are local and use OAuth. This module never scrapes YouTube Studio and
never automates browser clicks. Broadcast creation is idempotent per app run via
the database (prevents duplicates on retry).
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

from app.core.config import BASE_DIR, get_settings

log = logging.getLogger("app.youtube")

TOKEN_PATH = BASE_DIR / "config" / "token.json"


class YouTubeNotAuthorized(Exception):
    pass


def _creds() -> Credentials:
    s = get_settings()
    secrets_path = s.path(s.google_client_secrets_file)
    if not secrets_path.exists():
        raise YouTubeNotAuthorized(
            f"OAuth client secrets not found at {secrets_path}. "
            "Follow the Google Cloud setup in README."
        )
    creds: Credentials | None = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), s.youtube_scope_list)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), s.youtube_scope_list)
        creds = flow.run_local_server(port=0)
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return creds


def is_authorized() -> bool:
    try:
        _creds()
        return True
    except Exception:
        return False


def get_service():
    return build("youtube", "v3", credentials=_creds())


def get_channel_info(service=None) -> dict:
    service = service or get_service()
    resp = service.channels().list(part="snippet,statistics", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        return {}
    ch = items[0]
    return {
        "id": ch["id"],
        "title": ch["snippet"]["title"],
        "description": ch["snippet"].get("description", ""),
        "subscribers": ch.get("statistics", {}).get("subscriberCount"),
        "videos": ch.get("statistics", {}).get("videoCount"),
    }


def create_broadcast(
    service,
    title: str,
    description: str,
    privacy: str = "private",
    scheduled_start: str | None = None,
) -> dict:
    """Create a broadcast. Caller must persist the ID to avoid duplicates."""
    body: dict[str, Any] = {
        "snippet": {
            "title": title,
            "description": description,
            "scheduledStartTime": scheduled_start,
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    return service.liveBroadcasts().insert(part="snippet,status", body=body).execute()


def bind_stream(service, broadcast_id: str, stream_id: str) -> dict:
    return service.liveBroadcasts().bind(part="id,snippet", id=broadcast_id,
                                         body={"id": broadcast_id, "snippet": {"streamId": stream_id}}).execute()


def get_broadcast_status(service, broadcast_id: str) -> dict:
    resp = service.liveBroadcasts().list(part="id,snippet,status", id=broadcast_id).execute()
    items = resp.get("items", [])
    return items[0] if items else {}


def transition_broadcast(service, broadcast_id: str, status: str) -> dict:
    return service.liveBroadcasts().transition(
        part="id,snippet,status", id=broadcast_id,
        body={"id": broadcast_id, "snippet": {}, "status": {"lifeCycleStatus": status}},
    ).execute()