"""Har kuni 07:00 da ertalabki xabar: ob-havo, sug'orish maslahati, tuman ogohlantirishi."""
import asyncio
import logging

from aiogram import Bot

import texts
from api_client import Api, ApiError

log = logging.getLogger("bot.morning")
PAUSE_SECONDS = 0.1  # Telegram limiti: soniyasiga ~30 xabar


async def morning_message(api: Api, telegram_id: int, name: str) -> str:
    """Bitta fermer uchun ertalabki xabar matni."""
    return texts.morning_text(name, await api.today(telegram_id))


async def broadcast(bot: Bot, api: Api) -> None:
    """Ulangan har bir fermerga xabar yuboradi. Bittasida xato chiqsa, qolganlariga davom etadi."""
    try:
        farmers = await api.linked_farmers()
    except ApiError as error:
        log.error("Fermerlar ro'yxatini olib bo'lmadi: %s", error.message)
        return
    sent = 0
    for farmer in farmers:
        try:
            await bot.send_message(farmer["telegram_id"],
                                   await morning_message(api, farmer["telegram_id"], farmer["full_name"]))
            sent += 1
        except Exception as error:  # bot bloklangan, tarmoq xatosi va h.k.
            log.warning("Fermer %s ga xabar ketmadi: %s", farmer["farmer_id"], type(error).__name__)
        await asyncio.sleep(PAUSE_SECONDS)
    log.info("Ertalabki xabar: %s/%s yuborildi", sent, len(farmers))
