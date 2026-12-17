"""Bot sozlamalari. Hammasi ildizdagi .env dan o'qiladi: kalitlar kodga yozilmaydi."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
BOT_API_KEY = os.getenv("BOT_API_KEY", "")
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
SITE_URL = os.getenv("SITE_URL", "http://localhost:5173").rstrip("/")  # frontend manzili
TIMEZONE = "Asia/Tashkent"
MORNING_HOUR = 7


def check() -> None:
    """Kerakli kalitlar yo'q bo'lsa, tushunarli xabar bilan to'xtaydi."""
    missing = [name for name, value in (("TELEGRAM_BOT_TOKEN", TELEGRAM_BOT_TOKEN), ("BOT_API_KEY", BOT_API_KEY))
               if not value]
    if missing:
        sys.exit(f"Xato: .env faylida {', '.join(missing)} yo'q. .env.example ga qarang.")
