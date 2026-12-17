"""Respublika paneli: umumiy ko'rinish (faqat REPUBLIC roli).
DATA FIREWALL: faqat sanoqlar va maydon. Moliya, cost_uzs, raw_text, xodimlar, maoshlar va fermer ismlari yo'q."""
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import CurrentUser, require_republic
from app.models import Activity, Alert, Diagnosis, District, Farmer, Field, Region
from app.services.outbreaks import WINDOW

router = APIRouter(prefix="/api/republic", tags=["respublika paneli"])

ACTIVE_DAYS = 7  # shuncha kun ichida ish yozgan fermer "faol"
OPEN_STATUSES = ("open", "seen")  # chora ko'rilmagan ogohlantirishlar


def _count_map(db: Session, query) -> dict[int, int]:
    """(id, son) juftliklarini lug'atga aylantiradi."""
    return {key: value for key, value in db.execute(query).all()}


@router.get("/overview")
def overview(_user: CurrentUser = Depends(require_republic), db: Session = Depends(get_db)):
    """KPI, viloyatlar (ichida tumanlar), so'nggi ogohlantirishlar. Hammasi agregat."""
    now = now_tashkent()
    since_active, since_diag = now - timedelta(days=ACTIVE_DAYS), now - WINDOW

    farmers = _count_map(db, select(Farmer.district_id, func.count(Farmer.id)).group_by(Farmer.district_id))
    area = _count_map(db, select(Farmer.district_id, func.sum(Field.area_ha)).join(Field, Field.farmer_id == Farmer.id)
                      .group_by(Farmer.district_id))
    active = _count_map(db, select(Farmer.district_id, func.count(distinct(Activity.farmer_id)))
                        .join(Activity, Activity.farmer_id == Farmer.id)
                        .where(Activity.created_at >= since_active).group_by(Farmer.district_id))
    diagnoses = _count_map(db, select(Farmer.district_id, func.count(Diagnosis.id))
                           .join(Diagnosis, Diagnosis.farmer_id == Farmer.id)
                           .where(Diagnosis.created_at >= since_diag).group_by(Farmer.district_id))
    alerts = _count_map(db, select(Alert.district_id, func.count(Alert.id))
                        .where(Alert.status.in_(OPEN_STATUSES), Alert.created_at >= since_diag)
                        .group_by(Alert.district_id))
    red = _count_map(db, select(Farmer.district_id, func.count(Farmer.id)).where(Farmer.status == "red")
                     .group_by(Farmer.district_id))

    regions = []
    for region in db.scalars(select(Region).order_by(Region.name)):
        rows = []
        for d in db.scalars(select(District).where(District.region_id == region.id).order_by(District.name)):
            rows.append({"id": d.id, "name": d.name, "lat": d.lat, "lon": d.lon, "farmers": farmers.get(d.id, 0),
                         "area_ha": round(area.get(d.id) or 0, 1), "active": active.get(d.id, 0),
                         "diagnoses": diagnoses.get(d.id, 0), "alerts": alerts.get(d.id, 0), "red": red.get(d.id, 0)})
        coords = [(r["lat"], r["lon"]) for r in rows if r["lat"] is not None]
        total = {k: sum(r[k] for r in rows) for k in ("farmers", "active", "diagnoses", "alerts", "red")}
        regions.append({"id": region.id, "name": region.name, **total,
                        "area_ha": round(sum(r["area_ha"] for r in rows), 1),
                        "lat": sum(c[0] for c in coords) / len(coords) if coords else None,
                        "lon": sum(c[1] for c in coords) / len(coords) if coords else None, "districts": rows})

    kpi = {k: sum(r[k] for r in regions) for k in ("farmers", "active", "diagnoses", "alerts")}
    kpi["area_ha"] = round(sum(r["area_ha"] for r in regions), 1)

    recent = []
    names = {d.id: (d.name, d.region.name) for d in db.scalars(select(District))}
    for a in db.scalars(select(Alert).order_by(Alert.created_at.desc()).limit(8)):
        district, region = names.get(a.district_id, ("", ""))
        recent.append({"id": a.id, "district": district, "region": region, "disease": a.disease, "message": a.message,
                       "level": a.level, "status": a.status, "created_at": a.created_at})
    return {"kpi": kpi, "regions": regions, "recent_alerts": recent}
