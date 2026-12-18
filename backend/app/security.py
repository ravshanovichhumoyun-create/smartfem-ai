"""Parol xeshi (bcrypt), bir martalik kodlar va JWT token."""
import hashlib
import hmac
import re
import secrets
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
from passlib.context import CryptContext

from app import config

ALGORITHM = "HS256"
TOKEN_TTL = timedelta(days=1)
REMEMBER_TTL = timedelta(days=30)  # "Meni eslab qol" belgilansa
BOT_TOKEN_TTL = timedelta(hours=12)

FARMER, DISTRICT, REGION, REPUBLIC, SHOP = "FARMER", "DISTRICT", "REGION", "REPUBLIC", "SHOP"

_passwords = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Parolni bcrypt bilan xeshlaydi."""
    return _passwords.hash(password)


@lru_cache
def _dummy_hash() -> str:
    """Email topilmaganda ham parol tekshirgandek vaqt sarflash uchun (javob vaqtidan email bilinmasin)."""
    return _passwords.hash(secrets.token_urlsafe(16))


def verify_password(password: str, password_hash: str | None) -> bool:
    """Parol to'g'rimi. Xesh yo'q bo'lsa ham bir xil vaqt sarflaydi va False qaytaradi."""
    try:
        ok = _passwords.verify(password, password_hash or _dummy_hash())
    except ValueError:  # bcrypt 72 baytdan uzun parolni qabul qilmaydi
        return False
    return ok and password_hash is not None


def normalize_phone(raw: str) -> str | None:
    """Telefonni +998XXXXXXXXX ko'rinishiga keltiradi. "90 123 45 67", "998901234567" ham bo'ladi. Noto'g'ri bo'lsa None."""
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 9:
        digits = "998" + digits
    if len(digits) == 12 and digits.startswith("998"):
        return "+" + digits
    return None


def new_login_code() -> str:
    """Tasodifiy 6 xonali kod (kriptografik xavfsiz)."""
    return f"{secrets.randbelow(10**6):06d}"


def hash_code(phone: str, code: str) -> str:
    """Kod xeshi: maxfiy kalit bilan HMAC, baza o'g'irlansa ham kodlarni tiklab bo'lmaydi."""
    return hmac.new(config.jwt_secret().encode(), f"{phone}:{code}".encode(), hashlib.sha256).hexdigest()


def hmac_equal(a: str, b: str) -> bool:
    """Ikki satrni doimiy vaqtda solishtiradi (javob vaqtidan kodni taxmin qilib bo'lmasin)."""
    return hmac.compare_digest(a.encode(), b.encode())


def create_token(claims: dict, ttl: timedelta) -> tuple[str, int]:
    """JWT token va uning amal qilish muddati (soniya)."""
    now = datetime.now(UTC)
    payload = {**claims, "sub": str(claims["user_id"]), "iat": now, "exp": now + ttl}
    return jwt.encode(payload, config.jwt_secret(), algorithm=ALGORITHM), int(ttl.total_seconds())


def decode_token(token: str) -> dict:
    """Tokenni tekshiradi. Muddati o'tgan yoki soxta bo'lsa jwt.InvalidTokenError chiqaradi."""
    return jwt.decode(token, config.jwt_secret(), algorithms=[ALGORITHM],
                      options={"require": ["exp", "user_id", "role"]})
