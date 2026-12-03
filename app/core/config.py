"""Application configuration loaded from environment / .env file."""
from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Local server
    gl_host: str = "127.0.0.1"
    gl_port: int = 8000

    # OBS WebSocket
    obs_ws_host: str = "127.0.0.1"
    obs_ws_port: int = 4455
    obs_ws_password: str = ""

    # YouTube / Google
    google_client_secrets_file: str = "config/client_secret.json"
    youtube_scopes: str = (
        "https://www.googleapis.com/auth/youtube,"
        "https://www.googleapis.com/auth/youtube.readonly,"
        "https://www.googleapis.com/auth/yt-analytics.readonly"
    )

    # Telegram
    telegram_bot_token: str = ""
    telegram_allowed_user_id: str = ""

    # Overlay / branding
    channel_name: str = "Genshin Live"
    telegram_username: str = "@your_telegram_placeholder"
    upi_payment_uri: str = ""
    upi_qr_image: str = "assets/payment/upi_qr_placeholder.png"
    donation_panel_enabled: bool = False

    # Recording
    recording_dir: str = "data/recordings"
    min_free_disk_gb: float = 5.0

    # Approval
    approval_ttl_seconds: int = 900

    @property
    def youtube_scope_list(self) -> list[str]:
        return [s.strip() for s in self.youtube_scopes.split(",") if s.strip()]

    def path(self, value: str) -> Path:
        p = Path(value)
        return p if p.is_absolute() else (BASE_DIR / p)


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings() -> None:
    global _settings
    _settings = None