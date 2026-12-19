from vexora.handlers import _is_bot_mentioned


def test_only_explicit_bot_mentions_match_group_mention_filter():
    assert _is_bot_mentioned("@VEXORAll_bot", "VEXORAll_bot")
    assert _is_bot_mentioned("please check 8.8.8.8 @VEXORAll_bot", "VEXORAll_bot")
    assert _is_bot_mentioned("@vexorall_bot can you help?", "VEXORAll_bot")


def test_regular_group_messages_and_other_bots_do_not_match():
    assert not _is_bot_mentioned("8.8.8.8", "VEXORAll_bot")
    assert not _is_bot_mentioned("hello everyone", "VEXORAll_bot")
    assert not _is_bot_mentioned("@OtherBot check 8.8.8.8", "VEXORAll_bot")
    assert not _is_bot_mentioned("@VEXORAll_bot_Extra", "VEXORAll_bot")
    assert not _is_bot_mentioned("@VEXORAll_bot", None)
