"""Do'kon moduli mantiqi: katalog, diagnozga mos taklif, buyurtma, tumandagi talab (shaxssiz)."""
from datetime import timedelta

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.db import now_tashkent
from app.models import Diagnosis, Farmer, Order, Product, Shop
from app.schemas_shop import CatalogProductOut, DemandItem, DemandOut, ProductOfferOut
from app.services.outbreaks import MIN_CONFIDENCE, is_disease

DEMAND_DAYS = 14
MIN_CASES = 2  # bitta fermerni ajratib bo'lmasligi uchun: kamida 2 ta holat bo'lsa ko'rsatiladi
# Kasallik -> qaysi preparatlarga talab (qisqa ko'rsatma, do'kon panelidagi karta uchun)
DEMAND_HINTS = {
    "fitoftoroz": "mis preparatlariga", "alternarioz": "mis va kontakt fungitsidlarga",
    "un shudring": "oltingugurt va tizimli fungitsidlarga", "oidium": "oltingugurt preparatlariga",
    "vilt (so'lish)": "tuproq fungitsidlari va biopreparatlarga", "sariq zang": "tizimli fungitsidlarga",
    "peronosporoz": "mis preparatlariga", "parsha (qo'tir)": "kontakt fungitsidlarga",
}


def final_price(product: Product) -> int:
    """Chegirmadan keyingi narx (so'm)."""
    return product.price_uzs * (100 - product.discount_percent) // 100


def matches(product: Product, term: str) -> bool:
    """Mahsulot shu kasallik yoki ekinga mosmi (targets vergul bilan ajratilgan)."""
    term = term.strip().lower()
    return term in {t.strip().lower() for t in product.targets.split(",")}


def catalog(db: Session, farmer: Farmer, kind: str | None = None, crop: str | None = None) -> list[CatalogProductOut]:
    """Fermer viloyatidagi do'konlar mahsulotlari (qoldig'i borlari): avval o'z tumani, keyin chegirmasi kattalari."""
    from app.models import District
    query = (select(Product).join(Shop).join(District, District.id == Shop.district_id)
             .where(District.region_id == farmer.district.region_id, Product.stock > 0))
    if kind:
        query = query.where(Product.kind == kind)
    rows = [p for p in db.scalars(query) if not crop or matches(p, crop)]
    rows.sort(key=lambda p: (p.shop.district_id != farmer.district_id, -p.discount_percent, p.name))
    return [CatalogProductOut(**{c: getattr(p, c) for c in ("id", "name", "kind", "targets", "price_uzs",
                                                              "discount_percent", "stock", "unit")},
                              shop_name=p.shop.name, district_name=p.shop.district.name,
                              same_district=p.shop.district_id == farmer.district_id, final_price_uzs=final_price(p))
            for p in rows]


def offers_for_disease(db: Session, farmer: Farmer, disease: str, limit: int = 3) -> list[ProductOfferOut]:
    """Diagnozga mos mahsulotlar (dori). Taklifni platforma ko'rsatadi; do'kon fermerni bilmaydi."""
    if not is_disease(disease):
        return []
    found = [p for p in catalog(db, farmer, kind="dori") if disease.strip().lower() in
             {t.strip().lower() for t in p.targets.split(",")}]
    return [ProductOfferOut(product_id=p.id, name=p.name, shop_name=p.shop_name, price_uzs=p.price_uzs,
                            discount_percent=p.discount_percent, final_price_uzs=p.final_price_uzs, unit=p.unit,
                            same_district=p.same_district) for p in found[:limit]]


def place_order(db: Session, farmer: Farmer, product: Product, quantity: int) -> Order:
    """Buyurtma yaratadi va qoldiqdan ayiradi. Mahsulot fermer viloyatidagi do'konniki bo'lishi shart."""
    order = Order(code="tmp", farmer_id=farmer.id, shop_id=product.shop_id, product_id=product.id,
                  product_name=product.name, quantity=quantity, unit_price_uzs=final_price(product))
    product.stock -= quantity
    db.add(order)
    db.flush()
    order.code = f"SF-{1000 + order.id}"
    return order


def district_demand(db: Session, shop: Shop) -> DemandOut:
    """Do'kon tumanida oxirgi 14 kunda kasalliklar bo'yicha FAQAT umumiy raqam (fermerlar soni). Ism, telefon,
    id yo'q."""
    since = now_tashkent() - timedelta(days=DEMAND_DAYS)
    rows = db.execute(
        select(func.lower(Diagnosis.disease), func.count(distinct(Diagnosis.farmer_id)))
        .join(Farmer, Farmer.id == Diagnosis.farmer_id)
        .where(Farmer.district_id == shop.district_id, Diagnosis.created_at >= since,
               Diagnosis.confidence >= MIN_CONFIDENCE)
        .group_by(func.lower(Diagnosis.disease))).all()
    mine = list(db.scalars(select(Product).where(Product.shop_id == shop.id)))
    items = [DemandItem(disease=d, cases=n, hint=DEMAND_HINTS.get(d, "tegishli preparatlarga"),
                        products=sum(matches(p, d) for p in mine))
             for d, n in sorted(rows, key=lambda r: -r[1]) if is_disease(d) and n >= MIN_CASES]
    return DemandOut(district_name=shop.district.name, days=DEMAND_DAYS, items=items)
