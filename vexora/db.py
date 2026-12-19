from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import aiosqlite


class Database:
    def __init__(self, path: str, owner_ids: frozenset[int]):
        self.path = path
        self.owner_ids = owner_ids
        self.conn: aiosqlite.Connection | None = None

    async def initialize(self) -> None:
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.execute("PRAGMA journal_mode=WAL")
        await self.conn.execute("PRAGMA foreign_keys=ON")
        await self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT NOT NULL DEFAULT '',
                language TEXT NOT NULL DEFAULT 'mix',
                first_seen REAL NOT NULL,
                last_seen REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS restrictions (
                user_id INTEGER PRIMARY KEY,
                action TEXT NOT NULL CHECK(action IN ('ban','mute','kick')),
                expires_at REAL,
                reason TEXT NOT NULL DEFAULT '',
                actor_id INTEGER NOT NULL,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS staff (
                user_id INTEGER PRIMARY KEY,
                role TEXT NOT NULL CHECK(role IN ('admin')),
                granted_by INTEGER NOT NULL,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                target_id INTEGER,
                details TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_panels (
                user_id INTEGER PRIMARY KEY,
                message_id INTEGER NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_starts (
                user_id INTEGER PRIMARY KEY,
                started_at REAL NOT NULL
            );
            """
        )
        await self.conn.commit()

    def _db(self) -> aiosqlite.Connection:
        if self.conn is None:
            raise RuntimeError("Database is not initialized")
        return self.conn

    async def save_user(self, user_id: int, username: str | None, first_name: str) -> None:
        now = time.time()
        await self._db().execute(
            """INSERT INTO users(user_id,username,first_name,first_seen,last_seen)
               VALUES(?,?,?,?,?)
               ON CONFLICT(user_id) DO UPDATE SET
                 username=excluded.username,
                 first_name=excluded.first_name,
                 last_seen=excluded.last_seen""",
            (user_id, username, first_name or "", now, now),
        )
        await self._db().commit()

    async def get_user(self, user_id: int) -> dict[str, Any] | None:
        cursor = await self._db().execute("SELECT * FROM users WHERE user_id=?", (user_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None

    async def register_start(self, user_id: int) -> bool:
        """Return True only for the first /start event recorded for a user."""
        cursor = await self._db().execute(
            "INSERT OR IGNORE INTO user_starts(user_id,started_at) VALUES(?,?)",
            (user_id, time.time()),
        )
        await self._db().commit()
        return cursor.rowcount == 1

    async def get_panel_message_id(self, user_id: int) -> int | None:
        cursor = await self._db().execute(
            "SELECT message_id FROM user_panels WHERE user_id=?", (user_id,)
        )
        row = await cursor.fetchone()
        return int(row["message_id"]) if row else None

    async def set_panel_message_id(self, user_id: int, message_id: int) -> None:
        await self._db().execute(
            """INSERT INTO user_panels(user_id,message_id,updated_at) VALUES(?,?,?)
               ON CONFLICT(user_id) DO UPDATE SET
                 message_id=excluded.message_id, updated_at=excluded.updated_at""",
            (user_id, message_id, time.time()),
        )
        await self._db().commit()

    async def clear_panel_message_id(self, user_id: int) -> None:
        await self._db().execute("DELETE FROM user_panels WHERE user_id=?", (user_id,))
        await self._db().commit()

    async def set_language(self, user_id: int, language: str) -> None:
        if language not in {"fa", "en", "mix"}:
            language = "mix"
        await self._db().execute("UPDATE users SET language=? WHERE user_id=?", (language, user_id))
        await self._db().commit()

    async def get_language(self, user_id: int) -> str:
        cursor = await self._db().execute("SELECT language FROM users WHERE user_id=?", (user_id,))
        row = await cursor.fetchone()
        return str(row["language"]) if row else "mix"

    async def get_role(self, user_id: int) -> str | None:
        if user_id in self.owner_ids:
            return "owner"
        cursor = await self._db().execute("SELECT role FROM staff WHERE user_id=?", (user_id,))
        row = await cursor.fetchone()
        return str(row["role"]) if row else None

    async def add_admin(self, user_id: int, actor_id: int) -> None:
        await self._db().execute(
            "INSERT INTO staff(user_id,role,granted_by,created_at) VALUES(?,'admin',?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET role='admin',granted_by=excluded.granted_by,created_at=excluded.created_at",
            (user_id, actor_id, time.time()),
        )
        await self._db().commit()

    async def remove_admin(self, user_id: int) -> None:
        await self._db().execute("DELETE FROM staff WHERE user_id=?", (user_id,))
        await self._db().commit()

    async def set_restriction(
        self, user_id: int, action: str, actor_id: int, reason: str = "",
        duration_seconds: int | None = None,
    ) -> None:
        if action not in {"ban", "mute", "kick"}:
            raise ValueError("Unsupported restriction")
        expires = time.time() + duration_seconds if duration_seconds is not None else None
        await self._db().execute(
            """INSERT INTO restrictions(user_id,action,expires_at,reason,actor_id,created_at)
               VALUES(?,?,?,?,?,?)
               ON CONFLICT(user_id) DO UPDATE SET
                 action=excluded.action, expires_at=excluded.expires_at,
                 reason=excluded.reason, actor_id=excluded.actor_id, created_at=excluded.created_at""",
            (user_id, action, expires, reason[:300], actor_id, time.time()),
        )
        await self._db().commit()

    async def clear_restriction(self, user_id: int) -> bool:
        cursor = await self._db().execute("DELETE FROM restrictions WHERE user_id=?", (user_id,))
        await self._db().commit()
        return cursor.rowcount > 0

    async def get_restriction(self, user_id: int) -> dict[str, Any] | None:
        cursor = await self._db().execute("SELECT * FROM restrictions WHERE user_id=?", (user_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        item = dict(row)
        if item["expires_at"] is not None and float(item["expires_at"]) <= time.time():
            await self.clear_restriction(user_id)
            return None
        return item

    async def counts(self) -> dict[str, int]:
        result: dict[str, int] = {}
        for key, query in {
            "users": "SELECT COUNT(*) AS n FROM users",
            "bans": "SELECT COUNT(*) AS n FROM restrictions WHERE action IN ('ban','kick')",
            "mutes": "SELECT COUNT(*) AS n FROM restrictions WHERE action='mute'",
            "admins": "SELECT COUNT(*) AS n FROM staff",
        }.items():
            cursor = await self._db().execute(query)
            row = await cursor.fetchone()
            result[key] = int(row["n"])
        result["owners"] = len(self.owner_ids)
        return result

    async def staff_list(self) -> list[dict[str, Any]]:
        cursor = await self._db().execute(
            """SELECT staff.user_id, staff.granted_by, staff.created_at,
                      users.username, users.first_name
               FROM staff LEFT JOIN users ON users.user_id=staff.user_id
               ORDER BY staff.created_at DESC LIMIT 20"""
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

    async def recent_users(self, limit: int = 12) -> list[dict[str, Any]]:
        cursor = await self._db().execute(
            "SELECT user_id,username,first_name,language,last_seen FROM users ORDER BY last_seen DESC LIMIT ?",
            (max(1, min(limit, 30)),),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

    async def audit_log(self, limit: int = 12) -> list[dict[str, Any]]:
        cursor = await self._db().execute(
            "SELECT actor_id,action,target_id,details,created_at FROM audit ORDER BY id DESC LIMIT ?",
            (max(1, min(limit, 30)),),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

    async def add_audit(self, actor_id: int, action: str, target_id: int | None, details: str = "") -> None:
        await self._db().execute(
            "INSERT INTO audit(actor_id,action,target_id,details,created_at) VALUES(?,?,?,?,?)",
            (actor_id, action[:50], target_id, details[:300], time.time()),
        )
        await self._db().commit()

    async def close(self) -> None:
        if self.conn is not None:
            await self.conn.close()
            self.conn = None
