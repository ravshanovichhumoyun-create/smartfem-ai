"""Fermer uchun 7 kunlik sug'orish jadvali (dala bo'yicha) va tejalgan suv hisobi.
Har dala uchun kunlik suv "chelagi": tuproq zaxirasi − ekin sarfi (ET0 × Kc) + samarali yog'in + sug'orish."""
from app.services.water import (FORECAST_DAYS, LAYERS_MM, M3_PER_MM_HA, THETA_FC, THETA_WP, effective_rain_mm, kc_for,
                                soil_reserve_mm)

TAW_MM = (THETA_FC - THETA_WP) * sum(LAYERS_MM.values())  # o'simlik ololadigan jami suv, mm
TRIGGER = 0.5  # zaxira TAW ning shu ulushidan tushsa sug'oriladi (FAO-56: p ≈ 0.5)
RAIN_SKIP_MM = 5  # shundan ko'p yomg'ir bo'lsa sug'orilmaydi
HEAT_C = 35


def field_schedule(days: list[dict], soil: dict, crop: str, stage: str | None, area_ha: float) -> list[dict]:
    """Bitta dala uchun kunlar ro'yxati. Sabab kodlari: rain, rain_tomorrow, soil_ok, needed, heat.
    Qoida: yog'in ≥5 mm yoki ertaga ≥5 mm bo'lsa — sug'ormaymiz; zaxira yetarli bo'lsa — sug'ormaymiz;
    aks holda zaxirani to'ldiramiz (TAW − zaxira). Issiq (>35°C) kunda kechqurun sug'orish."""
    kc = kc_for(crop, stage)
    water = soil_reserve_mm(soil.get("m0_7"), soil.get("m7_28"))
    out = []
    for i, d in enumerate(days):
        etc = d["et0"] * kc
        pe = effective_rain_mm(d["rain"])
        tomorrow = days[i + 1]["rain"] if i + 1 < len(days) else 0
        after = water - etc  # bugun sug'orilmasa zaxira
        irrigate_mm, reason = 0.0, "soil_ok"
        if d["rain"] >= RAIN_SKIP_MM:
            reason = "rain"
        elif tomorrow >= RAIN_SKIP_MM and after > 0.2 * TAW_MM:
            reason = "rain_tomorrow"
        elif after < TRIGGER * TAW_MM:
            irrigate_mm = max(0.0, TAW_MM - water)
            reason = "heat" if (d["t_max"] or 0) > HEAT_C else "needed"
        water = max(0.0, min(TAW_MM, water + pe + irrigate_mm - etc))
        out.append({"date": d["date"], "irrigate": irrigate_mm >= 1, "mm": round(irrigate_mm, 1),
                    "m3": round(irrigate_mm * area_ha * M3_PER_MM_HA), "reason": reason if irrigate_mm >= 1 or reason in ("rain", "rain_tomorrow") else "soil_ok",
                    "baseline_m3": round(etc * area_ha * M3_PER_MM_HA, 1)})
    return out


def farmer_schedule(climate: dict, fields: list, today: str) -> dict:
    """Fermerning barcha dalalari: dala jadvallari + kunlik umumiy jadval (qaysi kun sug'orish, sababi).
    baseline_m3: odatiy usul — har kuni ekin sarflagan suvni qaytarish (yog'in va tuproq namligi hisobga olinmaydi)."""
    days = [d for d in climate["days"] if d["date"] >= today][:FORECAST_DAYS]
    per_field = [{"field_id": f.id, "name": f.name, "crop": f.crop, "area_ha": f.area_ha,
                  "days": field_schedule(days, climate["soil"], f.crop, f.stage, f.area_ha)} for f in fields]
    overall = []
    for i, d in enumerate(days):
        cells = [f["days"][i] for f in per_field]
        wet = [c for c in cells if c["irrigate"]]
        reasons = [c["reason"] for c in (wet or cells)]
        overall.append({"date": d["date"], "irrigate": bool(wet), "m3": sum(c["m3"] for c in cells),
                        "baseline_m3": round(sum(c["baseline_m3"] for c in cells), 1),
                        "reason": max(set(reasons), key=reasons.count) if reasons else "soil_ok",
                        "t_max": d["t_max"], "rain": d["rain"]})
    for f in per_field:
        f["week_m3"] = sum(c["m3"] for c in f["days"])
    return {"days": overall, "fields": per_field, "week_m3": sum(f["week_m3"] for f in per_field)}


def saved_for_day(day: dict) -> tuple[float, float, float]:
    """Kun uchun (odatiy, tavsiya, tejalgan) m³. Tejalgan = max(0, odatiy − tavsiya)."""
    return day["baseline_m3"], day["m3"], round(max(0.0, day["baseline_m3"] - day["m3"]), 1)
