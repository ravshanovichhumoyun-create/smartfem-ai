"""Davlat panellari uchun hudud filtri (Respublika: hammasi / viloyat / tuman; Viloyat: o'z viloyati / tuman).
Filtr HAR DOIM backend'da qo'llanadi: viloyat xodimi boshqa viloyatni so'rasa — 403."""
from dataclasses import dataclass, field

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import District, Farmer, Region
from app.security import REGION


@dataclass
class Scope:
    """Tanlangan hudud: tumanlar id ro'yxati (bo'sh bo'lmaydi)."""
    region_id: int | None
    district_id: int | None
    district_ids: list[int] = field(default_factory=list)

    def farmers(self):
        """Hududdagi fermerlar id si (so'rovga ichma-ich qo'yish uchun)."""
        return select(Farmer.id).where(Farmer.district_id.in_(self.district_ids))

    @property
    def level(self) -> str:
        """Jadvalda nima qatorlari bo'ladi: viloyatlar yoki tumanlar."""
        return "region" if self.region_id is None and self.district_id is None else "district"


def resolve(db: Session, role: str, own_region_id: int | None, region_id: int | None, district_id: int | None) -> Scope:
    """So'rovdagi region_id/district_id ni tekshiradi. Viloyat xodimi faqat o'z viloyati ichida."""
    if role == REGION:
        if region_id not in (None, own_region_id):
            raise HTTPException(403, "Siz faqat o'z viloyatingiz ma'lumotini ko'ra olasiz.")
        region_id = own_region_id
    district = None
    if district_id is not None:
        district = db.get(District, district_id)
        if district is None:
            raise HTTPException(404, "Bunday tuman topilmadi.")
        if role == REGION and district.region_id != own_region_id:
            raise HTTPException(403, "Bu tuman sizning viloyatingizda emas.")
        if region_id not in (None, district.region_id):
            raise HTTPException(422, "Tuman tanlangan viloyatga tegishli emas.")
        region_id = district.region_id
    elif region_id is not None and db.get(Region, region_id) is None:
        raise HTTPException(404, "Bunday viloyat topilmadi.")
    query = select(District.id)
    if district_id is not None:
        query = query.where(District.id == district_id)
    elif region_id is not None:
        query = query.where(District.region_id == region_id)
    return Scope(region_id, district_id, list(db.scalars(query)))
