"""Overlay branding loaded from a JSON file so it is editable without code changes."""
from __future__ import annotations

import json
from pathlib import Path

from app.core.config import BASE_DIR, get_settings

OVERLAY_CONFIG = BASE_DIR / "config" / "overlay.json"

DEFAULTS = {
    "channel_name": "Genshin Live",
    "telegram_username": "@your_telegram_placeholder",
    "donation_label": "Support the stream",
    "upi_qr_image": "assets/payment/upi_qr_placeholder.png",
    "donation_panel_enabled": False,
    "accent_color": "#5e81ac",
}


def load_overlay() -> dict:
    cfg = dict(DEFAULTS)
    s = get_settings()
    cfg["channel_name"] = s.channel_name or cfg["channel_name"]
    cfg["telegram_username"] = s.telegram_username or cfg["telegram_username"]
    cfg["upi_qr_image"] = s.upi_qr_image or cfg["upi_qr_image"]
    cfg["donation_panel_enabled"] = bool(s.donation_panel_enabled)
    if OVERLAY_CONFIG.exists():
        try:
            cfg.update(json.loads(OVERLAY_CONFIG.read_text(encoding="utf-8")))
        except Exception:
            pass
    return cfg


def save_overlay(cfg: dict) -> None:
    OVERLAY_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    OVERLAY_CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def is_public_ready(cfg: dict) -> tuple[bool, list[str]]:
    """Donation panel may only go public with a real, verified QR + username."""
    problems = []
    if cfg.get("donation_panel_enabled"):
        if "placeholder" in str(cfg.get("upi_qr_image", "")).lower():
            problems.append("UPI QR is still a placeholder.")
        if "placeholder" in str(cfg.get("telegram_username", "")).lower():
            problems.append("Telegram username is still a placeholder.")
    return (len(problems) == 0), problems