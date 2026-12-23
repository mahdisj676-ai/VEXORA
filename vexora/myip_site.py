from __future__ import annotations

import asyncio
import html
import ipaddress
import json
import logging
import os
import time
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp
from aiohttp import web

STATIC_DIR = Path(__file__).parent / "static"
STATIC_PAGE = STATIC_DIR / "myip.html"
STATIC_ASSETS = {
    "myip.v3.css": STATIC_DIR / "myip.v3.css",
    "myip.v3.js": STATIC_DIR / "myip.v3.js",
    "myip.v4.css": STATIC_DIR / "myip.v4.css",
    "myip.v4.js": STATIC_DIR / "myip.v4.js",
}
log = logging.getLogger("vexora.myip_site")


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _public_origin(value: str) -> tuple[str, str]:
    parsed = urlsplit(value.strip().rstrip("/"))
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("PUBLIC_SITE_ORIGIN must be an HTTPS origin without a path")
    return value.strip().rstrip("/"), parsed.netloc.lower()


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
    timeout = aiohttp.ClientTimeout(total=7, connect=3)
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
async def security_headers(request: web.Request, handler):
    response = await handler(request)
    is_asset = request.path.startswith("/assets/")
    if is_asset:
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    else:
        response.headers["Cache-Control"] = "no-store, no-cache, max-age=0, must-revalidate"
        response.headers["Pragma"] = "no-cache"

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Origin-Agent-Cluster"] = "?1"
    response.headers["X-DNS-Prefetch-Control"] = "off"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; "
        "base-uri 'none'; "
        "object-src 'none'; "
        "frame-ancestors 'none'; "
        "form-action 'self'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "upgrade-insecure-requests"
    )
    if request.app["trust_cloudflare"]:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


async def home(request: web.Request) -> web.Response:
    initial_ip = ""
    initial_version = ""
    initial_status = "در حال حاضر امکان تشخیص آی‌پی وجود ندارد."
    try:
        address = visitor_ip(request, request.app["trust_cloudflare"])
        initial_ip = address.compressed
        initial_version = f"IPv{address.version}"
        initial_status = "آی‌پی عمومی اتصال شما با موفقیت شناسایی شد."
    except ValueError:
        pass

    html_page = request.app["html_template"]
    html_page = html_page.replace("__INITIAL_IP__", html.escape(initial_ip, quote=True))
    html_page = html_page.replace("__INITIAL_VERSION__", html.escape(initial_version, quote=True))
    html_page = html_page.replace("__INITIAL_STATUS__", html.escape(initial_status))
    html_page = html_page.replace(
        "__REPORT_ENABLED__", "true" if request.app["report_enabled"] else "false"
    )
    return web.Response(text=html_page, content_type="text/html", charset="utf-8")


async def static_asset(request: web.Request) -> web.Response:
    name = request.match_info["name"]
    path = STATIC_ASSETS.get(name)
    if path is None or not path.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(path)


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

    origin = request.headers.get("Origin", "")
    try:
        origin_parts = urlsplit(origin)
        origin_value = f"{origin_parts.scheme}://{origin_parts.netloc}".lower()
    except ValueError:
        origin_value = ""

    expected_origin = request.app["public_origin"].lower()
    expected_host = request.app["public_host"]
    sec_fetch_site = request.headers.get("Sec-Fetch-Site", "").lower()
    if (
        origin_value != expected_origin
        or request.host.lower() != expected_host
        or (sec_fetch_site and sec_fetch_site != "same-origin")
    ):
        return web.json_response(
            {"ok": False, "message": "درخواست معتبر نیست؛ صفحه را دوباره باز کن."},
            status=403,
        )

    if request.content_type != "application/json":
        return web.json_response({"ok": False, "message": "درخواست معتبر نیست."}, status=415)

    try:
        payload = await request.json()
    except (ValueError, json.JSONDecodeError):
        return web.json_response({"ok": False, "message": "درخواست معتبر نیست."}, status=400)

    if not isinstance(payload, dict) or payload.get("consent") is not True:
        return web.json_response(
            {"ok": False, "message": "برای ارسال، ابتدا رضایت خودت را تأیید کن."},
            status=400,
        )

    try:
        address = visitor_ip(request, request.app["trust_cloudflare"])
    except ValueError as exc:
        return web.json_response({"ok": False, "message": str(exc)}, status=400)

    now = time.monotonic()
    ip_key = address.compressed
    async with request.app["report_lock"]:
        reports = request.app["last_reports"]
        cutoff = now - 600
        for key, sent_at in list(reports.items()):
            if sent_at <= cutoff:
                reports.pop(key, None)

        if ip_key in reports and now - reports[ip_key] < 60:
            return web.json_response(
                {"ok": False, "message": "این آی‌پی در ۶۰ ثانیهٔ گذشته ارسال شده است."},
                status=429,
            )

        global_reports = request.app["global_reports"]
        while global_reports and global_reports[0] <= now - 60:
            global_reports.popleft()
        if len(global_reports) >= 20:
            return web.json_response(
                {"ok": False, "message": "تعداد درخواست‌ها زیاد است؛ کمی بعد دوباره تلاش کن."},
                status=429,
            )

        if len(reports) >= 4096:
            oldest_key = next(iter(reports))
            reports.pop(oldest_key, None)
        reports[ip_key] = now
        global_reports.append(now)

    message = (
        "📩 <b>ارسال آی‌پی با رضایت بازدیدکننده</b>\n\n"
        f"🌐 آی‌پی عمومی: <code>{ip_key}</code>\n"
        f"نوع آدرس: IPv{address.version}\n"
        "منبع: myip.dabe27.ir\n\n"
        "بازدیدکننده با تأیید گزینهٔ رضایت و فشردن دکمه، ارسال این آی‌پی را تأیید کرده است."
    )

    try:
        sent = await request.app["telegram_sender"](
            request.app["bot_token"],
            request.app["owner_chat_id"],
            message,
        )
    except Exception as exc:
        log.warning("IP report delivery failed (%s)", type(exc).__name__)
        sent = False

    if not sent:
        async with request.app["report_lock"]:
            request.app["last_reports"].pop(ip_key, None)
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
    public_site_origin: str | None = None,
) -> web.Application:
    if trust_cloudflare is None:
        trust_cloudflare = _env_bool("IP_CAPTURE_TRUST_PROXY", False)

    if bot_token is None:
        bot_token = os.getenv("BOT_TOKEN", "").strip()
    if owner_chat_id is None:
        owner_chat_id = os.getenv("IP_REPORT_OWNER_ID", "9085965839").strip()
    if public_site_origin is None:
        public_site_origin = os.getenv(
            "PUBLIC_SITE_ORIGIN", "https://myip.dabe27.ir"
        ).strip()

    normalized_origin, public_host = _public_origin(public_site_origin)
    template = STATIC_PAGE.read_text(encoding="utf-8")

    app = web.Application(
        middlewares=[security_headers],
        client_max_size=1024,
    )
    app["trust_cloudflare"] = trust_cloudflare
    app["bot_token"] = bot_token
    app["owner_chat_id"] = owner_chat_id
    app["report_enabled"] = bool(bot_token and owner_chat_id.isdigit())
    app["telegram_sender"] = sender or telegram_sender
    app["public_origin"] = normalized_origin
    app["public_host"] = public_host
    app["html_template"] = template
    app["last_reports"] = {}
    app["global_reports"] = deque()
    app["report_lock"] = asyncio.Lock()
    app.router.add_get("/", home)
    app.router.add_get("/assets/{name}", static_asset)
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
        shutdown_timeout=3,
    )
