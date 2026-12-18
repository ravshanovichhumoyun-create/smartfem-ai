"""Sozlamalar. Hammasi .env dan o'qiladi: kalit va parollar kodga yozilmaydi."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

BOT_API_KEY = os.getenv("BOT_API_KEY", "")  # bot backend'ga shu kalit bilan murojaat qiladi
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
# 1 bo'lsa kirish kodlari server logiga ham yoziladi. FAQAT sinov uchun, ishda 0 bo'lsin
LOG_LOGIN_CODES = os.getenv("LOG_LOGIN_CODES", "0") == "1"

# 1 bo'lsa Telegram xabarlari yuborilmaydi, faqat logga yoziladi (sinov uchun; "yuborildi" deb hisoblanadi)
TELEGRAM_TEST_MODE = os.getenv("TELEGRAM_TEST_MODE", "0") == "1"

BOT_USERNAME = "agro_platforma_uz_bot"
BOT_LOGIN_URL = f"https://t.me/{BOT_USERNAME}?start=login"


def jwt_secret() -> str:
    """JWT imzo kaliti. Yo'q yoki qisqa bo'lsa server ishlamaydi (xavfsiz bo'lmagan holatda ishlamaslik uchun)."""
    secret = os.getenv("JWT_SECRET", "")
    if len(secret) < 32:
        raise RuntimeError("JWT_SECRET .env faylida yo'q yoki juda qisqa (kamida 32 belgi)")
    return secret
