"""SUV moduli API: fermer (sug'orish jadvali, tejash), tuman (o'z tumani), respublika (hamma tuman, tavsiyalar).
DATA FIREWALL: bu yerda faqat dala (ekin, maydon, bosqich) va ob-havo o'qiladi. Moliya, cost_uzs, raw_text,
xodimlar, maoshlar va fermer ismlari HECH QACHON qaytarilmaydi. Tuman faqat o'z tumanining fermerlarini hisoblaydi."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import CurrentUser, gov_scope, own_farmer, require_district, require_gov
from app.security import REGION
from app.services.scope import Scope
from app.models import District, Farmer, WaterRecommendation, WaterSaving
from app.services import irrigation, water

SOURCE_NOTE = "Open-Meteo (yo'ldosh va ob-havo modellari)"
HISTORY_NOTE = "Tarixiy ma'lumot: 15-21 iyul 2026, Open-Meteo arxivi"
Period = Literal["live", "july"]
Mode = Literal["natural", "canal"]  # tabiiy ta'minot / kanal bilan
CANAL_NOTE = "demo limit — real integratsiya: Suv xo'jaligi vazirligi"
DONE_VISIBLE = timedelta(days=3)  # bajarilgan tavsiya ro'yxatda shuncha vaqt ko'rinadi

farmer_router = APIRouter(prefix="/api/farmers/{farmer_id}/irrigation", tags=["suv: fermer"])
district_router = APIRouter(prefix="/api/district/water", tags=["suv: tuman"])
republic_router = APIRouter(prefix="/api/gov/water", tags=["suv: viloyat va respublika"])
router = APIRouter()
for _r in (farmer_router, district_router, republic_router):
    router.include_router(_r)


def _meta(climate: dict | None, period: str = "live", mode: str = "canal") -> dict:
    """Ma'lumot manbai, yangilangan vaqt va eski kesh belgisi. Tarixiy rejimda aniq yozuv ham qaytariladi."""
    return {"period": period, "mode": mode, "canal_note": CANAL_NOTE, "history_note": HISTORY_NOTE if period == "july" else None, "source": SOURCE_NOTE, "updated_at": climate["updated_at"] if climate else None,
            "stale": bool(climate and climate["stale"]), "available": climate is not None}


def _balance_out(b: dict, mode: str = "canal") -> dict:
    """Balansning tashqariga beriladigan qismi (hamma maydon agregat: fermer ismi yo'q).
    index/status/available/deficit/surplus — tanlangan rejim bo'yicha; ikkala rejim indeksi ham alohida beriladi."""
    out = {k: b[k] for k in ("area_ha", "demand_m3", "rain_m3", "soil_m3", "rain_eff_mm", "soil_mm", "canal_limit_m3_day",
                              "canal_m3") if k in b}
    out.update(index_natural=b["index"], status_natural=b["status"], index_canal=b["index_canal"],
               status_canal=b["status_canal"], natural_available_m3=b["available_m3"])
    suffix = "_canal" if mode == "canal" else ""
    out.update(index=b["index" + suffix], status=b["status" + suffix], available_m3=b["available" + suffix + "_m3"],
               deficit_m3=b["deficit" + suffix + "_m3"], surplus_m3=b["surplus" + suffix + "_m3"])
    return out


def _climate_summary(climate: dict | None, period: str = "live") -> dict | None:
    """Tuproq namligi, ET0, yog'in (o'tgan 7 kun + prognoz) va harorat."""
    if climate is None:
        return None
    today = (climate.get("today") if period == "july" else None) or now_tashkent().date().isoformat()
    past = [d for d in climate["days"] if d["date"] < today]
    ahead = [d for d in climate["days"] if d["date"] >= today][:water.FORECAST_DAYS]
    now = ahead[0] if ahead else None
    return {"soil_0_7": climate["soil"]["m0_7"], "soil_7_28": climate["soil"]["m7_28"],
            "et0_today": now["et0"] if now else None, "et0_week": round(sum(d["et0"] for d in ahead), 1),
            "rain_past_7d": round(sum(d["rain"] for d in past), 1), "rain_next_7d": round(sum(d["rain"] for d in ahead), 1),
            "t_min": now["t_min"] if now else None, "t_max": now["t_max"] if now else None,
            "rain_tomorrow": ahead[1]["rain"] if len(ahead) > 1 else None}


# ---------------- Tavsiyalarni saqlash holati ----------------

def _with_status(db: Session, computed: list[dict], district_ids: set[int] | None = None, period: str = "live",
                 mode: str = "canal") -> list[dict]:
    """Hisoblangan tavsiyalarga saqlangan holatni qo'shadi: yangi (saqlanmagan) / yuborildi / bajarildi.
    Oxirgi kunlarda saqlangan, lekin endi hisoblanmaydigan tavsiyalar ham (tarix sifatida) qo'shiladi."""
    if mode != "canal":  # "Tabiiy ta'minot" rejimida tavsiya ham, saqlangan tarix ham ko'rsatilmaydi
        return []
    if period == "july":  # tarixiy tavsiyalar saqlanmaydi va yuborilmaydi: hammasi "yangi" (faqat ko'rsatish)
        out = [{**r, "id": None, "status": "new", "sent_at": None} for r in computed]
        return [r for r in out if district_ids is None or r["from_id"] in district_ids or r["to_id"] in district_ids]
    since = now_tashkent() - DONE_VISIBLE
    stored = db.scalars(select(WaterRecommendation).where(
        (WaterRecommendation.status == "sent") | (WaterRecommendation.updated_at >= since))
        .order_by(WaterRecommendation.id.desc())).all()
    latest: dict[tuple[int, int], WaterRecommendation] = {}
    for rec in stored:
        latest.setdefault((rec.from_district_id, rec.to_district_id), rec)
    out, seen = [], set()
    for r in computed:
        key = (r["from_id"], r["to_id"])
        seen.add(key)
        rec = latest.get(key)
        out.append({**r, "id": rec.id if rec else None, "status": rec.status if rec else "new",
                    "sent_at": rec.created_at.isoformat(timespec="minutes") if rec else None})
    names = {d.id: d for d in db.scalars(select(District).where(District.id.in_(
        {i for k in latest for i in k})))} if latest else {}
    for key, rec in latest.items():
        if key not in seen:
            out.append({"canal_system": rec.canal_system, "from_id": key[0], "from_name": names[key[0]].name,
                        "to_id": key[1], "to_name": names[key[1]].name, "volume_m3": rec.volume_m3_day * water.FORECAST_DAYS,
                        "volume_m3_day": rec.volume_m3_day, "id": rec.id, "status": rec.status,
                        "sent_at": rec.created_at.isoformat(timespec="minutes")})
    if district_ids is not None:
        out = [r for r in out if r["from_id"] in district_ids or r["to_id"] in district_ids]
    return out


# ---------------- Fermer ----------------

class FollowedIn(BaseModel):
    """Fermer bugungi tavsiyaga amal qilganini tasdiqlaydi (body bo'sh)."""


def _saved_summary(db: Session, farmer_id: int, today: str) -> dict:
    """Oxirgi 7 kun (bugun bilan) tejalgan suv va foizi: faqat amal qilingan kunlar bo'yicha."""
    first = (now_tashkent().date() - timedelta(days=6)).isoformat()
    rows = db.scalars(select(WaterSaving).where(WaterSaving.farmer_id == farmer_id, WaterSaving.day >= first)).all()
    saved, baseline = sum(r.saved_m3 for r in rows), sum(r.baseline_m3 for r in rows)
    total = db.scalar(select(func.coalesce(func.sum(WaterSaving.saved_m3), 0)).where(WaterSaving.farmer_id == farmer_id))
    return {"week_m3": round(saved), "week_pct": round(saved / baseline * 100) if baseline > 0 else 0,
            "total_m3": round(total), "days_followed": len(rows), "followed_today": any(r.day == today for r in rows)}


def farmer_plan(db: Session, farmer: Farmer) -> dict:
    """Fermer uchun jadval (botda ham, saytda ham shu)."""
    district = farmer.district
    climate = water.load_climate(db, [district])[district.id]
    today = now_tashkent().date().isoformat()
    out = {**_meta(climate), "district_name": district.name, "saved": _saved_summary(db, farmer.id, today),
           "days": [], "fields": [], "week_m3": 0}
    if climate is not None:
        out.update(irrigation.farmer_schedule(climate, farmer.fields, today))
    return out


@farmer_router.get("")
def my_irrigation(farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """7 kunlik sug'orish jadvali: qaysi kun sug'orish/sug'ormaslik (sabab bilan), dala bo'yicha m³, tejalgan suv."""
    return farmer_plan(db, farmer)


@farmer_router.post("/followed")
def followed(_body: FollowedIn | None = None, farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """"Tavsiyaga amal qildim": bugungi tejalgan suv saqlanadi (kuniga bitta yozuv; qayta bosilsa yangilanadi)."""
    plan = farmer_plan(db, farmer)
    if not plan["days"]:
        raise HTTPException(503, "Ob-havo ma'lumoti hozir yo'q. Birozdan keyin urinib ko'ring.")
    today = now_tashkent().date().isoformat()
    base, planned, saved = irrigation.saved_for_day(plan["days"][0])
    row = db.scalar(select(WaterSaving).where(WaterSaving.farmer_id == farmer.id, WaterSaving.day == today))
    if row is None:
        row = WaterSaving(farmer_id=farmer.id, day=today, baseline_m3=0, planned_m3=0, saved_m3=0)
        db.add(row)
    row.baseline_m3, row.planned_m3, row.saved_m3 = base, planned, saved
    db.commit()
    return {"saved_today_m3": saved, "saved": _saved_summary(db, farmer.id, today)}


# ---------------- Tuman ----------------

@district_router.get("")
def district_water(period: Period = "live", mode: Mode = "canal", user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tuman: o'z suv indeksi, 7 kunlik grafik, iqlim, ekinlar, kanal tizimidagi qo'shnilar (faqat indeks va holat)
    va o'z tumaniga tegishli tavsiyalar. Boshqa tuman fermerlari ko'rinmaydi."""
    own = user.staff.district
    group = list(db.scalars(select(District).where(District.canal_system == own.canal_system))) if own.canal_system else [own]
    rows = water.build_all(db, group, period)
    me = next(r for r in rows if r["id"] == own.id)
    b = me["balance"]
    recs = _with_status(db, water.recommend(rows, mode), {own.id}, period, mode)
    climate = me["climate"]
    tomorrow = (_climate_summary(climate, period) or {}).get("rain_tomorrow")
    message = None
    if period == "july":
        message = None  # tarixiy rejimda fermerlarga xabar yuborilmaydi
    elif tomorrow is not None and tomorrow >= irrigation.RAIN_SKIP_MM:
        message = (f"🌧 Ertaga yomg'ir kutilmoqda (~{tomorrow:g} mm). Bugun sug'ormang — suv va pul tejaysiz.")
    elif b["status"] == "red":
        message = "💧 Tumanda suv taqchil. Sug'orishni erta tong yoki kechqurun, tomchilatib va me'yorida qiling."
    daily = [{**d, "available_cum_m3": d["available_canal_cum_m3"] if mode == "canal" else d["available_cum_m3"]}
             for d in b.get("daily", [])]
    return {**_meta(climate, period, mode), "district": {"id": own.id, "name": own.name, "basin": own.basin, "canal_system": own.canal_system},
            "balance": _balance_out(b, mode), "daily": daily, "crops": b.get("crops", []),
            "climate": _climate_summary(climate, period), "message": message,
            "peers": [{"id": r["id"], "name": r["name"], "index": _balance_out(r["balance"], mode)["index"],
                       "status": _balance_out(r["balance"], mode)["status"]} for r in rows],
            "recommendations": recs}


# ---------------- Respublika ----------------

@republic_router.get("")
def republic_water(period: Period = "live", mode: Mode = "canal", scope: Scope = Depends(gov_scope),
                   db: Session = Depends(get_db)):
    """Viloyat/respublika: tanlangan hududdagi tumanlar (xarita doirasi uchun), KPI, eng zor 5 tuman, tavsiyalar."""
    all_rows = water.build_all(db, None, period)
    recs_all = _with_status(db, water.recommend(all_rows, mode), None, period, mode)
    rows = [r for r in all_rows if r["id"] in set(scope.district_ids)]
    ids = {r["id"] for r in rows}
    recs = [r for r in recs_all if r["from_id"] in ids or r["to_id"] in ids]
    coords = {d.id: (d.lat, d.lon) for d in db.scalars(select(District))}
    items = []
    for r in rows:
        b, c = r["balance"], _climate_summary(r["climate"], period) or {}
        items.append({"id": r["id"], "name": r["name"], "region": r["region"], "region_id": r["region_id"], "basin": r["basin"],
                      "canal_system": r["canal_system"], "lat": coords[r["id"]][0], "lon": coords[r["id"]][1],
                      "rain_next_7d": c.get("rain_next_7d"), "rain_past_7d": c.get("rain_past_7d"),
                      "updated_at": r["climate"]["updated_at"] if r["climate"] else None, **_balance_out(b, mode)})
    scored = [i for i in items if i["index"] is not None]
    updated = [i["updated_at"] for i in items if i["updated_at"]]
    return {"period": period, "mode": mode, "canal_note": CANAL_NOTE, "history_note": HISTORY_NOTE if period == "july" else None,
            "source": SOURCE_NOTE,
            "updated_at": min(updated) if updated else None,
            "stale": any(r["climate"] and r["climate"]["stale"] for r in rows), "available": bool(scored),
            "kpi": {"red_count": sum(1 for i in scored if i["status"] == "red"), "districts": len(items),
                    "yellow_count": sum(1 for i in scored if i["status"] == "yellow"),
                    "green_count": sum(1 for i in scored if i["status"] == "green"), "deficit_m3": sum(i["deficit_m3"] for i in scored),
                    "savable_m3": sum(r["volume_m3"] for r in recs if r["status"] != "done")},
            "districts": items, "worst": sorted(scored, key=lambda i: i["index"])[:5], "recommendations": recs,
            "regions": [{"id": rid, "name": name} for rid, name in sorted({(r["region_id"], r["region"]) for r in all_rows},
                                                                          key=lambda x: x[1])]}


class SendIn(BaseModel):
    from_id: int
    to_id: int


class StatusIn(BaseModel):
    status: Literal["sent", "done"]


@republic_router.post("/recommendations")
def send_recommendation(body: SendIn, user: CurrentUser = Depends(require_gov), db: Session = Depends(get_db)):
    """"Suv xo'jaligi havza boshqarmasiga yuborish": tavsiyani saqlaydi (status: yuborildi).
    Tavsiya hozir ham amalda ekani qayta hisoblanib tekshiriladi: bitta kanal tizimi, yashil → qizil."""
    current = water.recommend(water.build_all(db))
    match = next((r for r in current if r["from_id"] == body.from_id and r["to_id"] == body.to_id), None)
    if match is None:
        raise HTTPException(400, "Bunday tavsiya mavjud emas: faqat bitta kanal tizimidagi yashil → qizil tumanlar.")
    donor = db.get(District, body.from_id)
    if user.role == REGION and (donor.region_id != user.region_id or db.get(District, body.to_id).region_id != user.region_id):
        raise HTTPException(403, "Siz faqat o'z viloyatingiz tumanlari uchun tavsiya yubora olasiz.")
    exists = db.scalar(select(WaterRecommendation).where(
        WaterRecommendation.from_district_id == body.from_id, WaterRecommendation.to_district_id == body.to_id,
        WaterRecommendation.status == "sent"))
    if exists:
        return {"id": exists.id, "status": exists.status}
    rec = WaterRecommendation(canal_system=match["canal_system"], basin=donor.basin, from_district_id=body.from_id,
                              to_district_id=body.to_id, volume_m3_day=match["volume_m3_day"], status="sent",
                              created_by=user.staff.id, updated_at=now_tashkent())
    db.add(rec)
    db.commit()
    return {"id": rec.id, "status": rec.status}


@republic_router.patch("/recommendations/{rec_id}")
def set_status(rec_id: int, body: StatusIn, user: CurrentUser = Depends(require_gov), db: Session = Depends(get_db)):
    """Tavsiya holatini o'zgartiradi (yuborildi / bajarildi)."""
    rec = db.get(WaterRecommendation, rec_id)
    if rec is None or (user.role == REGION and db.get(District, rec.from_district_id).region_id != user.region_id):
        raise HTTPException(404, "Tavsiya topilmadi.")
    rec.status, rec.updated_at = body.status, now_tashkent()
    db.commit()
    return {"id": rec.id, "status": rec.status}
