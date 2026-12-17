"""Tuman paneli (faqat DISTRICT roli). Tuman har doim token'dagi xodimning o'z tumani, filtr backend'da.
DATA FIREWALL: moliya, cost_uzs, raw_text, xodimlar va maoshlar bu yerda HECH QACHON o'qilmaydi."""
import json
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import case, distinct, func, select
from sqlalchemy.orm import Session

from app.crop_targets import CROP_TARGETS_HA
from app.db import get_db, now_tashkent
from app.deps import CurrentUser, require_district
from app.models import Activity, Alert, CropPlan, Diagnosis, Farmer, Field, Report
from app.schemas_district import (
    AlertPatch, AlertRow, AlertsOut, CardDiagnosis, CardField, CardWork, CropArea, CropRow, CropsOut, DiagnosesOut,
    DiseaseRow, DistrictSummary, FarmerCard, FarmerRow, InactiveRow, MapOut, MapPoint, ReportRow, ReviewIn,
    WatchRow, WeatherDay, WeatherOut, WeatherRisk)
from app.services import geo, report_export, telegram, weather
from app.services.district_data import (
    INACTIVE_DAYS, disease_field_map, farmer_ids as _farmer_ids, inactive_farmers, last_activity_map, needs_agronomist)
from app.services.outbreaks import MIN_CONFIDENCE, THRESHOLD, WINDOW, is_disease
from app.services.reports import YIELD_T_PER_HA

router = APIRouter(prefix="/api/district", tags=["tuman paneli"])

ACTIVE_DAYS = 7
SURPLUS_FROM = 85  # ekin balansi shu foizdan oshsa ogohlantirish
SHORTAGE_BELOW = 60  # ekin balansi shundan past bo'lsa tanqislik xavfi
FROST_C, HEAT_C = 0, 35  # 3 kunlik prognozda shu chegaradan sovuq/issiq bo'lsa xavf
OPEN_STATUSES = ("open", "seen")  # chora ko'rilmagan ogohlantirishlar


def farmer_ids(db: Session, district_id: int):
    """Tumandagi fermerlar id si (so'rovga ichma-ich qo'yish uchun)."""
    return _farmer_ids(district_id)


def disease_farmers(db: Session, district_id: int) -> dict[str, int]:
    """Oxirgi 14 kunda tumanda har bir kasallik nechta fermerda topilgan."""
    rows = db.execute(
        select(func.lower(Diagnosis.disease), func.count(distinct(Diagnosis.farmer_id)))
        .where(Diagnosis.farmer_id.in_(farmer_ids(db, district_id)),
               Diagnosis.created_at >= now_tashkent() - WINDOW, Diagnosis.confidence >= MIN_CONFIDENCE)
        .group_by(func.lower(Diagnosis.disease))).all()
    return {name: count for name, count in rows if is_disease(name)}


@router.get("/summary", response_model=DistrictSummary)
def summary(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Fermerlar, faol fermerlar, maydon, ekinlar, diagnozlar va ochiq ogohlantirishlar."""
    district = user.staff.district
    ids = farmer_ids(db, district.id)
    now = now_tashkent()
    farmers = db.scalar(select(func.count(Farmer.id)).where(Farmer.district_id == district.id))
    active = db.scalar(select(func.count(distinct(Activity.farmer_id)))
                       .where(Activity.farmer_id.in_(ids), Activity.created_at >= now - timedelta(days=ACTIVE_DAYS)))
    crops = db.execute(select(Field.crop, func.sum(Field.area_ha), func.count(Field.id))
                       .where(Field.farmer_id.in_(ids)).group_by(Field.crop)
                       .order_by(func.sum(Field.area_ha).desc())).all()
    diagnoses = db.scalar(select(func.count(Diagnosis.id))
                          .where(Diagnosis.farmer_id.in_(ids), Diagnosis.created_at >= now - WINDOW))
    open_alerts = db.scalar(select(func.count(Alert.id)).where(
        Alert.district_id == district.id, Alert.status.in_(OPEN_STATUSES), Alert.created_at >= now - WINDOW))
    help_needed = db.scalar(select(func.count(Farmer.id))
                            .where(Farmer.district_id == district.id, Farmer.status != "green"))
    pending = db.scalar(select(func.count(Diagnosis.id)).where(
        Diagnosis.farmer_id.in_(ids), needs_agronomist(), Diagnosis.agronomist_confirmed.is_(False)))
    return DistrictSummary(
        inactive_farmers=len(inactive_farmers(db, district.id)), agronomist_pending=pending,
        district_name=district.name, region_name=district.region.name, farmers=farmers, active_farmers=active,
        total_area_ha=round(sum(area for _, area, _ in crops), 2),
        crops=[CropArea(crop=c, area_ha=round(a, 2), fields=n) for c, a, n in crops],
        diagnoses_14d=diagnoses, open_alerts=open_alerts, help_needed=help_needed)


def alert_row(db: Session, a: Alert) -> AlertRow:
    """Ogohlantirish qatori. farmers_count: ogohlantirish chiqqan paytdan oldingi 14 kunda shu kasallikli fermerlar."""
    count = 0
    if a.disease:
        count = db.scalar(select(func.count(distinct(Diagnosis.farmer_id))).where(
            Diagnosis.farmer_id.in_(farmer_ids(db, a.district_id)), func.lower(Diagnosis.disease) == a.disease,
            Diagnosis.created_at >= a.created_at - WINDOW, Diagnosis.created_at <= a.created_at,
            Diagnosis.confidence >= MIN_CONFIDENCE)) or 0
    return AlertRow(id=a.id, disease=a.disease, message=a.message, level=a.level, status=a.status, note=a.note,
                    farmers_count=count, created_at=a.created_at, updated_at=a.updated_at)


@router.get("/alerts", response_model=AlertsOut)
def alerts(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tumandagi ogohlantirishlar tarixi (barchasi, yangisi birinchi) va chegaraga yetmagan kuzatuvdagi kasalliklar."""
    district_id = user.staff.district_id
    rows = db.scalars(select(Alert).where(Alert.district_id == district_id)
                      .order_by(Alert.created_at.desc()).limit(200)).all()
    out = [alert_row(db, a) for a in rows]
    alerted = {a.disease for a in rows if a.created_at >= now_tashkent() - WINDOW}
    watch = [WatchRow(disease=d, farmers_count=n) for d, n in sorted(disease_farmers(db, district_id).items(), key=lambda x: -x[1])
             if 2 <= n < THRESHOLD and d not in alerted]
    return AlertsOut(alerts=out, watch=watch, threshold=THRESHOLD)


@router.patch("/alerts/{alert_id}", response_model=AlertRow)
def mark_alert(alert_id: int, body: AlertPatch, user: CurrentUser = Depends(require_district),
               db: Session = Depends(get_db)):
    """Ogohlantirish holatini (yangi/ko'rildi/chora ko'rildi/yopildi) va izohini saqlaydi. Boshqa tuman: 404."""
    alert = db.get(Alert, alert_id)
    if alert is None or alert.district_id != user.staff.district_id:
        raise HTTPException(404, "Ogohlantirish topilmadi.")
    alert.status = body.status
    if body.note is not None:
        alert.note = body.note or None
    alert.updated_at = now_tashkent()
    db.commit()
    return alert_row(db, alert)


@router.get("/farmers", response_model=list[FarmerRow])
def farmers(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tumandagi fermerlar: ism, xo'jalik, telefon, ekinlar, maydon, holat, Telegram, oxirgi faollik (moliyasiz)."""
    district_id = user.staff.district_id
    last = last_activity_map(db, district_id)
    result = []
    for f in db.scalars(select(Farmer).where(Farmer.district_id == district_id).order_by(Farmer.full_name)):
        result.append(FarmerRow(id=f.id, full_name=f.full_name, farm_name=f.farm_name, phone=f.phone,
                                crops=sorted({x.crop for x in f.fields}), total_area_ha=f.total_area_ha,
                                status=f.status, telegram_linked=f.telegram_id is not None,
                                last_activity=last.get(f.id)))
    return result


@router.get("/farmers/{farmer_id}", response_model=FarmerCard)
def farmer_card(farmer_id: int, user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Fermer kartochkasi. Boshqa tuman fermeri: 404. Moliya, summa, matn (raw_text), xodimlar YO'Q."""
    farmer = db.get(Farmer, farmer_id)
    if farmer is None or farmer.district_id != user.staff.district_id:
        raise HTTPException(404, "Fermer topilmadi.")
    sick = disease_field_map(db, farmer.district_id)
    diagnoses = db.scalars(select(Diagnosis).where(Diagnosis.farmer_id == farmer.id)
                           .order_by(Diagnosis.created_at.desc(), Diagnosis.id.desc()).limit(20)).all()
    works = db.scalars(select(Activity).where(Activity.farmer_id == farmer.id)
                       .order_by(Activity.created_at.desc(), Activity.id.desc()).limit(10)).all()
    return FarmerCard(
        id=farmer.id, full_name=farmer.full_name, farm_name=farmer.farm_name, phone=farmer.phone,
        producer_type=farmer.producer_type, status=farmer.status, total_area_ha=farmer.total_area_ha,
        telegram_linked=farmer.telegram_id is not None,
        last_activity=last_activity_map(db, farmer.district_id).get(farmer.id),
        fields=[CardField(id=x.id, name=x.name, crop=x.crop, area_ha=x.area_ha, stage=x.stage,
                          disease=sick[x.id].disease if x.id in sick else None) for x in farmer.fields],
        diagnoses=[CardDiagnosis(id=d.id, created_at=d.created_at, field=d.field_name, crop=d.crop,
                                 disease=d.disease, severity=d.severity, confidence=d.confidence,
                                 escalate=d.escalate, confirmed=d.agronomist_confirmed) for d in diagnoses],
        works=[CardWork(type=w.type, field=w.field_name, quantity=w.quantity, unit=w.unit, source=w.source,
                        created_at=w.created_at) for w in works])


@router.get("/inactive", response_model=list[InactiveRow])
def inactive(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """14 kundan beri faol bo'lmagan fermerlar (telefon raqami bilan)."""
    now = now_tashkent()
    return [InactiveRow(id=f.id, full_name=f.full_name, farm_name=f.farm_name, phone=f.phone,
                        telegram_linked=f.telegram_id is not None, last_activity=at,
                        days=(now - at).days if at else None)
            for f, at in inactive_farmers(db, user.staff.district_id)]


@router.get("/diagnoses", response_model=DiagnosesOut)
def diagnoses(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Oxirgi 14 kundagi kasalliklar statistikasi (soni bo'yicha)."""
    rows = db.execute(
        select(func.lower(Diagnosis.disease), func.count(Diagnosis.id), func.count(distinct(Diagnosis.farmer_id)),
               func.sum(case((Diagnosis.severity == "high", 1), else_=0)), func.max(Diagnosis.created_at))
        .where(Diagnosis.farmer_id.in_(farmer_ids(db, user.staff.district_id)),
               Diagnosis.created_at >= now_tashkent() - WINDOW)
        .group_by(func.lower(Diagnosis.disease)).order_by(func.count(Diagnosis.id).desc())).all()
    items = [DiseaseRow(disease=d, cases=c, farmers=n, high=h or 0, last_at=at) for d, c, n, h, at in rows
             if is_disease(d)]
    return DiagnosesOut(days=WINDOW.days, total=sum(i.cases for i in items), items=items)


@router.get("/crops", response_model=CropsOut)
def crops(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tumandagi ekin maydoni, reja, kutilayotgan hosil va respublika ekin balansi (>=85% — ortiqcha)."""
    year = now_tashkent().year
    ids = farmer_ids(db, user.staff.district_id)
    area = dict(db.execute(select(Field.crop, func.sum(Field.area_ha)).where(Field.farmer_id.in_(ids))
                           .group_by(Field.crop)).all())
    planned = dict(db.execute(select(CropPlan.crop, func.sum(CropPlan.area_ha))
                              .where(CropPlan.farmer_id.in_(ids), CropPlan.season_year == year)
                              .group_by(CropPlan.crop)).all())
    national = dict(db.execute(select(CropPlan.crop, func.sum(CropPlan.area_ha))
                               .where(CropPlan.season_year == year).group_by(CropPlan.crop)).all())
    items = []
    for crop in sorted(set(area) | set(planned), key=lambda c: -(planned.get(c) or area.get(c) or 0)):
        norm = YIELD_T_PER_HA.get(crop)
        target = CROP_TARGETS_HA.get(crop)
        balance = round(national.get(crop, 0) / target * 100, 1) if target else None
        plan, fact = planned.get(crop, 0), area.get(crop, 0)
        items.append(CropRow(crop=crop, area_ha=round(fact, 2), planned_ha=round(plan, 2),
                             expected_yield_t=round(fact * norm, 1) if norm and crop in area else None,
                             planned_yield_t=round(plan * norm, 1) if norm and plan else None,
                             fact_pct=round(fact / plan * 100, 1) if plan else None,
                             balance_pct=balance, surplus=balance is not None and balance >= SURPLUS_FROM,
                             shortage=balance is not None and balance < SHORTAGE_BELOW))
    return CropsOut(season_year=year, items=items)


def report_row(report: Report, farmer: Farmer) -> ReportRow:
    """Hisobot qatori (moliyasiz: summary_json'da moliya yo'q)."""
    return ReportRow(id=report.id, farmer_id=farmer.id, farmer_name=farmer.full_name, farm_name=farmer.farm_name,
                     period=report.period, status=report.status, review_note=report.review_note,
                     reviewed_at=report.reviewed_at, summary=report.summary_json, created_at=report.created_at)


@router.get("/reports", response_model=list[ReportRow])
def reports(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Fermerlardan kelgan hisobotlar (qoralamalar ko'rinmaydi, moliyasiz)."""
    rows = db.execute(
        select(Report, Farmer).join(Farmer, Farmer.id == Report.farmer_id)
        .where(Farmer.district_id == user.staff.district_id, Report.status != "draft")
        .order_by(Report.period.desc(), Report.id.desc())).all()
    return [report_row(r, f) for r, f in rows]


@router.get("/reports/export")
def export_approved(period: Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")] = None,
                    user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tumanning barcha TASDIQLANGAN hisobotlari bitta CSV da (Agroportal formati, moliyasiz)."""
    query = (select(Report).join(Farmer, Farmer.id == Report.farmer_id)
             .where(Farmer.district_id == user.staff.district_id, Report.status == "approved")
             .order_by(Report.period, Farmer.full_name))
    if period:
        query = query.where(Report.period == period)
    summaries = [json.loads(r.summary_json) for r in db.scalars(query)]
    if not summaries:
        raise HTTPException(404, "Tasdiqlangan hisobot yo'q.")
    name = f"agroportal_{user.staff.district.name.split()[0]}_{period or 'barchasi'}.csv".replace("'", "")
    return Response(report_export.to_csv_many(summaries).encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.post("/reports/{report_id}/review", response_model=ReportRow)
def review_report(report_id: int, body: ReviewIn, user: CurrentUser = Depends(require_district),
                  db: Session = Depends(get_db)):
    """Yuborilgan hisobotni tasdiqlaydi yoki izoh bilan qaytaradi; fermerga botda xabar boradi."""
    row = db.execute(select(Report, Farmer).join(Farmer, Farmer.id == Report.farmer_id)
                     .where(Report.id == report_id, Farmer.district_id == user.staff.district_id)).first()
    if row is None or row[0].status == "draft":
        raise HTTPException(404, "Hisobot topilmadi.")
    report, farmer = row
    if report.status != "submitted":
        raise HTTPException(409, "Faqat yuborilgan hisobotni ko'rib chiqish mumkin.")
    if body.action == "return" and not body.note:
        raise HTTPException(422, "Qaytarish uchun izoh yozing.")
    report.status = "approved" if body.action == "approve" else "returned"
    report.review_note = body.note or None
    report.reviewed_at = now_tashkent()
    db.commit()
    if farmer.telegram_id is not None:
        if report.status == "approved":
            text = f"✅ {report.period} oylik hisobotingiz tasdiqlandi."
        else:
            text = (f"↩️ {report.period} oylik hisobotingiz qaytarildi.\n\nIzoh: {report.review_note}\n\n"
                    "Saytda tuzatib, qayta yuboring.")
        telegram.send_message(farmer.telegram_id, text)
    return report_row(report, farmer)


@router.get("/weather", response_model=WeatherOut)
def district_weather(user: CurrentUser = Depends(require_district)):
    """Tuman uchun 3 kunlik prognoz: sovuq (<=0°C) yoki issiq (>=35°C) bo'lsa xavf va fermerlarga tayyor xabar."""
    district = user.staff.district
    forecast = weather.get_forecast(district.lat, district.lon) if district.lat is not None else None
    if forecast is None:
        return WeatherOut(available=False, days=[], risks=[], message=None)
    days = [WeatherDay(date=d["date"], t_min=d["t_min"], t_max=d["t_max"], precipitation_mm=d["precipitation_mm"],
                       condition=d["condition"]) for d in forecast["days"]]
    risks = []
    for d in days:
        if d.t_min is not None and d.t_min <= FROST_C:
            risks.append(WeatherRisk(kind="frost", date=d.date, value=d.t_min))
        if d.t_max is not None and d.t_max >= HEAT_C:
            risks.append(WeatherRisk(kind="heat", date=d.date, value=d.t_max))
    parts = []
    frost = [r for r in risks if r.kind == "frost"]
    heat = [r for r in risks if r.kind == "heat"]
    if frost:
        low = min(r.value for r in frost)
        parts.append(f"❄️ Keyingi 3 kunda sovuq kutilmoqda ({low:.0f}°C gacha). Ko'chat va issiqxonalarni yoping, "
                     "sug'orishni kunning iliq paytida qiling.")
    if heat:
        high = max(r.value for r in heat)
        parts.append(f"☀️ Keyingi 3 kunda kuchli issiq kutilmoqda ({high:.0f}°C gacha). Kechqurun yoki erta tongda "
                     "sug'oring, ko'chatlarni soyalang.")
    return WeatherOut(available=True, days=days, risks=risks, message="\n\n".join(parts) or None)


@router.get("/map", response_model=MapOut)
def field_map(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tuman dalalari xaritada: kasallik bor joylar belgilanadi (so'nggi 14 kun)."""
    district = user.staff.district
    sick = disease_field_map(db, district.id)
    points = []
    for field, farmer in db.execute(select(Field, Farmer).join(Farmer, Farmer.id == Field.farmer_id)
                                    .where(Farmer.district_id == district.id).order_by(Field.id)):
        lat, lon = (field.lat, field.lon) if field.lat is not None else geo.field_point(field.id, district.lat, district.lon)
        d = sick.get(field.id)
        points.append(MapPoint(field_id=field.id, farmer_id=farmer.id, farmer_name=farmer.full_name, name=field.name,
                               crop=field.crop, area_ha=field.area_ha, lat=lat, lon=lon,
                               disease=d.disease if d else None, severity=d.severity if d else None))
    return MapOut(center=[district.lat, district.lon], points=points)
