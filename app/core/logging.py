"""Central logging setup with secret redaction."""
from __future__ import annotations

import logging
import re

_SECRET_PATTERNS = [
    re.compile(r"(password|passwd|pwd)\s*[=:]\s*\S+", re.IGNORECASE),
    re.compile(r"(token|secret|api[_-]?key)\s*[=:]\s*\S+", re.IGNORECASE),
    re.compile(r"Bearer\s+\S+", re.IGNORECASE),
]


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        for pat in _SECRET_PATTERNS:
            msg = pat.sub("***REDACTED***", msg)
        return msg


def setup_logging(level: int = logging.INFO) -> None:
    from app.core.config import BASE_DIR

    log_dir = BASE_DIR / "data" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(level)
    for h in list(root.handlers):
        root.removeHandler(h)

    fmt = RedactingFormatter(
        "%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)

    fh = logging.FileHandler(log_dir / "genshin-live.log", encoding="utf-8")
    fh.setFormatter(fmt)
    root.addHandler(fh)