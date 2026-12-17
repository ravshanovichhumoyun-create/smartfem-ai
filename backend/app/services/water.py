"""SUV moduli: Open-Meteo ma'lumoti (1 soat kesh) + FAO-56 usulida suv ehtiyoji va balansi + qayta taqsimlash.

Birliklar: 1 mm suv qatlami 1 ga maydonda = 10 m³.
Firewall: bu yerda faqat dalalar (ekin, bosqich, maydon) o'qiladi; moliya, xodim, fermer ismi — yo'q."""
import json
import logging
from datetime import datetime, timedelta

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import now_tashkent
from app.models import District, Farmer, Field, WaterCache, WaterHistory
from app.water_data import CANAL_FACTOR, CANAL_NORM_M3_HA_DAY, DEFAULT_KC, HISTORY_END, HISTORY_FROM, HISTORY_START, JULY_STAGE, KC

log = logging.getLogger("uvicorn.error")

API_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
LIVE, JULY = "live", "july"  # davrlar: bugun (jonli) / iyul 2026 (tarixiy)
CACHE = timedelta(hours=1)
TIMEOUT_SECONDS = 20
PAST_DAYS, FORECAST_DAYS = 7, 7  # o'tgan 7 kun + bugun va keyingi 6 kun (jami 7 kunlik prognoz)

M3_PER_MM_HA = 10  # 1 mm × 1 ga = 10 m³

# Tuproq: o'rtacha soz tuproq uchun taxminiy qiymatlar (m³/m³). Tuproq xaritasi yo'q, shuning uchun hamma tumanga bir xil.
THETA_WP = 0.12  # so'lish nuqtasi: undan past namlikni o'simlik ololmaydi
THETA_FC = 0.30  # dala nam sig'imi: undan ortig'i oqib ketadi
LAYERS_MM = {"m0_7": 70, "m7_28": 210}  # qatlam qalinligi, mm (0-7 sm va 7-28 sm)

RED_BELOW, GREEN_ABOVE = 0.6, 0.9  # suv indeksi chegaralari
MIN_TRANSFER_M3 = 1000  # bundan kam hajm tavsiya qilinmaydi
STAGE_KC = {"ekishga tayyorgarlik": 0, "o'sish": 0.5, "gullash": 1, "hosil pishishi": 2}


def status_of(index: float | None) -> str:
    """Holat: <0.6 qizil ("suvga zor"), 0.6-0.9 sariq, >0.9 yashil ("to'yingan")."""
    if index is None:
        return "none"
    return "red" if index < RED_BELOW else "yellow" if index <= GREEN_ABOVE else "green"


def kc_for(crop: str, stage: str | None) -> float:
    """Ekin koeffitsienti Kc bosqichga qarab (FAO-56): tayyorgarlik=Kc_ini, o'sish=ini va o'rta orasida,
    gullash=Kc_mid, hosil pishishi=Kc_end. Bosqich noma'lum bo'lsa — Kc_mid."""
    ini, mid, end = KC.get(crop, DEFAULT_KC)
    step = STAGE_KC.get(stage or "", 1)
    if step == 0:
        return ini
    if step == 0.5:
        return round((ini + mid) / 2, 3)
    return mid if step == 1 else end


def effective_rain_mm(rain: float) -> float:
    """Samarali yog'in (USDA-SCS formulasi, kunlik): yog'inning o'simlikka yetadigan qismi (qolgani oqib ketadi)."""
    if rain <= 0:
        return 0.0
    return rain * (125 - 0.2 * rain) / 125 if rain <= 250 / 3 else 125 / 3 + 0.1 * rain


def soil_reserve_mm(m0_7: float | None, m7_28: float | None) -> float:
    """Tuproqdagi o'simlik ololadigan suv zaxirasi (mm): (namlik − so'lish nuqtasi) × qatlam qalinligi.
    Namlik dala nam sig'imidan oshsa, ortig'i hisobga olinmaydi."""
    total = 0.0
    for theta, depth in ((m0_7, LAYERS_MM["m0_7"]), (m7_28, LAYERS_MM["m7_28"])):
        if theta is not None:
            total += (min(theta, THETA_FC) - THETA_WP if theta > THETA_WP else 0) * depth
    return total


def balance(et0: list[float], rain: list[float], soil: dict, fields: list[tuple[str, str | None, float]],
            dates: list[str] | None = None, canal_m3_day: float = 0) -> dict:
    """Tuman suv balansi keyingi 7 kun uchun (m³).
    1) Ehtiyoj: ETc = ET0 × Kc (mm), ekin ehtiyoji = maydon × ETc × 10. Tuman ehtiyoji = ekinlar yig'indisi.
    2) Mavjud suv = samarali yog'in (prognoz kunlari) + tuproq namligi zaxirasi, ikkalasi ham butun maydon bo'yicha.
       O'tgan 7 kun yog'ini hisobga olinmaydi: u tuproq namligida allaqachon bor (ikki marta sanalmasin).
    3) Suv indeksi (tabiiy) = mavjud / ehtiyoj.
    4) Kanal bilan: kanal suvi = sutkalik limit × kunlar soni; indeks = (yog'in + tuproq zaxirasi + kanal) / ehtiyoj."""
    et0_sum = sum(et0)
    crops: dict[str, dict] = {}
    for crop, stage, area in fields:
        row = crops.setdefault(crop, {"crop": crop, "area_ha": 0.0, "kc_x_area": 0.0})
        row["area_ha"] += area
        row["kc_x_area"] += kc_for(crop, stage) * area
    rows = []
    for row in crops.values():
        kc = row["kc_x_area"] / row["area_ha"]  # maydon bo'yicha o'rtacha Kc
        etc_mm = et0_sum * kc
        rows.append({"crop": row["crop"], "area_ha": round(row["area_ha"], 2), "kc": round(kc, 2),
                     "etc_mm": round(etc_mm, 1), "demand_m3": round(row["area_ha"] * etc_mm * M3_PER_MM_HA)})
    rows.sort(key=lambda r: -r["demand_m3"])
    area = sum(r["area_ha"] for r in rows)
    demand = sum(r["demand_m3"] for r in rows)
    rain_eff_mm = sum(effective_rain_mm(r or 0) for r in rain)
    soil_mm = soil_reserve_mm(soil.get("m0_7"), soil.get("m7_28"))
    rain_m3, soil_m3 = round(area * rain_eff_mm * M3_PER_MM_HA), round(area * soil_mm * M3_PER_MM_HA)
    available = rain_m3 + soil_m3
    index = round(available / demand, 2) if demand > 0 else None
    # Kunlik jamlanma grafik uchun: ehtiyoj (m³) va mavjud suv (tuproq zaxirasi + yog'in) kun sayin yig'iladi
    daily, dem_cum, rain_cum = [], 0.0, 0.0
    kc_area = sum(r["area_ha"] * r["kc"] for r in rows)  # Σ maydon × Kc
    for i, (e, r) in enumerate(zip(et0, rain, strict=True)):
        day_demand = kc_area * e * M3_PER_MM_HA
        dem_cum += day_demand
        rain_cum += area * effective_rain_mm(r or 0) * M3_PER_MM_HA
        daily.append({"date": dates[i] if dates else str(i), "et0": e, "rain": r or 0,
                      "demand_m3": round(day_demand), "demand_cum_m3": round(dem_cum),
                      "available_cum_m3": round(soil_m3 + rain_cum),
                      "available_canal_cum_m3": round(soil_m3 + rain_cum + canal_m3_day * (i + 1))})
    canal_m3 = round(canal_m3_day * len(et0))
    avail_canal = available + canal_m3
    index_canal = round(avail_canal / demand, 2) if demand > 0 else None
    return {"daily": daily, "canal_limit_m3_day": round(canal_m3_day), "canal_m3": canal_m3,
            "available_canal_m3": avail_canal, "index_canal": index_canal, "status_canal": status_of(index_canal),
            "deficit_canal_m3": max(0, demand - avail_canal), "surplus_canal_m3": max(0, avail_canal - demand),
            "area_ha": round(area, 2), "crops": rows, "demand_m3": demand, "rain_eff_mm": round(rain_eff_mm, 1),
            "soil_mm": round(soil_mm, 1), "rain_m3": rain_m3, "soil_m3": soil_m3, "available_m3": available,
            "index": index, "status": status_of(index), "deficit_m3": max(0, demand - available),
            "surplus_m3": max(0, available - demand)}


def recommend(rows: list[dict], mode: str = "canal") -> list[dict]:
    """Qayta taqsimlash tavsiyasi — "Kanal bilan" rejimida, FAQAT bitta kanal tizimi ichida: yashil tumandan qizil tumanga.
    Qizil tuman kamchiligini (ehtiyoj − mavjud) oladi. Yashil tuman faqat o'z kanal ortig'ini beradi:
    min(mavjud − ehtiyoj, kanal limiti): yog'in va tuproq namligini boshqaga berib bo'lmaydi.
    Katta ortiqcha → katta kamchilik (ochko'z usul). Hajm 7 kunlik balansdan m³/sutkaga o'tkaziladi va yaxlitlanadi: TAXMINIY raqam.
    Boshqa havzadagi tumanlar hech qachon bir guruhga tushmaydi (guruh = bitta kanal tizimi, u esa bitta havzada).
    "Tabiiy ta'minot" rejimida tavsiya yo'q: kanal suvi hisobga olinmagan."""
    if mode != "canal":
        return []
    result = []
    for canal in {r["canal_system"] for r in rows if r["canal_system"]}:
        group = [r for r in rows if r["canal_system"] == canal and r["balance"].get("index_canal") is not None]
        donors = sorted(([min(r["balance"]["surplus_canal_m3"], r["balance"]["canal_m3"]), r] for r in group
                         if r["balance"]["status_canal"] == "green"), key=lambda x: -x[0])
        needs = sorted(([r["balance"]["deficit_canal_m3"], r] for r in group if r["balance"]["status_canal"] == "red"),
                       key=lambda x: -x[0])
        for need in needs:
            for donor in donors:
                volume = min(need[0], donor[0])
                if volume < MIN_TRANSFER_M3:
                    continue
                result.append({"canal_system": canal, "from_id": donor[1]["id"], "from_name": donor[1]["name"],
                               "to_id": need[1]["id"], "to_name": need[1]["name"], "volume_m3": round(volume, -2),
                               "volume_m3_day": max(10, round(volume / FORECAST_DAYS, -1))})
                need[0] -= volume
                donor[0] -= volume
                if need[0] < MIN_TRANSFER_M3:
                    break
    return sorted(result, key=lambda r: -r["volume_m3"])


def assign_canal_limits(db: Session) -> None:
    """DEMO kanal limiti: limiti yo'q tumanlarga = maydon (ga) × 75 m³/ga/sutka × tumanga xos koeffitsient (water_data.CANAL_FACTOR).
    Koeffitsientlar kanal tizimi ichida ataylab turlicha (ba'zi tuman ortiqcha, ba'zisi yetishmaydi)."""
    areas = dict(db.execute(select(Farmer.district_id, func.coalesce(func.sum(Field.area_ha), 0))
                            .join(Field, Field.farmer_id == Farmer.id).group_by(Farmer.district_id)).all())
    for d in db.scalars(select(District).where(District.canal_limit_m3_day.is_(None))):
        factor = CANAL_FACTOR.get(d.name.removesuffix(" tumani"))
        if factor is not None and areas.get(d.id):
            d.canal_limit_m3_day = int(round(areas[d.id] * CANAL_NORM_M3_HA_DAY * factor, -1))


# ---------- Open-Meteo va kesh ----------

def _current_hour(times: list[str]) -> int:
    """Hozirgi soatga eng yaqin (o'tgan) indeks."""
    now = now_tashkent().strftime("%Y-%m-%dT%H:00")
    past = [i for i, t in enumerate(times) if t <= now]
    return past[-1] if past else 0


def _parse(item: dict, history: bool = False) -> dict:
    """Open-Meteo javobi (bitta nuqta) -> qisqa ko'rinish: 14 kunlik qator va hozirgi tuproq namligi."""
    daily, hourly = item["daily"], item["hourly"]
    days = [{"date": d, "et0": daily["et0_fao_evapotranspiration"][i] or 0, "rain": daily["precipitation_sum"][i] or 0,
             "t_min": daily["temperature_2m_min"][i], "t_max": daily["temperature_2m_max"][i]}
            for i, d in enumerate(daily["time"])]
    if history:  # tarixiy: tuproq namligi 15-iyul kuni o'rtachasi (hisob oynasi boshlanishi)
        idx = [i for i, t in enumerate(hourly["time"]) if t.startswith(HISTORY_FROM)]
        avg = lambda key: round(sum(hourly[key][i] for i in idx) / len(idx), 3)  # noqa: E731
        return {"days": days, "today": HISTORY_FROM, "soil": {"m0_7": avg("soil_moisture_0_to_7cm"),
                                                             "m7_28": avg("soil_moisture_7_to_28cm")}}
    h = _current_hour(hourly["time"])
    return {"days": days, "today": None, "soil": {"m0_7": hourly["soil_moisture_0_to_7cm"][h],
                                   "m7_28": hourly["soil_moisture_7_to_28cm"][h]}}


def _fetch(districts: list[District]) -> dict[int, dict]:
    """Bir so'rovda bir nechta tuman uchun ma'lumot oladi (Open-Meteo ko'p koordinatani qo'llaydi)."""
    params = {
        "latitude": ",".join(str(d.lat) for d in districts), "longitude": ",".join(str(d.lon) for d in districts),
        "timezone": "Asia/Tashkent", "past_days": PAST_DAYS, "forecast_days": FORECAST_DAYS,
        "daily": "et0_fao_evapotranspiration,precipitation_sum,temperature_2m_max,temperature_2m_min",
        "hourly": "soil_moisture_0_to_7cm,soil_moisture_7_to_28cm",
    }
    response = httpx.get(API_URL, params=params, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    data = response.json()
    items = data if isinstance(data, list) else [data]
    return {d.id: _parse(item) for d, item in zip(districts, items, strict=True)}


def _fetch_history(districts: list[District]) -> dict[int, dict]:
    """Archive API: 8-21 iyul 2026 (haqiqiy ET0, yog'in, harorat, tuproq namligi) bir so'rovda."""
    params = {
        "latitude": ",".join(str(d.lat) for d in districts), "longitude": ",".join(str(d.lon) for d in districts),
        "timezone": "Asia/Tashkent", "start_date": HISTORY_START, "end_date": HISTORY_END,
        "daily": "et0_fao_evapotranspiration,precipitation_sum,temperature_2m_max,temperature_2m_min",
        "hourly": "soil_moisture_0_to_7cm,soil_moisture_7_to_28cm",
    }
    response = httpx.get(ARCHIVE_URL, params=params, timeout=TIMEOUT_SECONDS * 2)
    response.raise_for_status()
    data = response.json()
    items = data if isinstance(data, list) else [data]
    return {d.id: _parse(item, history=True) for d, item in zip(districts, items, strict=True)}


def load_history(db: Session, districts: list[District]) -> dict[int, dict | None]:
    """Tarixiy ma'lumot: bazada bo'lsa — o'sha (arxiv o'zgarmaydi), yo'q bo'lsa Archive API'dan olib saqlaydi.
    Internet yo'q va saqlangani ham yo'q bo'lsa — None."""
    cached = {c.district_id: c for c in db.scalars(select(WaterHistory).where(WaterHistory.district_id.in_([d.id for d in districts])))}
    todo = [d for d in districts if d.lat is not None and d.id not in cached]
    if todo:
        try:
            now = now_tashkent()
            for start in range(0, len(todo), 50):
                for district_id, payload in _fetch_history(todo[start:start + 50]).items():
                    cached[district_id] = WaterHistory(district_id=district_id, payload_json=json.dumps(payload), fetched_at=now)
                    db.add(cached[district_id])
            db.commit()
        except (httpx.HTTPError, KeyError, ValueError, TypeError, IndexError, ZeroDivisionError) as error:
            db.rollback()
            log.warning("Open-Meteo arxiv xatosi: %r", error)
    out: dict[int, dict | None] = {}
    for d in districts:
        row = cached.get(d.id)
        if row is None:
            out[d.id] = None
            continue
        payload = json.loads(row.payload_json)
        payload.update(updated_at=row.fetched_at.isoformat(timespec="minutes"), stale=False)
        out[d.id] = payload
    return out


def load_climate(db: Session, districts: list[District], period: str = LIVE) -> dict[int, dict | None]:
    """Davr bo'yicha ma'lumot: "july" — tarixiy arxiv, aks holda jonli (quyida)."""
    if period == JULY:
        return load_history(db, districts)
    return load_live(db, districts)


def load_live(db: Session, districts: list[District]) -> dict[int, dict | None]:
    """Tumanlar uchun ma'lumot: kesh 1 soatdan yangi bo'lsa — keshdan, aks holda Open-Meteo'dan.
    Internet yoki Open-Meteo ishlamasa — oxirgi kesh (stale=True); umuman yo'q bo'lsa None.
    Natija: {tuman_id: {days, soil, updated_at, stale}}."""
    now = now_tashkent()
    cached = {c.district_id: c for c in db.scalars(select(WaterCache).where(WaterCache.district_id.in_([d.id for d in districts])))}
    todo = [d for d in districts if d.lat is not None and (d.id not in cached or now - cached[d.id].fetched_at >= CACHE)]
    failed = False
    if todo:
        try:
            for start in range(0, len(todo), 50):
                for district_id, payload in _fetch(todo[start:start + 50]).items():
                    row = cached.get(district_id)
                    if row is None:
                        row = cached[district_id] = WaterCache(district_id=district_id, payload_json="", fetched_at=now)
                        db.add(row)
                    row.payload_json, row.fetched_at = json.dumps(payload), now
            db.commit()
        except (httpx.HTTPError, KeyError, ValueError, TypeError, IndexError) as error:
            db.rollback()
            failed = True
            log.warning("Open-Meteo (suv) xatosi: %r — oxirgi kesh ishlatiladi", error)
    result: dict[int, dict | None] = {}
    for d in districts:
        row = cached.get(d.id)
        if row is None or not row.payload_json:
            result[d.id] = None
            continue
        payload = json.loads(row.payload_json)
        payload.update(updated_at=row.fetched_at.isoformat(timespec="minutes"),
                       stale=failed and d in todo or now - row.fetched_at >= CACHE)
        result[d.id] = payload
    return result


def district_fields(db: Session, district_ids: list[int]) -> dict[int, list[tuple[str, str | None, float]]]:
    """Tumanlar bo'yicha dalalar: (ekin, bosqich, maydon). Fermer ismi va moliya o'qilmaydi."""
    out: dict[int, list] = {i: [] for i in district_ids}
    for did, crop, stage, area in db.execute(
            select(Farmer.district_id, Field.crop, Field.stage, Field.area_ha)
            .join(Farmer, Farmer.id == Field.farmer_id).where(Farmer.district_id.in_(district_ids))):
        out[did].append((crop, stage, area))
    return out


def district_water(climate: dict | None, fields: list, period: str = LIVE, canal_m3_day: float = 0) -> dict | None:
    """Bitta tuman: keyingi 7 kun (bugundan boshlab) bo'yicha balans; ma'lumot yo'q bo'lsa None.
    Tarixiy rejimda "bugun" = 15 iyul, Kc esa iyuldagi ekin bosqichiga qarab olinadi."""
    if climate is None:
        return None
    today = climate.get("today") or now_tashkent().date().isoformat()
    if period == JULY:
        fields = [(crop, JULY_STAGE.get(crop, "gullash"), area) for crop, _stage, area in fields]
    ahead = [d for d in climate["days"] if d["date"] >= today][:FORECAST_DAYS]
    if not ahead:
        return None
    return balance([d["et0"] for d in ahead], [d["rain"] for d in ahead], climate["soil"], fields,
                   [d["date"] for d in ahead], canal_m3_day or 0)


def build_all(db: Session, districts: list[District] | None = None, period: str = LIVE) -> list[dict]:
    """Barcha (yoki berilgan) tumanlar uchun suv holati qatorlari. Ma'lumoti yo'q tuman ham qatorda (balance=None)."""
    districts = districts or list(db.scalars(select(District).order_by(District.id)))
    climate = load_climate(db, districts, period)
    fields = district_fields(db, [d.id for d in districts])
    rows = []
    for d in districts:
        bal = district_water(climate[d.id], fields[d.id], period, d.canal_limit_m3_day or 0)
        rows.append({"id": d.id, "name": d.name, "region": d.region.name, "region_id": d.region_id, "basin": d.basin,
                     "canal_system": d.canal_system, "climate": climate[d.id],
                     "balance": bal or {"index": None, "status": "none", "demand_m3": 0, "available_m3": 0,
                                        "deficit_m3": 0, "surplus_m3": 0, "index_canal": None, "status_canal": "none",
                                        "canal_limit_m3_day": d.canal_limit_m3_day or 0, "canal_m3": 0,
                                        "available_canal_m3": 0, "deficit_canal_m3": 0, "surplus_canal_m3": 0}})
    return rows
