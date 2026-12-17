"""Qibray tumanidagi bitta demo fermerning telefonini berilgan raqamga almashtiradi (o'z Telegramingizni sinash uchun).

Ishga tushirish (backend/ papkasidan):  venv/bin/python -m scripts.set_demo_phone "+998 90 123 45 67"
Raqam faqat bazaga (agro.db, gitda yo'q) yoziladi, kodga yozilmaydi.
"""
import sys

from sqlalchemy import select

from app.db import SessionLocal
from app.models import District, Farmer
from app.security import normalize_phone


def main() -> None:
    """Raqamni tekshiradi va Qibraydagi birinchi demo fermerga yozadi."""
    if len(sys.argv) != 2:
        sys.exit('Foydalanish: python -m scripts.set_demo_phone "+998901234567"')
    phone = normalize_phone(sys.argv[1])
    if phone is None:
        sys.exit("Telefon raqam noto'g'ri. Masalan: +998 90 123 45 67")
    with SessionLocal() as db:
        taken = db.scalar(select(Farmer).where(Farmer.phone == phone))
        if taken is not None:
            sys.exit(f"Bu raqam allaqachon fermer #{taken.id} ({taken.full_name}) da bor.")
        farmer = db.scalar(select(Farmer).join(District).where(District.name.like("Qibray%")).order_by(Farmer.id))
        if farmer is None:
            sys.exit("Qibray tumanida fermer topilmadi. Avval: python -m app.seed")
        farmer.phone = phone
        farmer.telegram_id = None  # botda qaytadan ulanadi
        db.commit()
        print(f"Tayyor: fermer #{farmer.id} {farmer.full_name} ({farmer.district.name}) telefoni almashtirildi.")
        print("Endi Telegram botda /start bosib, raqamingizni ulashing.")


if __name__ == "__main__":
    main()
