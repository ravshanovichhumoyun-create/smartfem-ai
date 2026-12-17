"""Xodimlar va ish haqi sxemalari. FAQAT fermerning o'z endpointlari uchun (Data Firewall, CLAUDE.md 6-bo'lim):
Tuman va Respublika endpointlarida bularni ISHLATMANG."""
import re
from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.schemas import OrmModel

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)]
Position = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]
Phone = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=30)]
Salary = Annotated[int, Field(ge=0, le=1_000_000_000)]


class WorkerIn(BaseModel):
    """Yangi xodim."""
    full_name: Name
    phone: Phone = None
    position: Position
    monthly_salary_uzs: Salary
    hired_at: date


class WorkerPatch(BaseModel):
    """Xodimni tahrirlash: berilgan maydonlargina o'zgaradi. is_active=false - ishdan bo'shatish."""
    full_name: Name | None = None
    phone: Phone = None
    position: Position | None = None
    monthly_salary_uzs: Salary | None = None
    hired_at: date | None = None
    is_active: bool | None = None


class PayIn(BaseModel):
    """Oylik to'lash. month ("2026-12") bo'sh bo'lsa joriy oy, amount bo'sh bo'lsa xodimning oyligi."""
    month: str | None = None
    amount_uzs: Annotated[int | None, Field(gt=0, le=1_000_000_000)] = None

    @field_validator("month")
    @classmethod
    def check_month(cls, v: str | None) -> str | None:
        """Oy "YYYY-MM" ko'rinishida bo'lishi shart."""
        if v is not None and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", v):
            raise ValueError("oy noto'g'ri")
        return v


class PaymentOut(OrmModel):
    """To'langan oylik."""
    id: int
    worker_id: int
    month: str
    amount_uzs: int
    paid_at: datetime


class WorkerOut(OrmModel):
    """Xodim va shu oydagi to'lov holati."""
    id: int
    full_name: str
    phone: str | None
    position: str
    monthly_salary_uzs: int
    hired_at: date
    is_active: bool
    paid_this_month_uzs: int = 0
    paid_this_month: bool = False
    payments: list[PaymentOut] = []  # oxirgi to'lovlar, yangisi birinchi


class WorkersSummary(BaseModel):
    """Tepadagi kartochkalar: faol xodimlar soni, oylik fond, shu oyda to'langan, to'lanmagan qolgan."""
    month: str
    count: int
    payroll_uzs: int
    paid_uzs: int
    unpaid_uzs: int


class WorkersOut(BaseModel):
    """Xodimlar sahifasi javobi."""
    summary: WorkersSummary
    workers: list[WorkerOut]
