"""Taqdimotdan oldin bazani to'liq demo holatga qaytaradi: python -m app.demo_reset
Qibray'da 2 ta fitoftoroz, ochiq ogohlantirish yo'q. Fermer #83 ning telefoni va telegram_id si saqlanadi
(shunda Telegramni qaytadan ulash shart emas). Boshqa hamma narsa tozalanib, qaytadan seed qilinadi."""
import shutil
import sys

from sqlalchemy import func, select

from app import seed
from app.db import DB_PATH, SessionLocal
from app.models import Alert, Diagnosis, District, Farmer

KEEP_FARMER_ID = 83


def main() -> None:
    """Zaxira nusxa oladi, #83 ma'lumotini eslab qoladi, seed qiladi va tiklaydi."""
    with SessionLocal() as db:
        keep = db.get(Farmer, KEEP_FARMER_ID)
        saved = (keep.phone, keep.telegram_id) if keep else None
    if DB_PATH.exists():
        shutil.copy(DB_PATH, DB_PATH.with_suffix(".db.bak"))  # xato bo'lsa qaytarib olish uchun

    seed.seed()

    with SessionLocal.begin() as db:
        farmer = db.get(Farmer, KEEP_FARMER_ID)
        if saved and farmer:
            phone, telegram_id = saved
            other = db.scalar(select(Farmer).where(Farmer.phone == phone, Farmer.id != KEEP_FARMER_ID))
            if other:  # raqam seed fermerida bo'lsa, unga boshqa raqam beriladi
                other.phone = f"+99899{other.id:07d}"
                db.flush()
            farmer.phone, farmer.telegram_id = phone, telegram_id
    with SessionLocal() as db:
        qibray = db.scalar(select(District.id).where(District.name.like("Qibray%")))
        blight = db.scalar(select(func.count(func.distinct(Diagnosis.farmer_id))).join(Farmer).where(
            Farmer.district_id == qibray, func.lower(Diagnosis.disease) == "fitoftoroz"))
        open_alerts = db.scalar(select(func.count(Alert.id)).where(Alert.status.in_(("open", "seen"))))
        farmer = db.get(Farmer, KEEP_FARMER_ID)
        print(f"Demo tayyor: Qibray'da fitoftoroz — {blight} ta, ochiq ogohlantirish — {open_alerts} ta.")
        if farmer:
            print(f"Fermer #{farmer.id} {farmer.full_name}: telefon {farmer.phone}, "
                  f"Telegram {'ulangan' if farmer.telegram_id else 'ulanmagan'}.")


if __name__ == "__main__":
    sys.exit(main())
