from __future__ import annotations

import ipaddress
import json
import logging
import os
import time
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp
from aiohttp import web

STATIC_PAGE = Path(__file__).parent / "static" / "myip.html"
log = logging.getLogger("vexora.myip_site")


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def visitor_ip(request: web.Request, trust_cloudflare: bool) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    """Resolve the public visitor IP without storing it."""
    if trust_cloudflare:
        candidate = request.headers.get("CF-Connecting-IP", "").strip()
        if not candidate:
            raise ValueError("سرور نتوانست آی‌پی ارسالی از Cloudflare را تشخیص دهد.")
    else:
        candidate = (request.remote or "").strip()

    if not candidate or "," in candidate:
        raise ValueError("آدرس آی‌پی قابل تشخیص نیست.")

    try:
        address = ipaddress.ip_address(candidate)
    except ValueError as exc:
        raise ValueError("آدرس آی‌پی معتبر نیست.") from exc

    if not address.is_global:
        raise ValueError("آدرس شناسایی‌شده، آی‌پی عمومی نیست.")

    return address


async def telegram_sender(bot_token: str, chat_id: str, message: str) -> bool:
    """Send an explicitly consented IP report through the existing VEXORA bot."""
    if not bot_token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    timeout = aiohttp.ClientTimeout(total=8, connect=4)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                url,
                json={
                    "chat_id": chat_id,
                    "text": message,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
            ) as response:
                if response.status != 200:
                    return False
                result = await response.json(content_type=None)
                return result.get("ok") is True
    except (aiohttp.ClientError, TimeoutError, ValueError):
        return False


@web.middleware
async def privacy_headers(request: web.Request, handler):
    response = await handler(request)
    response.headers["Cache-Control"] = "no-store, no-cache, max-age=0, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; "
        "style-src 'unsafe-inline'; "
        "script-src 'unsafe-inline'; "
        "connect-src 'self'; "
        "img-src 'self' data:; "
        "base-uri 'none'; "
        "form-action 'none'; "
        "frame-ancestors 'none'"
    )
    return response


async def home(request: web.Request) -> web.Response:
    if not STATIC_PAGE.is_file():
        raise web.HTTPInternalServerError(text="صفحهٔ اصلی سایت پیدا نشد.")

    try:
        address = visitor_ip(request, request.app["trust_cloudflare"])
        initial_data = {
            "ok": True,
            "ip": address.compressed,
            "version": f"IPv{address.version}",
            "can_send_report": request.app["report_enabled"],
        }
    except ValueError as exc:
        initial_data = {
            "ok": False,
            "message": str(exc),
            "can_send_report": request.app["report_enabled"],
        }

    # The IP is embedded in the no-store HTML response; no second initial request.
    payload = json.dumps(initial_data, ensure_ascii=False)
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    html = STATIC_PAGE.read_text(encoding="utf-8").replace(
        "/*__VEXORA_INITIAL_IP__*/", payload
    )
    return web.Response(text=html, content_type="text/html", charset="utf-8")


async def get_ip(request: web.Request) -> web.Response:
    try:
        address = visitor_ip(request, request.app["trust_cloudflare"])
    except ValueError as exc:
        return web.json_response({"ok": False, "message": str(exc)}, status=400)

    return web.json_response(
        {"ok": True, "ip": address.compressed, "version": f"IPv{address.version}"}
    )


async def send_ip_to_owner(request: web.Request) -> web.Response:
    """Send the visitor IP only after an explicit same-origin consent action."""
    if not request.app["report_enabled"]:
        return web.json_response(
            {"ok": False, "message": "ارسال آی‌پی فعلاً فعال نیست."},
            status=503,
        )

    # Browser fetch POSTs include Origin. Reject cross-origin submissions.
    origin = request.headers.get("Origin", "")
    try:
        origin_host = urlsplit(origin).netloc.lower()
    except ValueError:
        origin_host = ""
    if not origin_host or origin_host != request.host.lower():
        return web.json_response(
            {"ok": False, "message": "درخواست معتبر نیست؛ صفحه را دوباره باز کن."},
            status=403,
        )

    if request.content_type != "application/json":
        return web.json_response(
            {"ok": False, "message": "درخواست معتبر نیست."},
            status=415,
        )

    try:
        payload = await request.json()
    except (ValueError, json.JSONDecodeError):
        return web.json_response(
            {"ok": False, "message": "درخواست معتبر نیست."},
            status=400,
        )

    if not isinstance(payload, dict) or payload.get("consent") is not True:
        return web.json_response(
            {"ok": False, "message": "برای ارسال، ابتدا رضایت خودت را تأیید کن."},
            status=400,
        )

    try:
        address = visitor_ip(request, request.app["trust_cloudflare"])
    except ValueError as exc:
        return web.json_response({"ok": False, "message": str(exc)}, status=400)

    # Per-public-IP cooldown limits accidental repeated taps and simple spam.
    now = time.monotonic()
    last_reports = request.app["last_reports"]
    last_reports = {
        ip: sent_at for ip, sent_at in last_reports.items()
        if sent_at > now - 600
    }
    request.app["last_reports"] = last_reports
    last_sent = last_reports.get(address.compressed)
    if last_sent is not None and now - last_sent < 60:
        return web.json_response(
            {"ok": False, "message": "این آی‌پی همین چند لحظهٔ پیش ارسال شده؛ کمی بعد دوباره تلاش کن."},
            status=429,
        )

    last_reports[address.compressed] = now
    message = (
        "📩 <b>ارسال آی‌پی با رضایت بازدیدکننده</b>\n\n"
        f"🌐 آی‌پی عمومی: <code>{address.compressed}</code>\n"
        f"نوع آدرس: IPv{address.version}\n"
        "منبع: myip.dabe27.ir\n\n"
        "بازدیدکننده با تأیید گزینهٔ رضایت و فشردن دکمه، ارسال این آی‌پی را تأیید کرده است."
    )

    sender = request.app["telegram_sender"]
    try:
        sent = await sender(
            request.app["bot_token"],
            request.app["owner_chat_id"],
            message,
        )
    except Exception as exc:
        log.warning("IP report delivery failed (%s)", type(exc).__name__)
        sent = False

    if not sent:
        # Permit retry after a transient Telegram/API failure.
        last_reports.pop(address.compressed, None)
        return web.json_response(
            {"ok": False, "message": "ارسال به تلگرام انجام نشد. مالک باید ابتدا ربات VEXORA را Start کرده باشد."},
            status=502,
        )

    return web.json_response(
        {"ok": True, "message": "آی‌پی با موفقیت برای مالک VEXORA ارسال شد."}
    )


async def health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "service": "myip-site"})


def create_app(
    trust_cloudflare: bool | None = None,
    *,
    bot_token: str | None = None,
    owner_chat_id: str | None = None,
    sender=None,
) -> web.Application:
    if trust_cloudflare is None:
        trust_cloudflare = _env_bool("IP_CAPTURE_TRUST_PROXY", False)

    if bot_token is None:
        bot_token = os.getenv("BOT_TOKEN", "").strip()
    if owner_chat_id is None:
        owner_chat_id = os.getenv("IP_REPORT_OWNER_ID", "9085965839").strip()

    app = web.Application(
        middlewares=[privacy_headers],
        client_max_size=16 * 1024,
    )
    app["trust_cloudflare"] = trust_cloudflare
    app["bot_token"] = bot_token
    app["owner_chat_id"] = owner_chat_id
    app["report_enabled"] = bool(bot_token and owner_chat_id.isdigit())
    app["telegram_sender"] = sender or telegram_sender
    app["last_reports"] = {}
    app.router.add_get("/", home)
    app.router.add_get("/api/ip", get_ip)
    app.router.add_post("/api/send-to-owner", send_ip_to_owner)
    app.router.add_get("/healthz", health)
    return app


if __name__ == "__main__":
    port = int(os.getenv("MYIP_PORT", "8080"))
    web.run_app(
        create_app(),
        host="0.0.0.0",
        port=port,
        access_log=None,
    )
