# Agro Platforma — loyiha qoidalari (Claude Code shu faylni har safar o'qiydi)

## 1. Loyiha nima
Fermerlar uchun aqlli yordamchi + davlat (Tuman, Respublika) uchun monitoring paneli.
Fermer Telegram bot orqali OVOZ yoki RASM yuboradi -> AI (Gemini) tushunadi -> ma'lumot bazaga yoziladi ->
veb-saytdagi Fermer, Tuman va Respublika panellarida DARHOL ko'rinadi.
Bu demo emas, REAL ishlaydigan prototip: hech bir tugma "soxta" bo'lmasin, hamma narsa bazadan o'qiladi va bazaga yoziladi.

## 2. Texnologiyalar (o'zgartirma!)
- backend/  : Python 3.11+, FastAPI, SQLAlchemy 2, SQLite (fayl: backend/agro.db), Pydantic, uvicorn
- bot/      : Python, aiogram 3 (polling rejimi, webhook EMAS), httpx
- AI        : Google Gemini, rasmiy `google-genai` Python paketi. Model nomi .env dagi GEMINI_MODEL dan olinadi
- frontend/ : React + Vite (JavaScript), Tailwind CSS, Recharts (grafiklar), react-router-dom
- Bot va sayt BITTA backend va BITTA bazadan foydalanadi. Bot bazaga to'g'ridan-to'g'ri yozmaydi, faqat backend API orqali.

## 3. Papka tuzilmasi
```
agro-platforma/
  CLAUDE.md
  .env                (git'ga QO'SHILMAYDI)
  .env.example
  backend/  app/main.py, app/models.py, app/db.py, app/schemas.py, app/routers/*.py, app/services/gemini.py, app/seed.py
  bot/      main.py, handlers.py, api_client.py
  frontend/ src/pages/*, src/components/*, src/api.js
```

## 4. .env o'zgaruvchilari
```
GEMINI_API_KEY=...
GEMINI_MODEL=...          # AI Studio'dagi joriy Flash modeli nomi
TELEGRAM_BOT_TOKEN=...
BACKEND_URL=http://127.0.0.1:8000
```
Kalitlarni HECH QACHON kodga yozma. Faqat .env dan o'qi.

## 5. Ma'lumotlar bazasi (asosiy jadvallar)
- regions(id, name)                          -- 14 ta hudud (12 viloyat + Qoraqalpog'iston + Toshkent sh.)
- districts(id, region_id, name)
- farmers(id, district_id, full_name, farm_name, phone, telegram_id NULL, producer_type, total_area_ha, status: green/yellow/red)
- fields(id, farmer_id, name, crop, area_ha, stage)            -- dalalar (masalan "2-dala", "pomidor", 3.5 ga)
- activities(id, farmer_id, field_id NULL, type, description, quantity, unit, cost_uzs, source: voice/text/web, raw_text, created_at)
- finance(id, farmer_id, kind: expense/income, category, amount_uzs, note, activity_id NULL, created_at)   -- SHAXSIY MOLIYA
- diagnoses(id, farmer_id, field_id NULL, crop, disease, confidence, severity, actions_json, escalate bool, image_path, created_at)
- reports(id, farmer_id, period, summary_json, status: draft/submitted/approved/returned, created_at)
- alerts(id, district_id, type, message, level, created_at)   -- masalan bir tumanda 3+ bir xil kasallik
- crop_plans(id, farmer_id, season_year, crop, area_ha)        -- ekin balansi uchun

## 6. DATA FIREWALL (eng muhim qoida)
- `finance` jadvalini FAQAT fermerning o'zi ko'radi.
- Tuman va Respublika API endpointlari `finance` ma'lumotini HECH QACHON qaytarmaydi (hatto summasini ham).
- Tuman faqat o'z tumanidagi fermerlarni ko'radi (district_id bo'yicha filtr backend'da qilinadi, frontend'da emas).

## 7. AI qoidalari (o'yinchoq bo'lmasligi uchun)
- Gemini'ga har doim aniq JSON sxema bilan so'rov yubor (response_mime_type="application/json" + response_schema).
- Har bir AI javobida: natija + `confidence` (0-1) + qisqa izoh. confidence < 0.75 bo'lsa `escalate=true` ("agronomga yuborish tavsiya etiladi").
- Javob tili: o'zbek (lotin).
- Xato bo'lsa (timeout, 429, noto'g'ri JSON): 2 marta qayta urin, keyin foydalanuvchiga tushunarli o'zbekcha xabar qaytar. Hech qachon jim qotib qolmasin.
- 3 ta AI funksiya (backend/app/services/gemini.py):
  1. parse_activity(audio_bytes yoki matn) -> {field_name, type, description, quantity, unit, cost_uzs, confidence}
     Ovozni Gemini'ga to'g'ridan-to'g'ri audio (audio/ogg) sifatida yubor; alohida STT kerak emas.
  2. diagnose_plant(image_bytes, crop_hint) -> {crop, disease, severity, confidence, actions[], escalate, explanation}
     Agar rasmda o'simlik bo'lmasa -> disease="o'simlik topilmadi", confidence past.
  3. ask_agronomist(savol, fermer konteksti) -> qisqa amaliy javob (o'zbekcha, 5-6 jumla).

## 8. Telegram bot oqimi
- /start -> salom + "📱 Telefon raqamni yuborish" tugmasi -> raqam bazadagi fermer bilan solishtiriladi -> telegram_id saqlanadi.
  Topilmasa: yangi fermer sifatida qisqa ro'yxatdan o'tkazish (ism, tuman).
- Asosiy menyu (reply keyboard): 🎤 Ish yozish | 📸 O'simlik doktori | 💰 Xarajatlarim | ❓ Agronomga savol | 🌐 Kabinet
- Ovozli xabar -> AI parse -> tasdiqlash kartasi (✅ Saqlash / ✏️ Bekor) -> saqlansa activities + finance ga yoziladi.
- Rasm -> AI diagnoz -> chiroyli javob (kasallik, ishonch %, nima qilish kerak) -> diagnoses ga yoziladi.
- Har bir uzoq jarayonda "⏳ Tahlil qilinyapti..." xabari chiqsin.

## 9. Veb-sayt sahifalari
- /login : rol tanlash (👨‍🌾 Fermer — telefon raqam bilan | 🏢 Tuman — tuman tanlash | 🇺🇿 Respublika)
- /farmer : bugungi holat, dalalarim, oxirgi ishlar (bot'dan kelganlar ham), xarajat/daromad grafigi, AI diagnozlar tarixi,
            rasm yuklab diagnoz qilish, "oylik hisobot drafti" -> "Tasdiqlash va yuborish"
- /district : fermerlar jadvali (🟢🟡🔴), kelgan hisobotlar (Tasdiqlash/Qaytarish), kasallik ogohlantirishlari, "yordam kerak" ro'yxati
- /republic : 4 ta asosiy raqam, viloyatlar kartochkalari/jadvali (bosilsa tumanlari ochiladi), ekin balansi grafigi (85%+ bo'lsa ⚠️)
- Har 5 soniyada ma'lumot yangilansin (polling), shunda bot'dan kelgan narsa saytda o'zi paydo bo'ladi.
- Dizayn: yashil-oq, toza, katta shriftlar. MOBILE RESPONSIVE (360px dan 1440px gacha chiroyli).
- Interfeys tili: o'zbek (lotin).

## 10. Demo ma'lumotlar (backend/app/seed.py)
- 14 hudud, har birida 2-4 tuman (Toshkent viloyatida Qibray albatta bo'lsin)
- 80-120 ta fermer, real o'zbek ismlari, turli ekinlar, dalalar, oxirgi 30 kunlik ishlar va xarajatlar
- Qibray tumanida 2 ta tayyor "fitoftoroz" holati (3-chisi bot orqali kelganda ogohlantirish chiqsin)
- Ekin rejasi: piyoz 92% (ortiqcha), sabzi 60%, pomidor 75% va h.k.
- `python -m app.seed` bazani tozalab qaytadan to'ldiradi.

## 11. Kod yozish qoidalari
- Har bir bosqichdan keyin ishlashini O'ZING tekshir (server ishga tushir, endpointni chaqir) va natijani ayt.
- Kichik, tushunarli fayllar. Har bir funksiyaga qisqa o'zbekcha izoh.
- Xato xabarlari foydalanuvchiga o'zbekcha.
- Yangi kutubxona qo'shsang requirements.txt / package.json ga yoz.
- Ishni tugatgach qisqa xulosa: nima qilindi, qanday tekshirish mumkin.

## 12. Ishga tushirish
```
cd backend && uvicorn app.main:app --reload --port 8000
cd bot && python main.py
cd frontend && npm run dev
```
