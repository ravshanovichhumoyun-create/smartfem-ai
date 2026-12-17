"""Hamkor do'konlar: fermerga yaqinlari va diagnozdan keyingi chegirma taklifi."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import District, Farmer, Partner
from app.schemas import PartnerOfferOut, PartnerOut


def nearby_partners(db: Session, farmer: Farmer, category: str | None = None) -> list[PartnerOut]:
    """Fermer viloyatidagi do'konlar: avval o'z tumanidagilar, keyin chegirmasi kattalari."""
    query = select(Partner).join(District).where(District.region_id == farmer.district.region_id)
    if category:
        query = query.where(Partner.category == category)
    partners = sorted(db.scalars(query), key=lambda p: (p.district_id != farmer.district_id,
                                                         -p.discount_percent, p.name))
    return [PartnerOut(id=p.id, name=p.name, category=p.category, discount_percent=p.discount_percent,
                       promo_code=p.promo_code, phone=p.phone, district_id=p.district_id,
                       district_name=p.district.name, same_district=p.district_id == farmer.district_id)
            for p in partners]


def medicine_offer(db: Session, farmer: Farmer) -> PartnerOfferOut | None:
    """Kasallik topilganda: eng yaqin dori do'konidagi chegirma (yo'q bo'lsa None)."""
    partners = nearby_partners(db, farmer, "dori")
    if not partners:
        return None
    best = partners[0]
    where = "Yaqin do'konda" if best.same_district else f"{best.district_name}dagi do'konda"
    return PartnerOfferOut(
        partner_id=best.id, name=best.name, discount_percent=best.discount_percent, promo_code=best.promo_code,
        phone=best.phone,
        message=f"{where} shu dorilarga {best.discount_percent}% chegirma: {best.name}, promokod {best.promo_code}.")
