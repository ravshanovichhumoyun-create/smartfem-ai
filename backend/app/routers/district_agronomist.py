"""Tuman agronom navbati: ishonchi past (<0.75) yoki escalate=True diagnozlar. Xodim javob yozadi -> javob bot orqali
fermerga boradi, diagnoz "agronom tasdiqladi" bo'ladi. Faqat DISTRICT roli, faqat o'z tumani."""
import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import CurrentUser, require_district
from app.models import Diagnosis, Farmer, StaffUser
from app.routers.diagnoses import UPLOAD_DIR
from app.schemas_district import AgroOut, AgroRow, ReplyIn, ReplyOut
from app.services import telegram
from app.services.district_data import farmer_ids, needs_agronomist

router = APIRouter(prefix="/api/district/agronomist", tags=["tuman paneli"])


def _row(d: Diagnosis, farmer: Farmer, reviewer: StaffUser | None) -> AgroRow:
    """Navbat qatori."""
    return AgroRow(
        id=d.id, farmer_id=farmer.id, farmer_name=farmer.full_name, phone=farmer.phone, field=d.field_name,
        crop=d.crop, disease=d.disease, confidence=d.confidence, severity=d.severity,
        actions=json.loads(d.actions_json or "[]"), explanation=d.explanation, has_image=bool(d.image_path),
        created_at=d.created_at, status="answered" if d.agronomist_confirmed else "pending",
        reply=d.agronomist_reply, reviewer=reviewer.full_name if reviewer else None, reviewed_at=d.reviewed_at)


def _own(db: Session, user: CurrentUser, diagnosis_id: int) -> tuple[Diagnosis, Farmer]:
    """Navbatdagi diagnoz (faqat shu tuman fermerniki, aks holda 404)."""
    row = db.execute(select(Diagnosis, Farmer).join(Farmer, Farmer.id == Diagnosis.farmer_id)
                     .where(Diagnosis.id == diagnosis_id, Farmer.district_id == user.staff.district_id,
                            needs_agronomist())).first()
    if row is None:
        raise HTTPException(404, "Diagnoz topilmadi.")
    return row


@router.get("", response_model=AgroOut)
def queue(status: Annotated[str, Query(pattern="^(pending|answered|all)$")] = "all",
          user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Agronom navbati: javob kutayotganlar birinchi, keyin javob berilganlar."""
    query = (select(Diagnosis, Farmer).join(Farmer, Farmer.id == Diagnosis.farmer_id)
             .where(Farmer.district_id == user.staff.district_id, needs_agronomist())
             .order_by(Diagnosis.agronomist_confirmed, Diagnosis.created_at.desc()).limit(200))
    if status != "all":
        query = query.where(Diagnosis.agronomist_confirmed.is_(status == "answered"))
    staff = {s.id: s for s in db.scalars(select(StaffUser).where(StaffUser.district_id == user.staff.district_id))}
    items = [_row(d, f, staff.get(d.reviewed_by)) for d, f in db.execute(query)]
    count = db.scalar(select(func.count(Diagnosis.id)).where(
        Diagnosis.farmer_id.in_(farmer_ids(user.staff.district_id)), needs_agronomist(),
        Diagnosis.agronomist_confirmed.is_(False)))
    return AgroOut(pending=count, items=items)


@router.post("/{diagnosis_id}/reply", response_model=ReplyOut)
def reply(diagnosis_id: int, body: ReplyIn, user: CurrentUser = Depends(require_district),
          db: Session = Depends(get_db)):
    """Javobni saqlaydi, diagnozni "agronom tasdiqladi" qiladi va fermerga Telegramda yuboradi."""
    diagnosis, farmer = _own(db, user, diagnosis_id)
    diagnosis.agronomist_reply = body.text
    diagnosis.agronomist_confirmed = True
    diagnosis.reviewed_by = user.staff.id
    diagnosis.reviewed_at = now_tashkent()
    db.commit()
    delivered = False
    if farmer.telegram_id is not None:
        delivered = telegram.send_message(
            farmer.telegram_id,
            f"👨‍🌾 Agronom javobi\n\n🌿 {diagnosis.crop} — {diagnosis.disease}\n\n{body.text}\n\n"
            f"— {user.staff.full_name}, {user.staff.district.name}")
    return ReplyOut(item=_row(diagnosis, farmer, user.staff), delivered=delivered)


@router.get("/{diagnosis_id}/image")
def image(diagnosis_id: int, user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Diagnoz rasmi (token bilan; boshqa tuman rasmi 404)."""
    diagnosis, _ = _own(db, user, diagnosis_id)
    path = (UPLOAD_DIR.parents[1] / diagnosis.image_path).resolve() if diagnosis.image_path else None
    if path is None or not path.is_file() or not path.is_relative_to(UPLOAD_DIR.resolve()):
        raise HTTPException(404, "Rasm topilmadi.")
    return FileResponse(path)
