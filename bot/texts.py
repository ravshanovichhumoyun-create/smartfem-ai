"""Bot matnlari va klaviaturalar. Hammasi o'zbek lotin, qisqa, emoji bilan. Dinamik matn HTML'dan tozalanadi."""
from html import escape

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

import config

BTN_WORK = "🎤 Ish yozish"
BTN_DOCTOR = "📸 O'simlik doktori"
BTN_WATER = "💧 Sug'orish"
BTN_DISCOUNT = "🎁 Chegirmalar"
BTN_EXPENSES = "💰 Xarajatlarim"
BTN_ASK = "❓ Agronomga savol"
BTN_CABINET = "🌐 Kabinet"
MENU_BUTTONS = {BTN_WORK, BTN_DOCTOR, BTN_WATER, BTN_DISCOUNT, BTN_EXPENSES, BTN_ASK, BTN_CABINET}

WELCOME = (
    "🌱 <b>SmartFem AI</b>ga xush kelibsiz!\n\n"
    "🎤 Ovoz yuboring — ishlaringiz o'zi yoziladi\n"
    "📸 Rasm yuboring — AI kasallikni aniqlaydi\n"
    "💧 Ob-havo va sug'orish maslahati — har kuni 07:00 da\n"
    "🎁 Hamkor do'konlardan chegirmalar"
)
ASK_PHONE = "📱 Boshlash uchun pastdagi tugma orqali telefon raqamingizni yuboring."
NOT_LINKED = "🔒 Avval /start bosib, telefon raqamingizni ulashing."
NOT_REGISTERED = ("🤷 Bu raqam bilan fermer topilmadi.\n"
                  "Avval saytda ro'yxatdan o'ting, keyin /start ni qaytadan bosing.")
TIP_WORK = "🎤 Bajargan ishingizni ovozli xabar yoki matn bilan yozing.\nMasalan: «2-dalaga 50 kg o'g'it berdim, 300 ming so'm»."
TIP_DOCTOR = "📸 Kasal o'simlik rasmini yuboring. Barg yoki mevani yaqindan, yorug'da tushiring."
TIP_ASK = "❓ Savolingizni yozing. Masalan: «Pomidor bargi sarg'ayyapti, nima qilay?»"
TIP_IDLE = "Quyidagi menyudan tanlang, ovozli xabar yoki rasm yuboring 👇"
ANALYZING = "⏳ Tahlil qilinyapti..."
UNEXPECTED = "😔 Kutilmagan xato chiqdi. Birozdan keyin qayta urinib ko'ring."


def e(value) -> str:
    """Matnni HTML uchun xavfsiz qiladi."""
    return escape(str(value), quote=False)


def money(amount: int) -> str:
    """1250000 -> "1 250 000 so'm"."""
    return f"{amount:,}".replace(",", " ") + " so'm"


def main_menu() -> ReplyKeyboardMarkup:
    """Asosiy menyu."""
    rows = [[BTN_WORK, BTN_DOCTOR], [BTN_WATER, BTN_DISCOUNT], [BTN_EXPENSES, BTN_ASK], [BTN_CABINET]]
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=t) for t in row] for row in rows],
                               resize_keyboard=True)


def phone_keyboard() -> ReplyKeyboardMarkup:
    """Raqamni ulashish tugmasi."""
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📱 Raqamni ulashish", request_contact=True)]],
                               resize_keyboard=True, one_time_keyboard=True)


def confirm_keyboard(key: str) -> InlineKeyboardMarkup:
    """Ish kartasi tagidagi Saqlash / Bekor."""
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Saqlash", callback_data=f"save:{key}"),
        InlineKeyboardButton(text="✖️ Bekor", callback_data=f"cancel:{key}"),
    ]])


def cabinet_link() -> tuple[str, InlineKeyboardMarkup | None]:
    """Sayt login sahifasiga havola. Telegram faqat https tugmani qabul qiladi, lokalda oddiy matn."""
    url = f"{config.SITE_URL}/login"
    if url.startswith("https://"):
        return "🌐 Shaxsiy kabinetingiz:", InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="Saytga kirish", url=url)]])
    return f"🌐 Shaxsiy kabinet: {e(url)}\nKirish kodi shu botga keladi.", None


def activity_card(parsed: dict) -> str:
    """AI tushungan ish: tasdiqlash kartasi."""
    lines = ["🎤 <b>Shunday tushundim:</b>"]
    lines.append(f"🌱 Dala: {e(parsed['field_name'])}" if parsed.get("field_name") else "🌱 Dala: ko'rsatilmagan")
    lines.append(f"🔧 Ish: {e(parsed['type'])}")
    lines.append(f"📝 {e(parsed['description'])}")
    if parsed.get("quantity") is not None:
        lines.append(f"📦 Miqdor: {parsed['quantity']:g} {e(parsed.get('unit') or '')}".rstrip())
    if parsed.get("cost_uzs"):
        lines.append(f"💰 Xarajat: {money(parsed['cost_uzs'])}")
    lines.append(f"📊 Ishonch: {round(parsed['confidence'] * 100)}%")
    if parsed.get("escalate"):
        lines.append("\n⚠️ Ishonch past. Saqlashdan oldin tekshirib oling.")
    return "\n".join(lines)


def expense_card(card: dict) -> str:
    """AI tushungan xarajat: tasdiqlash kartasi."""
    lines = ["💰 <b>Xarajat:</b>"]
    lines.append(f"💵 Summa: {money(card['amount_uzs'])}" if card.get("amount_uzs") else "💵 Summa: aytilmagan")
    lines.append(f"🏷 Turi: {e(card['category'])}")
    if card.get("field_name"):
        lines.append(f"🌱 Dala: {e(card['field_name'])}")
    if card.get("note"):
        lines.append(f"📝 {e(card['note'])}")
    if card.get("confidence", 1) < 0.75:
        lines.append("\n⚠️ Ishonch past. Saqlashdan oldin tekshirib oling.")
    return "\n".join(lines)


SEVERITY = {"low": "past", "medium": "o'rtacha", "high": "yuqori"}


def diagnosis_text(result: dict) -> str:
    """Rasm diagnozi: kasallik, ishonch, nima qilish kerak, chegirma, tuman ogohlantirishi."""
    lines = ["🔬 <b>Diagnoz</b>",
             f"🌿 Ekin: {e(result['crop'])}",
             f"🦠 Holat: <b>{e(result['disease'])}</b>",
             f"📊 Ishonch: {round(result['confidence'] * 100)}%",
             f"⚡ Daraja: {SEVERITY.get(result['severity'], e(result['severity']))}"]
    if result.get("explanation"):
        lines.append(f"\n💡 {e(result['explanation'])}")
    if result.get("actions"):
        lines.append("\n✅ <b>Nima qilish kerak:</b>")
        lines += [f"{i}. {e(a)}" for i, a in enumerate(result["actions"], 1)]
    if result.get("escalate"):
        lines.append("\n⚠️ Ishonch past: diagnoz tuman agronomiga yuborildi. Javob shu yerga keladi.")
    if result.get("partner_offer"):
        lines.append(f"\n🎁 {e(result['partner_offer']['message'])}")
    if result.get("product_offers"):
        lines.append("\n🛒 <b>Mos mahsulotlar</b> (buyurtma — saytda, «Dori va o'g'it» bo'limida):")
        lines += [f"• {e(o['name'])} — {e(o['shop_name'])}, {o['final_price_uzs']:,} so'm".replace(",", " ")
                  + (f" (-{o['discount_percent']}%)" if o["discount_percent"] else "") for o in result["product_offers"]]
    if result.get("alert"):
        lines.append(f"\n🚨 {e(result['alert']['message'])}")
    return "\n".join(lines)


def weather_text(today: dict) -> str:
    """Ob-havo + sug'orish maslahati + tuman ogohlantirishlari ("💧 Sug'orish" va ertalabki xabar uchun)."""
    lines = [f"📍 {e(today['district_name'])}, {e(today['region_name'])}"]
    w = today.get("weather")
    if w:
        t, tm = w["today"], w["tomorrow"]
        lines.append(f"🌡 Hozir: {w['temperature_c']:.0f}°C, {e(w['condition'].lower())}")
        lines.append(f"📅 Bugun: {t['t_min']:.0f}…{t['t_max']:.0f}°C · Ertaga: {tm['t_min']:.0f}…{tm['t_max']:.0f}°C")
        lines.append(f"🌧 48 soatda yog'in: {w['rain_next_48h_mm']:g} mm")
    else:
        lines.append("🌡 Ob-havo ma'lumoti hozir yo'q.")
    lines.append(f"\n💧 <b>{e(today['advice']['text'])}</b>")
    for alert in today.get("district_alerts", [])[:2]:
        lines.append(f"\n🚨 {e(alert['message'])}")
    return "\n".join(lines)


REASONS = {"rain": "yomg'ir yog'adi", "rain_tomorrow": "ertaga yomg'ir kutilmoqda", "soil_ok": "tuproqda suv yetarli",
           "needed": "tuproq quriydi", "heat": "jazirama, kechqurun sug'oring"}
DAYS = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]


def irrigation_text(plan: dict) -> str:
    """7 kunlik sug'orish jadvali: kun, sug'orish/sug'ormaslik, sabab, taxminiy suv; tejalgan suv."""
    if not plan.get("days"):
        return "💧 Sug'orish jadvali uchun ob-havo ma'lumoti hozir yo'q."
    from datetime import date
    lines = ["💧 <b>7 kunlik sug'orish jadvali</b>"]
    for i, d in enumerate(plan["days"]):
        wd = DAYS[date.fromisoformat(d["date"]).weekday()]
        label = "Bugun" if i == 0 else f"{wd} {d['date'][8:]}"
        mark = "💧 Sug'oring" if d["irrigate"] else "⛔ Sug'ormang"
        water = f" — {d['m3']} m³" if d["irrigate"] else ""
        lines.append(f"{label}: {mark}{water} ({e(REASONS.get(d['reason'], ''))})")
    if plan["fields"]:
        lines.append("\n🌱 <b>Dalalar (hafta):</b>")
        lines += [f"• {e(f['name'])} ({e(f['crop'])}): ~{f['week_m3']} m³" for f in plan["fields"]]
    s = plan["saved"]
    lines.append(f"\n♻️ Shu hafta tejangan suv: <b>{s['week_m3']} m³ ({s['week_pct']}%)</b>")
    lines.append("Tavsiyaga amal qilgan kunlar hisoblanadi.")
    if plan.get("stale"):
        lines.append("⚠️ Internet yo'q: oxirgi saqlangan ma'lumot ko'rsatilmoqda.")
    lines.append("<i>Ma'lumot manbai: Open-Meteo. Keyingi bosqich: Sentinel-2 NDWI.</i>")
    return "\n".join(lines)


def followed_keyboard() -> InlineKeyboardMarkup:
    """Jadval tagidagi "Amal qildim" tugmasi."""
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Tavsiyaga amal qildim", callback_data="water_done")]])


def morning_text(name: str, today: dict) -> str:
    """Har kungi ertalabki xabar."""
    first = name.split()[0] if name else ""
    greeting = f"☀️ Xayrli tong, {e(first)}!" if first else "☀️ Xayrli tong!"
    return f"{greeting}\n\n{weather_text(today)}"


def partners_text(partners: list[dict]) -> str:
    """Hamkor do'konlar ro'yxati (o'z tumanidagilar birinchi)."""
    if not partners:
        return "🎁 Hozircha hududingizda hamkor do'konlar yo'q."
    lines = ["🎁 <b>Hamkor do'konlar chegirmasi</b>"]
    for p in partners[:8]:
        place = "o'z tumaningiz" if p["same_district"] else p["district_name"]
        lines.append(f"\n🏪 <b>{e(p['name'])}</b> — {p['discount_percent']}% ({e(p['category'])})\n"
                     f"   📍 {e(place)} · 📞 {e(p['phone'])}\n   🏷 Promokod: <code>{e(p['promo_code'])}</code>")
    return "\n".join(lines)


def expenses_text(finance: dict, workers: dict | None = None) -> str:
    """Shu oydagi xarajatlar: jami, turlari (ish haqi ham shu yerda) va xodimlar oyligi holati."""
    total = finance["total"]["expense_uzs"]
    if not total:
        lines = ["💰 Shu oyda xarajat yozilmagan.\nIsh yozganda summani ayting, u shu yerda ko'rinadi."]
    else:
        lines = [f"💰 <b>Shu oydagi xarajatlar:</b> {money(total)}"]
        lines += [f"• {e(c['category'])}: {money(c['amount_uzs'])}" for c in finance["expense_by_category"][:6]]
    if workers and workers["count"]:
        lines.append(f"\n👷 <b>Xodimlar ({workers['count']} ta)</b>\n"
                     f"• Oylik fond: {money(workers['payroll_uzs'])}\n"
                     f"• Shu oyda to'langan: {money(workers['paid_uzs'])}\n"
                     f"• To'lanmagan: {money(workers['unpaid_uzs'])}")
    return "\n".join(lines)


def answer_text(result: dict) -> str:
    """Agronom javobi."""
    text = f"👨‍🌾 {e(result['answer'])}"
    if result.get("escalate"):
        text += "\n\n⚠️ Ishonch past: murakkab holatda agronomga murojaat qiling."
    return text
