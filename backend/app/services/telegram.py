"""Backend fermerga bot nomidan xabar yuboradi (Telegram Bot API, TELEGRAM_BOT_TOKEN orqali)."""
import logging

import httpx

from app import config

log = logging.getLogger("uvicorn.error")

API_URL = "https://api.telegram.org/bot{token}/sendMessage"
TIMEOUT_SECONDS = 10
TEST_OUTBOX: list[tuple[int, str]] = []  # sinov rejimida "yuborilgan" xabarlar


def send_message(chat_id: int, text: str, reply_markup: dict | None = None) -> bool:
    """Xabar yuboradi. Yuborilsa True. Token logga tushmasligi uchun xatoning faqat turi yoziladi.
    reply_markup: inline tugmalar (ixtiyoriy). Sinov rejimida (TELEGRAM_TEST_MODE=1) faqat logga yoziladi."""
    if config.TELEGRAM_TEST_MODE:
        log.warning("[SINOV-BOT] chat %s: %s", chat_id, text.replace("\n", " | "))
        TEST_OUTBOX.append((chat_id, text))
        return True
    if not config.TELEGRAM_BOT_TOKEN:
        log.warning("Telegram: .env da TELEGRAM_BOT_TOKEN yo'q, xabar yuborilmadi")
        return False
    try:
        response = httpx.post(API_URL.format(token=config.TELEGRAM_BOT_TOKEN),
                              json={"chat_id": chat_id, "text": text, **({"reply_markup": reply_markup} if reply_markup else {})}, timeout=TIMEOUT_SECONDS)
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
    return send_message(telegram_id, f"🔐 SmartFem AI kirish kodi: {code} (5 daqiqa). Hech kimga bermang.")
