"""Authorization helpers for the Telegram bot.

Privileged commands are restricted to the configured numeric user ID.
Display names and usernames are never trusted for authorization.
"""
from __future__ import annotations

from app.core.config import get_settings


def is_authorized(user_id: int | str) -> bool:
    s = get_settings()
    if not s.telegram_allowed_user_id:
        return False
    try:
        return str(int(user_id)) == str(int(s.telegram_allowed_user_id))
    except (TypeError, ValueError):
        return False


def auth_denied_message() -> str:
    return "Unauthorized. This bot is restricted to the owner's Telegram user ID."