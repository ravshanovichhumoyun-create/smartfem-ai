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


OFFER_TEXT = {
    "uz": ("Yaqin do'konda", "{district}dagi do'konda", "{where} shu dorilarga {n}% chegirma: {name}, promokod {code}."),
    "ru": ("В ближайшем магазине", "В магазине ({district})", "{where} скидка {n}% на эти препараты: {name}, промокод {code}."),
    "en": ("At a nearby store", "At a store in {district}", "{where}: {n}% off these medicines at {name}, promo code {code}."),
}


def medicine_offer(db: Session, farmer: Farmer, lang: str = "uz") -> PartnerOfferOut | None:
    """Kasallik topilganda: eng yaqin dori do'konidagi chegirma (yo'q bo'lsa None). Matn fermer tilida."""
    partners = nearby_partners(db, farmer, "dori")
    if not partners:
        return None
    best = partners[0]
    near, far, template = OFFER_TEXT.get(lang, OFFER_TEXT["uz"])
    where = near if best.same_district else far.format(district=best.district_name)
    return PartnerOfferOut(
        partner_id=best.id, name=best.name, discount_percent=best.discount_percent, promo_code=best.promo_code,
        phone=best.phone,
        message=template.format(where=where, n=best.discount_percent, name=best.name, code=best.promo_code))
