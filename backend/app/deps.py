"""Kim so'rov yuboryapti va unga nima mumkin. Barcha ruxsatlar shu yerda, backend'da tekshiriladi."""
import hmac
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import config
from app.db import get_db
from app.models import Farmer, Shop, StaffUser
from app.services.scope import Scope, resolve as resolve_scope
from app.security import DISTRICT, FARMER, REGION, REPUBLIC, SHOP, decode_token

_bearer = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    """Tizimga kirgan foydalanuvchi: fermer yoki davlat xodimi."""
    role: str
    farmer: Farmer | None = None
    staff: StaffUser | None = None
    shop: Shop | None = None
    via_bot: bool = False  # token Telegram bot uchun berilgan

    @property
    def region_id(self) -> int | None:
        """Viloyat xodimining viloyati (boshqalarda None)."""
        return self.staff.region_id if self.staff else None

    @property
    def district_id(self) -> int | None:
        """Foydalanuvchi tumani (Respublika xodimida None)."""
        if self.shop:
            return self.shop.district_id
        return self.farmer.district_id if self.farmer else self.staff.district_id


def _unauthorized(message: str) -> HTTPException:
    """401: frontend buni ko'rib /login ga qaytaradi."""
    return HTTPException(401, message, headers={"WWW-Authenticate": "Bearer"})


def current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Session = Depends(get_db),
) -> CurrentUser:
    """Authorization: Bearer <token> ni tekshiradi va foydalanuvchini bazadan oladi."""
    if creds is None:
        raise _unauthorized("Avval tizimga kiring.")
    try:
        claims = decode_token(creds.credentials)
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Sessiya muddati tugadi. Qaytadan kiring.") from None
    except jwt.InvalidTokenError:
        raise _unauthorized("Kirish ma'lumoti yaroqsiz. Qaytadan kiring.") from None

    role = claims["role"]
    if role == FARMER:
        farmer = db.get(Farmer, claims["user_id"])
        if farmer is not None:
            return CurrentUser(role, farmer=farmer, via_bot=claims.get("via") == "bot")
    elif role in (DISTRICT, REGION, REPUBLIC):
        staff = db.get(StaffUser, claims["user_id"])
        if staff is not None and staff.role == role:
            return CurrentUser(role, staff=staff)
    elif role == SHOP:
        shop = db.get(Shop, claims["user_id"])
        if shop is not None:
            return CurrentUser(role, shop=shop)
    raise _unauthorized("Foydalanuvchi topilmadi. Qaytadan kiring.")


def require_farmer(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    """Faqat fermer."""
    if user.role != FARMER:
        raise HTTPException(403, "Bu bo'lim faqat fermerlar uchun.")
    return user


def require_shop(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    """Faqat do'kon (SHOP). Do'kon har doim token'dagi o'z do'koni bilan ishlaydi."""
    if user.role != SHOP or user.shop is None:
        raise HTTPException(403, "Bu bo'lim faqat do'konlar uchun.")
    return user


def require_staff(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    """Faqat davlat xodimi (tuman yoki respublika)."""
    if user.role not in (DISTRICT, REGION, REPUBLIC):
        raise HTTPException(403, "Bu bo'lim faqat davlat xodimlari uchun.")
    return user


def require_district(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    """Faqat TUMAN xodimi. Tuman har doim token'dagi xodimning o'z tumani (so'rovdan olinmaydi)."""
    if user.role != DISTRICT or user.staff is None or user.staff.district_id is None:
        raise HTTPException(403, "Bu bo'lim faqat tuman xodimlari uchun.")
    return user


def require_gov(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    """Viloyat yoki respublika xodimi (yig'ma panellar)."""
    if user.role not in (REGION, REPUBLIC):
        raise HTTPException(403, "Bu bo'lim faqat viloyat va respublika xodimlari uchun.")
    return user


def gov_scope(region_id: int | None = None, district_id: int | None = None,
              user: CurrentUser = Depends(require_gov), db: Session = Depends(get_db)) -> Scope:
    """Viloyat/tuman filtri (?region_id=&district_id=). Ruxsat tekshiruvi shu yerda, backend'da."""
    return resolve_scope(db, user.role, user.region_id, region_id, district_id)


def require_republic(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    """Faqat RESPUBLIKA xodimi."""
    if user.role != REPUBLIC:
        raise HTTPException(403, "Bu bo'lim faqat respublika xodimlari uchun.")
    return user


def own_farmer(farmer_id: int, user: CurrentUser = Depends(current_user)) -> Farmer:
    """Fermerning SHAXSIY ma'lumoti: faqat fermerning o'zi. Tuman va Respublika ham kira olmaydi."""
    if user.role != FARMER:
        raise HTTPException(403, "Bu ma'lumotni faqat fermerning o'zi ko'ra oladi.")
    if user.farmer.id != farmer_id:
        raise HTTPException(403, "Siz faqat o'z ma'lumotlaringizni ko'ra olasiz.")
    return user.farmer


def can_view_farmer(user: CurrentUser, farmer: Farmer) -> bool:
    """Ochiq (moliyasiz) ma'lumot: fermer o'zini, tuman o'z tumanini, respublika hammani ko'radi."""
    if user.role == FARMER:
        return user.farmer.id == farmer.id
    if user.role == DISTRICT:
        return user.staff.district_id == farmer.district_id
    if user.role == REGION:
        return user.staff.region_id == farmer.district.region_id
    return user.role == REPUBLIC


def is_bot(x_bot_key: Annotated[str | None, Header()] = None) -> bool:
    """So'rov Telegram botdan keldimi (X-Bot-Key sarlavhasi .env dagi BOT_API_KEY ga tengmi)."""
    if not config.BOT_API_KEY or not x_bot_key:
        return False
    return hmac.compare_digest(x_bot_key.encode(), config.BOT_API_KEY.encode())


def require_bot(from_bot: bool = Depends(is_bot)) -> None:
    """Faqat Telegram bot."""
    if not from_bot:
        raise HTTPException(403, "Bu amal faqat Telegram bot uchun.")
