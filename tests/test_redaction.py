import logging
from app.core.logging import RedactingFormatter


def _fmt(msg):
    rec = logging.LogRecord("t", logging.INFO, __file__, 1, msg, None, None)
    return RedactingFormatter("%(message)s").format(rec)


def test_redacts_password():
    out = _fmt("connecting with password=supersecret123")
    assert "supersecret123" not in out
    assert "REDACTED" in out


def test_redacts_token():
    out = _fmt("Authorization: Bearer abc.def.ghi")
    assert "abc.def.ghi" not in out


def test_redacts_api_key():
    out = _fmt("api_key=ZZZ999 failed")
    assert "ZZZ999" not in out
    assert "REDACTED" in out


def test_normal_message_untouched():
    out = _fmt("stream started normally")
    assert out == "stream started normally"