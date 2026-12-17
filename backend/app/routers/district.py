"""Tuman paneli (faqat DISTRICT roli). Tuman har doim token'dagi xodimning o'z tumani, filtr backend'da.
DATA FIREWALL: moliya, cost_uzs, raw_text, xodimlar va maoshlar bu yerda HECH QACHON o'qilmaydi."""
from collections import defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import case, distinct, func, select
from sqlalchemy.orm import Session

from app.crop_targets import CROP_TARGETS_HA
from app.db import get_db, now_tashkent
from app.deps import CurrentUser, require_district
from app.models import Activity, Alert, CropPlan, Diagnosis, Farmer, Field, Report
from app.schemas_district import (
    AlertPatch, AlertRow, AlertsOut, BroadcastIn, BroadcastOut, CropArea, CropRow, CropsOut, DiagnosesOut,
    DiseaseRow, DistrictSummary, FarmerRow, ReportRow, ReviewIn, WatchRow)
from app.services import telegram
from app.services.outbreaks import MIN_CONFIDENCE, THRESHOLD, WINDOW, is_disease
from app.services.reports import YIELD_T_PER_HA

router = APIRouter(prefix="/api/district", tags=["tuman paneli"])

ACTIVE_DAYS = 7
SURPLUS_FROM = 85  # ekin balansi shu foizdan oshsa ogohlantirish


def farmer_ids(db: Session, district_id: int):
    """Tumandagi fermerlar id si (so'rovga ichma-ich qo'yish uchun)."""
    return select(Farmer.id).where(Farmer.district_id == district_id)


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
        Alert.district_id == district.id, Alert.status != "resolved", Alert.created_at >= now - WINDOW))
    help_needed = db.scalar(select(func.count(Farmer.id))
                            .where(Farmer.district_id == district.id, Farmer.status != "green"))
    return DistrictSummary(
        district_name=district.name, region_name=district.region.name, farmers=farmers, active_farmers=active,
        total_area_ha=round(sum(area for _, area, _ in crops), 2),
        crops=[CropArea(crop=c, area_ha=round(a, 2), fields=n) for c, a, n in crops],
        diagnoses_14d=diagnoses, open_alerts=open_alerts, help_needed=help_needed)


@router.get("/alerts", response_model=AlertsOut)
def alerts(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tumandagi kasallik ogohlantirishlari (14 kun) va chegaraga yetmagan kuzatuvdagi kasalliklar."""
    district_id = user.staff.district_id
    counts = disease_farmers(db, district_id)
    rows = db.scalars(select(Alert).where(Alert.district_id == district_id, Alert.created_at >= now_tashkent() - WINDOW)
                      .order_by(Alert.created_at.desc())).all()
    out = [AlertRow(id=a.id, disease=a.disease, message=a.message, level=a.level, status=a.status,
                    farmers_count=counts.get(a.disease or "", 0), created_at=a.created_at) for a in rows]
    alerted = {a.disease for a in rows}
    watch = [WatchRow(disease=d, farmers_count=n) for d, n in sorted(counts.items(), key=lambda x: -x[1])
             if 2 <= n < THRESHOLD and d not in alerted]
    return AlertsOut(alerts=out, watch=watch, threshold=THRESHOLD)


@router.patch("/alerts/{alert_id}", response_model=AlertRow)
def mark_alert(alert_id: int, body: AlertPatch, user: CurrentUser = Depends(require_district),
               db: Session = Depends(get_db)):
    """Ogohlantirishni "ko'rildi" yoki "chora ko'rildi" deb belgilaydi. Boshqa tuman ogohlantirishi 404."""
    alert = db.get(Alert, alert_id)
    if alert is None or alert.district_id != user.staff.district_id:
        raise HTTPException(404, "Ogohlantirish topilmadi.")
    alert.status = body.status
    db.commit()
    count = disease_farmers(db, alert.district_id).get(alert.disease or "", 0)
    return AlertRow(id=alert.id, disease=alert.disease, message=alert.message, level=alert.level,
                    status=alert.status, farmers_count=count, created_at=alert.created_at)


@router.get("/farmers", response_model=list[FarmerRow])
def farmers(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tumandagi fermerlar: ism, xo'jalik, ekinlar, maydon, holat, oxirgi faollik (moliyasiz)."""
    district_id = user.staff.district_id
    last = dict(db.execute(select(Activity.farmer_id, func.max(Activity.created_at))
                           .where(Activity.farmer_id.in_(farmer_ids(db, district_id)))
                           .group_by(Activity.farmer_id)).all())
    result = []
    for f in db.scalars(select(Farmer).where(Farmer.district_id == district_id).order_by(Farmer.full_name)):
        result.append(FarmerRow(id=f.id, full_name=f.full_name, farm_name=f.farm_name,
                                crops=sorted({x.crop for x in f.fields}), total_area_ha=f.total_area_ha,
                                status=f.status, last_activity=last.get(f.id)))
    return result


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
        items.append(CropRow(crop=crop, area_ha=round(area.get(crop, 0), 2), planned_ha=round(planned.get(crop, 0), 2),
                             expected_yield_t=round(area[crop] * norm, 1) if norm and crop in area else None,
                             balance_pct=balance, surplus=balance is not None and balance >= SURPLUS_FROM))
    return CropsOut(season_year=year, items=items)


@router.get("/reports", response_model=list[ReportRow])
def reports(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Fermerlardan kelgan hisobotlar (qoralamalar ko'rinmaydi, moliyasiz)."""
    rows = db.execute(
        select(Report, Farmer).join(Farmer, Farmer.id == Report.farmer_id)
        .where(Farmer.district_id == user.staff.district_id, Report.status != "draft")
        .order_by(Report.period.desc(), Report.id.desc())).all()
    return [ReportRow(id=r.id, farmer_id=f.id, farmer_name=f.full_name, farm_name=f.farm_name, period=r.period,
                      status=r.status, summary=r.summary_json, created_at=r.created_at) for r, f in rows]


@router.post("/reports/{report_id}/review", response_model=ReportRow)
def review_report(report_id: int, body: ReviewIn, user: CurrentUser = Depends(require_district),
                  db: Session = Depends(get_db)):
    """Yuborilgan hisobotni tasdiqlaydi yoki qaytaradi (qaytarilganini fermer tuzatib qayta yuboradi)."""
    row = db.execute(select(Report, Farmer).join(Farmer, Farmer.id == Report.farmer_id)
                     .where(Report.id == report_id, Farmer.district_id == user.staff.district_id)).first()
    if row is None or row[0].status == "draft":
        raise HTTPException(404, "Hisobot topilmadi.")
    report, farmer = row
    if report.status != "submitted":
        raise HTTPException(409, "Faqat yuborilgan hisobotni ko'rib chiqish mumkin.")
    report.status = "approved" if body.action == "approve" else "returned"
    db.commit()
    return ReportRow(id=report.id, farmer_id=farmer.id, farmer_name=farmer.full_name, farm_name=farmer.farm_name,
                     period=report.period, status=report.status, summary=report.summary_json,
                     created_at=report.created_at)


@router.post("/broadcast", response_model=BroadcastOut)
def broadcast(body: BroadcastIn, user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tumandagi Telegramga ulangan barcha fermerlarga bot orqali xabar yuboradi."""
    district = user.staff.district
    farmers_ = db.scalars(select(Farmer).where(Farmer.district_id == district.id)).all()
    linked = [f for f in farmers_ if f.telegram_id is not None]
    text = f"📢 {district.name}:\n\n{body.message}"
    sent = sum(1 for f in linked if telegram.send_message(f.telegram_id, text))
    return BroadcastOut(total=len(farmers_), linked=len(linked), sent=sent, failed=len(linked) - sent)
