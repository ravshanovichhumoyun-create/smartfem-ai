"""FAQAT fermerning o'z endpointlari uchun: bu yerda pul (cost_uzs, finance) va raw_text bor.
Tuman va Respublika endpointlarida bu sxemalarni ISHLATMANG (Data Firewall, CLAUDE.md 6-bo'lim)."""
from datetime import date as Date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.schemas import OrmModel
from app.services.ai_schemas import ActivityType, Unit


class ActivityIn(BaseModel):
    """Yangi dala ishi. Fermer token'dan olinadi; farmer_id berilsa, u bilan bir xil bo'lishi shart.
    Dala field_id yoki field_name ("2-dala", bot AI'dan oladi) bilan ko'rsatiladi."""
    farmer_id: int | None = None
    field_id: int | None = None
    field_name: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=100)] = None
    type: ActivityType
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    quantity: Annotated[float | None, Field(ge=0, le=10_000_000)] = None
    unit: Unit | None = None
    cost_uzs: Annotated[int | None, Field(ge=0, le=100_000_000_000)] = None
    source: Literal["voice", "text", "web"] = "web"  # voice/text faqat botdan qabul qilinadi
    raw_text: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=2000)] = None
    # Saytdagi forma uchun: ish sanasi (bo'sh bo'lsa hozir) va moliyadagi xarajat turi (bo'sh bo'lsa ish turi)
    date: Date | None = None
    category: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=50)] = None


class ActivityOut(OrmModel):
    """Dala ishi, xarajati bilan (faqat fermerning o'ziga)."""
    id: int
    farmer_id: int
    field_id: int | None
    field_name: str | None
    type: str
    description: str
    quantity: float | None
    unit: str | None
    cost_uzs: int | None
    source: str
    raw_text: str | None
    created_at: datetime


class MoneyTotals(BaseModel):
    """Xarajat, daromad va qoldiq (so'mda)."""
    expense_uzs: int = 0
    income_uzs: int = 0
    balance_uzs: int = 0


class MonthFinance(MoneyTotals):
    """Bir oylik yig'indi. month: "2026-12"."""
    month: str


class CategoryAmount(BaseModel):
    """Xarajat turi bo'yicha jami."""
    category: str
    amount_uzs: int


class FinanceEntryOut(OrmModel):
    """Bitta moliya yozuvi."""
    id: int
    kind: str
    category: str
    amount_uzs: int
    note: str | None
    activity_id: int | None
    created_at: datetime


class FinanceOut(BaseModel):
    """Fermerning shaxsiy moliyasi oylar kesimida (grafik uchun) + oxirgi yozuvlar."""
    months: list[MonthFinance]
    total: MoneyTotals
    expense_by_category: list[CategoryAmount]
    recent: list[FinanceEntryOut]
