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
        return cls(
            bot_token=token,
            owner_ids=owners,
            db_path=db_path,
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )


settings = Settings.from_env()
