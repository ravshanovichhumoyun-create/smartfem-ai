"""API javoblari shakli. DIQQAT: bu yerda finance, cost_uzs va raw_text yo'q (Data Firewall).
Ular faqat schemas_private.py da."""
import json
from datetime import datetime
from typing import Annotated

from app.schemas_shop import ProductOfferOut
from pydantic import AliasChoices, BaseModel, BeforeValidator, ConfigDict, Field


class OrmModel(BaseModel):
    """SQLAlchemy obyektidan to'g'ridan-to'g'ri o'qiydigan asos."""
    model_config = ConfigDict(from_attributes=True)


class RegionOut(OrmModel):
    """Hudud."""
    id: int
    name: str


class DistrictOut(OrmModel):
    """Tuman."""
    id: int
    region_id: int
    name: str
    lat: float | None = None
    lon: float | None = None


class FieldOut(OrmModel):
    """Dala."""
    id: int
    name: str
    crop: str
    area_ha: float
    stage: str | None


class FarmerOut(OrmModel):
    """Fermer (ro'yxat uchun)."""
    id: int
    district_id: int
    full_name: str
    farm_name: str | None
    phone: str
    producer_type: str
    total_area_ha: float
    status: str


class FarmerDetailOut(FarmerOut):
    """Bitta fermer: tumani, hududi va dalalari bilan."""
    district: DistrictOut
    region: RegionOut
    fields: list[FieldOut]


def _json_value(value):
    """Bazadagi JSON matnni Python obyektiga aylantiradi (allaqachon obyekt bo'lsa o'zgarmaydi)."""
    return json.loads(value) if isinstance(value, str) else value


JsonList = Annotated[list[str], BeforeValidator(_json_value)]
JsonDict = Annotated[dict, BeforeValidator(_json_value)]


class DiagnosisOut(OrmModel):
    """AI diagnozi."""
    id: int
    farmer_id: int
    field_id: int | None
    field_name: str | None
    crop: str
    disease: str
    confidence: float
    severity: str
    actions: JsonList = Field(validation_alias=AliasChoices("actions", "actions_json"))
    escalate: bool
    agronomist_reply: str | None = None
    agronomist_confirmed: bool = False
    reviewed_at: datetime | None = None
    has_image: bool = False
    created_at: datetime


class AlertOut(OrmModel):
    """Tuman ogohlantirishi."""
    id: int
    district_id: int
    type: str
    disease: str | None
    message: str
    level: str
    created_at: datetime


class PartnerOfferOut(BaseModel):
    """Diagnozdan keyingi chegirma taklifi."""
    partner_id: int
    name: str
    discount_percent: int
    promo_code: str
    phone: str
    message: str


class DiagnosisLocal(BaseModel):
    """Diagnozning fermer tilidagi matnlari (til o'zbekcha bo'lmasa)."""
    crop: str
    disease: str
    actions: list[str]
    explanation: str


class DiagnosisSavedOut(DiagnosisOut):
    """Yangi diagnoz: izoh, tumanda ogohlantirish chiqqan bo'lsa u, va yaqin do'kon chegirmasi."""
    explanation: str
    local: DiagnosisLocal | None = None  # fermer tilidagi matnlar (uz bo'lmasa)
    alert: AlertOut | None = None
    partner_offer: PartnerOfferOut | None = None
    product_offers: list[ProductOfferOut] = []  # diagnozga mos mahsulotlar (do'kon fermerni ko'rmaydi)


class ReportOut(OrmModel):
    """Oylik hisobot. summary ichida moliya YO'Q (tumanga yuboriladi)."""
    id: int
    farmer_id: int
    period: str
    status: str
    review_note: str | None = None  # tuman izohi (hisobot qaytarilganda)
    summary: JsonDict = Field(validation_alias=AliasChoices("summary", "summary_json"))
    created_at: datetime


class PartnerOut(OrmModel):
    """Hamkor do'kon."""
    id: int
    name: str
    category: str
    discount_percent: int
    promo_code: str
    phone: str
    district_id: int
    district_name: str
    same_district: bool  # fermer bilan bir tumandami


class DayWeather(BaseModel):
    """Bir kunlik prognoz."""
    date: str
    t_max: float | None
    t_min: float | None
    precipitation_mm: float
    precipitation_probability: int | None
    condition: str


class WeatherOut(BaseModel):
    """Joriy ob-havo va 2 kunlik prognoz (Open-Meteo)."""
    observed_at: str
    temperature_c: float | None
    humidity: int | None
    wind_ms: float | None
    condition: str
    weather_code: int | None = None  # WMO kodi (frontend animatsiyasi uchun)
    is_day: bool = True
    today: DayWeather
    tomorrow: DayWeather
    rain_next_48h_mm: float


class AdviceOut(BaseModel):
    """Sug'orish maslahati. kind: rain / heat / frost / normal / unknown."""
    kind: str
    text: str


class TodayOut(BaseModel):
    """Fermer panelidagi "Bugungi holat" kartasi va botdagi "Sug'orish" tugmasi uchun."""
    date: str
    district_name: str
    region_name: str
    weather: WeatherOut | None
    advice: AdviceOut
    activities_today: int
    district_alerts: list[AlertOut]
