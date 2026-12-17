"""Backend fermerga bot nomidan xabar yuboradi (Telegram Bot API, TELEGRAM_BOT_TOKEN orqali)."""
import logging

import httpx

from app import config

log = logging.getLogger("uvicorn.error")

API_URL = "https://api.telegram.org/bot{token}/sendMessage"
TIMEOUT_SECONDS = 10


def send_message(chat_id: int, text: str) -> bool:
    """Xabar yuboradi. Yuborilsa True. Token logga tushmasligi uchun xatoning faqat turi yoziladi."""
    if not config.TELEGRAM_BOT_TOKEN:
        log.warning("Telegram: .env da TELEGRAM_BOT_TOKEN yo'q, xabar yuborilmadi")
        return False
    try:
        response = httpx.post(API_URL.format(token=config.TELEGRAM_BOT_TOKEN),
                              json={"chat_id": chat_id, "text": text}, timeout=TIMEOUT_SECONDS)
    except httpx.HTTPError as error:
        log.warning("Telegram'ga ulanib bo'lmadi: %s", type(error).__name__)
        return False
    if response.status_code != 200:
        try:
            reason = response.json().get("description", "")
        except ValueError:
            reason = ""
        log.warning("Telegram xabarni qabul qilmadi (chat %s): %s %s", chat_id, response.status_code, reason)
        return False
    return True


def send_login_code(telegram_id: int, code: str) -> bool:
    """Saytga kirish kodini fermerning Telegramiga yuboradi."""
    if config.LOG_LOGIN_CODES:
        log.warning("[SINOV] Kirish kodi (telegram %s): %s", telegram_id, code)
    return send_message(telegram_id, f"🔐 Agro Platforma kirish kodi: {code} (5 daqiqa). Hech kimga bermang.")
