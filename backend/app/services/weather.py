"""Ob-havo (Open-Meteo, kalitsiz) va sug'orish maslahati (CLAUDE.md 9.2).
Natija tuman bo'yicha 30 daqiqa keshlanadi: frontend har 5 soniyada so'rasa ham Open-Meteo'ga ortiqcha yuk yo'q."""
import logging
import threading
import time
from datetime import datetime, timedelta

import httpx

log = logging.getLogger("uvicorn.error")

API_URL = "https://api.open-meteo.com/v1/forecast"
CACHE_SECONDS = 30 * 60
TIMEOUT_SECONDS = 10
RAIN_MM = 5  # 48 soatda shundan ko'p yog'in bo'lsa sug'ormaslik tavsiya etiladi
HEAT_C = 35

# WMO ob-havo kodlari (Open-Meteo shu kodlarni qaytaradi)
CONDITIONS = {
    0: "Ochiq osmon", 1: "Asosan ochiq", 2: "Qisman bulutli", 3: "Bulutli", 45: "Tumanli havo", 48: "Tumanli havo",
    51: "Mayda yomg'ir", 53: "Mayda yomg'ir", 55: "Mayda yomg'ir", 56: "Muzli yomg'ir", 57: "Muzli yomg'ir",
    61: "Yengil yomg'ir", 63: "Yomg'ir", 65: "Kuchli yomg'ir", 66: "Muzli yomg'ir", 67: "Muzli yomg'ir",
    71: "Yengil qor", 73: "Qor", 75: "Kuchli qor", 77: "Qor donachalari", 80: "Jala", 81: "Jala",
    82: "Kuchli jala", 85: "Qor yog'adi", 86: "Kuchli qor", 95: "Momaqaldiroq", 96: "Do'l bilan momaqaldiroq",
    99: "Do'l bilan momaqaldiroq",
}

_cache: dict[tuple[float, float], tuple[float, dict]] = {}
_lock = threading.Lock()


def _day(daily: dict, index: int) -> dict:
    """Bir kunlik prognoz."""
    code = daily["weather_code"][index]
    return {
        "date": daily["time"][index],
        "t_max": daily["temperature_2m_max"][index],
        "t_min": daily["temperature_2m_min"][index],
        "precipitation_mm": daily["precipitation_sum"][index] or 0,
        "precipitation_probability": daily["precipitation_probability_max"][index],
        "condition": CONDITIONS.get(code, "Noma'lum"),
    }


def _parse(data: dict) -> dict:
    """Open-Meteo javobini qisqa ko'rinishga keltiradi va keyingi 48 soat yog'inini hisoblaydi."""
    current, hourly, daily = data["current"], data["hourly"], data["daily"]
    now = datetime.fromisoformat(current["time"])
    until = now + timedelta(hours=48)
    rain_48h = sum(mm or 0 for t, mm in zip(hourly["time"], hourly["precipitation"], strict=True)
                   if now < datetime.fromisoformat(t) <= until)
    return {
        "observed_at": current["time"],
        "temperature_c": current["temperature_2m"],
        "humidity": current["relative_humidity_2m"],
        "wind_ms": current["wind_speed_10m"],
        "condition": CONDITIONS.get(current["weather_code"], "Noma'lum"),
        "weather_code": current["weather_code"],  # animatsiya uchun (frontend)
        "is_day": bool(current.get("is_day", 1)),
        "today": _day(daily, 0),
        "tomorrow": _day(daily, 1),
        "days": [_day(daily, i) for i in range(len(daily["time"]))],  # 3 kunlik prognoz (tuman xavfi uchun)
        "rain_next_48h_mm": round(rain_48h, 1),
    }


def get_forecast(lat: float, lon: float) -> dict | None:
    """Joriy ob-havo va 2 kunlik prognoz. Open-Meteo ishlamasa: eski kesh yoki None (xato chiqarmaydi)."""
    key = (round(lat, 2), round(lon, 2))
    with _lock:
        cached = _cache.get(key)
    if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
        return cached[1]
    params = {
        "latitude": lat, "longitude": lon, "timezone": "Asia/Tashkent", "forecast_days": 3,
        "wind_speed_unit": "ms",
        "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m,is_day",
        "hourly": "precipitation",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
                 "precipitation_probability_max",
    }
    try:
        response = httpx.get(API_URL, params=params, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        forecast = _parse(response.json())
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as error:
        log.warning("Open-Meteo xatosi (%s, %s): %r", lat, lon, error)
        return cached[1] if cached else None
    with _lock:
        _cache[key] = (time.monotonic(), forecast)
    return forecast


def irrigation_advice(forecast: dict | None) -> dict:
    """Bitta amaliy sug'orish maslahati: yomg'ir, jazirama, sovuq yoki oddiy kun."""
    if forecast is None:
        return {"kind": "unknown",
                "text": "Ob-havo ma'lumoti hozir yo'q. Sug'orishdan oldin tuproq namligini qo'lda tekshiring."}
    today = forecast["today"]
    if forecast["rain_next_48h_mm"] > RAIN_MM:
        return {"kind": "rain", "text": f"Ertaga yomg'ir kutilmoqda (~{forecast['rain_next_48h_mm']:g} mm), "
                                        "bugun sug'ormang — suv va pul tejaysiz."}
    if today["t_max"] is not None and today["t_max"] > HEAT_C:
        return {"kind": "heat", "text": f"Bugun {today['t_max']:.0f}°C gacha issiq. Kechqurun yoki erta tongda "
                                        "sug'oring — bug'lanish kamroq."}
    if today["t_min"] is not None and today["t_min"] <= 0:
        return {"kind": "frost", "text": f"Kechasi {today['t_min']:.0f}°C gacha sovuq. Ko'chatlarni yoping, "
                                         "sug'orishni kunning iliq paytida qiling."}
    return {"kind": "normal", "text": "Yomg'ir kutilmayapti: sug'orishni odatdagi jadval bo'yicha, "
                                      "erta tongda qiling."}
