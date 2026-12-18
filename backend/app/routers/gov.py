"""Viloyat va Respublika paneli: tumandagilarning yig'ma ko'rinishi (REGION va REPUBLIC rollari).
Hudud filtri: ?region_id=&district_id= (Viloyat xodimi uchun faqat o'z viloyati ichida, aks holda 403).
DATA FIREWALL: faqat sanoqlar va maydon. Moliya, cost_uzs, raw_text, xodimlar, maoshlar, buyurtma narxlari va
fermer ismlari bu yerda HECH QACHON qaytarilmaydi."""
import json
from collections import Counter, defaultdict
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import case, distinct, func, select
from sqlalchemy.orm import Session

from app.crop_targets import CROP_TARGETS_HA
from app.db import get_db, now_tashkent
from app.deps import CurrentUser, gov_scope, require_gov
from app.models import (Activity, Alert, CropPlan, Diagnosis, District, Farmer, Field, Order, Product, Region, Report,
                        Shop, SubsidyApplication, SubsidyProgram)
from app.security import REGION
from app.services import report_export
from app.services.gov_units import Units
from app.services.outbreaks import MIN_CONFIDENCE, WINDOW, is_disease
from app.services.reports import YIELD_T_PER_HA
from app.services.scope import Scope
from app.services.shop import DEMAND_HINTS, MIN_CASES, matches
from app.services.district_data import INACTIVE_DAYS, needs_agronomist

router = APIRouter(prefix="/api/gov", tags=["viloyat va respublika paneli"])

ACTIVE_DAYS = 7  # shuncha kun ichida ish yozgan fermer "faol"
OPEN_STATUSES = ("open", "seen")  # chora ko'rilmagan ogohlantirishlar
SURPLUS_FROM, SHORTAGE_BELOW = 85, 60  # ekin balansi chegaralari, %


def _map(db: Session, query) -> dict:
    """(kalit, son) juftliklarini lug'atga aylantiradi."""
    return {key: value for key, value in db.execute(query).all()}


@router.get("/scope")
def scope_options(user: CurrentUser = Depends(require_gov), db: Session = Depends(get_db)):
    """Filtr uchun: foydalanuvchiga ruxsat etilgan viloyatlar va tumanlar."""
    regions = select(Region).order_by(Region.name)
    districts = select(District).order_by(District.name)
    if user.role == REGION:
        regions = regions.where(Region.id == user.region_id)
        districts = districts.where(District.region_id == user.region_id)
    return {"role": user.role, "region_id": user.region_id,
            "regions": [{"id": r.id, "name": r.name} for r in db.scalars(regions)],
            "districts": [{"id": d.id, "region_id": d.region_id, "name": d.name} for d in db.scalars(districts)]}


@router.get("/overview")
def overview(scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """KPI, viloyatlar (ichida tumanlar), reyting va so'nggi ogohlantirishlar. Hammasi agregat."""
    now = now_tashkent()
    since_active, since_diag = now - timedelta(days=ACTIVE_DAYS), now - WINDOW
    in_scope = Farmer.district_id.in_(scope.district_ids)

    farmers = _map(db, select(Farmer.district_id, func.count(Farmer.id)).where(in_scope).group_by(Farmer.district_id))
    area = _map(db, select(Farmer.district_id, func.sum(Field.area_ha)).join(Field, Field.farmer_id == Farmer.id)
                .where(in_scope).group_by(Farmer.district_id))
    active = _map(db, select(Farmer.district_id, func.count(distinct(Activity.farmer_id)))
                  .join(Activity, Activity.farmer_id == Farmer.id)
                  .where(in_scope, Activity.created_at >= since_active).group_by(Farmer.district_id))
    diagnoses = _map(db, select(Farmer.district_id, func.count(Diagnosis.id))
                     .join(Diagnosis, Diagnosis.farmer_id == Farmer.id)
                     .where(in_scope, Diagnosis.created_at >= since_diag).group_by(Farmer.district_id))
    alerts = _map(db, select(Alert.district_id, func.count(Alert.id))
                  .where(Alert.district_id.in_(scope.district_ids), Alert.status.in_(OPEN_STATUSES),
                         Alert.created_at >= since_diag).group_by(Alert.district_id))
    red = _map(db, select(Farmer.district_id, func.count(Farmer.id)).where(in_scope, Farmer.status == "red")
               .group_by(Farmer.district_id))

    districts = list(db.scalars(select(District).where(District.id.in_(scope.district_ids)).order_by(District.name)))
    region_names = {r.id: r.name for r in db.scalars(select(Region))}
    regions = []
    for rid in sorted({d.region_id for d in districts}, key=lambda i: region_names[i]):
        rows = [{"id": d.id, "name": d.name, "lat": d.lat, "lon": d.lon, "farmers": farmers.get(d.id, 0),
                 "area_ha": round(area.get(d.id) or 0, 1), "active": active.get(d.id, 0),
                 "diagnoses": diagnoses.get(d.id, 0), "alerts": alerts.get(d.id, 0), "red": red.get(d.id, 0)}
                for d in districts if d.region_id == rid]
        coords = [(r["lat"], r["lon"]) for r in rows if r["lat"] is not None]
        total = {k: sum(r[k] for r in rows) for k in ("farmers", "active", "diagnoses", "alerts", "red")}
        regions.append({"id": rid, "name": region_names[rid], **total, "area_ha": round(sum(r["area_ha"] for r in rows), 1),
                        "lat": sum(c[0] for c in coords) / len(coords) if coords else None,
                        "lon": sum(c[1] for c in coords) / len(coords) if coords else None, "districts": rows})

    kpi = {k: sum(r[k] for r in regions) for k in ("farmers", "active", "diagnoses", "alerts", "red")}
    kpi["area_ha"] = round(sum(r["area_ha"] for r in regions), 1)
    kpi["districts"] = len(districts)
    kpi["regions"] = len(regions)

    # Reyting: faollik foizi (yuqori — yaxshi); xarita va jadval shu qatorlardan
    flat = ([{**{k: v for k, v in r.items() if k != "districts"}, "kind": "region", "region": None} for r in regions]
            if scope.level == "region" else
            [{**d, "kind": "district", "region": r["name"]} for r in regions for d in r["districts"]])
    for row in flat:
        row["active_pct"] = round(row["active"] / row["farmers"] * 100) if row["farmers"] else 0
    ranking = sorted(flat, key=lambda r: (-r["active_pct"], -r["farmers"]))

    names = {d.id: (d.name, region_names[d.region_id]) for d in districts}
    recent = []
    for a in db.scalars(select(Alert).where(Alert.district_id.in_(scope.district_ids))
                        .order_by(Alert.created_at.desc()).limit(8)):
        district, region = names[a.district_id]
        recent.append({"id": a.id, "district": district, "region": region, "disease": a.disease, "message": a.message,
                       "level": a.level, "status": a.status, "created_at": a.created_at})
    return {"kpi": kpi, "regions": regions, "ranking": ranking, "recent_alerts": recent}


@router.get("/alerts")
def alerts(scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """Kasallik ogohlantirishlari hududlar bo'yicha: ro'yxat, kasalliklar kesimi, hududlar kesimi."""
    from app.routers.district import alert_row  # fermerlar sonini hisoblash (xuddi tuman panelidagidek)
    since = now_tashkent() - WINDOW
    units = Units(db, scope)
    rows = list(db.scalars(select(Alert).where(Alert.district_id.in_(scope.district_ids))
                           .order_by(Alert.created_at.desc()).limit(200)))
    items = []
    for a in rows:
        d = units.districts[a.district_id]
        r = alert_row(db, a)
        items.append({"id": a.id, "district": d.name, "region": units.region_names[d.region_id], "disease": a.disease,
                      "message": a.message, "level": a.level, "status": a.status, "note": a.note,
                      "farmers_count": r.farmers_count, "created_at": a.created_at, "updated_at": a.updated_at})
    live = [a for a in rows if a.created_at >= since and a.status in OPEN_STATUSES]
    by_disease = Counter(a.disease for a in live if a.disease)
    per = defaultdict(dict)
    for a in live:
        per[a.district_id]["open"] = per[a.district_id].get("open", 0) + 1
        per[a.district_id]["high"] = per[a.district_id].get("high", 0) + (a.level == "high")
    return {"items": items, "open": len(live), "high": sum(a.level == "high" for a in live),
            "diseases": [{"disease": d, "alerts": n} for d, n in by_disease.most_common()],
            "units": units.table(per, ("open", "high"))}


@router.get("/diagnoses")
def diagnoses(scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """Oxirgi 14 kundagi diagnozlar: kasalliklar, ekinlar, og'irlik, kunlik dinamika, hududlar."""
    now = now_tashkent()
    since = now - WINDOW
    in_scope = Diagnosis.farmer_id.in_(scope.farmers())
    base = (in_scope, Diagnosis.created_at >= since)
    diseases = [{"disease": d, "cases": c, "farmers": n, "districts": k, "high": h or 0}
                for d, c, n, k, h in db.execute(
                    select(func.lower(Diagnosis.disease), func.count(Diagnosis.id), func.count(distinct(Diagnosis.farmer_id)),
                           func.count(distinct(Farmer.district_id)), func.sum(case((Diagnosis.severity == "high", 1), else_=0)))
                    .join(Farmer, Farmer.id == Diagnosis.farmer_id).where(*base)
                    .group_by(func.lower(Diagnosis.disease)).order_by(func.count(Diagnosis.id).desc())).all()
                if is_disease(d)]
    crops = _map(db, select(Diagnosis.crop, func.count(Diagnosis.id)).where(*base).group_by(Diagnosis.crop))
    severity = _map(db, select(Diagnosis.severity, func.count(Diagnosis.id)).where(*base).group_by(Diagnosis.severity))
    daily = _map(db, select(func.date(Diagnosis.created_at), func.count(Diagnosis.id)).where(*base)
                 .group_by(func.date(Diagnosis.created_at)))
    trend = [{"date": (now.date() - timedelta(days=i)).isoformat(),
              "cases": daily.get((now.date() - timedelta(days=i)).isoformat(), 0)} for i in range(WINDOW.days - 1, -1, -1)]
    per = defaultdict(dict)
    for district_id, n in db.execute(select(Farmer.district_id, func.count(Diagnosis.id))
                                     .join(Diagnosis, Diagnosis.farmer_id == Farmer.id)
                                     .where(Farmer.district_id.in_(scope.district_ids), Diagnosis.created_at >= since)
                                     .group_by(Farmer.district_id)):
        per[district_id]["cases"] = n
    pending = db.scalar(select(func.count(Diagnosis.id)).where(in_scope, needs_agronomist(), Diagnosis.agronomist_confirmed.is_(False)))
    return {"days": WINDOW.days, "total": sum(d["cases"] for d in diseases), "diseases": diseases,
            "crops": [{"crop": c, "cases": n} for c, n in sorted(crops.items(), key=lambda x: -x[1])],
            "severity": {k: severity.get(k, 0) for k in ("low", "medium", "high")}, "trend": trend,
            "agronomist_pending": pending, "units": Units(db, scope).table(per, ("cases",))}


@router.get("/crops")
def crops(scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """Ekinlar va hosil: hududdagi maydon, reja, kutilayotgan hosil; respublika balansi (ortiqcha/tanqislik)."""
    year = now_tashkent().year
    ids = scope.farmers()
    area = _map(db, select(Field.crop, func.sum(Field.area_ha)).where(Field.farmer_id.in_(ids)).group_by(Field.crop))
    planned = _map(db, select(CropPlan.crop, func.sum(CropPlan.area_ha))
                   .where(CropPlan.farmer_id.in_(ids), CropPlan.season_year == year).group_by(CropPlan.crop))
    national = _map(db, select(CropPlan.crop, func.sum(CropPlan.area_ha)).where(CropPlan.season_year == year)
                    .group_by(CropPlan.crop))
    items = []
    for crop in sorted(set(area) | set(planned), key=lambda c: -(planned.get(c) or area.get(c) or 0)):
        norm, target = YIELD_T_PER_HA.get(crop), CROP_TARGETS_HA.get(crop)
        balance = round(national.get(crop, 0) / target * 100, 1) if target else None
        fact, plan = area.get(crop, 0), planned.get(crop, 0)
        items.append({"crop": crop, "area_ha": round(fact, 1), "planned_ha": round(plan, 1),
                      "expected_yield_t": round(fact * norm, 1) if norm else None, "balance_pct": balance,
                      "surplus": balance is not None and balance >= SURPLUS_FROM,
                      "shortage": balance is not None and balance < SHORTAGE_BELOW})
    return {"season_year": year, "items": items, "surplus": sum(i["surplus"] for i in items),
            "shortage": sum(i["shortage"] for i in items),
            "total_area_ha": round(sum(i["area_ha"] for i in items), 1),
            "total_yield_t": round(sum(i["expected_yield_t"] or 0 for i in items), 1)}


@router.get("/farmers")
def farmers_stats(scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """Fermerlar statistikasi: faol/nofaol, Telegram ulanganlar, holat (yashil/sariq/qizil). Ismlarsiz."""
    now = now_tashkent()
    # Faol = oxirgi 7 kunda ish yozgan (umumiy KPI va tuman paneli bilan bir xil); nofaol = 14 kun ish ham, diagnoz ham yo'q
    worked = {fid for (fid,) in db.execute(select(Activity.farmer_id).where(
        Activity.farmer_id.in_(scope.farmers()), Activity.created_at >= now - timedelta(days=ACTIVE_DAYS)).distinct())}
    last: dict[int, object] = {}
    for model in (Activity, Diagnosis):
        for fid, at in db.execute(select(model.farmer_id, func.max(model.created_at))
                                  .where(model.farmer_id.in_(scope.farmers())).group_by(model.farmer_id)):
            if at and (fid not in last or at > last[fid]):
                last[fid] = at
    per = defaultdict(lambda: defaultdict(int))
    for f_id, district_id, telegram_id, status in db.execute(
            select(Farmer.id, Farmer.district_id, Farmer.telegram_id, Farmer.status)
            .where(Farmer.district_id.in_(scope.district_ids))):
        at, row = last.get(f_id), per[district_id]
        row["total"] += 1
        row["linked"] += telegram_id is not None
        row["active"] += f_id in worked
        row["inactive"] += at is None or at < now - timedelta(days=INACTIVE_DAYS)
        row[status] += 1
    keys = ("total", "linked", "active", "inactive", "green", "yellow", "red")
    units = Units(db, scope).table(per, keys)
    total = {k: sum(u[k] for u in units) for k in keys}
    return {"total": total, "inactive_days": INACTIVE_DAYS, "active_days": ACTIVE_DAYS, "units": units}


@router.get("/subsidies")
def subsidies(scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """Subsidiya statistikasi: holatlar, dasturlar, hududlar. Fermer ismlari va summalar yo'q."""
    apps = db.execute(select(SubsidyApplication, Farmer.district_id).join(Farmer, Farmer.id == SubsidyApplication.farmer_id)
                      .where(Farmer.district_id.in_(scope.district_ids))).all()
    status = Counter(a.status for a, _ in apps)
    programs = {p.id: p for p in db.scalars(select(SubsidyProgram).order_by(SubsidyProgram.id))}
    by_program = [{"code": p.code, "name": p.name, **{s: sum(1 for a, _ in apps if a.program_id == p.id and a.status == s)
                                                       for s in ("submitted", "review", "approved", "rejected")}}
                  for p in programs.values()]
    decided = [(a.updated_at - a.created_at).total_seconds() / 86400 for a, _ in apps
               if a.status in ("approved", "rejected") and a.updated_at]
    per = defaultdict(lambda: defaultdict(int))
    for a, district_id in apps:
        per[district_id]["total"] += 1
        per[district_id][a.status] += 1
        per[district_id]["area_ha"] += a.area_ha
    units = Units(db, scope).table(per, ("total", "submitted", "review", "approved", "rejected", "area_ha"))
    for u in units:
        u["area_ha"] = round(u["area_ha"], 1)
    decided_n = status["approved"] + status["rejected"]
    return {"total": len(apps), "status": {s: status.get(s, 0) for s in ("submitted", "review", "approved", "rejected")},
            "approval_pct": round(status["approved"] / decided_n * 100) if decided_n else None,
            "avg_days": round(sum(decided) / len(decided), 1) if decided else None,
            "programs": by_program, "units": units}


def _reports_query(scope: Scope, period: str | None = None, status: str | None = None):
    """Hududdagi yuborilgan (qoralama emas) hisobotlar."""
    query = (select(Report, Farmer.district_id).join(Farmer, Farmer.id == Report.farmer_id)
             .where(Farmer.district_id.in_(scope.district_ids), Report.status != "draft"))
    if period:
        query = query.where(Report.period == period)
    if status:
        query = query.where(Report.status == status)
    return query


@router.get("/reports")
def reports(scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """Hisobotlar: holatlar va hududlar kesimi (tasdiqlanganlar Agroportal CSV da yuklanadi). Ismlarsiz."""
    rows = db.execute(_reports_query(scope)).all()
    status = Counter(r.status for r, _ in rows)
    per = defaultdict(lambda: defaultdict(int))
    for r, district_id in rows:
        per[district_id]["total"] += 1
        per[district_id][r.status] += 1
    periods = sorted({r.period for r, _ in rows}, reverse=True)
    return {"total": len(rows), "status": {s: status.get(s, 0) for s in ("submitted", "approved", "returned")},
            "periods": periods, "units": Units(db, scope).table(per, ("total", "submitted", "approved", "returned"))}


@router.get("/reports/export")
def export_reports(period: Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")] = None,
                   scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """Hududdagi TASDIQLANGAN hisobotlar bitta Agroportal CSV da (moliyasiz)."""
    query = _reports_query(scope, period, "approved").join(District, District.id == Farmer.district_id) \
        .order_by(Report.period, District.name, Farmer.full_name)
    summaries = [json.loads(r.summary_json) for r, _ in db.execute(query)]
    if not summaries:
        raise HTTPException(404, "Tasdiqlangan hisobot yo'q.")
    name = f"agroportal_{'tuman' if scope.district_id else 'viloyat' if scope.region_id else 'respublika'}_{period or 'barchasi'}.csv"
    return Response(report_export.to_csv_many(summaries).encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/shops")
def shops(scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """Do'konlar va talab: faqat umumiy raqamlar (do'konlar, mahsulotlar, buyurtmalar soni, kasallik bo'yicha talab).
    Narx, summa va fermer yo'q."""
    since = now_tashkent() - WINDOW
    shop_rows = list(db.scalars(select(Shop).where(Shop.district_id.in_(scope.district_ids))))
    shop_ids = [s.id for s in shop_rows]
    products = list(db.scalars(select(Product).where(Product.shop_id.in_(shop_ids)))) if shop_ids else []
    orders = db.execute(select(Order.status, Shop.district_id).join(Shop, Shop.id == Order.shop_id)
                        .where(Shop.district_id.in_(scope.district_ids), Order.created_at >= now_tashkent() - timedelta(days=30))).all()
    per = defaultdict(lambda: defaultdict(int))
    for s in shop_rows:
        per[s.district_id]["shops"] += 1
    shop_district = {s.id: s.district_id for s in shop_rows}
    for p in products:
        per[shop_district[p.shop_id]]["products"] += 1
    for _, district_id in orders:
        per[district_id]["orders"] += 1
    cases = db.execute(select(func.lower(Diagnosis.disease), func.count(distinct(Diagnosis.farmer_id)))
                       .where(Diagnosis.farmer_id.in_(scope.farmers()), Diagnosis.created_at >= since,
                              Diagnosis.confidence >= MIN_CONFIDENCE).group_by(func.lower(Diagnosis.disease))).all()
    demand = [{"disease": d, "cases": n, "hint": DEMAND_HINTS.get(d, "tegishli preparatlarga"),
               "products": sum(matches(p, d) for p in products)}
              for d, n in sorted(cases, key=lambda r: -r[1]) if is_disease(d) and n >= MIN_CASES]
    order_status = Counter(s for s, _ in orders)
    return {"shops": len(shop_rows), "products": len(products), "orders_30d": len(orders),
            "orders": {s: order_status.get(s, 0) for s in ("new", "ready", "given")}, "days": WINDOW.days,
            "demand": demand, "uncovered": sum(1 for d in demand if d["products"] == 0),
            "units": Units(db, scope).table(per, ("shops", "products", "orders"))}
