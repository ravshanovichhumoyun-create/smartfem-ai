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
    inactive_farmers: int  # 14 kundan beri faol emas
    agronomist_pending: int  # javob kutayotgan diagnozlar


class AlertRow(BaseModel):
    """Kasallik tarqalishi ogohlantirishi. status: open / seen / action / closed."""
    id: int
    disease: str | None
    message: str
    level: str
    status: str
    note: str | None = None
    farmers_count: int
    created_at: datetime
    updated_at: datetime | None = None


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
    """Ogohlantirish holati: ko'rildi / chora ko'rildi / yopildi, ixtiyoriy izoh bilan."""
    status: Literal["open", "seen", "action", "closed"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class FarmerRow(BaseModel):
    """Tumandagi fermer (moliyasiz, xodimsiz)."""
    id: int
    full_name: str
    farm_name: str | None
    crops: list[str]
    total_area_ha: float
    status: str
    phone: str
    telegram_linked: bool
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
    planned_yield_t: float | None
    fact_pct: float | None  # haqiqiy maydon / reja * 100
    balance_pct: float | None  # respublika bo'yicha reja / me'yor
    surplus: bool  # balans 85% dan oshgan
    shortage: bool  # balans 60% dan past: tanqislik xavfi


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
    review_note: str | None = None
    reviewed_at: datetime | None = None
    summary: Annotated[ReportSummary, BeforeValidator(_json)] = Field(
        validation_alias=AliasChoices("summary", "summary_json"))
    created_at: datetime


class ReviewIn(BaseModel):
    """Hisobotni tasdiqlash yoki izoh bilan qaytarish (qaytarishda izoh majburiy)."""
    action: Literal["approve", "return"]
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class AudienceIn(BaseModel):
    """Xabar kimga: hammasi / ekin bo'yicha / ogohlantirishi borlar / nofaollar / qo'lda tanlanganlar."""
    audience: Literal["all", "crop", "alerted", "inactive", "manual"] = "all"
    crop: str | None = None  # audience=crop
    disease: str | None = None  # audience=alerted: faqat shu kasallik
    farmer_ids: list[int] = []  # audience=manual


class BroadcastIn(AudienceIn):
    """Tumandagi fermerlarga xabar."""
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)]


class AudiencePreview(BaseModel):
    """Yuborishdan oldin: nechta fermerga ketadi."""
    total: int  # tanlangan fermerlar
    linked: int  # xabar oladiganlar (Telegramga ulangan)
    unlinked: int


class BroadcastOut(BaseModel):
    """Xabar natijasi."""
    id: int
    total: int
    linked: int
    sent: int
    failed: int


class RecipientRow(BaseModel):
    """Xabar oluvchi. status: sent / failed / no_telegram."""
    farmer_id: int
    full_name: str
    status: str


class BroadcastRow(BaseModel):
    """Yuborilgan xabar tarixi."""
    id: int
    audience: str
    detail: str | None
    text: str
    total: int
    linked: int
    sent: int
    staff_name: str
    created_at: datetime


class BroadcastDetail(BroadcastRow):
    """Xabar va oluvchilar ro'yxati."""
    recipients: list[RecipientRow]


class InactiveRow(BaseModel):
    """14 kundan beri faol bo'lmagan fermer."""
    id: int
    full_name: str
    farm_name: str | None
    phone: str
    telegram_linked: bool
    last_activity: datetime | None
    days: int | None  # None: hech qachon faol bo'lmagan


class CardField(BaseModel):
    """Fermer kartochkasidagi dala."""
    id: int
    name: str
    crop: str
    area_ha: float
    stage: str | None
    disease: str | None  # so'nggi 14 kunda aniqlangan kasallik


class CardDiagnosis(BaseModel):
    """Kartochkadagi diagnoz."""
    id: int
    created_at: datetime
    field: str | None
    crop: str
    disease: str
    severity: str
    confidence: float
    escalate: bool
    confirmed: bool  # agronom tasdiqlagan


class CardWork(BaseModel):
    """Kartochkadagi oxirgi ish (summasiz, matnsiz)."""
    type: str
    field: str | None
    quantity: float | None
    unit: str | None
    source: str
    created_at: datetime


class FarmerCard(BaseModel):
    """Fermer kartochkasi: dalalar, ekinlar, diagnozlar, oxirgi faollik, Telegram holati. Moliya/xodim YO'Q."""
    id: int
    full_name: str
    farm_name: str | None
    phone: str
    producer_type: str
    status: str
    total_area_ha: float
    telegram_linked: bool
    last_activity: datetime | None
    fields: list[CardField]
    diagnoses: list[CardDiagnosis]
    works: list[CardWork]


class AgroRow(BaseModel):
    """Agronom navbatidagi diagnoz (ishonch past yoki escalate)."""
    id: int
    farmer_id: int
    farmer_name: str
    phone: str
    field: str | None
    crop: str
    disease: str
    confidence: float
    severity: str
    actions: list[str]
    explanation: str | None
    has_image: bool
    created_at: datetime
    status: str  # pending / answered
    reply: str | None
    reviewer: str | None
    reviewed_at: datetime | None


class AgroOut(BaseModel):
    """Agronom navbati."""
    pending: int
    items: list[AgroRow]


class ReplyIn(BaseModel):
    """Agronom javobi."""
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1500)]


class ReplyOut(BaseModel):
    """Javob saqlandi; delivered: fermerga Telegramda yetib bordimi."""
    item: AgroRow
    delivered: bool


class WeatherDay(BaseModel):
    """Bir kunlik prognoz."""
    date: str
    t_min: float | None
    t_max: float | None
    precipitation_mm: float
    condition: str


class WeatherRisk(BaseModel):
    """Xavf: frost (sovuq) yoki heat (issiq)."""
    kind: Literal["frost", "heat"]
    date: str
    value: float


class WeatherOut(BaseModel):
    """Tumanning 3 kunlik ob-havo xavfi va fermerlarga yuborish uchun tayyor matn."""
    available: bool
    days: list[WeatherDay]
    risks: list[WeatherRisk]
    message: str | None


class MapPoint(BaseModel):
    """Xaritadagi dala."""
    field_id: int
    farmer_id: int
    farmer_name: str
    name: str
    crop: str
    area_ha: float
    lat: float
    lon: float
    disease: str | None
    severity: str | None


class MapOut(BaseModel):
    """Xarita ma'lumoti."""
    center: list[float]
    points: list[MapPoint]
