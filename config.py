from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _owner_ids(raw: str) -> frozenset[int]:
    result: set[int] = set()
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        if not item.isdigit():
            raise ValueError("OWNER_IDS must contain numeric Telegram user IDs separated by commas")
        result.add(int(item))
    return frozenset(result)


@dataclass(frozen=True)
class Settings:
    bot_token: str
    owner_ids: frozenset[int]
    db_path: str
    log_level: str
    ip_capture_base_url: str
    ip_capture_port: int
    ip_capture_trust_proxy: bool

    @classmethod
    def from_env(cls) -> "Settings":
        token = os.getenv("BOT_TOKEN", "").strip()
        owners = _owner_ids(os.getenv("OWNER_IDS", ""))
        if not token or token == "PUT_YOUR_TELEGRAM_BOT_TOKEN_HERE":
            raise ValueError("Set BOT_TOKEN in .env before starting VEXORA")
        if not owners:
            raise ValueError("Set at least one numeric Telegram user ID in OWNER_IDS")
        db_path = os.getenv("DB_PATH", "./data/vexora.db").strip()
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        ip_capture_base_url = os.getenv("IP_CAPTURE_BASE_URL", "").strip().rstrip("/")
        ip_capture_port = int(os.getenv("IP_CAPTURE_PORT", "8080"))
        if not 1 <= ip_capture_port <= 65535:
            raise ValueError("IP_CAPTURE_PORT must be between 1 and 65535")
        if ip_capture_base_url:
            from urllib.parse import urlsplit
            base = urlsplit(ip_capture_base_url)
            if base.scheme != "https" or not base.netloc or base.path not in {"", "/"} or base.query or base.fragment:
                raise ValueError("IP_CAPTURE_BASE_URL must be a public HTTPS base URL")
        ip_capture_trust_proxy = os.getenv("IP_CAPTURE_TRUST_PROXY", "false").strip().lower() in {"1", "true", "yes", "on"}
        return cls(
            bot_token=token,
            owner_ids=owners,
            db_path=db_path,
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            ip_capture_base_url=ip_capture_base_url,
            ip_capture_port=ip_capture_port,
            ip_capture_trust_proxy=ip_capture_trust_proxy,
        )


settings = Settings.from_env()
