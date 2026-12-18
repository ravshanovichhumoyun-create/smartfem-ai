"""Kirish va ro'yxatdan o'tish so'rovlari va javoblari."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Phone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=9, max_length=25)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)]
TelegramId = Annotated[int, Field(gt=0)]


class PhoneIn(BaseModel):
    """Kod so'rash."""
    phone: Phone


class VerifyCodeIn(BaseModel):
    """Kodni tasdiqlash."""
    phone: Phone
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\d{6}$")]
    remember_me: bool = False


class RegisterIn(BaseModel):
    """Yangi fermer. telegram_id faqat bot yuborganda qabul qilinadi."""
    phone: Phone
    full_name: Name
    farm_name: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=150)] = None
    district_id: int
    producer_type: Literal["fermer", "dehqon xo'jaligi", "tomorqa"] = "fermer"
    telegram_id: TelegramId | None = None


class StaffLoginIn(BaseModel):
    """Davlat xodimi kirishi."""
    email: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=150)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    remember_me: bool = False


class LinkTelegramIn(BaseModel):
    """Bot: fermer Telegramda o'z kontaktini yubordi."""
    phone: Phone
    telegram_id: TelegramId


class BotTokenIn(BaseModel):
    """Bot: shu Telegram foydalanuvchisi nomidan ishlash uchun token."""
    telegram_id: TelegramId


class CodeRequestOut(BaseModel):
    """Kod so'rash natijasi. need_bot / not_registered bo'lsa frontend mos sahifani ochadi."""
    status: Literal["code_sent", "need_bot", "not_registered"]
    message: str
    phone: str
    bot_url: str | None = None
    expires_in: int | None = None


class RegisterOut(BaseModel):
    """Ro'yxatdan o'tish natijasi."""
    status: Literal["need_bot", "linked"]
    message: str
    farmer_id: int
    bot_url: str | None = None


class LinkTelegramOut(BaseModel):
    """Telegram ulanish natijasi."""
    status: Literal["linked"]
    message: str
    farmer_id: int
    full_name: str


class TokenOut(BaseModel):
    """Kirish tokeni."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    role: Literal["FARMER", "DISTRICT", "REGION", "REPUBLIC", "SHOP"]
    farmer_id: int | None = None
    district_id: int | None = None
    region_id: int | None = None


class MeOut(BaseModel):
    """Joriy foydalanuvchi (panel yuqorisidagi ism va rol uchun)."""
    role: Literal["FARMER", "DISTRICT", "REGION", "REPUBLIC", "SHOP"]
    user_id: int
    full_name: str
    farmer_id: int | None = None
    farm_name: str | None = None
    phone: str | None = None
    telegram_linked: bool | None = None
    email: str | None = None
    district_id: int | None = None
    district_name: str | None = None
    region_id: int | None = None
    region_name: str | None = None
