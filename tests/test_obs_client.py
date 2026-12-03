import base64
import hashlib

from app.obs.client import _auth_secret, _auth_response, ObsClient


def test_auth_secret_deterministic():
    s1 = _auth_secret("pw", "salt123")
    s2 = _auth_secret("pw", "salt123")
    assert s1 == s2
    expected = base64.b64encode(hashlib.sha256(b"pwsalt123").digest()).decode()
    assert s1 == expected


def test_auth_response_deterministic():
    r = _auth_response("secret", "challenge")
    expected = base64.b64encode(hashlib.sha256(b"secretchallenge").digest()).decode()
    assert r == expected


def test_client_url_uses_localhost():
    c = ObsClient(host="127.0.0.1", port=4455, password="x")
    assert c.url == "ws://127.0.0.1:4455"


def test_client_never_exposes_password_in_url():
    c = ObsClient(host="127.0.0.1", port=4455, password="supersecret")
    assert "supersecret" not in c.url