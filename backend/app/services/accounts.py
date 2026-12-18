"""Fermer akkaunti: Telegram ulash va token berish (auth va bot routerlari ishlatadi)."""
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Farmer, Shop, StaffUser
from app.schemas_auth import TokenOut
from app.security import FARMER, SHOP, create_token


def attach_telegram(db: Session, farmer: Farmer, telegram_id: int) -> None:
    """Telegram akkauntni fermerga ulaydi. Bu akkaunt boshqa raqamga ulangan bo'lsa, eskisidan uziladi
    (fermer raqamini almashtirgan bo'lishi mumkin)."""
    db.execute(update(Farmer).where(Farmer.telegram_id == telegram_id, Farmer.id != farmer.id)
               .values(telegram_id=None))
    db.flush()
    farmer.telegram_id = telegram_id


def farmer_by_phone(db: Session, phone: str) -> Farmer | None:
    """Telefon bo'yicha fermer."""
    return db.scalar(select(Farmer).where(Farmer.phone == phone))


def farmer_token(farmer: Farmer, ttl: timedelta, via_bot: bool = False) -> TokenOut:
    """Fermer uchun token. via_bot: bot fermer nomidan ishlashi uchun."""
    claims = {"user_id": farmer.id, "role": FARMER, "farmer_id": farmer.id}
    if via_bot:
        claims["via"] = "bot"
    token, expires_in = create_token(claims, ttl)
    return TokenOut(access_token=token, expires_in=expires_in, role=FARMER, farmer_id=farmer.id,
                    district_id=farmer.district_id)


def staff_token(staff: StaffUser, ttl: timedelta) -> TokenOut:
    """Davlat xodimi uchun token."""
    token, expires_in = create_token(
        {"user_id": staff.id, "role": staff.role, "district_id": staff.district_id,
                                     "region_id": staff.region_id}, ttl)
    return TokenOut(access_token=token, expires_in=expires_in, role=staff.role, district_id=staff.district_id,
                    region_id=staff.region_id)


def shop_token(shop: Shop, ttl: timedelta) -> TokenOut:
    """Do'kon uchun token."""
    token, expires_in = create_token({"user_id": shop.id, "role": SHOP, "district_id": shop.district_id}, ttl)
    return TokenOut(access_token=token, expires_in=expires_in, role=SHOP, district_id=shop.district_id)
