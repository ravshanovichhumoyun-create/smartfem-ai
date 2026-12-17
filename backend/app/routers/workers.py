"""Fermerning XODIMLARI va ish haqi. Faqat fermerning o'zi (own_farmer): Tuman va Respublika bu yerga KIRA OLMAYDI
(Data Firewall). Oylik to'langanda moliyaga "ish haqi" xarajati ham yoziladi."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import own_farmer
from app.models import Farmer, Finance, SalaryPayment, Worker
from app.schemas_workers import (PayIn, PaymentOut, WorkerIn, WorkerOut, WorkerPatch, WorkersOut, WorkersSummary)

router = APIRouter(prefix="/api/farmers/{farmer_id}/workers", tags=["xodimlar"])
PAYMENTS_SHOWN = 6  # har xodim uchun ko'rsatiladigan oxirgi to'lovlar soni


def own_worker(db: Session, farmer: Farmer, worker_id: int) -> Worker:
    """Fermerning xodimi (boshqa fermerniki yoki yo'q bo'lsa 404)."""
    worker = db.get(Worker, worker_id)
    if worker is None or worker.farmer_id != farmer.id:
        raise HTTPException(404, "Bunday xodim topilmadi.")
    return worker


def worker_out(worker: Worker, payments: list[SalaryPayment], month: str) -> WorkerOut:
    """Xodim + shu oydagi to'lov holati + oxirgi to'lovlar."""
    paid = sum(p.amount_uzs for p in payments if p.month == month)
    out = WorkerOut.model_validate(worker)
    out.paid_this_month_uzs = paid
    out.paid_this_month = paid > 0
    out.payments = [PaymentOut.model_validate(p) for p in payments[:PAYMENTS_SHOWN]]
    return out


def build_list(db: Session, farmer: Farmer) -> WorkersOut:
    """Hamma xodimlar (faollar birinchi) va yig'indilar."""
    month = f"{now_tashkent():%Y-%m}"
    workers = db.scalars(select(Worker).where(Worker.farmer_id == farmer.id)
                         .order_by(Worker.is_active.desc(), Worker.id)).all()
    pays: dict[int, list[SalaryPayment]] = {w.id: [] for w in workers}
    for p in db.scalars(select(SalaryPayment).join(Worker).where(Worker.farmer_id == farmer.id)
                        .order_by(SalaryPayment.month.desc(), SalaryPayment.id.desc())):
        pays[p.worker_id].append(p)
    items = [worker_out(w, pays[w.id], month) for w in workers]
    active = [w for w in items if w.is_active]
    # Shu oyda ishga kirganlar ham hisobga olinadi; keyingi oyda kiradiganlar emas
    due = [w for w in active if f"{w.hired_at:%Y-%m}" <= month]
    summary = WorkersSummary(
        month=month, count=len(active), payroll_uzs=sum(w.monthly_salary_uzs for w in active),
        paid_uzs=sum(w.paid_this_month_uzs for w in items),
        unpaid_uzs=sum(max(w.monthly_salary_uzs - w.paid_this_month_uzs, 0) for w in due))
    return WorkersOut(summary=summary, workers=items)


@router.get("", response_model=WorkersOut)
def list_workers(farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Xodimlar ro'yxati va tepadagi kartochkalar uchun yig'indilar."""
    return build_list(db, farmer)


@router.post("", response_model=WorkerOut, status_code=201)
def create_worker(body: WorkerIn, farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Yangi xodim qo'shadi."""
    if body.hired_at > now_tashkent().date():
        raise HTTPException(422, "Ishga kirgan sana kelajakda bo'lishi mumkin emas.")
    worker = Worker(farmer_id=farmer.id, **body.model_dump())
    db.add(worker)
    db.commit()
    return worker_out(worker, [], f"{now_tashkent():%Y-%m}")


@router.patch("/{worker_id}", response_model=WorkerOut)
def update_worker(worker_id: int, body: WorkerPatch, farmer: Farmer = Depends(own_farmer),
                  db: Session = Depends(get_db)):
    """Xodim ma'lumotini tahrirlaydi. is_active=false - "o'chirish" (faol emas), true - qayta faollashtirish."""
    worker = own_worker(db, farmer, worker_id)
    changes = body.model_dump(exclude_unset=True)
    for key in ("full_name", "position", "monthly_salary_uzs", "hired_at", "is_active"):
        if key in changes and changes[key] is None:
            raise HTTPException(422, f"Noto'g'ri yoki kiritilmagan ma'lumot: {key}")
    if changes.get("hired_at") and changes["hired_at"] > now_tashkent().date():
        raise HTTPException(422, "Ishga kirgan sana kelajakda bo'lishi mumkin emas.")
    for key, value in changes.items():
        setattr(worker, key, value)
    db.commit()
    month = f"{now_tashkent():%Y-%m}"
    return worker_out(worker, list(db.scalars(select(SalaryPayment).where(SalaryPayment.worker_id == worker.id)
                                              .order_by(SalaryPayment.month.desc(), SalaryPayment.id.desc()))), month)


@router.delete("/{worker_id}", response_model=WorkerOut)
def deactivate_worker(worker_id: int, farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Xodimni faol emas qiladi (to'lov tarixi saqlanadi)."""
    return update_worker(worker_id, WorkerPatch(is_active=False), farmer, db)


@router.post("/{worker_id}/pay", response_model=PaymentOut, status_code=201)
def pay_salary(worker_id: int, body: PayIn | None = None, farmer: Farmer = Depends(own_farmer),
               db: Session = Depends(get_db)):
    """Oylik to'laydi va moliyaga "ish haqi" xarajati yozadi. Bir oyga bir marta."""
    body = body or PayIn()
    worker = own_worker(db, farmer, worker_id)
    now = now_tashkent()
    month = body.month or f"{now:%Y-%m}"
    if month > f"{now:%Y-%m}":
        raise HTTPException(422, "Kelgusi oy uchun oylik to'lab bo'lmaydi.")
    if not worker.is_active:
        raise HTTPException(409, "Bu xodim faol emas. Avval uni qayta faollashtiring.")
    amount = body.amount_uzs or worker.monthly_salary_uzs
    if amount <= 0:
        raise HTTPException(422, "Oylik summasi 0 bo'lishi mumkin emas. Avval xodim oyligini kiriting.")
    if db.scalar(select(SalaryPayment.id).where(SalaryPayment.worker_id == worker.id, SalaryPayment.month == month)):
        raise HTTPException(409, f"{worker.full_name}ga {month} oyi uchun oylik allaqachon to'langan.")

    finance = Finance(farmer_id=farmer.id, kind="expense", category="ish haqi", amount_uzs=amount,
                      note=f"{worker.full_name} ({worker.position}), {month} oyi ish haqi", created_at=now)
    db.add(finance)
    db.flush()
    payment = SalaryPayment(worker_id=worker.id, month=month, amount_uzs=amount, paid_at=now, finance_id=finance.id)
    db.add(payment)
    try:
        db.commit()
    except IntegrityError:  # ikki marta tez bosilganda
        db.rollback()
        raise HTTPException(409, "Bu oy uchun oylik allaqachon to'langan.") from None
    return payment
