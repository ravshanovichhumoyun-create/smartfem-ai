"""Fermerning SHAXSIY kabineti: dalalar, ishlar (xarajati bilan), moliya.
Faqat fermerning o'zi (token bo'yicha). Tuman va Respublika bu yerga KIRA OLMAYDI (Data Firewall)."""
from datetime import datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import CurrentUser, own_farmer, require_farmer
from app.models import Activity, Farmer, Field, Finance
from app.schemas import FieldOut
from app.schemas_private import (ActivityIn, ActivityOut, CategoryAmount, FinanceEntryOut, FinanceOut, MoneyTotals,
                                 MonthFinance)
from app.services.gemini import normalize_field_name

router = APIRouter(prefix="/api", tags=["fermer kabineti"])


def own_field(farmer: Farmer, field_id: int | None = None, name: str | None = None) -> Field | None:
    """Fermerning dalasi: id bo'yicha (topilmasa 404) yoki nomi bo'yicha ("2 dala" -> "2-dala", topilmasa None)."""
    if field_id is not None:
        field = next((f for f in farmer.fields if f.id == field_id), None)
        if field is None:
            raise HTTPException(404, "Sizda bunday dala yo'q.")
        return field
    if name:
        wanted = (normalize_field_name(name) or "").lower()
        return next((f for f in farmer.fields if f.name.lower() == wanted), None)
    return None


def activity_time(day) -> datetime:
    """Ish vaqti: sana berilmasa hozir; berilsa o'sha kun (bugun bo'lsa hozirgi soat, o'tgan kun bo'lsa 12:00)."""
    now = now_tashkent()
    if day is None or day == now.date():
        return now
    if day > now.date():
        raise HTTPException(422, "Sana kelajakda bo'lishi mumkin emas.")
    if day < now.date() - timedelta(days=366):
        raise HTTPException(422, "Sana juda eski: eng ko'pi bilan 1 yil oldin.")
    return datetime.combine(day, time(12, 0))


@router.post("/activities", response_model=ActivityOut, status_code=201)
def create_activity(body: ActivityIn, user: CurrentUser = Depends(require_farmer), db: Session = Depends(get_db)):
    """Dala ishini saqlaydi. Xarajat (cost_uzs) bo'lsa, fermerning moliyasiga ham yoziladi."""
    farmer = user.farmer
    if body.farmer_id not in (None, farmer.id):
        raise HTTPException(403, "Siz faqat o'zingiz uchun ish yoza olasiz.")
    # Saytdan kelgani doim "web"; ovoz/matn manbasini faqat bot ko'rsata oladi
    source = (body.source if body.source != "web" else "text") if user.via_bot else "web"
    field = own_field(farmer, body.field_id, body.field_name)
    created_at = activity_time(body.date)

    activity = Activity(farmer_id=farmer.id, field_id=field.id if field else None, type=body.type,
                        description=body.description, quantity=body.quantity,
                        unit=body.unit if body.quantity is not None else None,
                        cost_uzs=body.cost_uzs or None, source=source, raw_text=body.raw_text, created_at=created_at)
    db.add(activity)
    db.flush()
    if body.cost_uzs:
        db.add(Finance(farmer_id=farmer.id, kind="expense", category=body.category or body.type,
                       amount_uzs=body.cost_uzs, note=body.description, activity_id=activity.id,
                       created_at=activity.created_at))
    db.commit()
    return activity


@router.get("/farmers/{farmer_id}/fields", response_model=list[FieldOut])
def list_fields(farmer: Farmer = Depends(own_farmer)):
    """Fermerning dalalari."""
    return farmer.fields


@router.get("/farmers/{farmer_id}/activities", response_model=list[ActivityOut])
def list_activities(
    farmer: Farmer = Depends(own_farmer),
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    db: Session = Depends(get_db),
):
    """Oxirgi ishlar (botdan kelganlari ham), yangisi birinchi."""
    return db.scalars(select(Activity).where(Activity.farmer_id == farmer.id)
                      .order_by(Activity.created_at.desc(), Activity.id.desc()).limit(limit).offset(offset)).all()


def last_months(count: int) -> list[str]:
    """Oxirgi count oy, eskisidan yangisiga: ["2026-07", ..., "2026-12"]."""
    now = now_tashkent()
    year, month = now.year, now.month
    months = []
    for _ in range(count):
        months.append(f"{year}-{month:02d}")
        year, month = (year - 1, 12) if month == 1 else (year, month - 1)
    return months[::-1]


def totals(expense: int, income: int) -> dict:
    """Xarajat, daromad va qoldiq."""
    return {"expense_uzs": expense, "income_uzs": income, "balance_uzs": income - expense}


@router.get("/farmers/{farmer_id}/finance", response_model=FinanceOut)
def finance(
    farmer: Farmer = Depends(own_farmer),
    months: Annotated[int, Query(ge=1, le=24)] = 6,
    db: Session = Depends(get_db),
):
    """Shaxsiy moliya: oylar kesimida xarajat/daromad, xarajat turlari va oxirgi 20 yozuv."""
    month_list = last_months(months)
    start = datetime.strptime(month_list[0], "%Y-%m")
    in_range = (Finance.farmer_id == farmer.id, Finance.created_at >= start)

    month_col = func.strftime("%Y-%m", Finance.created_at)
    sums = {(m, kind): amount for m, kind, amount in db.execute(
        select(month_col, Finance.kind, func.sum(Finance.amount_uzs)).where(*in_range)
        .group_by(month_col, Finance.kind))}
    month_rows = [MonthFinance(month=m, **totals(sums.get((m, "expense"), 0), sums.get((m, "income"), 0)))
                  for m in month_list]

    categories = db.execute(
        select(Finance.category, func.sum(Finance.amount_uzs).label("amount"))
        .where(*in_range, Finance.kind == "expense").group_by(Finance.category).order_by(func.sum(Finance.amount_uzs).desc()))
    recent = db.scalars(select(Finance).where(Finance.farmer_id == farmer.id)
                        .order_by(Finance.created_at.desc(), Finance.id.desc()).limit(20))
    return FinanceOut(
        months=month_rows,
        total=MoneyTotals(**totals(sum(r.expense_uzs for r in month_rows), sum(r.income_uzs for r in month_rows))),
        expense_by_category=[CategoryAmount(category=c, amount_uzs=a) for c, a in categories],
        recent=[FinanceEntryOut.model_validate(f) for f in recent],
    )
