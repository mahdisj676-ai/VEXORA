import asyncio

from vexora.db import Database


def test_dashboard_message_id_is_persisted_and_cleared(tmp_path):
    async def scenario():
        database = Database(str(tmp_path / "data" / "vexora.db"), frozenset({9085965839}))
        await database.initialize()
        try:
            assert await database.get_panel_message_id(42) is None

            await database.set_panel_message_id(42, 1001)
            assert await database.get_panel_message_id(42) == 1001

            await database.set_panel_message_id(42, 1002)
            assert await database.get_panel_message_id(42) == 1002

            await database.clear_panel_message_id(42)
            assert await database.get_panel_message_id(42) is None
        finally:
            await database.close()

    asyncio.run(scenario())
