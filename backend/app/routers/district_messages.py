"""Tuman: fermerlarga xabar yuborish va xabarlar tarixi (faqat DISTRICT roli, faqat o'z tumani).
DATA FIREWALL: xabar oluvchilar faqat ism va yetib borgani; moliya va xodim ma'lumoti yo'q."""
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import CurrentUser, require_district
from app.models import Broadcast, BroadcastRecipient, Farmer
from app.schemas_district import (
    AudienceIn, AudiencePreview, BroadcastDetail, BroadcastIn, BroadcastOut, BroadcastRow, RecipientRow)
from app.services import telegram
from app.services.district_data import resolve_audience

router = APIRouter(prefix="/api/district", tags=["tuman paneli"])


def _linked(farmers: list[Farmer]) -> list[Farmer]:
    """Telegramga ulangan fermerlar (faqat shularga xabar yetadi)."""
    return [f for f in farmers if f.telegram_id is not None]


def _detail(a: AudienceIn) -> str | None:
    """Tarixda ko'rsatiladigan izoh: ekin yoki kasallik nomi."""
    return a.crop if a.audience == "crop" else a.disease if a.audience == "alerted" else None


@router.post("/broadcast/preview", response_model=AudiencePreview)
def preview(body: AudienceIn, user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Yuborishdan oldin: "N ta fermerga ketadi" (Telegramga ulanganlar soni)."""
    farmers = resolve_audience(db, user.staff.district_id, body)
    linked = len(_linked(farmers))
    return AudiencePreview(total=len(farmers), linked=linked, unlinked=len(farmers) - linked)


@router.post("/broadcast", response_model=BroadcastOut)
def broadcast(body: BroadcastIn, user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tanlangan fermerlarga bot orqali xabar yuboradi va tarixga yozadi."""
    district = user.staff.district
    farmers = resolve_audience(db, district.id, body)
    linked = _linked(farmers)
    if not linked:
        raise HTTPException(422, "Tanlanganlar orasida Telegramga ulangan fermer yo'q, xabar yuborilmadi.")
    text = f"📢 {district.name}:\n\n{body.message}"
    with ThreadPoolExecutor(max_workers=8) as pool:
        delivered = dict(zip((f.id for f in linked), pool.map(lambda f: telegram.send_message(f.telegram_id, text), linked)))
    record = Broadcast(district_id=district.id, staff_id=user.staff.id, audience=body.audience,
                       audience_detail=_detail(body), text=body.message, total=len(farmers), linked=len(linked),
                       sent=sum(delivered.values()))
    db.add(record)
    db.flush()
    for f in farmers:
        status = "no_telegram" if f.id not in delivered else "sent" if delivered[f.id] else "failed"
        db.add(BroadcastRecipient(broadcast_id=record.id, farmer_id=f.id, status=status))
    db.commit()
    return BroadcastOut(id=record.id, total=record.total, linked=record.linked, sent=record.sent,
                        failed=record.linked - record.sent)


def _row(b: Broadcast) -> dict:
    """Tarix qatori maydonlari."""
    return dict(id=b.id, audience=b.audience, detail=b.audience_detail, text=b.text, total=b.total, linked=b.linked,
                sent=b.sent, staff_name=b.staff.full_name, created_at=b.created_at)


@router.get("/broadcasts", response_model=list[BroadcastRow])
def history(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Yuborilgan xabarlar: kimga, qachon, nima, nechta fermerga yetdi."""
    rows = db.scalars(select(Broadcast).where(Broadcast.district_id == user.staff.district_id)
                      .order_by(Broadcast.created_at.desc(), Broadcast.id.desc()).limit(100))
    return [BroadcastRow(**_row(b)) for b in rows]


@router.get("/broadcasts/{broadcast_id}", response_model=BroadcastDetail)
def history_detail(broadcast_id: int, user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Bitta xabar va oluvchilar ro'yxati. Boshqa tuman xabari: 404."""
    b = db.get(Broadcast, broadcast_id)
    if b is None or b.district_id != user.staff.district_id:
        raise HTTPException(404, "Xabar topilmadi.")
    rows = db.execute(select(BroadcastRecipient, Farmer).join(Farmer, Farmer.id == BroadcastRecipient.farmer_id)
                      .where(BroadcastRecipient.broadcast_id == b.id).order_by(Farmer.full_name)).all()
    return BroadcastDetail(**_row(b), recipients=[RecipientRow(farmer_id=f.id, full_name=f.full_name, status=r.status)
                                                  for r, f in rows])
