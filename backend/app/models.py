"""Ma'lumotlar bazasi jadvallari (CLAUDE.md, 5-bo'lim)."""
from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, now_tashkent


class Region(Base):
    """Hudud: 12 viloyat + Qoraqalpog'iston + Toshkent shahri."""
    __tablename__ = "regions"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class District(Base):
    """Tuman."""
    __tablename__ = "districts"

    id: Mapped[int] = mapped_column(primary_key=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))

    region: Mapped[Region] = relationship()


class Farmer(Base):
    """Fermer. Botdan ro'yxatdan o'tganda faqat ism, tuman va telefon ma'lum bo'ladi."""
    __tablename__ = "farmers"
    __table_args__ = (CheckConstraint("status IN ('green','yellow','red')", name="ck_farmer_status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(150))
    farm_name: Mapped[str | None] = mapped_column(String(150))
    phone: Mapped[str] = mapped_column(String(20), unique=True)
    telegram_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    producer_type: Mapped[str] = mapped_column(String(50), default="fermer")
    total_area_ha: Mapped[float] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(String(10), default="green")

    district: Mapped[District] = relationship()
    fields: Mapped[list["Field"]] = relationship(order_by="Field.id")


class Field(Base):
    """Fermerning dalasi (masalan "2-dala", pomidor, 3.5 ga)."""
    __tablename__ = "fields"

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    crop: Mapped[str] = mapped_column(String(50))
    area_ha: Mapped[float]
    stage: Mapped[str | None] = mapped_column(String(50))


class Activity(Base):
    """Daladagi ish (ovoz, matn yoki sayt orqali kiritilgan)."""
    __tablename__ = "activities"
    __table_args__ = (CheckConstraint("source IN ('voice','text','web')", name="ck_activity_source"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    field_id: Mapped[int | None] = mapped_column(ForeignKey("fields.id"))
    type: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(Text)
    quantity: Mapped[float | None]
    unit: Mapped[str | None] = mapped_column(String(20))
    cost_uzs: Mapped[int | None] = mapped_column(BigInteger)
    source: Mapped[str] = mapped_column(String(10))
    raw_text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent, index=True)


class Finance(Base):
    """SHAXSIY MOLIYA: faqat fermerning o'zi ko'radi. Tuman/Respublika API'larida ISHLATILMASIN."""
    __tablename__ = "finance"
    __table_args__ = (CheckConstraint("kind IN ('expense','income')", name="ck_finance_kind"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    category: Mapped[str] = mapped_column(String(50))
    amount_uzs: Mapped[int] = mapped_column(BigInteger)
    note: Mapped[str | None] = mapped_column(Text)
    activity_id: Mapped[int | None] = mapped_column(ForeignKey("activities.id"))
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent, index=True)


class Diagnosis(Base):
    """AI qo'ygan o'simlik diagnozi. actions_json: tavsiyalar ro'yxati (JSON matn)."""
    __tablename__ = "diagnoses"
    __table_args__ = (CheckConstraint("severity IN ('low','medium','high')", name="ck_diagnosis_severity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    field_id: Mapped[int | None] = mapped_column(ForeignKey("fields.id"))
    crop: Mapped[str] = mapped_column(String(50))
    disease: Mapped[str] = mapped_column(String(100), index=True)
    confidence: Mapped[float]
    severity: Mapped[str] = mapped_column(String(10))
    actions_json: Mapped[str] = mapped_column(Text, default="[]")
    escalate: Mapped[bool] = mapped_column(default=False)
    image_path: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent, index=True)


class Report(Base):
    """Fermerning oylik hisoboti (tumanga yuboriladi). period: "2026-12" ko'rinishida."""
    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint("status IN ('draft','submitted','approved','returned')", name="ck_report_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    period: Mapped[str] = mapped_column(String(20))
    summary_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(10), default="draft")
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent)


class Alert(Base):
    """Tuman uchun ogohlantirish (masalan 3+ bir xil kasallik)."""
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    type: Mapped[str] = mapped_column(String(50))
    message: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent)


class CropPlan(Base):
    """Fermerning mavsumiy ekin rejasi (ekin balansi uchun)."""
    __tablename__ = "crop_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    season_year: Mapped[int] = mapped_column(index=True)
    crop: Mapped[str] = mapped_column(String(50), index=True)
    area_ha: Mapped[float]
