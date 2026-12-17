"""Telegram bot (aiogram 3, polling). Ishga tushirish: cd bot && python main.py"""
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

import config
import handlers
import morning


async def main() -> None:
    """Botni va har kunlik 07:00 rejalashtiruvchisini ishga tushiradi."""
    config.check()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # so'rov manzillari logga tushmasin

    bot = Bot(config.TELEGRAM_BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(handlers.router)

    scheduler = AsyncIOScheduler(timezone=config.TIMEZONE)
    scheduler.add_job(morning.broadcast, CronTrigger(hour=config.MORNING_HOUR, minute=0),
                      args=[bot, handlers.api], id="morning", misfire_grace_time=3600)
    scheduler.start()

    await bot.set_my_commands([BotCommand(command="start", description="Boshlash"),
                               BotCommand(command="test_morning", description="Ertalabki xabarni ko'rish")])
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await handlers.api.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
