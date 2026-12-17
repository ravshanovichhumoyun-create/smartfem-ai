"""Faqat Telegram bot chaqiradigan endpointlar (X-Bot-Key sarlavhasi bilan)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_bot
from app.models import Farmer
from app.schemas_auth import BotTokenIn, LinkTelegramIn, LinkTelegramOut, TokenOut
from app.security import BOT_TOKEN_TTL, normalize_phone
from app.services.accounts import attach_telegram, farmer_by_phone, farmer_token

router = APIRouter(prefix="/api", tags=["bot"], dependencies=[Depends(require_bot)])


@router.post("/farmers/link-telegram", response_model=LinkTelegramOut)
def link_telegram(body: LinkTelegramIn, db: Session = Depends(get_db)):
    """Fermer botga o'z kontaktini yubordi: raqam bo'yicha topib, telegram_id ni saqlaydi.

    Bot faqat foydalanuvchining O'Z kontaktini yuborishi shart (contact.user_id == from_user.id),
    aks holda begona raqamga kirish kodi olish mumkin bo'lib qoladi.
    """
    phone = normalize_phone(body.phone)
    if phone is None:
        raise HTTPException(422, "Telefon raqam noto'g'ri.")
    farmer = farmer_by_phone(db, phone)
    if farmer is None:
        raise HTTPException(404, "Bu raqam bilan fermer topilmadi. Ro'yxatdan o'ting.")
    attach_telegram(db, farmer, body.telegram_id)
    db.commit()
    return LinkTelegramOut(status="linked", farmer_id=farmer.id, full_name=farmer.full_name,
                           message="Telegram ulandi. Endi saytga qayting va kodni so'rang.")


@router.post("/auth/bot-token", response_model=TokenOut)
def bot_token(body: BotTokenIn, db: Session = Depends(get_db)):
    """Bot shu Telegram foydalanuvchisi (fermer) nomidan ishlashi uchun qisqa muddatli token."""
    farmer = db.scalar(select(Farmer).where(Farmer.telegram_id == body.telegram_id))
    if farmer is None:
        raise HTTPException(404, "Bu Telegram akkaunt hech bir fermerga ulanmagan.")
    return farmer_token(farmer, BOT_TOKEN_TTL, via_bot=True)


class BotFarmerOut(BaseModel):
    """Telegramga ulangan fermer (ertalabki xabar uchun)."""
    farmer_id: int
    telegram_id: int
    full_name: str


@router.get("/bot/farmers", response_model=list[BotFarmerOut])
def linked_farmers(db: Session = Depends(get_db)):
    """Telegramga ulangan fermerlar: bot har kuni ertalab shularga xabar yozadi (xabarni o'chirib qo'yganlar kirmaydi). Faqat id va ism, boshqa narsa yo'q."""
    farmers = db.scalars(select(Farmer).where(Farmer.telegram_id.is_not(None), Farmer.morning_enabled.is_(True)).order_by(Farmer.id))
    return [BotFarmerOut(farmer_id=f.id, telegram_id=f.telegram_id, full_name=f.full_name) for f in farmers]
