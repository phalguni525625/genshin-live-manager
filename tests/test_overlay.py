from app.core import overlay


def test_placeholder_not_public_ready(monkeypatch):
    cfg = dict(overlay.DEFAULTS)
    cfg["donation_panel_enabled"] = True
    ready, problems = overlay.is_public_ready(cfg)
    assert not ready
    assert any("placeholder" in p.lower() for p in problems)


def test_disabled_panel_is_ready():
    cfg = dict(overlay.DEFAULTS)
    cfg["donation_panel_enabled"] = False
    ready, problems = overlay.is_public_ready(cfg)
    assert ready and problems == []


def test_real_assets_ready():
    cfg = dict(overlay.DEFAULTS)
    cfg["donation_panel_enabled"] = True
    cfg["upi_qr_image"] = "assets/payment/upi_qr_real.png"
    cfg["telegram_username"] = "@realuser"
    ready, problems = overlay.is_public_ready(cfg)
    assert ready and problems == []


def test_load_overlay_defaults():
    cfg = overlay.load_overlay()
    assert "channel_name" in cfg and "telegram_username" in cfg