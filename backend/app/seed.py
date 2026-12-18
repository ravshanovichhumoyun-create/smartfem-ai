"""Bazani TOZALAB, demo ma'lumot bilan qaytadan to'ldiradi: python -m app.seed"""
import json
import random
from collections import defaultdict
from datetime import timedelta

from sqlalchemy.orm import Session

from app import seed_data as data
from app.crop_targets import CROP_TARGETS_HA
from app.db import Base, SessionLocal, engine, now_tashkent
from app.models import (Activity, Alert, CropPlan, Diagnosis, District, Farmer, Field, Finance, Partner, Region, Report,
                        StaffUser)
from app.security import hash_password
from app.seed_directives import add_demo_directives
from app.seed_shops import add_demo_shops
from app.seed_survey_subsidy import add_survey_demo
from app.seed_water import add_demo_water_savings
from app.seed_workers import add_demo_workers
from app.services import geo, water as water_service
from app.services.reports import build_summary
from app.water_data import DISTRICT_CANAL

FARMERS_PER_DISTRICT = 2
QIBRAY_FARMERS = 10
rng = random.Random(42)  # har safar bir xil demo ma'lumot chiqadi
NOW = now_tashkent()


def random_time(max_days: int = 29, min_days: int = 1):
    """min_days..max_days kun oldingi tasodifiy ish vaqti (6:00-19:59)."""
    day = NOW - timedelta(days=rng.randint(min_days, max_days))
    return day.replace(hour=rng.randint(6, 19), minute=rng.randint(0, 59), second=0)


def make_names(count: int) -> list[str]:
    """Takrorlanmaydigan ism-familiyalar."""
    names: set[str] = set()
    result = []
    while len(result) < count:
        female = rng.random() < 0.15
        first = rng.choice(data.FEMALE_NAMES if female else data.MALE_NAMES)
        name = f"{first} {rng.choice(data.SURNAMES)}{'a' if female else ''}"
        if name not in names:
            names.add(name)
            result.append(name)
    return result


def add_locations(db: Session) -> list[District]:
    """14 hudud va tumanlarni qo'shadi."""
    districts = []
    for region_name, district_names in data.REGIONS.items():
        region = Region(name=region_name)
        db.add(region)
        db.flush()
        districts += [District(region_id=region.id, name=f"{name} tumani", lat=data.DISTRICT_COORDS[name][0],
                               lon=data.DISTRICT_COORDS[name][1], basin=DISTRICT_CANAL[name][0],
                               canal_system=DISTRICT_CANAL[name][1]) for name in district_names]
    db.add_all(districts)
    db.flush()
    return districts


def add_farmer(db: Session, district: District, name: str, number: int, producer: str) -> Farmer:
    """Fermer va uning dalalarini qo'shadi. Telefon raqamlar sun'iy: +998900000001, ..."""
    surname = name.split()[-1]
    suffix = {"fermer": "fermer xo'jaligi", "dehqon xo'jaligi": "dehqon xo'jaligi", "tomorqa": "tomorqasi"}
    field_count, area_range, crops = data.PRODUCERS[producer]
    crops = rng.sample(crops, rng.randint(*field_count))
    fields = [
        Field(name=f"{i}-dala", crop=crop, area_ha=round(rng.uniform(*area_range), 2), stage=rng.choice(data.STAGES))
        for i, crop in enumerate(crops, start=1)
    ]
    farmer = Farmer(
        district_id=district.id, full_name=name, farm_name=f"{surname} {suffix[producer]}",
        phone=f"+99890{number:07d}", producer_type=producer, fields=fields,
        total_area_ha=round(sum(f.area_ha for f in fields), 2),
    )
    db.add(farmer)
    db.flush()
    for field in farmer.fields:  # dalalar tuman markazi atrofida (xarita uchun; Qibray'da Qibray atrofida)
        field.lat, field.lon = geo.field_point(field.id, district.lat, district.lon)
    return farmer


def add_activity(db: Session, farmer: Farmer, min_days: int = 1) -> None:
    """Bitta dala ishi va unga mos moliya yozuvi."""
    field = rng.choice(farmer.fields)
    created_at = random_time(min_days=min_days)
    source = rng.choices(["voice", "text", "web"], weights=[6, 2, 2])[0]
    harvest = data.HARVEST.get(field.crop) if rng.random() < 0.2 else None

    if harvest:
        price_range, yield_range = harvest
        work, unit, result = "hosil yig'ish", "kg", "hosil yig'ildi"
        quantity = round(rng.uniform(*yield_range) * field.area_ha)
        cost = quantity * 300  # terimchilar haqi
    else:
        work = rng.choice(list(data.WORKS))
        unit, per_ha, price, result = data.WORKS[work]
        quantity = round(rng.uniform(*per_ha) * field.area_ha, 1)
        cost = quantity * rng.uniform(*price)
    cost = max(round(cost, -3), 10_000)

    description = f"{field.name} ({field.crop}) {result}"
    raw_text = None
    if source != "web":
        raw_text = f"Bugun {field.name}da {field.crop} {result}, {quantity:g} {unit}, {int(cost)} so'm ketdi"
    activity = Activity(
        farmer_id=farmer.id, field_id=field.id, type=work, description=description, quantity=quantity,
        unit=unit, cost_uzs=int(cost), source=source, raw_text=raw_text, created_at=created_at,
    )
    db.add(activity)
    db.flush()
    db.add(Finance(farmer_id=farmer.id, kind="expense", category=work, amount_uzs=int(cost),
                   note=description, activity_id=activity.id, created_at=created_at))
    if harvest:
        income = int(round(quantity * rng.uniform(*price_range), -3))
        db.add(Finance(farmer_id=farmer.id, kind="income", category="hosil sotuvi", amount_uzs=income,
                       note=f"{field.crop}, {quantity:g} kg", activity_id=activity.id, created_at=created_at))


def add_other_expenses(db: Session, farmer: Farmer) -> None:
    """Dala ishiga bog'lanmagan xarajatlar (yoqilg'i, transport va h.k.)."""
    for category, amount in rng.sample(data.OTHER_EXPENSES, rng.randint(1, 2)):
        db.add(Finance(farmer_id=farmer.id, kind="expense", category=category,
                       amount_uzs=int(round(rng.uniform(*amount), -3)), created_at=random_time()))


def add_diagnosis(db: Session, farmer: Farmer, field: Field, disease: str, severity: str,
                  confidence: float, created_at) -> None:
    """AI diagnoz yozuvi. Ishonch 0.75 dan past bo'lsa agronomga yuboriladi (escalate)."""
    db.add(Diagnosis(
        farmer_id=farmer.id, field_id=field.id, crop=field.crop, disease=disease, confidence=confidence,
        severity=severity, actions_json=json.dumps(data.DISEASE_ACTIONS, ensure_ascii=False),
        escalate=confidence < 0.75, created_at=created_at,
        explanation=f"Bargdagi belgilar {disease} ga mos keladi. Aniq xulosa uchun dalani tekshirish tavsiya etiladi.",
    ))


def add_health(db: Session, farmer: Farmer) -> None:
    """Fermer holati (yashil/sariq/qizil) va unga mos kasallik diagnozi."""
    farmer.status = rng.choices(["green", "yellow", "red"], weights=[70, 20, 10])[0]
    if farmer.status != "green":
        field = rng.choice(farmer.fields)
        severity = "high" if farmer.status == "red" else "medium"
        add_diagnosis(db, farmer, field, data.DISEASES[field.crop], severity,
                      round(rng.uniform(0.62, 0.96), 2), random_time(20))


def add_qibray_blight(db: Session, farmers: list[Farmer]) -> None:
    """Qibray'da aynan 2 ta fitoftoroz: 3-chisi botdan kelganda ogohlantirish chiqadi."""
    for farmer, days_ago, confidence in zip(farmers, (2, 4), (0.91, 0.87), strict=True):
        field = farmer.fields[0]
        field.crop, field.stage = "pomidor", "gullash"
        farmer.status = "red"
        add_diagnosis(db, farmer, field, "fitoftoroz", "high", confidence, NOW - timedelta(days=days_ago))


def add_qibray_extras(db: Session, qibray: list[Farmer]) -> None:
    """Qibray demo: agronom navbati uchun 2 ta ishonchi past diagnoz va ogohlantirishlar tarixi uchun yopilgan holat."""
    for farmer, disease, confidence, days_ago in ((qibray[3], "un shudring", 0.58, 1), (qibray[4], "vilt (so'lish)", 0.66, 3)):
        add_diagnosis(db, farmer, farmer.fields[-1], disease, "medium", confidence, NOW - timedelta(days=days_ago))
    for farmer, days_ago in zip(qibray[5:8], (26, 25, 24), strict=True):  # yopilgan ogohlantirish asosi
        add_diagnosis(db, farmer, farmer.fields[0], "alternarioz", "medium", 0.84, NOW - timedelta(days=days_ago))
    db.add(Alert(district_id=qibray[0].district_id, type="disease", disease="alternarioz", level="medium",
                 message="Qibray tumani: so'nggi 14 kunda 3 ta fermerda alternarioz aniqlandi. "
                         "Dalalarni tekshirish va profilaktika tavsiya etiladi.",
                 status="closed", note="Dalalar ko'zdan kechirildi, fungitsid sepildi.",
                 created_at=NOW - timedelta(days=23), updated_at=NOW - timedelta(days=20)))


def add_crop_plans(db: Session, farmers: list[Farmer]) -> None:
    """Ekin rejalari: dala maydonlari asosida, jami foiz CROP_PLAN_PERCENT ga moslanadi."""
    by_crop = defaultdict(list)
    for farmer in farmers:
        for field in farmer.fields:
            by_crop[field.crop].append(field)
    for crop, fields in by_crop.items():
        planned = CROP_TARGETS_HA[crop] * data.CROP_PLAN_PERCENT[crop] / 100
        scale = planned / sum(f.area_ha for f in fields)
        for field in fields:
            db.add(CropPlan(farmer_id=field.farmer_id, season_year=NOW.year, crop=crop,
                            area_ha=round(field.area_ha * scale, 3)))


def add_staff(db: Session, districts: list[District]) -> None:
    """Demo davlat xodimlari (parol bcrypt bilan xeshlanadi)."""
    by_name = {d.name: d for d in districts}
    regions = {r.name: r.id for r in db.query(Region)}
    password_hash = hash_password(data.DEMO_PASSWORD)
    for email, full_name, role, place in data.STAFF_USERS:
        district_id = by_name[f"{place} tumani"].id if role == "DISTRICT" else None
        region_id = regions[place] if role == "REGION" else None
        db.add(StaffUser(email=email, full_name=full_name, role=role, district_id=district_id, region_id=region_id,
                         password_hash=password_hash))


def add_partners(db: Session, districts: list[District]) -> None:
    """Demo hamkor do'konlar. Telefonlar sun'iy (+998 (00) ...), haqiqiy raqam emas."""
    by_name = {d.name: d for d in districts}
    for number, (district, name, category, discount, promo) in enumerate(data.PARTNERS, start=1):
        db.add(Partner(district_id=by_name[f"{district} tumani"].id, name=name, category=category,
                       discount_percent=discount, promo_code=promo, phone=f"+998 (00) 000-01-{number:02d}"))


def add_demo_reports(db: Session, qibray: list[Farmer]) -> None:
    """Qibray fermerlaridan joriy oy uchun tayyor hisobotlar: 3 ta yuborilgan, 1 ta tasdiqlangan (moliyasiz)."""
    period = f"{NOW:%Y-%m}"
    for farmer, status in zip(qibray[2:6], ("submitted", "submitted", "submitted", "approved")):
        db.add(Report(farmer_id=farmer.id, period=period, status=status,
                      summary_json=json.dumps(build_summary(db, farmer, period), ensure_ascii=False)))


def farmer_plan(districts: list[District]) -> list[District]:
    """Har fermer uchun tuman (jami 100): Qibray 10, so'rovnoma tumanlari 5 tadan, qolganlarda 2 (9 tasida 1)."""
    from app.seed_survey_subsidy import MIN_FARMERS, SURVEY_DISTRICTS
    survey = {f"{n} tumani" for n in SURVEY_DISTRICTS}
    others = [d for d in districts if d.name != "Qibray tumani" and d.name not in survey]
    short = {d.id for d in others[::5][:len(survey) * (MIN_FARMERS - FARMERS_PER_DISTRICT)]}  # 1 tadan: jami o'zgarmasin
    plan = []
    for d in districts:
        count = (QIBRAY_FARMERS if d.name == "Qibray tumani" else MIN_FARMERS if d.name in survey
                 else FARMERS_PER_DISTRICT - 1 if d.id in short else FARMERS_PER_DISTRICT)
        plan += [d] * count
    return plan


def seed() -> None:
    """Hamma jadvalni o'chirib, qaytadan yaratadi va to'ldiradi."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        districts = add_locations(db)
        plan = farmer_plan(districts)
        tashkent_city_id = districts[-1].region_id
        farmers, qibray = [], []
        for number, (district, name) in enumerate(zip(plan, make_names(len(plan)), strict=True), start=1):
            # Toshkent shahrida yirik fermer xo'jaligi bo'lmaydi
            weights = [0, 4, 6] if district.region_id == tashkent_city_id else [6, 3, 1]
            producer = rng.choices(list(data.PRODUCERS), weights=weights)[0]
            farmer = add_farmer(db, district, name, number, producer)
            farmers.append(farmer)
            if district.name == "Qibray tumani":
                qibray.append(farmer)

        add_qibray_blight(db, qibray[:2])
        inactive = qibray[6:9]  # Qibray'da 3 ta nofaol fermer (14 kundan beri ish yozmagan)
        for farmer in farmers:
            if farmer not in qibray[:2] and farmer not in inactive:
                add_health(db, farmer)
            for _ in range(rng.randint(4, 9)):
                add_activity(db, farmer, min_days=15 if farmer in inactive else 1)
            add_other_expenses(db, farmer)
        add_qibray_extras(db, qibray)
        add_crop_plans(db, farmers)
        add_staff(db, districts)
        db.flush()
        add_demo_directives(db)
        add_partners(db, districts)
        db.flush()
        add_demo_shops(db)
        add_demo_workers(db)
        add_demo_reports(db, qibray)
        db.flush()
        add_survey_demo(db)
        db.flush()
        water_service.assign_canal_limits(db)
        db.flush()
        water_rows = add_demo_water_savings(db, farmers)
        print(f"Suv tejash: {water_rows} ta 'amal qildim' kuni")
    print(f"Tayyor: {len(districts)} tuman, {len(farmers)} fermer, "
          f"{len(data.STAFF_USERS)} xodim, {len(data.PARTNERS)} hamkor do'kon")


if __name__ == "__main__":
    seed()
