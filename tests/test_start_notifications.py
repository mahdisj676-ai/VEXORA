import asyncio
from types import SimpleNamespace

from vexora.db import Database
from vexora.handlers import _owner_start_notification


def test_first_start_is_recorded_once_per_telegram_account(tmp_path):
    async def scenario():
        database = Database(str(tmp_path / "data" / "vexora.db"), frozenset({9085965839}))
        await database.initialize()
        try:
            await database.save_user(101, "first_user", "First")
            assert await database.register_start(101) is True
            assert await database.register_start(101) is False

            await database.save_user(202, None, "Second")
            assert await database.register_start(202) is True
            assert await database.register_start(202) is False

            counts = await database.counts()
            assert counts["users"] == 2
        finally:
            await database.close()

    asyncio.run(scenario())


def test_owner_start_notice_contains_account_details_and_escapes_html():
    user = SimpleNamespace(
        id=123456,
        first_name="<New>",
        last_name="User",
        username="new_user",
    )
    notice = _owner_start_notification(user, registered_users=17)

    assert "NEW USER STARTED VEXORA" in notice
    assert "tg://user?id=123456" in notice
    assert "&lt;New&gt;" in notice
    assert "@new_user" in notice
    assert "123456" in notice
    assert "17" in notice
