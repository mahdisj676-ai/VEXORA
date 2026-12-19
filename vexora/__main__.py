import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from config import settings
from vexora.db import Database
from vexora.handlers import build_router
from vexora.ip_capture import IPCapture


async def main() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    db = Database(settings.db_path, settings.owner_ids)
    await db.initialize()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    await bot.set_my_commands([
        BotCommand(command="start", description="Open VEXORA Control Deck"),
        BotCommand(command="help", description="Show lookup and safety guide"),
        BotCommand(command="id", description="Show your Telegram numeric ID"),
        BotCommand(command="owner", description="Open owner / staff console"),
        BotCommand(command="cancel", description="Cancel current input and return to menu"),
        BotCommand(command="menu", description="Open VEXORA menu in this chat"),
        BotCommand(command="myip", description="Show your public IP address"),
    ])

    dp = Dispatcher(storage=MemoryStorage())
    bot_identity = await bot.get_me()
    ip_capture = IPCapture(
        bot=bot,
        base_url=settings.ip_capture_base_url,
        port=settings.ip_capture_port,
        trust_proxy=settings.ip_capture_trust_proxy,
    )
    await ip_capture.start(bot_identity.username)
    dp.include_router(build_router(
        db,
        settings.owner_ids,
        bot_username=bot_identity.username,
        ip_capture=ip_capture,
    ))

    try:
        logging.getLogger("vexora").info("VEXORA is starting")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await ip_capture.close()
        await bot.session.close()
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())
