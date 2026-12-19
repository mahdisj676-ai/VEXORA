import pytest

from vexora.db import Database


@pytest.mark.asyncio
async def test_user_restriction_and_staff_lifecycle(tmp_path):
    db = Database(str(tmp_path / "vexora.sqlite3"), frozenset({101}))
    await db.initialize()
    try:
        await db.save_user(202, "sample_user", "Sample")
        assert (await db.get_user(202))["username"] == "sample_user"
        assert await db.get_role(101) == "owner"
        assert await db.get_role(202) is None

        await db.add_admin(202, 101)
        assert await db.get_role(202) == "admin"
        assert (await db.staff_list())[0]["user_id"] == 202
        await db.remove_admin(202)
        assert await db.get_role(202) is None

        await db.set_restriction(202, "mute", 101, "test", 120)
        restriction = await db.get_restriction(202)
        assert restriction["action"] == "mute"
        assert restriction["reason"] == "test"
        assert await db.clear_restriction(202) is True
        assert await db.get_restriction(202) is None

        counts = await db.counts()
        assert counts["users"] == 1
        assert counts["owners"] == 1
    finally:
        await db.close()
