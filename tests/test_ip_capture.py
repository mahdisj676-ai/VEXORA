import pytest

from vexora.ip_capture import proxy_client_ip, resolve_public_client_ip


def test_resolves_public_ipv4_from_direct_connection():
    assert resolve_public_client_ip("8.8.8.8") == "8.8.8.8"


def test_resolves_public_ipv6_from_direct_connection():
    assert resolve_public_client_ip("2001:4860:4860::8888") == "2001:4860:4860::8888"


def test_rejects_private_or_invalid_addresses():
    with pytest.raises(ValueError):
        resolve_public_client_ip("192.168.1.20")
    with pytest.raises(ValueError):
        resolve_public_client_ip("not-an-ip")


def test_ignores_forwarded_ip_unless_proxy_is_trusted():
    assert resolve_public_client_ip(
        "8.8.8.8",
        real_ip="1.1.1.1",
        trust_proxy=False,
    ) == "8.8.8.8"


def test_uses_real_ip_only_when_proxy_is_trusted():
    assert resolve_public_client_ip(
        "127.0.0.1",
        real_ip="1.1.1.1",
        trust_proxy=True,
    ) == "1.1.1.1"


def test_rejects_non_public_proxy_address():
    with pytest.raises(ValueError):
        resolve_public_client_ip(
            "127.0.0.1",
            real_ip="10.0.0.5",
            trust_proxy=True,
        )



def test_prefers_cloudflare_connecting_ip_header():
    headers = {
        "CF-Connecting-IP": "1.1.1.1",
        "X-Real-IP": "8.8.8.8",
    }
    assert proxy_client_ip(headers) == "1.1.1.1"
    assert resolve_public_client_ip(
        "172.20.0.2",
        real_ip=proxy_client_ip(headers),
        trust_proxy=True,
    ) == "1.1.1.1"


def test_falls_back_to_x_real_ip_for_trusted_local_proxy():
    assert proxy_client_ip({"X-Real-IP": "8.8.8.8"}) == "8.8.8.8"
