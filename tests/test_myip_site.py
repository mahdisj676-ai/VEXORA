import pytest
from aiohttp.test_utils import TestClient, TestServer

from vexora.myip_site import create_app

ORIGIN = "https://myip.dabe27.ir"
HOST_HEADERS = {"Host": "myip.dabe27.ir"}


@pytest.mark.asyncio
async def test_home_is_persian_rtl_uses_local_assets_and_embeds_initial_ip():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        response = await client.get(
            "/",
            headers={**HOST_HEADERS, "CF-Connecting-IP": "1.1.1.1"},
        )
        body = await response.text()
        assert response.status == 200
        assert 'lang="fa"' in body
        assert 'dir="rtl"' in body
        assert 'data-ip="1.1.1.1"' in body
        assert 'data-ip-version="IPv4"' in body
        assert "/assets/myip.v4.css" in body
        assert "/assets/myip.v4.js" in body
        assert "<style>" not in body
        assert "<script>" not in body
        assert response.headers["Cache-Control"].startswith("no-store")
        assert "default-src 'none'" in response.headers["Content-Security-Policy"]
        assert "unsafe-inline" not in response.headers["Content-Security-Policy"]
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["Referrer-Policy"] == "no-referrer"
        assert response.headers["Strict-Transport-Security"] == "max-age=31536000"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_static_assets_are_cached_and_served_locally():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        css = await client.get("/assets/myip.v4.css")
        js = await client.get("/assets/myip.v4.js")
        assert css.status == 200
        assert js.status == 200
        assert "max-age=31536000" in css.headers["Cache-Control"]
        assert "immutable" in js.headers["Cache-Control"]
        assert "fonts.googleapis.com" not in await css.text()
        assert 'fetch("/api/ip"' in await js.text()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_api_returns_cloudflare_visitor_ip():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        response = await client.get("/api/ip", headers={"CF-Connecting-IP": "1.1.1.1"})
        data = await response.json()
        assert response.status == 200
        assert data == {"ok": True, "ip": "1.1.1.1", "version": "IPv4"}
        assert response.headers["Cache-Control"].startswith("no-store")
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_api_rejects_missing_or_private_cloudflare_ip():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        missing = await client.get("/api/ip")
        private = await client.get("/api/ip", headers={"CF-Connecting-IP": "10.0.0.4"})
        assert missing.status == 400
        assert private.status == 400
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_health_endpoint():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        response = await client.get("/healthz")
        assert response.status == 200
        assert await response.json() == {"ok": True, "service": "myip-site"}
        assert response.headers["Cache-Control"].startswith("no-store")
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_send_requires_explicit_same_origin_consent():
    sent = []

    async def fake_sender(bot_token, chat_id, message):
        sent.append((bot_token, chat_id, message))
        return True

    app = create_app(
        trust_cloudflare=True,
        bot_token="test-token",
        owner_chat_id="9085965839",
        sender=fake_sender,
    )
    client = TestClient(TestServer(app))
    await client.start_server()
    try:
        response = await client.post(
            "/api/send-to-owner",
            json={"consent": True},
            headers={
                **HOST_HEADERS,
                "CF-Connecting-IP": "8.8.4.4",
                "Origin": ORIGIN,
                "Sec-Fetch-Site": "same-origin",
            },
        )
        data = await response.json()
        assert response.status == 200
        assert data["ok"] is True
        assert len(sent) == 1
        assert sent[0][0] == "test-token"
        assert sent[0][1] == "9085965839"
        assert "8.8.4.4" in sent[0][2]
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_send_rejects_missing_consent_and_cross_origin():
    sent = []

    async def fake_sender(*args):
        sent.append(args)
        return True

    app = create_app(
        trust_cloudflare=True,
        bot_token="test-token",
        owner_chat_id="9085965839",
        sender=fake_sender,
    )
    client = TestClient(TestServer(app))
    await client.start_server()
    try:
        no_consent = await client.post(
            "/api/send-to-owner",
            json={"consent": False},
            headers={**HOST_HEADERS, "CF-Connecting-IP": "8.8.4.4", "Origin": ORIGIN},
        )
        cross_origin = await client.post(
            "/api/send-to-owner",
            json={"consent": True},
            headers={
                **HOST_HEADERS,
                "CF-Connecting-IP": "8.8.4.4",
                "Origin": "https://attacker.example",
            },
        )
        assert no_consent.status == 400
        assert cross_origin.status == 403
        assert sent == []
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_send_is_rate_limited_per_ip():
    sent = []

    async def fake_sender(*args):
        sent.append(args)
        return True

    app = create_app(
        trust_cloudflare=True,
        bot_token="test-token",
        owner_chat_id="9085965839",
        sender=fake_sender,
    )
    client = TestClient(TestServer(app))
    await client.start_server()
    try:
        headers = {
            **HOST_HEADERS,
            "CF-Connecting-IP": "8.8.4.4",
            "Origin": ORIGIN,
            "Sec-Fetch-Site": "same-origin",
        }
        first = await client.post("/api/send-to-owner", json={"consent": True}, headers=headers)
        second = await client.post("/api/send-to-owner", json={"consent": True}, headers=headers)
        assert first.status == 200
        assert second.status == 429
        assert len(sent) == 1
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_send_is_disabled_without_bot_token():
    app = create_app(trust_cloudflare=True, bot_token="", owner_chat_id="9085965839")
    client = TestClient(TestServer(app))
    await client.start_server()
    try:
        response = await client.get("/", headers={**HOST_HEADERS, "CF-Connecting-IP": "8.8.4.4"})
        body = await response.text()
        assert response.status == 200
        assert 'data-report-enabled="false"' in body
    finally:
        await client.close()



@pytest.mark.asyncio
async def test_ios_compatible_assets_are_available_and_copy_fallback_is_present():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        css = await client.get("/assets/myip.v4.css")
        js = await client.get("/assets/myip.v4.js")
        html_response = await client.get(
            "/",
            headers={**HOST_HEADERS, "CF-Connecting-IP": "2001:4860:4860::8888"},
        )
        page = await html_response.text()
        js_body = await js.text()
        css_body = await css.text()
        assert css.status == 200 and js.status == 200
        assert 'data-ip="2001:4860:4860::8888"' in page
        assert "100dvh" in css_body
        assert "safe-area-inset-bottom" in css_body
        assert "-webkit-backdrop-filter" in css_body
        assert "function legacyCopy" in js_body
        assert "setSelectionRange" in js_body
    finally:
        await client.close()
