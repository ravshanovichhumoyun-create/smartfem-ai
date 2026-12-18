"""Ochiq statistika (token kerak emas). Faqat umumiy sonlar: shaxsiy va moliyaviy ma'lumot YO'Q."""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Diagnosis, District, Farmer, Partner, Shop, WaterSaving

router = APIRouter(prefix="/api/public", tags=["ochiq"])


@router.get("/stats")
def public_stats(db: Session = Depends(get_db)):
    """Landing uchun jonli sonlar: fermerlar, tumanlar, maydon, diagnozlar, tejalgan suv, do'konlar."""
    one = lambda q: db.scalar(q) or 0  # noqa: E731
    return {
        "farmers": one(select(func.count(Farmer.id))),
        "districts": one(select(func.count(func.distinct(Farmer.district_id)))) or one(select(func.count(District.id))),
        "area_ha": round(one(select(func.sum(Farmer.total_area_ha)))),
        "diagnoses": one(select(func.count(Diagnosis.id))),
        "water_saved_m3": round(one(select(func.sum(WaterSaving.saved_m3)))),
        "shops": one(select(func.count(Shop.id))) + one(select(func.count(Partner.id))),
    }
