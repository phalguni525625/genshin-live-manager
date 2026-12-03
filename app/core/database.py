"""SQLite persistence layer using the stdlib sqlite3 module."""
from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.core.config import BASE_DIR

_DB_PATH = BASE_DIR / "data" / "database" / "genshin_live.db"
_local = threading.local()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_conn() -> sqlite3.Connection:
    conn = getattr(_local, "conn", None)
    if conn is None:
        _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        _local.conn = conn
    return conn


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS broadcasts (
    id TEXT PRIMARY KEY,
    youtube_broadcast_id TEXT,
    title TEXT NOT NULL,
    description TEXT,
    privacy TEXT NOT NULL DEFAULT 'private',
    status TEXT NOT NULL DEFAULT 'created',
    scheduled_start TEXT,
    created_at TEXT,
    updated_at TEXT,
    thumbnail_path TEXT,
    stream_key_fingerprint TEXT
);

CREATE TABLE IF NOT EXISTS approvals (
    id TEXT PRIMARY KEY,
    action TEXT NOT NULL,
    target_id TEXT NOT NULL,
    payload TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    requested_by TEXT,
    created_at TEXT,
    expires_at TEXT,
    decided_at TEXT
);

CREATE TABLE IF NOT EXISTS recordings (
    id TEXT PRIMARY KEY,
    broadcast_id TEXT,
    path TEXT NOT NULL,
    size_bytes INTEGER,
    container TEXT,
    remuxed_path TEXT,
    status TEXT NOT NULL DEFAULT 'recording',
    started_at TEXT,
    stopped_at TEXT
);

CREATE TABLE IF NOT EXISTS analytics_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    broadcast_id TEXT,
    captured_at TEXT,
    metrics TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT,
    actor TEXT,
    action TEXT,
    detail TEXT
);

CREATE TABLE IF NOT EXISTS stream_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT,
    level TEXT,
    event TEXT,
    detail TEXT
);
"""


def init_db() -> None:
    with transaction() as conn:
        conn.executescript(SCHEMA)


def set_setting(key: str, value: str) -> None:
    with transaction() as conn:
        conn.execute(
            "INSERT INTO settings(key,value,updated_at) VALUES(?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, value, _now()),
        )


def get_setting(key: str, default: str | None = None) -> str | None:
    row = get_conn().execute(
        "SELECT value FROM settings WHERE key=?", (key,)
    ).fetchone()
    return row["value"] if row else default


def audit(actor: str, action: str, detail: str = "") -> None:
    with transaction() as conn:
        conn.execute(
            "INSERT INTO audit_log(ts,actor,action,detail) VALUES(?,?,?,?)",
            (_now(), actor, action, detail),
        )


def log_event(level: str, event: str, detail: str = "") -> None:
    with transaction() as conn:
        conn.execute(
            "INSERT INTO stream_events(ts,level,event,detail) VALUES(?,?,?,?)",
            (_now(), level, event, detail),
        )