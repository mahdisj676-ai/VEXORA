import asyncio

import pytest

from vexora.services import (
    reverse_dns_lookup,
    security_headers_check,
    tls_certificate_check,
    website_status_check,
    whois_lookup,
)


def test_reverse_dns_rejects_non_public_addresses_before_network_access():
    async def scenario():
        with pytest.raises(ValueError):
            await reverse_dns_lookup("127.0.0.1")
        with pytest.raises(ValueError):
            await reverse_dns_lookup("169.254.169.254")
    asyncio.run(scenario())


def test_tls_and_rdap_require_public_fully_qualified_domains():
    async def scenario():
        with pytest.raises(ValueError):
            await tls_certificate_check("localhost")
        with pytest.raises(ValueError):
            await whois_lookup("localhost")
    asyncio.run(scenario())


def test_website_checks_reject_private_destinations():
    async def scenario():
        with pytest.raises(ValueError):
            await website_status_check("http://127.0.0.1")
        with pytest.raises(ValueError):
            await security_headers_check("http://10.0.0.1")
    asyncio.run(scenario())
