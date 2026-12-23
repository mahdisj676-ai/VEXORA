from __future__ import annotations

import ipaddress
import json
import os
from pathlib import Path

from aiohttp import web

STATIC_PAGE = Path(__file__).parent / "static" / "myip.html"


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def visitor_ip(request: web.Request, trust_cloudflare: bool) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    """Resolve the public visitor IP without storing it.

    When Cloudflare Tunnel is enabled, trust only Cloudflare's documented
    CF-Connecting-IP header. Otherwise use the direct TCP peer address.
    """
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
        }
    except ValueError as exc:
        initial_data = {"ok": False, "message": str(exc)}

    # Embed the visitor IP into this no-store HTML response so the browser
    # does not need a second network round-trip on the initial page load.
    payload = json.dumps(initial_data, ensure_ascii=False)
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    html = STATIC_PAGE.read_text(encoding="utf-8").replace(
        "/*__VEXORA_INITIAL_IP__*/", payload
    )
    return web.Response(text=html, content_type="text/html", charset="utf-8")


async def get_ip(request: web.Request) -> web.Response:
    trust_cloudflare = request.app["trust_cloudflare"]
    try:
        address = visitor_ip(request, trust_cloudflare)
    except ValueError as exc:
        return web.json_response(
            {"ok": False, "message": str(exc)},
            status=400,
        )

    # The visitor IP is returned to the same browser request only.
    # It is not written to a database, file, or application log.
    return web.json_response(
        {
            "ok": True,
            "ip": address.compressed,
            "version": f"IPv{address.version}",
        }
    )


async def health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "service": "myip-site"})


def create_app(trust_cloudflare: bool | None = None) -> web.Application:
    if trust_cloudflare is None:
        trust_cloudflare = _env_bool("IP_CAPTURE_TRUST_PROXY", False)

    app = web.Application(
        middlewares=[privacy_headers],
        client_max_size=16 * 1024,
    )
    app["trust_cloudflare"] = trust_cloudflare
    app.router.add_get("/", home)
    app.router.add_get("/api/ip", get_ip)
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
