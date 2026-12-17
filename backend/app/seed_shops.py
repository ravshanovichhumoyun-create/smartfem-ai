"""Demo do'konlar (SHOP roli) va ularning mahsulotlari. `python -m app.seed_shops` — mavjud bazaga ham qo'shadi
(bor akkauntga tegmaydi); to'liq `python -m app.seed` ham shuni chaqiradi."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, engine
from app.models import District, Order, Product, Shop
from app.seed_data import DEMO_PASSWORD
from app.security import hash_password

# (email, nomi, tuman, telefon, [(nom, tur, kasallik/ekin, narx, chegirma %, qoldiq, birlik)])
SHOPS = [
    ("qibray.dori@agro.demo", "Qibray Agro-Dori (demo)", "Qibray", "+998 (00) 000-02-01", [
        ("Mis xlorokisi 50%", "dori", "fitoftoroz, peronosporoz, alternarioz, pomidor, kartoshka", 68_000, 10, 120, "kg"),
        ("Ridomil Gold", "dori", "fitoftoroz, peronosporoz, kartoshka, pomidor", 185_000, 15, 45, "kg"),
        ("Skor 250 EC", "dori", "alternarioz, parsha (qo'tir), pomidor, olma", 142_000, 10, 30, "litr"),
        ("Topaz 100 EC", "dori", "un shudring, oidium, bodring, uzum", 128_000, 12, 38, "litr"),
        ("Tilt 250 EC", "dori", "sariq zang, bug'doy", 96_000, 0, 60, "litr"),
        ("Fundazol 50%", "dori", "vilt (so'lish), paxta", 74_000, 8, 52, "kg"),
        ("Kolloid oltingugurt", "dori", "un shudring, oidium, uzum", 22_000, 0, 200, "kg"),
        ("Aliette 80%", "dori", "fitoftoroz, peronosporoz, piyoz", 210_000, 20, 18, "kg"),
    ]),
    ("qibray.ogit@agro.demo", "Yashil Dala O'g'it va Urug' (demo)", "Qibray", "+998 (00) 000-02-02", [
        ("Karbamid (azotli o'g'it)", "o'g'it", "paxta, bug'doy, pomidor, kartoshka", 4_800, 5, 2000, "kg"),
        ("Ammofos", "o'g'it", "paxta, bug'doy, sabzi, piyoz", 6_900, 0, 1500, "kg"),
        ("Kaliy sulfat", "o'g'it", "pomidor, bodring, uzum, olma", 9_800, 10, 600, "kg"),
        ("Superfosfat", "o'g'it", "kartoshka, sabzi, piyoz", 3_900, 0, 1800, "kg"),
        ("Pomidor urug'i (gibrid)", "urug'", "pomidor", 380_000, 10, 25, "kg"),
        ("Bodring urug'i (gibrid)", "urug'", "bodring", 290_000, 0, 20, "kg"),
        ("Mis kuporosi", "dori", "fitoftoroz, un shudring, uzum, olma", 41_000, 12, 90, "kg"),
        ("Trixoderma (biofungitsid)", "dori", "vilt (so'lish), fitoftoroz, pomidor", 56_000, 15, 70, "kg"),
    ]),
]


def add_demo_shops(db: Session) -> int:
    """Demo do'konlarni qo'shadi (email bo'yicha takrorlamaydi). Nechta yangi do'kon qo'shilganini qaytaradi."""
    password_hash = hash_password(DEMO_PASSWORD)
    added = 0
    for email, name, district_name, phone, products in SHOPS:
        if db.scalar(select(Shop).where(Shop.email == email)):
            continue
        district = db.scalar(select(District).where(District.name == f"{district_name} tumani"))
        shop = Shop(district_id=district.id, name=name, email=email, password_hash=password_hash, phone=phone)
        db.add(shop)
        db.flush()
        for product_name, kind, targets, price, discount, stock, unit in products:
            db.add(Product(shop_id=shop.id, name=product_name, kind=kind, targets=targets, price_uzs=price,
                           discount_percent=discount, stock=stock, unit=unit))
        added += 1
    return added


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as session:
        print(f"Qo'shildi: {add_demo_shops(session)} do'kon")
