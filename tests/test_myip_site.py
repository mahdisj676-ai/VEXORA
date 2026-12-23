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
        assert 'window.__VEXORA_INITIAL_IP__ = {"ok": true, "ip": "1.1.1.1", "version": "IPv4"}' in body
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
