"""Oylik hisobot (Agroportal formati) yig'ish. Hisobot tumanga ketadi: MOLIYA, cost_uzs va raw_text KIRMAYDI."""
from collections import defaultdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import now_tashkent
from app.models import Activity, Diagnosis, Farmer

# Taxminiy o'rtacha hosildorlik, tonna/ga (kutilayotgan hosil uchun; rasmiy me'yor emas)
YIELD_T_PER_HA = {
    "paxta": 3.2, "bug'doy": 5.5, "piyoz": 40, "sabzi": 35, "pomidor": 45,
    "kartoshka": 25, "bodring": 35, "uzum": 12, "olma": 18,
}


def current_period() -> str:
    """Joriy oy: "2026-12"."""
    return f"{now_tashkent():%Y-%m}"


def month_bounds(period: str) -> tuple[datetime, datetime]:
    """Oyning boshi va keyingi oyning boshi."""
    year, month = map(int, period.split("-"))
    start = datetime(year, month, 1)
    end = datetime(year + month // 12, month % 12 + 1, 1)
    return start, end


def group_works(activities: list[Activity]) -> list[dict]:
    """Ishlarni turi va birligi bo'yicha guruhlaydi: necha marta, jami miqdor."""
    groups: dict[tuple, dict] = {}
    for activity in activities:
        key = (activity.type, activity.unit if activity.quantity is not None else None)
        group = groups.setdefault(key, {"type": key[0], "count": 0, "quantity": None, "unit": key[1]})
        group["count"] += 1
        if activity.quantity is not None:
            group["quantity"] = round((group["quantity"] or 0) + activity.quantity, 2)
    return sorted(groups.values(), key=lambda g: (-g["count"], g["type"]))


def works_text(works: list[dict]) -> str:
    """Ishlar bir qatorda: "sug'orish: 3 marta, 2400 m³; o'g'itlash: 1 marta"."""
    parts = []
    for work in works:
        text = f"{work['type']}: {work['count']} marta"
        if work["quantity"] is not None and work["unit"]:
            text += f", {work['quantity']:g} {work['unit']}"
        parts.append(text)
    return "; ".join(parts) or "-"


def build_summary(db: Session, farmer: Farmer, period: str) -> dict:
    """Hisobot mazmuni: xo'jalik, dalalar (ekin, maydon, bajarilgan ishlar, kutilayotgan hosil), kasalliklar."""
    start, end = month_bounds(period)
    activities = db.scalars(select(Activity).where(
        Activity.farmer_id == farmer.id, Activity.created_at >= start, Activity.created_at < end)).all()
    by_field = defaultdict(list)
    for activity in activities:
        by_field[activity.field_id].append(activity)

    fields = []
    for field in farmer.fields:
        norm = YIELD_T_PER_HA.get(field.crop)
        fields.append({
            "name": field.name, "crop": field.crop, "area_ha": field.area_ha, "stage": field.stage,
            "works": group_works(by_field.get(field.id, [])),
            "expected_yield_t": round(field.area_ha * norm, 1) if norm else None,
        })
    diagnoses = db.scalars(select(Diagnosis).where(
        Diagnosis.farmer_id == farmer.id, Diagnosis.created_at >= start, Diagnosis.created_at < end)
        .order_by(Diagnosis.created_at)).all()

    return {
        "period": period,
        "farm": {"farm_name": farmer.farm_name or farmer.full_name, "full_name": farmer.full_name,
                 "producer_type": farmer.producer_type, "district": farmer.district.name,
                 "region": farmer.district.region.name},
        "fields": fields,
        "other_works": group_works(by_field.get(None, [])),  # dalasi ko'rsatilmagan ishlar
        "diagnoses": [{"date": f"{d.created_at:%Y-%m-%d}", "field": d.field_name, "crop": d.crop,
                       "disease": d.disease, "severity": d.severity} for d in diagnoses],
        "totals": {
            "fields": len(fields),
            "area_ha": round(sum(f["area_ha"] for f in fields), 2),
            "activities": len(activities),
            "expected_yield_t": round(sum(f["expected_yield_t"] or 0 for f in fields), 1),
        },
        "generated_at": f"{now_tashkent():%Y-%m-%d %H:%M}",
    }
