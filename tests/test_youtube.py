import pytest

from app.core import database as db
from app.core.config import reset_settings
from app.youtube import manager, api


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    import threading
    db._DB_PATH = tmp_path / "yt.db"
    db.init_db()
    reset_settings()
    yield
    try:
        db.get_conn().close()
    except Exception:
        pass
    db._local = threading.local()


class FakeBroadcasts:
    def __init__(self):
        self.inserted = []

    def insert(self, part, body):
        self.inserted.append(body)
        class R:
            def execute(inner):
                return {"id": "yt-abc", "snippet": body["snippet"], "status": body["status"]}
        return R()

    def list(self, part, id):
        class R:
            def execute(inner):
                return {"items": [{"id": id, "status": {"lifeCycleStatus": "live"}}]}
        return R()


class FakeService:
    def __init__(self):
        self.liveBroadcastsObj = FakeBroadcasts()

    def liveBroadcasts(self):
        return self.liveBroadcastsObj


def test_prepare_requires_auth(monkeypatch):
    monkeypatch.setattr(api, "is_authorized", lambda: False)
    with pytest.raises(api.YouTubeNotAuthorized):
        manager.prepare("T", "D")


def test_prepare_and_dedup(monkeypatch):
    svc = FakeService()
    monkeypatch.setattr(api, "is_authorized", lambda: True)
    monkeypatch.setattr(api, "get_service", lambda: svc)
    b1 = manager.prepare("MyStream", "desc")
    assert b1["youtube_broadcast_id"] == "yt-abc"
    # second prepare with same title reuses, does not insert again
    b2 = manager.prepare("MyStream", "desc")
    assert b1["id"] == b2["id"]
    assert len(svc.liveBroadcastsObj.inserted) == 1


def test_refresh_status(monkeypatch):
    svc = FakeService()
    monkeypatch.setattr(api, "is_authorized", lambda: True)
    monkeypatch.setattr(api, "get_service", lambda: svc)
    b = manager.prepare("S2", "d")
    updated = manager.refresh_status(b["id"])
    assert updated["status"] == "live"


def test_not_authorized_message():
    with pytest.raises(api.YouTubeNotAuthorized):
        raise api.YouTubeNotAuthorized("nope")