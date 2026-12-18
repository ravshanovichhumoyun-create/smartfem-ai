"""Demo: "tavsiyaga amal qildim" kunlari (water_savings), iyul-avgust 2026.
Raqamlar QO'LDA yozilmaydi: Open-Meteo ARXIV ob-havosi (haqiqiy ET0, yog'in, harorat, tuproq namligi) ustida
fermer jadvalidagi ayni formula (services.irrigation.farmer_schedule + saved_for_day) ishlatiladi."""
import json
import random
from datetime import date, timedelta
from types import SimpleNamespace

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DB_PATH
from app.models import Farmer, WaterSaving
from app.services import irrigation
from app.services.water import ARCHIVE_URL, FORECAST_DAYS, TIMEOUT_SECONDS
from app.water_data import JULY_STAGE

START, END = date(2026, 7, 1), date(2026, 8, 31)
KEEP_FARMER_ID = 83
CACHE = DB_PATH.with_name("water_archive_cache.json")  # arxiv o'zgarmaydi: oflayn qayta seed uchun saqlanadi
DAILY = "et0_fao_evapotranspiration,precipitation_sum,temperature_2m_max,temperature_2m_min"


def _fetch(districts: list) -> dict[str, dict]:
    """Tumanlar uchun 1-iyul…(31-avgust + prognoz oynasi) arxivi: kunlar va har kunlik tuproq namligi."""
    end = END + timedelta(days=FORECAST_DAYS)
    params = {"latitude": ",".join(str(d.lat) for d in districts), "longitude": ",".join(str(d.lon) for d in districts),
              "timezone": "Asia/Tashkent", "start_date": START.isoformat(), "end_date": end.isoformat(),
              "daily": DAILY, "hourly": "soil_moisture_0_to_7cm,soil_moisture_7_to_28cm"}
    resp = httpx.get(ARCHIVE_URL, params=params, timeout=TIMEOUT_SECONDS * 3)
    resp.raise_for_status()
    data = resp.json()
    out = {}
    for d, item in zip(districts, data if isinstance(data, list) else [data], strict=True):
        daily, hourly = item["daily"], item["hourly"]
        days = [{"date": t, "et0": daily["et0_fao_evapotranspiration"][i] or 0, "rain": daily["precipitation_sum"][i] or 0,
                 "t_min": daily["temperature_2m_min"][i], "t_max": daily["temperature_2m_max"][i]} for i, t in enumerate(daily["time"])]
        soil = {}
        for key in ("soil_moisture_0_to_7cm", "soil_moisture_7_to_28cm"):
            per_day: dict[str, list] = {}
            for t, v in zip(hourly["time"], hourly[key]):
                if v is not None:
                    per_day.setdefault(t[:10], []).append(v)
            soil[key] = {k: sum(v) / len(v) for k, v in per_day.items()}
        out[str(d.id)] = {"days": days, "soil": soil}
    return out


def _load(db: Session, districts: list) -> dict[str, dict]:
    """Keshdan, yetmasa Open-Meteo arxividan. Internet bo'lmasa va kesh yo'q bo'lsa — bo'sh."""
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    todo = [d for d in districts if str(d.id) not in cache and d.lat is not None]
    if todo:
        try:
            cache.update(_fetch(todo))
            CACHE.write_text(json.dumps(cache))
        except (httpx.HTTPError, KeyError, ValueError, IndexError) as error:
            print(f"Ogohlantirish: arxiv ob-havo olinmadi ({error!r}), suv tejash demo yozuvlari qo'shilmadi.")
    return cache


def add_demo_water_savings(db: Session, farmers: list[Farmer], count: int = 36) -> int:
    """30-40 fermer: iyul-avgustning tasodifiy haftalarida 3-6 kun "amal qildim". #83 — 6 hafta. Qo'shilgan yozuvlar soni."""
    rng = random.Random(2026)
    chosen = rng.sample([f for f in farmers if f.id != KEEP_FARMER_ID and f.fields], count - 1)
    keep = next((f for f in farmers if f.id == KEEP_FARMER_ID and f.fields), None)
    if keep:
        chosen.append(keep)
    climates = _load(db, list({f.district for f in chosen}, ))
    weeks = [START + timedelta(days=7 * i) for i in range((END - START).days // 7 + 1)]  # 9 hafta
    added = 0
    for farmer in chosen:
        clim = climates.get(str(farmer.district_id))
        if not clim:
            continue
        fields = [SimpleNamespace(id=f.id, name=f.name, crop=f.crop, area_ha=f.area_ha, stage=JULY_STAGE.get(f.crop, "gullash"))
                  for f in farmer.fields]
        n_weeks = 6 if farmer.id == KEEP_FARMER_ID else rng.randint(2, 7)
        for week in sorted(rng.sample(weeks, n_weeks)):
            for offset in sorted(rng.sample(range(7), rng.randint(3, 6))):
                day = week + timedelta(days=offset)
                if day > END:
                    continue
                key = day.isoformat()
                if key not in clim["soil"]["soil_moisture_0_to_7cm"]:
                    continue
                # Fermer "amal qildim" bosgan kundagi jadval: shu kundan 7 kunlik oyna + shu kungi tuproq namligi
                climate = {"days": clim["days"], "soil": {"m0_7": clim["soil"]["soil_moisture_0_to_7cm"][key],
                                                           "m7_28": clim["soil"]["soil_moisture_7_to_28cm"][key]}}
                plan = irrigation.farmer_schedule(climate, fields, key)
                if not plan["days"]:
                    continue
                base, planned, saved = irrigation.saved_for_day(plan["days"][0])
                db.add(WaterSaving(farmer_id=farmer.id, day=key, baseline_m3=base, planned_m3=planned, saved_m3=saved))
                added += 1
    return added
