import json
from datetime import datetime, timedelta, timezone

import pytest

from app.core import database as db
from app.core.config import get_settings, reset_settings
from app.approvals import workflow


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    db._DB_PATH = tmp_path / "test.db"
    db.init_db()
    reset_settings()
    yield
    try:
        db.get_conn().close()
    except Exception:
        pass
    db._local = __import__("threading").local()


def test_config_defaults():
    s = get_settings()
    assert s.gl_host == "127.0.0.1"
    assert s.approval_ttl_seconds == 900
    assert len(s.youtube_scope_list) >= 1


def test_db_persistence():
    db.set_setting("foo", "bar")
    assert db.get_setting("foo") == "bar"
    db.set_setting("foo", "baz")
    assert db.get_setting("foo") == "baz"


def test_approval_lifecycle():
    ap = workflow.create_approval("go_live", "bc123", {"title": "Test"})
    assert ap["status"] == "pending"
    ok, msg = workflow.decide_approval(ap["id"], True, "user1", expected_target="bc123")
    assert ok and "approved" in msg
    assert workflow.get_approval(ap["id"])["status"] == "approved"


def test_approval_target_mismatch():
    ap = workflow.create_approval("go_live", "bc123")
    ok, msg = workflow.decide_approval(ap["id"], True, "user1", expected_target="different")
    assert not ok and "mismatch" in msg.lower()


def test_approval_expiry():
    ap = workflow.create_approval("go_live", "bc123")
    conn = db.get_conn()
    past = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
    conn.execute("UPDATE approvals SET expires_at=? WHERE id=?", (past, ap["id"]))
    conn.commit()
    ok, msg = workflow.decide_approval(ap["id"], True, "user1", expected_target="bc123")
    assert not ok and "expired" in msg.lower()
    assert workflow.get_approval(ap["id"])["status"] == "expired"


def test_double_decide_rejected():
    ap = workflow.create_approval("go_live", "bc123")
    workflow.decide_approval(ap["id"], True, "user1", expected_target="bc123")
    ok, msg = workflow.decide_approval(ap["id"], True, "user1", expected_target="bc123")
    assert not ok and "already" in msg.lower()


def test_audit_and_events():
    db.audit("tester", "did.thing", "detail")
    db.log_event("INFO", "connected", "obs")
    rows = db.get_conn().execute("SELECT * FROM audit_log").fetchall()
    assert len(rows) == 1 and rows[0]["action"] == "did.thing"