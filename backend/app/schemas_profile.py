"""Fermer profili, dalalari va xarajat formasi (FAQAT fermerning o'ziga, Data Firewall)."""
from datetime import date as Date
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.schemas import DistrictOut, FieldOut, OrmModel, RegionOut

Text150 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)]
STAGES = ["ekishga tayyorgarlik", "o'sish", "gullash", "hosil pishishi"]


class ProfileOut(BaseModel):
    """Fermer profili: shaxsiy ma'lumot, joylashuv, dalalar, Telegram va sozlamalar."""
    id: int
    full_name: str
    phone: str
    farm_name: str | None
    producer_type: str
    total_area_ha: float
    telegram_linked: bool
    morning_enabled: bool
    district: DistrictOut
    region: RegionOut
    fields: list[FieldOut]


class ProfilePatch(BaseModel):
    """Profilni qisman o'zgartirish. Telefon o'zgarmaydi (kirish va Telegram shu raqamga bog'langan)."""
    full_name: Text150 | None = None
    farm_name: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=150)] = None
    district_id: int | None = None
    morning_enabled: bool | None = None


class FieldIn(BaseModel):
    """Yangi dala."""
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    crop: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]
    area_ha: Annotated[float, Field(gt=0, le=100_000)]
    stage: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=50)] = None


class FieldPatch(BaseModel):
    """Dalani qisman o'zgartirish."""
    name: Annotated[str | None, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] = None
    crop: Annotated[str | None, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)] = None
    area_ha: Annotated[float | None, Field(gt=0, le=100_000)] = None
    stage: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=50)] = None


class ExpenseIn(BaseModel):
    """Saytdagi xarajat formasi: faqat moliyaga yoziladi (ish sifatida EMAS)."""
    date: Date | None = None
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]
    amount_uzs: Annotated[int, Field(gt=0, le=100_000_000_000)]
    note: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=300)] = None
