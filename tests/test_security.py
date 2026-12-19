import pytest

from vexora.security import (
    classify_target,
    is_public_ip,
    normalize_domain,
    normalize_public_url,
    parse_duration,
)


def test_public_ip_classification():
    assert is_public_ip("8.8.8.8")
    assert is_public_ip("2606:4700:4700::1111")
    assert not is_public_ip("127.0.0.1")
    assert not is_public_ip("10.0.0.2")
    assert not is_public_ip("169.254.169.254")
    assert not is_public_ip("192.168.1.1")


def test_domain_normalization():
    assert normalize_domain("Example.COM.") == "example.com"
    with pytest.raises(ValueError):
        normalize_domain("localhost")
    with pytest.raises(ValueError):
        normalize_domain("not a domain")


def test_url_policy():
    assert normalize_public_url("example.com").startswith("https://")
    assert normalize_public_url("https://[2606:4700:4700::1111]/").startswith("https://[2606:4700:4700::1111]")
    with pytest.raises(ValueError):
        normalize_public_url("http://127.0.0.1")
    with pytest.raises(ValueError):
        normalize_public_url("http://169.254.169.254/latest/meta-data")
    with pytest.raises(ValueError):
        normalize_public_url("http://user:pass@example.com")
    with pytest.raises(ValueError):
        normalize_public_url("http://example.com:8080")


def test_target_classifier():
    assert classify_target("8.8.8.8") == "ip"
    assert classify_target("example.com") == "domain"
    assert classify_target("https://example.com/path") == "url"
    assert classify_target("not a target") == "invalid"


def test_durations():
    assert parse_duration("30m") == 1800
    assert parse_duration("2h") == 7200
    assert parse_duration("7d") == 604800
    assert parse_duration("perm") is None
    with pytest.raises(ValueError):
        parse_duration("0h")
    with pytest.raises(ValueError):
        parse_duration("3weeks")
