"""Tuman paneli uchun umumiy so'rovlar. DATA FIREWALL: faqat ruxsat etilgan jadvallar (fermer, dala, ish turi, diagnoz).
Moliya, cost_uzs, raw_text, xodimlar va maoshlar bu yerda HECH QACHON o'qilmaydi."""
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db import now_tashkent
from app.models import Activity, Diagnosis, Farmer, Field
from app.schemas_district import AudienceIn
from app.services.outbreaks import MIN_CONFIDENCE, WINDOW, is_disease

INACTIVE_DAYS = 14
ESCALATE_BELOW = 0.75  # shundan past ishonch yoki escalate=True: agronom navbati


def farmer_ids(district_id: int):
    """Tumandagi fermerlar id si (so'rovga ichma-ich qo'yish uchun)."""
    return select(Farmer.id).where(Farmer.district_id == district_id)


def last_activity_map(db: Session, district_id: int) -> dict[int, datetime]:
    """Fermer -> oxirgi faolligi (ish yoki diagnoz, qaysi biri keyin bo'lsa)."""
    ids = farmer_ids(district_id)
    result: dict[int, datetime] = {}
    for model in (Activity, Diagnosis):
        for farmer_id, at in db.execute(select(model.farmer_id, func.max(model.created_at))
                                        .where(model.farmer_id.in_(ids)).group_by(model.farmer_id)):
            if at and (farmer_id not in result or at > result[farmer_id]):
                result[farmer_id] = at
    return result


def inactive_farmers(db: Session, district_id: int) -> list[tuple[Farmer, datetime | None]]:
    """14 kundan beri faol emas (yoki hech qachon faol bo'lmagan) fermerlar, eng uzoq nofaoli birinchi."""
    last, limit = last_activity_map(db, district_id), now_tashkent() - timedelta(days=INACTIVE_DAYS)
    rows = [(f, last.get(f.id)) for f in db.scalars(select(Farmer).where(Farmer.district_id == district_id))]
    rows = [(f, at) for f, at in rows if at is None or at < limit]
    return sorted(rows, key=lambda r: (r[1] is not None, r[1] or datetime.min, r[0].full_name))


def disease_field_map(db: Session, district_id: int) -> dict[int, Diagnosis]:
    """Dala -> so'nggi 14 kundagi eng og'ir kasallik diagnozi (xarita va kartochka uchun)."""
    rank = {"low": 0, "medium": 1, "high": 2}
    found: dict[int, Diagnosis] = {}
    for d in db.scalars(select(Diagnosis).where(
            Diagnosis.farmer_id.in_(farmer_ids(district_id)), Diagnosis.field_id.is_not(None),
            Diagnosis.created_at >= now_tashkent() - WINDOW, Diagnosis.confidence >= MIN_CONFIDENCE)):
        if is_disease(d.disease) and (d.field_id not in found or rank[d.severity] > rank[found[d.field_id].severity]):
            found[d.field_id] = d
    return found


def needs_agronomist():
    """Agronom navbati sharti: escalate=True yoki ishonch 0.75 dan past."""
    return or_(Diagnosis.escalate.is_(True), Diagnosis.confidence < ESCALATE_BELOW)


def resolve_audience(db: Session, district_id: int, a: AudienceIn) -> list[Farmer]:
    """Xabar oluvchilar: faqat shu tumandagi fermerlar (filtr backend'da)."""
    in_district = select(Farmer).where(Farmer.district_id == district_id).order_by(Farmer.full_name)
    if a.audience == "all":
        return list(db.scalars(in_district))
    if a.audience == "manual":
        if not a.farmer_ids:
            raise HTTPException(422, "Kamida bitta fermerni tanlang.")
        return list(db.scalars(in_district.where(Farmer.id.in_(a.farmer_ids))))
    if a.audience == "crop":
        if not a.crop:
            raise HTTPException(422, "Ekinni tanlang.")
        ids = select(Field.farmer_id).where(func.lower(Field.crop) == a.crop.strip().lower())
        return list(db.scalars(in_district.where(Farmer.id.in_(ids))))
    if a.audience == "inactive":
        return [f for f, _ in inactive_farmers(db, district_id)]
    query = select(Diagnosis.farmer_id, Diagnosis.disease).where(
        Diagnosis.farmer_id.in_(farmer_ids(district_id)), Diagnosis.created_at >= now_tashkent() - WINDOW,
        Diagnosis.confidence >= MIN_CONFIDENCE)
    sick = {fid for fid, name in db.execute(query)
            if is_disease(name) and (not a.disease or name.strip().lower() == a.disease.strip().lower())}
    return list(db.scalars(in_district.where(Farmer.id.in_(sick)))) if sick else []
