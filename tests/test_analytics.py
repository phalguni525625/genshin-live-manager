import threading
import pytest

from app.core import database as db
from app.core.config import reset_settings
from app.analytics import report as R


@pytest.fixture(autouse=True)
def fresh(tmp_path):
    db._DB_PATH = tmp_path / "an.db"
    db.init_db()
    reset_settings()
    yield
    try:
        db.get_conn().close()
    except Exception:
        pass
    db._local = threading.local()


def test_missing_analytics_not_zero():
    rep = R.build_report("nope")
    assert rep["analytics_available"] is False
    assert rep["analytics"] == {}


def test_snapshot_roundtrip():
    R.save_snapshot("b1", {"views": 10, "watch_time": 3600})
    snap = R.latest_snapshot("b1")
    assert snap["views"] == 10


def test_report_includes_recording():
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO broadcasts(id,title,privacy,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
            ("b1", "T", "private", "complete", "2026-01-01", "2026-01-01"),
        )
        conn.execute(
            "INSERT INTO recordings(id,broadcast_id,path,size_bytes,container,status,started_at) VALUES(?,?,?,?,?,?,?)",
            ("r1", "b1", "C:/x.mkv", 1234, "mkv", "complete", "2026-01-01"),
        )
    rep = R.build_report("b1")
    assert rep["broadcast"]["title"] == "T"
    assert rep["recording"]["size_bytes"] == 1234
    txt = R.format_report_text(rep)
    assert "T" in txt and "1234" in txt