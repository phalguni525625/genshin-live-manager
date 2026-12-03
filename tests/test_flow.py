import asyncio
import threading

import pytest

from app.core import database as db
from app.core.config import reset_settings
from app.approvals import flow, workflow
from app.youtube import manager as yt_manager
from app.youtube import api
from app.obs import client as obs_client


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    db._DB_PATH = tmp_path / "flow.db"
    db.init_db()
    reset_settings()
    yield
    try:
        db.get_conn().close()
    except Exception:
        pass
    db._local = threading.local()


class FakeBroadcasts:
    def insert(self, part, body):
        class R:
            def execute(inner):
                return {"id": "yt-1", "snippet": body["snippet"], "status": body["status"]}
        return R()


class FakeService:
    def liveBroadcasts(self):
        return FakeBroadcasts()


class FakeObs:
    def __init__(self, *a, **k):
        pass
    async def connect(self): pass
    async def set_current_scene(self, n): pass
    async def start_recording(self): pass
    async def get_record_status(self): return {"outputActive": True}
    async def start_streaming(self): pass
    async def get_stream_status(self): return {"outputActive": True}
    async def stop_streaming(self): return {"outputActive": False}
    async def stop_recording(self): return {"outputActive": False}
    async def close(self): pass


def _prep(monkeypatch):
    monkeypatch.setattr(api, "is_authorized", lambda: True)
    monkeypatch.setattr(api, "get_service", lambda: FakeService())
    monkeypatch.setattr(obs_client, "ObsClient", FakeObs)
    return flow.prepare("Title", "Desc")


def test_prepare_creates_pending_approval(monkeypatch):
    res = _prep(monkeypatch)
    assert res["approval"]["status"] == "pending"
    assert res["broadcast"]["status"] == "created"


def test_start_requires_matching_approval(monkeypatch):
    res = _prep(monkeypatch)
    bid = res["broadcast"]["id"]
    # approval created for a DIFFERENT target -> rejected
    wrong_ap = workflow.create_approval("go_live", "other-target")["id"]
    with pytest.raises(flow.FlowError):
        asyncio.run(flow.start(bid, wrong_ap, "u"))
    # correct flow: fresh approval for the right target
    aid2 = workflow.create_approval("go_live", bid)["id"]
    out = asyncio.run(flow.start(bid, aid2, "u"))
    assert out["broadcast"] == bid


def test_start_rejected_if_already_live(monkeypatch):
    res = _prep(monkeypatch)
    bid = res["broadcast"]["id"]
    yt_manager.mark_live(bid)
    aid = workflow.create_approval("go_live", bid)["id"]
    with pytest.raises(flow.FlowError):
        asyncio.run(flow.start(bid, aid, "u"))


def test_stop_requires_approval(monkeypatch):
    res = _prep(monkeypatch)
    bid = res["broadcast"]["id"]
    stop_ap = flow.request_stop(bid)
    out = asyncio.run(flow.stop(bid, stop_ap["id"], "u"))
    assert "stream" in out and "recording" in out
    assert yt_manager.get(bid)["status"] == "complete"