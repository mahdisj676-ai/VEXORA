from __future__ import annotations

import asyncio
import html
import ipaddress
import json
import re
import socket
import ssl
import time
from datetime import datetime, timezone
from urllib.parse import quote, urljoin, urlsplit

import aiohttp
import dns.asyncresolver
import dns.exception
import dns.resolver

from vexora.security import is_public_ip, normalize_domain, normalize_public_url


class SafePublicResolver(aiohttp.abc.AbstractResolver):
    """Resolver that rejects every non-public address, including mixed DNS answers."""

    async def resolve(self, host: str, port: int = 0, family: int = socket.AF_UNSPEC):
        try:
            direct = ipaddress.ip_address(host)
        except ValueError:
            direct = None
        if direct is not None:
            if not is_public_ip(str(direct)):
                raise OSError("Non-public destination blocked")
            addresses = [(socket.AF_INET6 if direct.version == 6 else socket.AF_INET, str(direct))]
        else:
            loop = asyncio.get_running_loop()
            infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM, family=family)
            addresses = []
            for fam, _socktype, proto, _canonname, sockaddr in infos:
                address = sockaddr[0].split("%", 1)[0]
                if not is_public_ip(address):
                    raise OSError("DNS resolved to a non-public destination; request blocked")
                addresses.append((fam, address))
        if not addresses:
            raise OSError("No public DNS address found")
        unique = []
        seen = set()
        for fam, address in addresses:
            if (fam, address) in seen:
                continue
            seen.add((fam, address))
            unique.append({
                "hostname": host, "host": address, "port": port,
                "family": fam, "proto": 0, "flags": 0,
            })
        return unique

    async def close(self) -> None:
        return None


async def ip_lookup(value: str) -> dict:
    ip = ipaddress.ip_address(value.strip())
    if not is_public_ip(str(ip)):
        raise ValueError("Only public IP addresses can be queried")
    timeout = aiohttp.ClientTimeout(total=9, connect=4)
    url = f"https://ipwho.is/{ip.compressed}"
    async with aiohttp.ClientSession(timeout=timeout, trust_env=False) as session:
        async with session.get(url, headers={"User-Agent": "VEXORA-Network-Intelligence/0.1"}) as response:
            if response.status != 200:
                raise RuntimeError(f"IP information provider returned HTTP {response.status}")
            data = await response.json(content_type=None)
    if not data.get("success", True):
        raise RuntimeError(str(data.get("message", "IP lookup failed"))[:160])
    connection = data.get("connection") or {}
    timezone = data.get("timezone") or {}
    security = data.get("security") or {}
    return {
        "ip": str(ip),
        "version": data.get("type") or f"IPv{ip.version}",
        "continent": data.get("continent") or "Unknown",
        "country": data.get("country") or "Unknown",
        "region": data.get("region") or "Unknown",
        "city": data.get("city") or "Unknown",
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "timezone": timezone.get("id") or "Unknown",
        "isp": connection.get("isp") or "Unknown",
        "org": connection.get("org") or "Unknown",
        "asn": connection.get("asn") or "Unknown",
        "vpn": security.get("vpn"),
        "proxy": security.get("proxy"),
        "tor": security.get("tor"),
        "hosting": security.get("hosting"),
    }


async def domain_lookup(value: str) -> dict[str, list[str]]:
    domain = normalize_domain(value)
    resolver = dns.asyncresolver.Resolver()
    resolver.timeout = 2.5
    resolver.lifetime = 3.5
    record_types = ("A", "AAAA", "CNAME", "MX", "NS", "TXT", "CAA", "SOA")
    async def query(kind: str):
        try:
            answers = await resolver.resolve(domain, kind, lifetime=3.5, raise_on_no_answer=False)
            if answers.rrset is None:
                return kind, []
            values = []
            for answer in answers:
                text = answer.to_text()
                if kind == "TXT":
                    text = text.replace('" "', "")
                    text = text.strip('"')
                values.append(text[:220])
            return kind, values[:8]
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers,
                dns.exception.Timeout, OSError):
            return kind, []
    results = await asyncio.gather(*(query(kind) for kind in record_types))
    output = {kind: values for kind, values in results}
    if not any(output.values()):
        raise RuntimeError("No public DNS records were returned for this domain")
    return output


def _extract_title(body: bytes) -> str:
    sample = body.decode("utf-8", errors="ignore")
    match = re.search(r"<title[^>]*>(.*?)</title\s*>", sample, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return "Not provided"
    title = re.sub(r"\s+", " ", html.unescape(match.group(1))).strip()
    return title[:180] or "Not provided"


async def url_trace(value: str) -> dict:
    current = normalize_public_url(value)
    timeout = aiohttp.ClientTimeout(total=14, connect=5, sock_read=6)
    connector = aiohttp.TCPConnector(
        resolver=SafePublicResolver(), use_dns_cache=False, ssl=True, limit=2,
    )
    chain: list[dict] = []
    started = time.perf_counter()
    async with aiohttp.ClientSession(
        connector=connector, timeout=timeout, trust_env=False,
        headers={"User-Agent": "VEXORA-Link-Inspector/0.1", "Accept": "text/html,*/*;q=0.5"},
    ) as session:
        for _ in range(5):
            current = normalize_public_url(current)
            async with session.get(current, allow_redirects=False) as response:
                location = response.headers.get("Location")
                chain.append({
                    "url": str(response.url)[:350],
                    "status": response.status,
                })
                if response.status in {301, 302, 303, 307, 308} and location:
                    current = urljoin(str(response.url), location)
                    continue
                body = await response.content.read(65536)
                return {
                    "chain": chain,
                    "final_url": str(response.url)[:350],
                    "status": response.status,
                    "content_type": response.headers.get("Content-Type", "Unknown")[:100],
                    "server": response.headers.get("Server", "Not disclosed")[:100],
                    "title": _extract_title(body),
                    "truncated": len(body) >= 65536,
                    "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
                    "security_headers": {
                        key: response.headers.get(key)
                        for key in (
                            "Strict-Transport-Security",
                            "Content-Security-Policy",
                            "X-Content-Type-Options",
                            "X-Frame-Options",
                            "Referrer-Policy",
                            "Permissions-Policy",
                        )
                    },
                }
    raise RuntimeError("Redirect limit reached; no further redirects were followed")


async def _public_target_ip(target: str) -> str:
    try:
        address = ipaddress.ip_address(target)
        if not is_public_ip(str(address)):
            raise ValueError("Only public IP addresses can be tested")
        return address.compressed
    except ValueError as exc:
        if "Only public" in str(exc):
            raise
    domain = normalize_domain(target)
    loop = asyncio.get_running_loop()
    infos = await loop.getaddrinfo(domain, None, type=socket.SOCK_STREAM)
    values = []
    for _family, _type, _proto, _canonname, sockaddr in infos:
        address = sockaddr[0].split("%", 1)[0]
        if not is_public_ip(address):
            raise ValueError("This domain resolves to a non-public IP; test blocked")
        values.append(address)
    if not values:
        raise RuntimeError("Domain did not resolve to an IP address")
    return values[0]


async def ping_test(target: str) -> dict:
    address = await _public_target_ip(target.strip())
    try:
        process = await asyncio.create_subprocess_exec(
            "ping", "-n", "-c", "4", "-W", "2", address,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        stdout, _ = await asyncio.wait_for(process.communicate(), timeout=12)
    except FileNotFoundError as exc:
        raise RuntimeError("The ping utility is not installed on this server") from exc
    except asyncio.TimeoutError:
        process.kill()
        await process.wait()
        raise RuntimeError("Ping test timed out")
    output = stdout.decode("utf-8", errors="replace")
    loss = re.search(r"(\d+(?:\.\d+)?)% packet loss", output)
    rtt = re.search(r"=\s*([\d.]+)/([\d.]+)/([\d.]+)", output)
    return {
        "target": target[:180],
        "resolved_ip": address,
        "success": process.returncode == 0,
        "packet_loss": loss.group(1) + "%" if loss else "Unknown",
        "min_ms": rtt.group(1) if rtt else None,
        "avg_ms": rtt.group(2) if rtt else None,
        "max_ms": rtt.group(3) if rtt else None,
        "output": output[-850:],
    }


async def reverse_dns_lookup(value: str) -> dict:
    try:
        address = ipaddress.ip_address(value.strip())
    except ValueError as exc:
        raise ValueError("Enter a valid IPv4 or IPv6 address") from exc
    if not is_public_ip(str(address)):
        raise ValueError("Reverse DNS is limited to public IP addresses")
    resolver = dns.asyncresolver.Resolver()
    resolver.timeout = 2.0
    resolver.lifetime = 3.5
    try:
        answers = await resolver.resolve(address.reverse_pointer, "PTR", lifetime=3.5)
        names = [answer.to_text().rstrip(".") for answer in list(answers)[:8]]
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        names = []
    except (dns.exception.Timeout, OSError) as exc:
        raise RuntimeError("The public DNS resolver did not respond in time") from exc
    return {"ip": address.compressed, "ptr": names}


async def mail_dns_audit(value: str) -> dict:
    domain = normalize_domain(value)
    resolver = dns.asyncresolver.Resolver()
    resolver.timeout = 2.0
    resolver.lifetime = 3.5

    async def query(name: str, record_type: str) -> list[str]:
        try:
            answers = await resolver.resolve(name, record_type, lifetime=3.5, raise_on_no_answer=False)
            if answers.rrset is None:
                return []
            return [answer.to_text().strip('"')[:240] for answer in list(answers)[:12]]
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
            return []
        except (dns.exception.Timeout, OSError):
            return []

    mx, txt, dmarc_txt = await asyncio.gather(
        query(domain, "MX"),
        query(domain, "TXT"),
        query(f"_dmarc.{domain}", "TXT"),
    )
    spf = [item for item in txt if item.lower().startswith("v=spf1")]
    dmarc = [item for item in dmarc_txt if item.lower().startswith("v=dmarc1")]
    return {
        "domain": domain,
        "mx": mx,
        "spf": spf,
        "dmarc": dmarc,
        "checks": {
            "MX": bool(mx),
            "SPF": bool(spf),
            "DMARC": bool(dmarc),
        },
    }


async def whois_lookup(value: str) -> dict:
    """Fetch public RDAP registration metadata, deliberately excluding contact details."""
    domain = normalize_domain(value)
    current = f"https://rdap.org/domain/{quote(domain, safe='.-')}"
    timeout = aiohttp.ClientTimeout(total=12, connect=5, sock_read=6)
    connector = aiohttp.TCPConnector(
        resolver=SafePublicResolver(), use_dns_cache=False, ssl=True, limit=1,
    )
    payload = None
    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        trust_env=False,
        headers={
            "User-Agent": "VEXORA-RDAP-Lookup/0.2",
            "Accept": "application/rdap+json, application/json",
        },
    ) as session:
        for _ in range(5):
            parts = urlsplit(current)
            if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
                raise RuntimeError("RDAP referral must use a valid HTTPS destination")
            async with session.get(current, allow_redirects=False) as response:
                if response.status in {301, 302, 303, 307, 308}:
                    location = response.headers.get("Location")
                    if not location:
                        raise RuntimeError("RDAP service returned an empty referral")
                    current = urljoin(current, location)
                    continue
                if response.status == 404:
                    raise RuntimeError("No public RDAP registration record was found")
                if response.status == 429:
                    raise RuntimeError("RDAP service rate limit reached; try again later")
                if response.status != 200:
                    raise RuntimeError(f"RDAP service returned HTTP {response.status}")
                if response.content_length is not None and response.content_length > 1_000_000:
                    raise RuntimeError("RDAP response is larger than the allowed limit")
                raw_payload = await response.content.read(1_000_001)
                if len(raw_payload) > 1_000_000:
                    raise RuntimeError("RDAP response is larger than the allowed limit")
                try:
                    payload = json.loads(raw_payload.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise RuntimeError("RDAP service returned an invalid response") from exc
                break
        if payload is None:
            raise RuntimeError("Too many RDAP referrals")

    events = {}
    for item in (payload.get("events") or []):
        action = str(item.get("eventAction", "")).lower()
        if action in {"registration", "expiration", "last changed", "last update of rdap database"}:
            events[action] = item.get("eventDate", "Unknown")

    nameservers = sorted({
        str(item.get("ldhName", "")).rstrip(".").lower()
        for item in (payload.get("nameservers") or [])
        if item.get("ldhName")
    })[:8]
    secure_dns = payload.get("secureDNS") or {}
    return {
        "domain": domain,
        "handle": str(payload.get("handle") or "Not disclosed")[:100],
        "status": [str(item)[:80] for item in (payload.get("status") or [])[:10]],
        "events": events,
        "nameservers": nameservers,
        "dnssec": secure_dns.get("delegationSigned", None),
        "privacy_note": "Registrant contact details are intentionally not displayed.",
    }


async def tls_certificate_check(value: str) -> dict:
    domain = normalize_domain(value)
    loop = asyncio.get_running_loop()
    try:
        infos = await asyncio.wait_for(
            loop.getaddrinfo(domain, 443, type=socket.SOCK_STREAM),
            timeout=4.0,
        )
    except (OSError, asyncio.TimeoutError) as exc:
        raise RuntimeError("The domain could not be resolved to a public address") from exc

    addresses = []
    for family, _type, _proto, _canonname, sockaddr in infos:
        address = sockaddr[0].split("%", 1)[0]
        if not is_public_ip(address):
            raise ValueError("TLS check blocked because DNS returned a non-public address")
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise RuntimeError("No public address was found for this domain")

    context = ssl.create_default_context()
    reader = None
    writer = None
    last_error = None
    for address in addresses[:4]:
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(
                    address,
                    443,
                    ssl=context,
                    server_hostname=domain,
                ),
                timeout=7.0,
            )
            break
        except (OSError, ssl.SSLError, asyncio.TimeoutError) as exc:
            last_error = exc
    if writer is None:
        raise RuntimeError("Could not establish a verified TLS connection") from last_error

    try:
        ssl_object = writer.get_extra_info("ssl_object")
        cert = ssl_object.getpeercert() if ssl_object else {}
        if not cert:
            raise RuntimeError("The server did not provide a readable certificate")
        not_before = datetime.fromtimestamp(
            ssl.cert_time_to_seconds(cert["notBefore"]), tz=timezone.utc
        )
        not_after = datetime.fromtimestamp(
            ssl.cert_time_to_seconds(cert["notAfter"]), tz=timezone.utc
        )
        now = datetime.now(timezone.utc)
        days_left = (not_after - now).days
        issuer = ", ".join(
            f"{key}={value}"
            for group in cert.get("issuer", [])
            for key, value in group
        )[:240] or "Not disclosed"
        subject = ", ".join(
            f"{key}={value}"
            for group in cert.get("subject", [])
            for key, value in group
        )[:240] or domain
        sans = [
            str(value)[:120]
            for key, value in cert.get("subjectAltName", [])
            if key == "DNS"
        ][:12]
        cipher = ssl_object.cipher() if ssl_object else None
        return {
            "domain": domain,
            "subject": subject,
            "issuer": issuer,
            "valid_from": not_before.isoformat(),
            "valid_until": not_after.isoformat(),
            "days_remaining": days_left,
            "is_expired": now >= not_after,
            "is_valid_now": not (now < not_before or now >= not_after),
            "san": sans,
            "tls_version": ssl_object.version() if ssl_object else "Unknown",
            "cipher": cipher[0] if cipher else "Unknown",
        }
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except OSError:
            pass


async def website_status_check(value: str) -> dict:
    result = await url_trace(value)
    return {
        "url": value[:350],
        "final_url": result["final_url"],
        "status": result["status"],
        "elapsed_ms": result["elapsed_ms"],
        "redirects": max(0, len(result["chain"]) - 1),
        "content_type": result["content_type"],
        "server": result["server"],
        "title": result["title"],
    }


async def security_headers_check(value: str) -> dict:
    result = await url_trace(value)
    headers = result["security_headers"]
    required = (
        "Strict-Transport-Security",
        "Content-Security-Policy",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Referrer-Policy",
        "Permissions-Policy",
    )
    return {
        "url": result["final_url"],
        "status": result["status"],
        "is_https": result["final_url"].lower().startswith("https://"),
        "headers": headers,
        "present": [key for key in required if headers.get(key)],
        "missing": [
            key for key in required
            if (key != "Strict-Transport-Security" or result["final_url"].lower().startswith("https://"))
            and not headers.get(key)
        ],
    }
