import pytest
from aiohttp.test_utils import TestClient, TestServer

from vexora.myip_site import create_app


@pytest.mark.asyncio
async def test_home_is_persian_rtl_and_has_no_external_dependencies():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        response = await client.get(
            "/",
            headers={"CF-Connecting-IP": "1.1.1.1"},
        )
        body = await response.text()
        assert response.status == 200
        assert 'lang="fa"' in body
        assert 'dir="rtl"' in body
        assert "/api/ip" in body
        assert '"ip": "1.1.1.1", "version": "IPv4"' in body
        assert '"can_send_report": false' in body
        assert response.headers["Cache-Control"].startswith("no-store")
        assert "Content-Security-Policy" in response.headers
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_api_returns_cloudflare_visitor_ip():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        response = await client.get(
            "/api/ip",
            headers={"CF-Connecting-IP": "1.1.1.1"},
        )
        data = await response.json()
        assert response.status == 200
        assert data == {"ok": True, "ip": "1.1.1.1", "version": "IPv4"}
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_api_does_not_guess_visitor_ip_when_trusted_proxy_header_is_missing():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        response = await client.get("/api/ip")
        data = await response.json()
        assert response.status == 400
        assert data["ok"] is False
        assert "Cloudflare" in data["message"]
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_api_rejects_private_or_invalid_forwarded_addresses():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        response = await client.get(
            "/api/ip",
            headers={"CF-Connecting-IP": "10.0.0.4"},
        )
        assert response.status == 400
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
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_home_embeds_error_when_cloudflare_header_is_missing():
    client = TestClient(TestServer(create_app(trust_cloudflare=True)))
    await client.start_server()
    try:
        response = await client.get("/")
        body = await response.text()
        assert response.status == 200
        assert "سرور نتوانست آی‌پی ارسالی از Cloudflare را تشخیص دهد." in body
        assert 'window.__VEXORA_INITIAL_IP__ = {"ok": false' in body
    finally:
        await client.close()



@pytest.mark.asyncio
async def test_ip_is_sent_only_after_explicit_same_origin_consent():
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
        origin = str(client.make_url("/")).rstrip("/")
        response = await client.post(
            "/api/send-to-owner",
            json={"consent": True},
            headers={"CF-Connecting-IP": "8.8.4.4", "Origin": origin},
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
async def test_ip_report_is_not_sent_without_consent():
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
        origin = str(client.make_url("/")).rstrip("/")
        response = await client.post(
            "/api/send-to-owner",
            json={"consent": False},
            headers={"CF-Connecting-IP": "8.8.4.4", "Origin": origin},
        )
        assert response.status == 400
        assert sent == []
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_ip_report_rejects_cross_origin_request():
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
        response = await client.post(
            "/api/send-to-owner",
            json={"consent": True},
            headers={
                "CF-Connecting-IP": "8.8.4.4",
                "Origin": "https://attacker.example",
            },
        )
        assert response.status == 403
        assert sent == []
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_ip_report_is_disabled_without_bot_token():
    app = create_app(trust_cloudflare=True, bot_token="", owner_chat_id="9085965839")
    client = TestClient(TestServer(app))
    await client.start_server()
    try:
        response = await client.get("/", headers={"CF-Connecting-IP": "8.8.4.4"})
        body = await response.text()
        assert "can_send_report" in body
        assert '"can_send_report": false' in body
    finally:
        await client.close()
