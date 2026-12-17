"""Fermer profili: ma'lumot, tahrirlash, dalalar va xarajat qo'shish. Faqat fermerning o'zi (token bo'yicha).
Bu router farmers.py dan OLDIN ulanadi, aks holda /farmers/me "id" deb o'qilib qoladi."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import CurrentUser, require_farmer
from app.models import Activity, District, Diagnosis, Farmer, Field, Finance
from app.routers.farmer_data import activity_time
from app.schemas import FieldOut
from app.schemas_private import FinanceEntryOut
from app.schemas_profile import ExpenseIn, FieldIn, FieldPatch, ProfileOut, ProfilePatch

router = APIRouter(prefix="/api/farmers/me", tags=["profil"])


def profile_out(farmer: Farmer) -> ProfileOut:
    """Profil javobi."""
    return ProfileOut(id=farmer.id, full_name=farmer.full_name, phone=farmer.phone, farm_name=farmer.farm_name,
                      producer_type=farmer.producer_type, total_area_ha=farmer.total_area_ha,
                      telegram_linked=farmer.telegram_id is not None, morning_enabled=farmer.morning_enabled,
                      district=farmer.district, region=farmer.district.region, fields=farmer.fields)


def recount_area(farmer: Farmer) -> None:
    """Fermerning umumiy maydonini dalalar yig'indisiga tenglaydi."""
    farmer.total_area_ha = round(sum(f.area_ha for f in farmer.fields), 2)


def own_field_or_404(farmer: Farmer, field_id: int) -> Field:
    """Fermerning dalasi, boshqaning dalasi bo'lsa 404."""
    field = next((f for f in farmer.fields if f.id == field_id), None)
    if field is None:
        raise HTTPException(404, "Sizda bunday dala yo'q.")
    return field


@router.get("", response_model=ProfileOut)
def get_profile(user: CurrentUser = Depends(require_farmer)):
    """Mening profilim."""
    return profile_out(user.farmer)


@router.patch("", response_model=ProfileOut)
def update_profile(body: ProfilePatch, user: CurrentUser = Depends(require_farmer), db: Session = Depends(get_db)):
    """Ism, xo'jalik nomi, tuman va ertalabki xabar sozlamasini o'zgartiradi."""
    farmer = user.farmer
    data = body.model_dump(exclude_unset=True)
    if data.get("full_name") is None:
        data.pop("full_name", None)
    if "district_id" in data:
        if data["district_id"] is None or db.get(District, data["district_id"]) is None:
            raise HTTPException(404, "Bunday tuman topilmadi")
    if data.get("morning_enabled") is None:
        data.pop("morning_enabled", None)
    if "farm_name" in data:
        data["farm_name"] = data["farm_name"] or None
    for key, value in data.items():
        setattr(farmer, key, value)
    db.commit()
    db.refresh(farmer)
    return profile_out(farmer)


@router.post("/fields", response_model=FieldOut, status_code=201)
def add_field(body: FieldIn, user: CurrentUser = Depends(require_farmer), db: Session = Depends(get_db)):
    """Yangi dala qo'shadi."""
    farmer = user.farmer
    field = Field(farmer_id=farmer.id, **body.model_dump())
    db.add(field)
    db.flush()
    db.refresh(farmer)
    recount_area(farmer)
    db.commit()
    return field


@router.patch("/fields/{field_id}", response_model=FieldOut)
def edit_field(field_id: int, body: FieldPatch, user: CurrentUser = Depends(require_farmer),
               db: Session = Depends(get_db)):
    """Dalani tahrirlaydi."""
    farmer = user.farmer
    field = own_field_or_404(farmer, field_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        if key == "stage":
            value = value or None  # bo'sh bosqich = ko'rsatilmagan
        elif value is None:
            continue  # nom, ekin, maydon bo'sh bo'lishi mumkin emas
        setattr(field, key, value)
    recount_area(farmer)
    db.commit()
    return field


@router.delete("/fields/{field_id}", status_code=204)
def delete_field(field_id: int, user: CurrentUser = Depends(require_farmer), db: Session = Depends(get_db)):
    """Dalani o'chiradi. Shu dalaga bog'liq ish va diagnozlar saqlanadi, faqat dalasiz qoladi."""
    farmer = user.farmer
    field = own_field_or_404(farmer, field_id)
    db.execute(update(Activity).where(Activity.field_id == field.id).values(field_id=None))
    db.execute(update(Diagnosis).where(Diagnosis.field_id == field.id).values(field_id=None))
    db.delete(field)
    db.flush()
    db.refresh(farmer)
    recount_area(farmer)
    db.commit()


@router.post("/expenses", response_model=FinanceEntryOut, status_code=201)
def add_expense(body: ExpenseIn, user: CurrentUser = Depends(require_farmer), db: Session = Depends(get_db)):
    """Xarajat qo'shadi. FAQAT finance ga yoziladi: dala ishi (activities) yaratilmaydi."""
    entry = Finance(farmer_id=user.farmer.id, kind="expense", category=body.category, amount_uzs=body.amount_uzs,
                    note=body.note or None, created_at=activity_time(body.date))
    db.add(entry)
    db.commit()
    return entry
