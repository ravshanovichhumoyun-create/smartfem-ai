"""SQLite ulanishi va sessiyalar."""
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Baza fayli doim backend/agro.db (qaysi papkadan ishga tushirilishidan qat'i nazar)
# (sinov uchun AGRO_DB_PATH bilan boshqa fayl ko'rsatish mumkin)
DB_PATH = Path(os.getenv("AGRO_DB_PATH") or Path(__file__).resolve().parent.parent / "agro.db")

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Barcha modellar uchun asos."""


@event.listens_for(engine, "connect")
def _enable_foreign_keys(connection, _record):
    """SQLite'da tashqi kalitlar sukut bo'yicha o'chiq, har ulanishda yoqamiz."""
    connection.execute("PRAGMA foreign_keys=ON")


def get_db():
    """Har bir so'rov uchun alohida sessiya beradi va oxirida yopadi."""
    with SessionLocal() as db:
        yield db


def now_tashkent() -> datetime:
    """Hozirgi Toshkent vaqti. Bazadagi barcha created_at shu vaqtda (zonasiz) saqlanadi."""
    return datetime.now(ZoneInfo("Asia/Tashkent")).replace(tzinfo=None, microsecond=0)
