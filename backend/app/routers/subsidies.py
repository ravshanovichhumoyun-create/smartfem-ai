"""DEMO subsidiya: dasturlar, ariza yuborish (fermer), ko'rib chiqish (tuman). Tuman faqat o'z tumani arizalarini ko'radi.
Tasdiqlanganda fermerga Telegramda bitta xabar ketadi. Moliya ma'lumoti bu yerda ishlatilmaydi."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import CurrentUser, own_farmer, require_district
from app.models import Farmer, SubsidyApplication, SubsidyProgram
from app.services import telegram

router = APIRouter(tags=["subsidiya (demo)"])


class ApplyIn(BaseModel):
    """Ariza formasi."""
    program_id: int
    area_ha: float = PField(gt=0, le=10000)
    note: str | None = PField(default=None, max_length=500)


class DecisionIn(BaseModel):
    """Tuman qarori."""
    decision: Literal["approved", "rejected"]


def eligible(farmer: Farmer, program: SubsidyProgram) -> bool:
    """"Sizga mos": fermerning umumiy maydoni dastur talabidan kam emas."""
    return farmer.total_area_ha >= program.min_area_ha


def app_out(a: SubsidyApplication, with_farmer: bool = False) -> dict:
    """Ariza qatori."""
    out = {"id": a.id, "program_id": a.program_id, "program_code": a.program.code, "program_name": a.program.name,
           "area_ha": a.area_ha, "note": a.note, "status": a.status, "created_at": a.created_at}
    if with_farmer:
        out |= {"farmer_name": a.farmer.full_name, "farm_name": a.farmer.farm_name, "phone": a.farmer.phone}
    return out


@router.get("/api/farmers/{farmer_id}/subsidies")
def programs(farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Dasturlar ("mos" belgisi bilan) va fermerning arizalari."""
    progs = db.scalars(select(SubsidyProgram).order_by(SubsidyProgram.id)).all()
    apps = db.scalars(select(SubsidyApplication).where(SubsidyApplication.farmer_id == farmer.id)
                      .order_by(SubsidyApplication.id.desc())).all()
    return {"programs": [{"id": p.id, "code": p.code, "name": p.name, "description": p.description,
                          "eligible": eligible(farmer, p)} for p in progs],
            "applications": [app_out(a) for a in apps]}


@router.post("/api/farmers/{farmer_id}/subsidies")
def apply(body: ApplyIn, farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Ariza yuboradi (holat: Yuborildi). Shu dasturga ochiq ariza bo'lsa, qayta qabul qilinmaydi."""
    program = db.get(SubsidyProgram, body.program_id)
    if program is None:
        raise HTTPException(404, "Bunday dastur topilmadi.")
    busy = db.scalar(select(SubsidyApplication.id).where(
        SubsidyApplication.farmer_id == farmer.id, SubsidyApplication.program_id == program.id,
        SubsidyApplication.status.in_(("submitted", "review"))))
    if busy:
        raise HTTPException(409, "Bu dastur uchun arizangiz ko'rib chiqilmoqda.")
    application = SubsidyApplication(farmer_id=farmer.id, program_id=program.id, area_ha=body.area_ha,
                                     note=(body.note or "").strip() or None)
    db.add(application)
    db.commit()
    return app_out(application)


@router.get("/api/district/subsidies")
def district_list(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tumandagi arizalar. Yangi (Yuborildi) arizalar ochilganda "Ko'rib chiqilmoqda" holatiga o'tadi."""
    rows = db.scalars(select(SubsidyApplication).join(Farmer).where(Farmer.district_id == user.staff.district_id)
                      .order_by(SubsidyApplication.id.desc())).all()
    changed = False
    for a in rows:
        if a.status == "submitted":
            a.status, a.updated_at, changed = "review", now_tashkent(), True
    if changed:
        db.commit()
    return [app_out(a, with_farmer=True) for a in rows]


@router.patch("/api/district/subsidies/{application_id}")
def decide(application_id: int, body: DecisionIn, user: CurrentUser = Depends(require_district),
           db: Session = Depends(get_db)):
    """Tasdiqlash yoki rad etish. Boshqa tuman arizasi: 404. Qaror bir marta; tasdiqlanganda fermerga botda xabar."""
    a = db.get(SubsidyApplication, application_id)
    if a is None or a.farmer.district_id != user.staff.district_id:
        raise HTTPException(404, "Ariza topilmadi.")
    if a.status in ("approved", "rejected"):
        raise HTTPException(409, "Bu ariza bo'yicha qaror allaqachon qabul qilingan.")
    a.status, a.updated_at = body.decision, now_tashkent()
    db.commit()
    notified = False
    if body.decision == "approved" and a.farmer.telegram_id:
        notified = telegram.send_message(
            a.farmer.telegram_id, f"✅ Subsidiya arizangiz tasdiqlandi: {a.program.name}. (Demo)")
    return {**app_out(a, with_farmer=True), "notified": notified}
