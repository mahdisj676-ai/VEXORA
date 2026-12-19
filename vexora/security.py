from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit


_DOMAIN_LABEL = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")
_DURATION = re.compile(r"^(\d+)(m|h|d)$", re.IGNORECASE)


def is_public_ip(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value.strip().split("%", 1)[0])
    except ValueError:
        return False
    return bool(address.is_global and not (
        address.is_private or address.is_loopback or address.is_link_local
        or address.is_multicast or address.is_reserved or address.is_unspecified
    ))


def normalize_domain(value: str) -> str:
    domain = value.strip().rstrip(".")
    if not domain or len(domain) > 253 or any(c.isspace() for c in domain):
        raise ValueError("Invalid domain name")
    try:
        domain = domain.encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise ValueError("Invalid internationalized domain") from exc
    if "." not in domain or domain.lower() in {"localhost", "local"}:
        raise ValueError("Enter a public, fully-qualified domain")
    labels = domain.split(".")
    if any(not _DOMAIN_LABEL.fullmatch(label) for label in labels):
        raise ValueError("Invalid domain name")
    if len(labels[-1]) < 2:
        raise ValueError("Invalid top-level domain")
    return domain


def normalize_public_url(value: str) -> str:
    raw = value.strip()
    if not raw:
        raise ValueError("Enter a URL")
    if "://" not in raw:
        raw = "https://" + raw
    parts = urlsplit(raw)
    if parts.scheme.lower() not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS links are supported")
    if not parts.hostname or parts.username is not None or parts.password is not None:
        raise ValueError("URL host is missing or contains credentials")
    try:
        port = parts.port
    except ValueError as exc:
        raise ValueError("Invalid URL port") from exc
    if port not in (None, 80, 443):
        raise ValueError("Only standard web ports 80 and 443 are allowed")
    host = parts.hostname.rstrip(".")
    try:
        import ipaddress
        ipaddress.ip_address(host)
        if not is_public_ip(host):
            raise ValueError("Private and reserved IP destinations are blocked")
    except ValueError as exc:
        if str(exc) == "Private and reserved IP destinations are blocked":
            raise
        host = normalize_domain(host)
    path = parts.path or "/"
    from urllib.parse import urlunsplit
    # IPv6 literals must be bracketed when reconstructed as a URL authority.
    netloc_host = f"[{host}]" if ":" in host else host
    netloc = netloc_host
    if port:
        netloc = f"{netloc_host}:{port}"
    return urlunsplit((parts.scheme.lower(), netloc, path, parts.query, ""))


def parse_duration(value: str) -> int | None:
    token = value.strip().lower()
    if token in {"perm", "permanent", "forever"}:
        return None
    match = _DURATION.fullmatch(token)
    if not match:
        raise ValueError("Use a duration such as 30m, 2h, 7d, or perm")
    amount = int(match.group(1))
    unit = match.group(2).lower()
    if amount < 1:
        raise ValueError("Duration must be greater than zero")
    seconds = amount * {"m": 60, "h": 3600, "d": 86400}[unit]
    if seconds > 365 * 86400:
        raise ValueError("Maximum duration is 365 days")
    return seconds


def classify_target(value: str) -> str:
    text = value.strip()
    if not text:
        return "invalid"
    try:
        ipaddress.ip_address(text)
        return "ip"
    except ValueError:
        pass
    if text.lower().startswith(("http://", "https://")) or "/" in text:
        return "url"
    try:
        normalize_domain(text)
        return "domain"
    except ValueError:
        return "invalid"
