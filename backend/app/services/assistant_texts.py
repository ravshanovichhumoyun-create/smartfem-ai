"""Yordamchining serverdagi tayyor matnlari (uz/ru/en): xatolar va sug'orish javobi. AI ishlatilmaydi."""

LANGS = ("uz", "ru", "en")

ERRORS = {
    "busy": {
        "uz": "Hozir band, 1 daqiqadan keyin urinib ko'ring.",
        "ru": "Сейчас занято, попробуйте через 1 минуту.",
        "en": "Busy right now, please try again in 1 minute.",
    },
    "network": {
        "uz": "AI xizmatiga ulanib bo'lmadi. Internetni tekshirib, qayta urinib ko'ring.",
        "ru": "Не удалось связаться с ИИ. Проверьте интернет и повторите.",
        "en": "Could not reach the AI service. Check your connection and try again.",
    },
    "bad_json": {
        "uz": "AI javobini tushunib bo'lmadi. Iltimos, qayta urinib ko'ring.",
        "ru": "Не удалось разобрать ответ ИИ. Попробуйте ещё раз.",
        "en": "Could not understand the AI reply. Please try again.",
    },
    "config": {
        "uz": "AI xizmati sozlanmagan. Administratorga murojaat qiling.",
        "ru": "ИИ не настроен. Обратитесь к администратору.",
        "en": "The AI service is not configured. Contact the administrator.",
    },
    "rejected": {
        "uz": "AI so'rovni qabul qilmadi. Administratorga murojaat qiling.",
        "ru": "ИИ не принял запрос. Обратитесь к администратору.",
        "en": "The AI rejected the request. Contact the administrator.",
    },
}

IRRIGATION = {
    "uz": {
        "no_fields": "Sug'orish jadvali uchun avval profilingizga dala qo'shing.",
        "no_data": "Ob-havo ma'lumoti hozir yo'q. Sug'orishdan oldin tuproq namligini qo'lda tekshiring.",
        "today_yes": "Bugun sug'oring: taxminan {m3} m³ suv.",
        "today_no": "Bugun sug'ormang — {why}.",
        "next": "Keyingi kunlar: {list}.",
        "none_next": "Keyingi 7 kunda sug'orish shart emas.",
        "item": "{date} — {m3} m³",
        "reasons": {"rain": "yomg'ir yog'adi", "rain_tomorrow": "ertaga yomg'ir kutilmoqda",
                    "soil_ok": "tuproqda namlik yetarli", "needed": "tuproq namligi kamaygan",
                    "heat": "issiq (kechqurun yoki erta tongda sug'oring)"},
        "heat_note": " Issiq kun: kechqurun yoki erta tongda sug'oring.",
    },
    "ru": {
        "no_fields": "Для графика полива сначала добавьте поле в профиль.",
        "no_data": "Данных о погоде сейчас нет. Перед поливом проверьте влажность почвы вручную.",
        "today_yes": "Сегодня полейте: примерно {m3} м³ воды.",
        "today_no": "Сегодня не поливайте — {why}.",
        "next": "Ближайшие дни: {list}.",
        "none_next": "В ближайшие 7 дней полив не нужен.",
        "item": "{date} — {m3} м³",
        "reasons": {"rain": "будет дождь", "rain_tomorrow": "завтра ожидается дождь",
                    "soil_ok": "влаги в почве достаточно", "needed": "влажность почвы снизилась",
                    "heat": "жарко (поливайте вечером или рано утром)"},
        "heat_note": " Жаркий день: поливайте вечером или рано утром.",
    },
    "en": {
        "no_fields": "Add a field to your profile first to get an irrigation schedule.",
        "no_data": "No weather data right now. Check soil moisture by hand before watering.",
        "today_yes": "Water today: about {m3} m³.",
        "today_no": "Do not water today — {why}.",
        "next": "Coming days: {list}.",
        "none_next": "No watering needed in the next 7 days.",
        "item": "{date} — {m3} m³",
        "reasons": {"rain": "rain is expected", "rain_tomorrow": "rain is expected tomorrow",
                    "soil_ok": "soil moisture is enough", "needed": "soil moisture is low",
                    "heat": "it is hot (water in the evening or early morning)"},
        "heat_note": " Hot day: water in the evening or early morning.",
    },
}


def error_text(code: str, lang: str) -> str:
    """AI xatosi matni fermer tilida."""
    return ERRORS.get(code, ERRORS["busy"]).get(lang, ERRORS["busy"]["uz"])


def irrigation_text(plan: dict, lang: str) -> str:
    """7 kunlik jadvaldan qisqa javob: bugun sug'orish/sug'ormaslik va keyingi sug'orish kunlari."""
    tx = IRRIGATION.get(lang, IRRIGATION["uz"])
    days = plan.get("days") or []
    if not plan.get("fields"):
        return tx["no_fields"]
    if not days:
        return tx["no_data"]
    first, rest = days[0], days[1:]
    if first["irrigate"]:
        text = tx["today_yes"].format(m3=round(first["m3"]))
        if first["reason"] == "heat":
            text += tx["heat_note"]
    else:
        text = tx["today_no"].format(why=tx["reasons"].get(first["reason"], tx["reasons"]["soil_ok"]))
    wet = [tx["item"].format(date=f"{d['date'][8:10]}.{d['date'][5:7]}", m3=round(d["m3"])) for d in rest if d["irrigate"]]
    return f"{text} " + (tx["next"].format(list="; ".join(wet)) if wet else tx["none_next"])
