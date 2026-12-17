"""Tuman paneli javoblari. DATA FIREWALL: bu yerda moliya, xarajat summasi, raw_text, xodim va maosh YO'Q.
Javob faqat shu sxemadagi maydonlardan iborat (qo'shimcha maydon avtomatik tashlab yuboriladi)."""
import json
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AliasChoices, BaseModel, BeforeValidator, Field, StringConstraints

from app.schemas import OrmModel


class CropArea(BaseModel):
    """Ekin bo'yicha maydon."""
    crop: str
    area_ha: float
    fields: int


class DistrictSummary(BaseModel):
    """Tuman bo'yicha asosiy raqamlar."""
    district_name: str
    region_name: str
    farmers: int
    active_farmers: int  # oxirgi 7 kunda ish yozganlar
    total_area_ha: float
    crops: list[CropArea]
    diagnoses_14d: int
    open_alerts: int
    help_needed: int  # holati sariq yoki qizil fermerlar


class AlertRow(BaseModel):
    """Kasallik tarqalishi ogohlantirishi. status: open / seen / resolved."""
    id: int
    disease: str | None
    message: str
    level: str
    status: str
    farmers_count: int
    created_at: datetime


class WatchRow(BaseModel):
    """Hali ogohlantirish chegarasiga yetmagan, lekin kuzatuvdagi kasallik."""
    disease: str
    farmers_count: int


class AlertsOut(BaseModel):
    """Ogohlantirishlar va kuzatuvdagi kasalliklar."""
    alerts: list[AlertRow]
    watch: list[WatchRow]
    threshold: int


class AlertPatch(BaseModel):
    """Ogohlantirish holatini belgilash: ko'rildi yoki chora ko'rildi."""
    status: Literal["seen", "resolved"]


class FarmerRow(BaseModel):
    """Tumandagi fermer (moliyasiz, xodimsiz)."""
    id: int
    full_name: str
    farm_name: str | None
    crops: list[str]
    total_area_ha: float
    status: str
    last_activity: datetime | None


class DiseaseRow(BaseModel):
    """Kasallik statistikasi."""
    disease: str
    cases: int
    farmers: int
    high: int  # og'ir holatlar soni
    last_at: datetime


class DiagnosesOut(BaseModel):
    """Oxirgi N kun kasalliklari."""
    days: int
    total: int
    items: list[DiseaseRow]


class CropRow(BaseModel):
    """Ekin rejasi va hosil prognozi."""
    crop: str
    area_ha: float  # tumandagi dalalar maydoni
    planned_ha: float  # tumandagi reja
    expected_yield_t: float | None
    balance_pct: float | None  # respublika bo'yicha reja / me'yor
    surplus: bool  # balans 85% dan oshgan


class CropsOut(BaseModel):
    """Tuman ekin rejasi."""
    season_year: int
    items: list[CropRow]


def _json(value):
    """Bazadagi JSON matn -> obyekt."""
    return json.loads(value) if isinstance(value, str) else value


class WorkRow(BaseModel):
    """Bajarilgan ish turi bo'yicha jami (summasiz)."""
    type: str
    count: int
    quantity: float | None = None
    unit: str | None = None


class ReportField(BaseModel):
    """Hisobotdagi dala."""
    name: str
    crop: str
    area_ha: float
    stage: str | None = None
    works: list[WorkRow] = []
    expected_yield_t: float | None = None


class ReportDiagnosis(BaseModel):
    """Hisobotdagi diagnoz."""
    date: str
    field: str | None = None
    crop: str
    disease: str
    severity: str


class ReportTotals(BaseModel):
    """Hisobot jami."""
    fields: int
    area_ha: float
    activities: int
    expected_yield_t: float


class ReportSummary(BaseModel):
    """Hisobot mazmuni: faqat ruxsat etilgan maydonlar."""
    fields: list[ReportField] = []
    other_works: list[WorkRow] = []
    diagnoses: list[ReportDiagnosis] = []
    totals: ReportTotals


class ReportRow(OrmModel):
    """Fermerdan kelgan hisobot."""
    id: int
    farmer_id: int
    farmer_name: str
    farm_name: str | None
    period: str
    status: str
    summary: Annotated[ReportSummary, BeforeValidator(_json)] = Field(
        validation_alias=AliasChoices("summary", "summary_json"))
    created_at: datetime


class ReviewIn(BaseModel):
    """Hisobotni tasdiqlash yoki qaytarish."""
    action: Literal["approve", "return"]


class BroadcastIn(BaseModel):
    """Tumandagi fermerlarga xabar."""
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)]


class BroadcastOut(BaseModel):
    """Xabar natijasi."""
    total: int  # tumandagi fermerlar
    linked: int  # Telegramga ulanganlar
    sent: int
    failed: int
