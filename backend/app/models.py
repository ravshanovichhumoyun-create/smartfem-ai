"""Ma'lumotlar bazasi jadvallari (CLAUDE.md, 5-bo'lim)."""
from datetime import date, datetime

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, String, Text, UniqueConstraint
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
    lat: Mapped[float | None]  # tuman markazi koordinatasi (ob-havo uchun)
    lon: Mapped[float | None]
    basin: Mapped[str | None] = mapped_column(String(50))  # daryo havzasi (suv moduli)
    canal_system: Mapped[str | None] = mapped_column(String(100), index=True)  # kanal tizimi (demo nom)
    canal_limit_m3_day: Mapped[int | None]  # sutkalik kanal suvi limiti, m³/sutka (DEMO limit)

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
    morning_enabled: Mapped[bool] = mapped_column(default=True, server_default="1")  # 07:00 ertalabki xabar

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
    lat: Mapped[float | None]  # dala nuqtasi (xarita uchun)
    lon: Mapped[float | None]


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

    field: Mapped[Field | None] = relationship()

    @property
    def field_name(self) -> str | None:
        """Dala nomi (dala ko'rsatilmagan bo'lsa None)."""
        return self.field.name if self.field else None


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
    explanation: Mapped[str | None] = mapped_column(Text)  # AI ning qisqa izohi (agronom navbatida ko'rinadi)
    agronomist_reply: Mapped[str | None] = mapped_column(Text)  # tuman agronomining javobi
    agronomist_confirmed: Mapped[bool] = mapped_column(default=False, server_default="0")
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("staff_users.id"))
    reviewed_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent, index=True)

    field: Mapped[Field | None] = relationship()

    @property
    def has_image(self) -> bool:
        """Diagnozga rasm biriktirilganmi."""
        return bool(self.image_path)

    @property
    def field_name(self) -> str | None:
        """Dala nomi (dala ko'rsatilmagan bo'lsa None)."""
        return self.field.name if self.field else None


class AssistantMessage(Base):
    """AI yordamchi suhbati (FAQAT fermerning o'ziga ko'rinadi). payload_json: karta (ish, xarajat, diagnoz...)."""
    __tablename__ = "assistant_messages"
    __table_args__ = (CheckConstraint("role IN ('user','assistant')", name="ck_assistant_role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    role: Mapped[str] = mapped_column(String(10))
    kind: Mapped[str] = mapped_column(String(20), default="text")  # text/activity/expense/diagnosis/answer/error
    text: Mapped[str | None] = mapped_column(Text)
    payload_json: Mapped[str | None] = mapped_column(Text)
    image_path: Mapped[str | None] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(String(10), default="web")  # web / bot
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
    review_note: Mapped[str | None] = mapped_column(Text)  # tuman xodimining izohi (qaytarilganda)
    reviewed_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent)


class Alert(Base):
    """Tuman uchun ogohlantirish (masalan 3+ bir xil kasallik)."""
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    type: Mapped[str] = mapped_column(String(50))
    disease: Mapped[str | None] = mapped_column(String(100))  # kasallik ogohlantirishida kasallik nomi
    message: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(10))
    # open (yangi) / seen (ko'rildi) / action (chora ko'rildi) / closed (yopildi)
    status: Mapped[str] = mapped_column(String(10), default="open", server_default="open")
    note: Mapped[str | None] = mapped_column(Text)  # tuman xodimining izohi
    updated_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent, index=True)


class CropPlan(Base):
    """Fermerning mavsumiy ekin rejasi (ekin balansi uchun)."""
    __tablename__ = "crop_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    season_year: Mapped[int] = mapped_column(index=True)
    crop: Mapped[str] = mapped_column(String(50), index=True)
    area_ha: Mapped[float]


class StaffUser(Base):
    """Davlat xodimi: DISTRICT (o'z tumani), REGION (o'z viloyati) yoki REPUBLIC (butun respublika)."""
    __tablename__ = "staff_users"
    __table_args__ = (
        CheckConstraint("role IN ('DISTRICT','REGION','REPUBLIC')", name="ck_staff_role"),
        CheckConstraint("role != 'DISTRICT' OR district_id IS NOT NULL", name="ck_staff_district"),
        CheckConstraint("role != 'REGION' OR region_id IS NOT NULL", name="ck_staff_region"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10))
    district_id: Mapped[int | None] = mapped_column(ForeignKey("districts.id"))
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id"))  # viloyat xodimi uchun

    district: Mapped[District | None] = relationship()
    region: Mapped[Region | None] = relationship()


class LoginCode(Base):
    """Fermerga Telegram orqali yuborilgan bir martalik kirish kodi (kodning o'zi emas, xeshi saqlanadi)."""
    __tablename__ = "login_codes"

    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String(20), index=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime]
    used: Mapped[bool] = mapped_column(default=False)
    attempts: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent)


class Partner(Base):
    """Hamkor do'kon: o'z tumanidagi fermerlarga chegirma beradi."""
    __tablename__ = "partners"
    __table_args__ = (
        CheckConstraint("category IN ('urug''', 'o''g''it', 'dori', 'texnika')", name="ck_partner_category"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    category: Mapped[str] = mapped_column(String(20))
    discount_percent: Mapped[int]
    promo_code: Mapped[str] = mapped_column(String(30))
    phone: Mapped[str] = mapped_column(String(30))

    district: Mapped[District] = relationship()


class Worker(Base):
    """Fermerning xodimi (traktorchi, ishchi, qorovul...). SHAXSIY: faqat fermerning o'zi ko'radi.
    O'chirilganda yozuv saqlanadi, faqat is_active=False bo'ladi (to'lov tarixi yo'qolmasin)."""
    __tablename__ = "workers"

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(150))
    phone: Mapped[str | None] = mapped_column(String(30))
    position: Mapped[str] = mapped_column(String(50))
    monthly_salary_uzs: Mapped[int] = mapped_column(BigInteger)
    hired_at: Mapped[date]
    is_active: Mapped[bool] = mapped_column(default=True)


class SalaryPayment(Base):
    """Xodimga to'langan oylik. Har oyga bitta to'lov. finance_id: moliyadagi "ish haqi" yozuvi."""
    __tablename__ = "salary_payments"
    __table_args__ = (UniqueConstraint("worker_id", "month", name="uq_salary_worker_month"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    worker_id: Mapped[int] = mapped_column(ForeignKey("workers.id"), index=True)
    month: Mapped[str] = mapped_column(String(7), index=True)  # "2026-12"
    amount_uzs: Mapped[int] = mapped_column(BigInteger)
    paid_at: Mapped[datetime] = mapped_column(default=now_tashkent)
    finance_id: Mapped[int | None] = mapped_column(ForeignKey("finance.id"))


class Broadcast(Base):
    """Tuman xodimi fermerlarga yuborgan xabar (tarix). audience: all/crop/alerted/inactive/manual."""
    __tablename__ = "broadcasts"

    id: Mapped[int] = mapped_column(primary_key=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff_users.id"))
    audience: Mapped[str] = mapped_column(String(20))
    audience_detail: Mapped[str | None] = mapped_column(String(100))  # ekin yoki kasallik nomi
    text: Mapped[str] = mapped_column(Text)
    total: Mapped[int]  # tanlangan fermerlar
    linked: Mapped[int]  # shulardan Telegramga ulanganlari
    sent: Mapped[int]  # yetib borgani
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent, index=True)

    staff: Mapped[StaffUser] = relationship()


class BroadcastRecipient(Base):
    """Xabar kimga ketgani. status: sent / failed / no_telegram."""
    __tablename__ = "broadcast_recipients"

    id: Mapped[int] = mapped_column(primary_key=True)
    broadcast_id: Mapped[int] = mapped_column(ForeignKey("broadcasts.id"), index=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    status: Mapped[str] = mapped_column(String(12))


class WaterCache(Base):
    """Open-Meteo suv ma'lumoti keshi (tuman uchun bitta qator). 1 soatdan keyin yangilanadi;
    internet bo'lmasa eng oxirgi qator ko'rsatiladi."""
    __tablename__ = "water_cache"

    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), primary_key=True)
    payload_json: Mapped[str] = mapped_column(Text)
    fetched_at: Mapped[datetime] = mapped_column(default=now_tashkent)


class WaterRecommendation(Base):
    """Qayta taqsimlash tavsiyasi (bitta kanal tizimi ichida): yashil tumandan qizil tumanga.
    "Havza boshqarmasiga yuborish" bosilganda saqlanadi. status: sent (yuborildi) / done (bajarildi);
    "yangi" tavsiya hali saqlanmagan, har safar hisoblanadi."""
    __tablename__ = "water_recommendations"
    __table_args__ = (CheckConstraint("status IN ('sent','done')", name="ck_water_rec_status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    canal_system: Mapped[str] = mapped_column(String(100))
    basin: Mapped[str] = mapped_column(String(50))
    from_district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    to_district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    volume_m3_day: Mapped[int]  # taxminiy hajm, m³/sutka
    status: Mapped[str] = mapped_column(String(10), default="sent")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("staff_users.id"))
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent, index=True)
    updated_at: Mapped[datetime | None]


class WaterSaving(Base):
    """Fermer sug'orish tavsiyasiga amal qilgan kun va tejalgan suv (keyin subsidiya uchun). Kuniga bitta yozuv."""
    __tablename__ = "water_savings"
    __table_args__ = (UniqueConstraint("farmer_id", "day", name="uq_water_saving_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    day: Mapped[str] = mapped_column(String(10), index=True)  # "2026-12-17"
    baseline_m3: Mapped[float]  # odatiy usulda ketadigan suv
    planned_m3: Mapped[float]  # tavsiya bo'yicha suv
    saved_m3: Mapped[float]  # tejalgan = max(0, odatiy − tavsiya)
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent)


class WaterHistory(Base):
    """Open-Meteo ARXIV ma'lumoti (2026-yil 15-21 iyul + undan oldingi 7 kun), tuman uchun bitta qator.
    Arxiv o'zgarmaydi, shuning uchun muddati tugamaydi: bir marta olinadi va saqlanadi."""
    __tablename__ = "water_history"

    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), primary_key=True)
    payload_json: Mapped[str] = mapped_column(Text)
    fetched_at: Mapped[datetime] = mapped_column(default=now_tashkent)


class Survey(Base):
    """So'rovnoma (DEMO: bitta tayyor, seed'dan). Savollar: ekin va gektar."""
    __tablename__ = "surveys"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent)


class SurveyAnswer(Base):
    """Fermerning javobi: qaysi ekin necha gektar. Bir fermer bitta so'rovnomaga bir marta javob beradi."""
    __tablename__ = "survey_answers"
    __table_args__ = (UniqueConstraint("survey_id", "farmer_id", name="uq_survey_farmer"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    survey_id: Mapped[int] = mapped_column(ForeignKey("surveys.id"), index=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    crop: Mapped[str] = mapped_column(String(50))
    area_ha: Mapped[float]
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent)


class SubsidyProgram(Base):
    """Subsidiya dasturi (DEMO). min_area_ha: "Sizga mos" belgisi uchun eng kam umumiy maydon."""
    __tablename__ = "subsidy_programs"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)  # water / diesel / seed (frontend tarjimasi uchun)
    name: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    min_area_ha: Mapped[float] = mapped_column(default=0)


class SubsidyApplication(Base):
    """Subsidiya arizasi. Holat: submitted -> review -> approved / rejected."""
    __tablename__ = "subsidy_applications"
    __table_args__ = (CheckConstraint("status IN ('submitted','review','approved','rejected')", name="ck_subsidy_status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)
    program_id: Mapped[int] = mapped_column(ForeignKey("subsidy_programs.id"), index=True)
    area_ha: Mapped[float]
    note: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="submitted")
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent)
    updated_at: Mapped[datetime | None]

    program: Mapped[SubsidyProgram] = relationship()
    farmer: Mapped[Farmer] = relationship()


class Shop(Base):
    """Dori/o'g'it do'koni (SHOP roli): o'z email+paroli bor, faqat o'z tumani va mahsulotlari bilan ishlaydi."""
    __tablename__ = "shops"

    id: Mapped[int] = mapped_column(primary_key=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True)
    name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(30), default="")

    district: Mapped[District] = relationship()


class Product(Base):
    """Do'kon mahsuloti. targets: qaysi kasallik/ekin uchun (vergul bilan, kichik harfda)."""
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("kind IN ('dori', 'o''g''it', 'urug''')", name="ck_product_kind"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    shop_id: Mapped[int] = mapped_column(ForeignKey("shops.id"), index=True)
    name: Mapped[str] = mapped_column(String(150))
    kind: Mapped[str] = mapped_column(String(20))
    targets: Mapped[str] = mapped_column(String(300), default="")
    price_uzs: Mapped[int]
    discount_percent: Mapped[int] = mapped_column(default=0)
    stock: Mapped[int] = mapped_column(default=0)
    unit: Mapped[str] = mapped_column(String(20), default="dona")

    shop: Mapped[Shop] = relationship()


class Order(Base):
    """Fermer buyurtmasi. Do'konga faqat code (masalan SF-1042), mahsulot va miqdor ko'rinadi, fermer shaxsi emas."""
    __tablename__ = "orders"
    __table_args__ = (CheckConstraint("status IN ('new','ready','given')", name="ck_order_status"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(12), unique=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), index=True)  # do'konga ko'rsatilmaydi
    shop_id: Mapped[int] = mapped_column(ForeignKey("shops.id"), index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str] = mapped_column(String(150))  # buyurtma paytidagi nom (mahsulot o'chsa ham qoladi)
    quantity: Mapped[int]
    unit_price_uzs: Mapped[int]  # chegirmadan keyingi narx
    status: Mapped[str] = mapped_column(String(10), default="new")
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent)
    updated_at: Mapped[datetime | None]

    shop: Mapped[Shop] = relationship()


class Directive(Base):
    """E'lon (ma'lumot uchun) yoki buyruq (bajarish talab qilinadi, muddat bilan).
    Zanjir: respublika -> viloyat -> tuman -> fermer. Quyiga uzatilganda yangi Directive yaratiladi va
    parent_recipient_id yuqoridagi qabul qiluvchi qatoriga ishora qiladi (FK emas: aylana bog'lanish bo'lmasin)."""
    __tablename__ = "directives"
    __table_args__ = (
        CheckConstraint("kind IN ('announcement','order')", name="ck_directive_kind"),
        CheckConstraint("priority IN ('normal','important','urgent')", name="ck_directive_priority"),
        CheckConstraint("sender_level IN ('REPUBLIC','REGION','DISTRICT')", name="ck_directive_level"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(15))
    priority: Mapped[str] = mapped_column(String(10), default="normal")
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text, default="")
    comment: Mapped[str | None] = mapped_column(Text)  # uzatuvchi izohi
    due_date: Mapped[date | None]
    attachment_name: Mapped[str | None] = mapped_column(String(200))
    attachment_path: Mapped[str | None] = mapped_column(String(300))
    sender_staff_id: Mapped[int] = mapped_column(ForeignKey("staff_users.id"))
    sender_level: Mapped[str] = mapped_column(String(10))
    sender_region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id"), index=True)
    sender_district_id: Mapped[int | None] = mapped_column(ForeignKey("districts.id"), index=True)
    parent_recipient_id: Mapped[int | None] = mapped_column(index=True)
    created_at: Mapped[datetime] = mapped_column(default=now_tashkent, index=True)

    sender: Mapped[StaffUser] = relationship()
    recipients: Mapped[list["DirectiveRecipient"]] = relationship(back_populates="directive", order_by="DirectiveRecipient.id")


class DirectiveRecipient(Base):
    """Qabul qiluvchi (viloyat, tuman yoki fermer) va uning holati: new -> read -> in_progress -> done."""
    __tablename__ = "directive_recipients"
    __table_args__ = (
        UniqueConstraint("directive_id", "target_type", "target_id", name="uq_directive_target"),
        CheckConstraint("target_type IN ('region','district','farmer')", name="ck_recipient_type"),
        CheckConstraint("status IN ('new','read','in_progress','done')", name="ck_recipient_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    directive_id: Mapped[int] = mapped_column(ForeignKey("directives.id"), index=True)
    target_type: Mapped[str] = mapped_column(String(10))
    target_id: Mapped[int] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(String(12), default="new")
    report_note: Mapped[str | None] = mapped_column(Text)  # "Bajarildi" izohi (hisobot)
    delivery: Mapped[str | None] = mapped_column(String(12))  # fermer: sent / failed / no_telegram
    read_at: Mapped[datetime | None]
    updated_at: Mapped[datetime | None]

    directive: Mapped[Directive] = relationship(back_populates="recipients")
