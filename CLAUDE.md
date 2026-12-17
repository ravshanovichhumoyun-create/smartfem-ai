# SmartFem AI — loyiha qoidalari (Claude Code shu faylni har safar o'qiydi)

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
GEMINI_VISION_MODEL=...   # faqat rasm diagnozi uchun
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
- workers(id, farmer_id, full_name, phone, position, monthly_salary_uzs, hired_at, is_active)   -- fermer xodimlari (SHAXSIY)
- salary_payments(id, worker_id, month, amount_uzs, paid_at, finance_id)   -- oylik to'lovlari (SHAXSIY; to'langanda finance ga "ish haqi" ham yoziladi)
- shops(id, district_id, name, email, password_hash, phone)   -- dori/o'g'it do'konlari (SHOP roli)
- products(id, shop_id, name, kind: dori/o'g'it/urug', targets, price_uzs, discount_percent, stock, unit)
- orders(id, code, farmer_id, shop_id, product_id, product_name, quantity, unit_price_uzs, status: new/ready/given, created_at)
- staff_users(id, full_name, email, password_hash, role: DISTRICT/REPUBLIC, district_id NULL)   -- davlat xodimlari
- login_codes(id, phone, code_hash, expires_at, used bool, attempts int)                        -- bir martalik kirish kodlari

## 6. DATA FIREWALL (eng muhim qoida)
- `finance` jadvalini FAQAT fermerning o'zi ko'radi.
- Tuman va Respublika API endpointlari `finance` ma'lumotini HECH QACHON qaytarmaydi (hatto summasini ham).
- Tuman va Respublika endpointlari activities.raw_text, cost_uzs va finance ma'lumotlarini hech qachon qaytarmaydi.
- `workers` (xodimlar) va `salary_payments` (maoshlar) FAQAT fermerning o'ziga ko'rinadi. Tuman va Respublika endpointlari xodimlar sonini, ismini, maoshini va to'lovlarini HECH QACHON qaytarmaydi (hisobotlar va CSV/PDF ga ham kirmaydi). Endpointlar faqat `own_farmer` bilan himoyalanadi.
- DO'KON (SHOP) FERMERNI HECH QACHON KO'RMAYDI: do'kon endpointlari (/api/shop/*) fermer ismi, telefoni, id'si, xo'jaligi yoki dalasini qaytarmaydi. Buyurtmada faqat kod (SF-1042), mahsulot, miqdor va holat ko'rinadi. "Tumanda talab" kartasi faqat umumiy raqam (kamida 2 ta holat, masalan "Qibray: 14 kunda 3 ta fitoftoroz → mis preparatlariga talab"). Do'kon faqat o'z mahsulotlari va buyurtmalarini ko'radi (shop_id bo'yicha filtr backend'da). Diagnozga mos mahsulot taklifini platforma fermerga ko'rsatadi, do'konga fermer haqida xabar bormaydi.
- Tuman faqat o'z tumanidagi fermerlarni ko'radi (district_id bo'yicha filtr backend'da qilinadi, frontend'da emas).

## 7. AI qoidalari (o'yinchoq bo'lmasligi uchun)
- Gemini'ga har doim aniq JSON sxema bilan so'rov yubor (response_mime_type="application/json" + response_schema).
- Har bir AI javobida: natija + `confidence` (0-1) + qisqa izoh. confidence < 0.75 bo'lsa `escalate=true` ("agronomga yuborish tavsiya etiladi").
- Javob tili: o'zbek (lotin).
- Modellar: matn, ovoz va savollar GEMINI_MODEL'da. Rasm diagnozi GEMINI_VISION_MODEL'da, limit tugasa (429) GEMINI_MODEL'ga o'tadi va logga yoziladi.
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
- Asosiy menyu (reply keyboard): 🎤 Ish yozish | 📸 O'simlik doktori | 💧 Sug'orish | 🎁 Chegirmalar | 💰 Xarajatlarim | ❓ Agronomga savol | 🌐 Kabinet
- Ovozli xabar -> AI parse -> tasdiqlash kartasi (✅ Saqlash / ✏️ Bekor) -> saqlansa activities + finance ga yoziladi.
- Rasm -> AI diagnoz -> chiroyli javob (kasallik, ishonch %, nima qilish kerak) -> diagnoses ga yoziladi.
- Har bir uzoq jarayonda "⏳ Tahlil qilinyapti..." xabari chiqsin.
- /start login (saytdan kelgan deep link): raqamni so'raydi, ulaydi, "Endi saytga qayting va kodni so'rang" deydi.
- Saytdan kod so'ralganda backend bot orqali fermerga yuboradi: "🔐 SmartFem AI kirish kodi: 123456 (5 daqiqa). Hech kimga bermang."
- /start da chiroyli xush kelibsiz xabari + bot imkoniyatlari (4 qator) — bot o'zi ham reklama vazifasini bajaradi.

## 8.1. HAQIQIY KIRISH VA RO'YXATDAN O'TISH (soxta emas!)
- Backend: JWT token (python-jose yoki PyJWT), parollar bcrypt (passlib) bilan xeshlanadi. Token ichida: user_id, role, farmer_id yoki district_id.
- Har bir himoyalangan API token'ni tekshiradi. Rol bo'yicha ruxsat BACKEND'da tekshiriladi (fermer faqat o'zini, tuman faqat o'z tumanini).
- FERMER kirishi (Telegram orqali tasdiqlash kodi — haqiqiy ishlaydi, SMS kerak emas):
  1. Saytda telefon raqam kiritadi -> POST /api/auth/request-code
  2. Agar raqam bot'ga ulangan bo'lsa: bot fermerga 6 xonali kod yuboradi (5 daqiqa amal qiladi, 5 ta urinish).
     Ulanmagan bo'lsa: saytda "Avval botimizga kiring" + t.me/agro_platforma_uz_bot?start=login tugmasi chiqadi.
  3. Kodni kiritadi -> POST /api/auth/verify-code -> JWT -> /farmer
  - Ro'yxatdan o'tish: yangi raqam bo'lsa ism, xo'jalik nomi, viloyat/tuman so'raladi -> yangi farmer yaratiladi.
- DAVLAT XODIMI kirishi: email + parol (POST /api/auth/staff-login). seed.py da demo akkauntlar yaratilsin
  (masalan qibray@agro.demo / Demo2026!, respublika@agro.demo / Demo2026!) va README'ga yozilsin.
- "OneID orqali kirish" tugmasi bor, lekin bosilganda modal: "OneID integratsiyasi davlat bilan kelishuvdan keyin ulanadi".
  OneID / gov.uz logotipi, ranglari yoki sahifasini NUSXALAMA — faqat oddiy matnli tugma.
- Chiqish (logout), "Meni eslab qol", token muddati tugasa avtomatik /login ga qaytarish.

## 9. Veb-sayt sahifalari
- / (LANDING — bosh sahifa):
  * HERO: butun ekran, orqada ovozsiz, avtomatik takrorlanadigan VIDEO; 3-4 ta qishloq xo'jaligi videosi har ~8 soniyada
    silliq (crossfade 1s) almashadi. Ustida qorong'i gradient (matn o'qilishi uchun). Videolar frontend/public/videos/ da
    (Pexels/Coverr bepul videolari, siqilgan mp4, har biri <5MB). Video yuklanmasa — rasm (poster) ko'rsatilsin.
    Ustida: 1 qatorli sarlavha, 1 qatorli izoh, 2 tugma: [Kirish] [Telegram botni ochish].
  * "MUAMMO → YECHIM" bloki: 3 ta katta raqamli karta (har birida 1 raqam + 1 qisqa jumla, ortiqcha matn YO'Q):
      "~40%" — hosil zararkunanda va kasallik tufayli yo'qoladi (FAO)
      "9% → 14%" — suv taqchilligi o'sishi kutilmoqda (Qishloq xo'jaligi vaziri, 2025)
      "3.5 mln" — qishloq xo'jaligida band odamlar
    Ostida 3 ta yechim kartasi: 🎤 Ovoz bilan qayd | 📸 AI o'simlik doktori | 📊 Davlat uchun real vaqt monitoring
  * "Qanday ishlaydi" — 3 qadam (ikonka + 3-4 so'z).
  * Telegram bot reklama bloki: bot nomi, QR kod (t.me/agro_platforma_uz_bot), [Botni ochish] tugmasi.
  * FOOTER: logo, qisqa tavsif (1 jumla), havolalar (Bosh sahifa, Kirish, Bot), Yordam xizmati:
    Call-markaz: "+998 (00) 000-00-00 (demo)" — haqiqiy kishining raqami bo'lmasin, "demo" deb belgilansin,
    Telegram: @agro_platforma_uz_bot, Email: support@agro.demo. "© 2026 SmartFem AI — startap prototipi".
    Davlat organi ekanmiz deb yozilmasin.
- /login : 2 ta tab — [Fermer] (telefon + Telegram kodi) | [Davlat xodimi] (email + parol). Pastda "OneID orqali kirish" (8.1 ga qarang).
- /register : yangi fermer ro'yxatdan o'tishi (8.1).
- /farmer : bugungi holat, dalalarim, oxirgi ishlar (bot'dan kelganlar ham), xarajat/daromad grafigi, AI diagnozlar tarixi,
            rasm yuklab diagnoz qilish, "oylik hisobot drafti" -> "Tasdiqlash va yuborish"
- /district : fermerlar jadvali (🟢🟡🔴), kelgan hisobotlar (Tasdiqlash/Qaytarish), kasallik ogohlantirishlari, "yordam kerak" ro'yxati
- /republic : 4 ta asosiy raqam, viloyatlar kartochkalari/jadvali (bosilsa tumanlari ochiladi), ekin balansi grafigi (85%+ bo'lsa ⚠️)
- Har 5 soniyada ma'lumot yangilansin (polling), shunda bot'dan kelgan narsa saytda o'zi paydo bo'ladi.
- Interfeys tili: o'zbek (lotin).

## 9.1. DIZAYN QOIDALARI (qat'iy)
- Brend: "SmartFem AI", logo frontend/public/logo.png (dumaloq varianti: logo-round.png). Ranglar (tailwind.config'da nomlab qo'y):
  forest #14532D (sidebar, footer), primary #1F7A4D (tugmalar), primary-light #DCFCE7 (ikonka foni),
  accent #E8A93B (oltin, faqat eng muhim 1 ta tugma/belgi), bg #FAF7EF (krem fon), surface #FFFFFF (kartalar),
  text, muted, status: yashil #22A06B, sariq #E8A317, qizil #D64545.
  Qorong'i rejim: yashil-qora fon (#08140D), brend yashil saqlanadi.
  Ranglar oz va tinch bo'lsin, ko'zni charchatmasin. Neon, keskin gradient, ko'p rang ishlatma.
- Shrift: "Manrope" yoki "Inter" (o' g' harflarini to'g'ri ko'rsatadi). Sarlavhalar 600-700, matn 400.
- Kartalar: oq fon, rounded-2xl, juda yumshoq soya (shadow-sm), ichida bo'sh joy (p-6). Kartalar orasi keng.
- Animatsiyalar (framer-motion): faqat yumshoq va qisqa — 200-300ms, ease-out.
  Sahifa/kartalar paydo bo'lganda: fade + 8px yuqoriga siljish. Tugma hover: biroz ko'tarilish (translateY -1px) + soya.
  Raqamlar 0 dan sanab chiqadi (count-up, 1s). Sakrash, aylanish, uzoq yoki ko'p animatsiya YO'Q.
  prefers-reduced-motion yoqilgan bo'lsa animatsiyalar o'chsin.
- MATN QOIDASI: har bir blokda 1 sarlavha + ko'pi bilan 1 qisqa jumla. Bir narsani ikki marta tushuntirma.
  Uzun paragraflar, takroriy izohlar, keraksiz "subtitle"lar YO'Q. Ikonkalar (lucide-react) matn o'rnini bosadi.
- Panellarda: chapda yig'iladigan sidebar (mobil'da pastki menyu), yuqorida foydalanuvchi ismi + chiqish.
- Bo'sh holat: chiroyli ikonka + 1 jumla ("Hali ishlar yo'q. Botga ovoz yuboring"). Yuklanish: skeleton.
- MOBILE RESPONSIVE: 360px, 768px, 1440px da tekshirilsin.

## 9.2. FERMERNI USHLAB QOLISH VA DAVLAT QO'LLASHI UCHUN 4 TA FUNKSIYA (muhim!)
1. ⏰ HAR KUNI ERTALABKI XABAR (bot o'zi yozadi):
   - Har kuni 07:00 da (APScheduler) botga ulangan har bir fermerga: bugungi ob-havo + 1 ta amaliy maslahat.
   - Ob-havo: Open-Meteo API (bepul, kalit kerak emas), tumanning koordinatasi bo'yicha (districts jadvaliga lat, lon qo'sh).
   - Demo uchun: /test_morning buyrug'i shu xabarni darhol yuborsin.
2. 💧 SUV TEJASH MASLAHATI:
   - Ob-havo prognozida keyingi 48 soatda yomg'ir (>5 mm) bo'lsa: "Ertaga yomg'ir kutilmoqda, bugun sug'ormang — suv va pul tejaysiz".
   - Kuchli issiq (>35°C) bo'lsa: "Kechqurun yoki erta tongda sug'oring — bug'lanish kamroq".
   - Bu maslahat ertalabki xabarda, fermer panelidagi "Bugungi holat" kartasida va bot'dagi "💧 Sug'orish" tugmasida chiqadi.
3. 💰 HAMKOR DO'KONLARDAN CHEGIRMA:
   - partners(id, name, district_id, category: urug'/o'g'it/dori/texnika, discount_percent, promo_code, phone) jadvali, seed'da 8-10 ta demo do'kon ("demo" belgisi bilan).
   - Bot'da "🎁 Chegirmalar" tugmasi va fermer panelida "Chegirmalar" bo'limi: fermerning tumanidagi do'konlar.
   - AI kasallik aniqlaganda javob oxirida: "Yaqin do'konda shu dorilarga 10% chegirma: [do'kon nomi]".
4. 🏛️ AGROPORTALGA TAYYOR HISOBOT:
   - Fermer panelida oylik hisobot yonida "Agroportal formatida yuklab olish" tugmasi (CSV + chiroyli PDF):
     xo'jalik, tuman, ekin turi, maydon (ga), bajarilgan ishlar, kutilayotgan hosil. MOLIYA MA'LUMOTLARI KIRMAYDI.
   - Tuman panelida: "Tumanning barcha tasdiqlangan hisobotlarini yuklab olish" tugmasi (bitta CSV).
   - Landing'da bitta jumla: "Hisobotni Agroportalga tayyor holda beradi — fermer ikki marta yozmaydi".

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
