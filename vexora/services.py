from __future__ import annotations

import asyncio
import html
import ipaddress
import re
import socket
from urllib.parse import urljoin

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
    record_types = ("A", "AAAA", "CNAME", "MX", "NS", "TXT", "CAA")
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
