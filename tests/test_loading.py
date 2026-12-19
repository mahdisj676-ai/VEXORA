from vexora.handlers import _loading_text


def test_loader_is_animated_and_replaces_static_status_text():
    first = _loading_text(0, 0)
    second = _loading_text(1, 2)

    assert first != second
    assert "VEXORA ENGINE" in first
    assert "ANALYZING TARGET" in first
    assert "ELAPSED 02s" in second
    assert "در حال بررسی امن مقصد" not in first
