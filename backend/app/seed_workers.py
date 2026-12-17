"""Demo xodimlar va ish haqi to'lovlari (fermer #83, Qibray). Alohida: python -m app.seed_workers
(bazani tozalamaydi, xodimi bor bo'lsa hech narsa qilmaydi). python -m app.seed ham shuni chaqiradi."""
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal, now_tashkent
from app.models import Farmer, Finance, SalaryPayment, Worker

DEMO_FARMER_ID = 83
# (ism, telefon [sun'iy], lavozim, oylik so'm, necha oy oldin ishga kirgan)
DEMO_WORKERS = [
    ("Rustam Karimov", "+998900001001", "traktorchi", 4_500_000, 14),
    ("Dilshod Ergashev", "+998900001002", "ishchi", 3_200_000, 9),
    ("Sardor Tursunov", "+998900001003", "ishchi", 3_000_000, 2),
    ("Bahodir Usmonov", "+998900001004", "qorovul", 2_800_000, 20),
]
PAID_MONTHS = 3  # o'tgan 3 oy


def month_back(today: date, back: int) -> tuple[int, int]:
    """Bugundan back oy oldingi (yil, oy)."""
    index = today.year * 12 + today.month - 1 - back
    return index // 12, index % 12 + 1


def add_demo_workers(db: Session) -> int:
    """Demo fermerga 4 xodim va o'tgan 3 oylik to'lovlarni (moliyadagi "ish haqi" bilan) qo'shadi. Soni qaytadi."""
    farmer = db.get(Farmer, DEMO_FARMER_ID)
    if farmer is None or db.scalar(select(Worker.id).where(Worker.farmer_id == farmer.id)):
        return 0
    today = now_tashkent().date()
    for name, phone, position, salary, months_ago in DEMO_WORKERS:
        year, month = month_back(today, months_ago)
        worker = Worker(farmer_id=farmer.id, full_name=name, phone=phone, position=position,
                        monthly_salary_uzs=salary, hired_at=date(year, month, 1))
        db.add(worker)
        db.flush()
        for back in range(PAID_MONTHS, 0, -1):
            year, month = month_back(today, back)
            if date(year, month, 1) < worker.hired_at.replace(day=1):
                continue  # ishga kirmasdan oldingi oyga to'lov yo'q
            paid_at = datetime(year, month, 28, 12, 0)
            label = f"{year}-{month:02d}"
            finance = Finance(farmer_id=farmer.id, kind="expense", category="ish haqi", amount_uzs=salary,
                              note=f"{name} ({position}), {label} oyi ish haqi", created_at=paid_at)
            db.add(finance)
            db.flush()
            db.add(SalaryPayment(worker_id=worker.id, month=label, amount_uzs=salary, paid_at=paid_at,
                                 finance_id=finance.id))
    return len(DEMO_WORKERS)


if __name__ == "__main__":
    with SessionLocal.begin() as session:
        added = add_demo_workers(session)
    print(f"{added} ta demo xodim qo'shildi" if added else "O'tkazib yuborildi: fermer #83 yo'q yoki xodimlari bor")
