from __future__ import annotations

import ipaddress
import logging
import secrets
import time
from collections.abc import Mapping
from urllib.parse import urlsplit

from aiohttp import web
from aiogram import Bot

log = logging.getLogger("vexora.ip_capture")


def proxy_client_ip(headers: Mapping[str, str]) -> str | None:
    """Return Cloudflare's visitor IP header, falling back to a trusted local proxy header."""
    return headers.get("CF-Connecting-IP") or headers.get("X-Real-IP")


def resolve_public_client_ip(
    remote: str | None,
    real_ip: str | None = None,
    trust_proxy: bool = False,
) -> str:
    """Resolve the visitor's public IP, trusting proxy headers only when configured."""
    candidate = real_ip.strip() if trust_proxy and real_ip else (remote or "").strip()
    if not candidate or "," in candidate:
        raise ValueError("The visitor IP address could not be determined")
    try:
        address = ipaddress.ip_address(candidate)
    except ValueError as exc:
        raise ValueError("The visitor IP address was invalid") from exc
    if not address.is_global:
        raise ValueError("The detected address is not a public IP address")
    return address.compressed


class IPCapture:
    """One-time, consent-based public-IP lookup that returns the result to the user."""

    TOKEN_TTL_SECONDS = 120

    def __init__(
        self,
        bot: Bot,
        base_url: str,
        port: int = 8080,
        trust_proxy: bool = False,
    ) -> None:
        self.bot = bot
        self.base_url = base_url.rstrip("/")
        self.port = port
        self.trust_proxy = trust_proxy
        self.bot_username: str | None = None
        self._pending: dict[str, tuple[int, float]] = {}
        self._runner: web.AppRunner | None = None
        self._ready = False

        if self.base_url:
            parsed = urlsplit(self.base_url)
            if parsed.scheme != "https" or not parsed.netloc or parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
                raise ValueError("IP_CAPTURE_BASE_URL must be a public HTTPS base URL")

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self._ready)

    def create_url(self, user_id: int) -> str | None:
        if not self.enabled:
            return None
        now = time.monotonic()
        self._pending = {
            token: value
            for token, value in self._pending.items()
            if value[1] > now
        }
        token = secrets.token_urlsafe(32)
        self._pending[token] = (int(user_id), now + self.TOKEN_TTL_SECONDS)
        return f"{self.base_url}/my-ip/{token}"

    async def start(self, bot_username: str | None) -> None:
        self.bot_username = bot_username
        if not self.base_url:
            log.info("My IP endpoint is disabled: IP_CAPTURE_BASE_URL is not configured")
            return

        app = web.Application(client_max_size=1024)
        app.router.add_get("/", self._maintenance)
        app.router.add_get("/my-ip/{token}", self._maintenance)
        self._runner = web.AppRunner(app, access_log=None)
        await self._runner.setup()
        site = web.TCPSite(self._runner, host="0.0.0.0", port=self.port)
        await site.start()
        self._ready = True
        log.info("My IP endpoint listening on container port %s", self.port)

    async def close(self) -> None:
        self._ready = False
        if self._runner is not None:
            await self._runner.cleanup()
            self._runner = None
        self._pending.clear()

    async def _maintenance(self, request: web.Request) -> web.Response:
        """Keep the hostname and tunnel online while showing a maintenance notice."""
        return web.Response(
            text="با عرض پوزش، این سرویس فعلاً در دسترس نیست.\nبه‌زودی دوباره فعال می‌شود.",
            content_type="text/plain",
            charset="utf-8",
            status=200,
            headers={"Cache-Control": "no-store, max-age=0"},
        )

    async def _handle_request(self, request: web.Request) -> web.Response:
        token = request.match_info.get("token", "")
        pending = self._pending.pop(token, None)
        if pending is None or pending[1] <= time.monotonic():
            headers = {"Cache-Control": "no-store, max-age=0"}
            if self.bot_username:
                headers["Location"] = f"https://t.me/{self.bot_username}"
                return web.Response(status=302, body=b"", headers=headers)
            return web.Response(status=204, body=b"", headers=headers)

        user_id, _expires_at = pending
        try:
            visitor_ip = resolve_public_client_ip(
                request.remote,
                proxy_client_ip(request.headers),
                trust_proxy=self.trust_proxy,
            )
            message = (
                "🌍 <b>YOUR PUBLIC IP ADDRESS</b>\n"
                f"<code>{visitor_ip}</code>\n\n"
                "This is the public IP address visible to VEXORA for the network you are using. "
                "A VPN or proxy may change it. This result was sent only to this chat and was not saved."
            )
        except ValueError as exc:
            message = (
                "⚠️ <b>MY IP CHECK COULD NOT COMPLETE</b>\n"
                f"{str(exc)}\n"
                "Please check that Cloudflare Tunnel forwards the CF-Connecting-IP visitor header correctly."
            )

        try:
            await self.bot.send_message(user_id, message, disable_web_page_preview=True)
        except Exception as exc:
            log.warning("Could not send My IP result to Telegram user %s (%s)", user_id, type(exc).__name__)

        headers = {"Cache-Control": "no-store, max-age=0"}
        if self.bot_username:
            headers["Location"] = f"https://t.me/{self.bot_username}"
            return web.Response(status=302, body=b"", headers=headers)
        return web.Response(status=204, body=b"", headers=headers)
