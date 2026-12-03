import threading
import pytest

from app.core import database as db
from app.core.config import reset_settings, get_settings
from bot import bot
from bot.auth import is_authorized


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch):
    db._DB_PATH = tmp_path / "bot.db"
    db.init_db()
    reset_settings()
    yield
    try:
        db.get_conn().close()
    except Exception:
        pass
    db._local = threading.local()


def test_help_is_public():
    out = bot.handle_command("/start", "", user_id=999)
    assert "Genshin Live Manager" in out


def test_unauthorized_user_blocked(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "telegram_allowed_user_id", "12345")
    out = bot.handle_command("/status", "", user_id=999)
    assert "Unauthorized" in out


def test_authorized_user_allowed(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "telegram_allowed_user_id", "12345")
    out = bot.handle_command("/recording", "", user_id=12345)
    assert "Recording dir" in out


def test_auth_numeric_only(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "telegram_allowed_user_id", "12345")
    assert is_authorized(12345)
    assert not is_authorized("12345abc")
    assert not is_authorized(999)


def test_no_token_local_mode():
    # default settings have no token
    assert bot.enabled() is False