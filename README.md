# SmartFem AI

Fermerlar uchun aqlli yordamchi (Telegram bot + AI) va davlat uchun monitoring paneli. Startap prototipi.

## Ishga tushirish

```
cp .env.example .env      # kalitlarni to'ldiring (JWT_SECRET va BOT_API_KEY ni yarating)
cd backend && python -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python -m app.seed                          # bazani tozalab, demo ma'lumot bilan to'ldiradi
venv/bin/uvicorn app.main:app --reload --port 8000   # API hujjati: http://127.0.0.1:8000/docs
```

## Frontend (sayt)

```
cd frontend && npm install
npm run dev        # http://localhost:5173  (backend 8000-portda ishlab turishi kerak)
```

`/api` so'rovlari vite orqali backend'ga yo'naltiriladi (CORS kerak emas). Botdagi "🌐 Kabinet" havolasi `.env` dagi `SITE_URL` (`http://localhost:5173`) ga ulangan.

- `/` landing, `/login` (fermer: Telegram kodi; davlat xodimi: email + parol), `/register`.
- `/farmer` — ob-havo va sug'orish, ishlar, xarajat grafigi va formasi, xodimlar va oylik, diagnoz, chegirmalar, hisobot (CSV/PDF).
- `/district` — tuman paneli ("Suv" bo'limi bilan), `/republic` — respublika paneli (hozircha faqat "Suv": xarita, KPI, tavsiyalar).
- DEMO modullar: fermer bosh sahifasida "Yangi so'rovnoma" va "Subsidiya" bo'limi; tuman "So'rovnoma" va "Subsidiya" (Tasdiqlash/Rad etish → fermerga Telegram xabari); respublika "So'rovnoma". Ma'lumot bazani tozalamasdan: `venv/bin/python -m app.seed_survey_subsidy` (seed ham chaqiradi).
- Hero videolari: `frontend/public/videos/video1..4.mp4` (siqilgan, har biri <5 MB).

## Telegram bot

```
cd bot && python3.12 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python main.py        # backend ishlab turishi kerak (uvicorn, 8000-port)
```

`.env` da `TELEGRAM_BOT_TOKEN`, `BOT_API_KEY` (backend bilan bir xil), `BACKEND_URL` bo'lishi shart; `SITE_URL` — botdagi "🌐 Kabinet" havolasi uchun.

- `/start` — raqamni "Raqamni ulashish" tugmasi bilan ulaydi. `/start login` (saytdan kelgan havola) ham shu oqim.
- 🎤 ovozli yoki matnli xabar → AI tushunadi → "Saqlash / Bekor"; 📸 rasm → diagnoz; 💧 ob-havo va sug'orish; 🎁 chegirmalar; 💰 shu oydagi xarajatlar; ❓ agronomga savol; 🌐 sayt.
- Har kuni 07:00 (Toshkent vaqti) ulangan fermerlarga ertalabki xabar. Sinash: `/test_morning`.
- Sayt kirish kodini backend o'zi botga yuboradi (`TELEGRAM_BOT_TOKEN` orqali), botdan alohida amal talab qilinmaydi.

## Demo akkauntlar

Sayt: http://localhost:5173/login. Hammasida parol bir xil: `Demo2026!`

**Davlat xodimlari** (kirish sahifasida "Davlat xodimi" tabi)

| Email | Rol |
|---|---|
| qibray@agro.demo | Tuman (Qibray) |
| zangiota@agro.demo | Tuman (Zangiota) |
| respublika@agro.demo | Respublika |
| republic@agro.demo | Respublika (suv moduli) |

**Do'konlar** ("Do'kon" tabi, panel: `/shop`)

| Email | Do'kon |
|---|---|
| qibray.dori@agro.demo | Qibray Agro-Dori (demo): dorilar |
| qibray.ogit@agro.demo | Yashil Dala O'g'it va Urug' (demo) |

**Fermerlar** ("Fermer" tabi): parol yo'q, telefon + Telegram kodi bilan kiriladi. Kod faqat botga ulangan fermerga boradi.

| Telefon | Ism | Holat |
|---|---|---|
| +998 90 000 00 83 | Alisher Boboyev (Qibray) | botga ulangan, kira oladi |
| +998 90 000 00 84 | Jamshid Ismoilov (Qibray) | botga ulanmagan |
| +998 90 000 00 85 | Zulfiya Fayziyeva (Qibray) | botga ulanmagan |
| +998 90 000 00 86 | Anvar Ergashev (Qibray) | botga ulanmagan |

Qolgan seed fermerlar ham `+998 90 000 00 NN` raqamlarida. Ulanmagan raqam bilan kirishda sayt "Avval botga kiring" deydi: botda `/start` bosib o'sha raqamni yuboring (raqam bazadagi bilan mos bo'lishi shart).

`POST /api/auth/staff-login` → `{"email": "...", "password": "..."}` (do'kon ham shu yerdan kiradi).

## Fermer kirishi (Telegram kodi)

1. `POST /api/auth/request-code` `{"phone": "+998..."}`:
   - `code_sent` — kod botga yuborildi (5 daqiqa, 5 urinish);
   - `need_bot` — avval botda raqamni yuborish kerak (`bot_url`);
   - `not_registered` — avval `POST /api/auth/register`.
2. `POST /api/auth/verify-code` `{"phone", "code", "remember_me"}` → JWT.

Sinovda `.env` dagi `LOG_LOGIN_CODES=1` bo'lsa, kod server logida ham chiqadi. Ishda `0` qiling.

## Bot uchun

Bot backend'ga `X-Bot-Key: <BOT_API_KEY>` sarlavhasi bilan murojaat qiladi:

- `POST /api/farmers/link-telegram` — fermer o'z kontaktini yuborganda;
- `POST /api/auth/register` (+ `telegram_id`) — botda yangi fermer;
- `POST /api/auth/bot-token` `{"telegram_id"}` — fermer nomidan ishlash uchun token.

## Tuman paneli (`/district`)

Umumiy ko'rinish (ob-havo xavfi bilan), fermerlar (belgilab xabar, kartochka, nofaollar), ogohlantirishlar (tarix, holat, izoh),
agronom navbati, ekinlar va hosil, xarita (Leaflet + OpenStreetMap), hisobotlar (izoh bilan qaytarish, tasdiqlanganlar CSV),
xabarlar tarixi, profil va sozlamalar (til, qorong'i rejim). Hammasi `/api/district/*` orqali, faqat DISTRICT roli.
Eski bazaga yangi ustunlar server yonganda avtomatik qo'shiladi. To'liq demo ma'lumot (nofaollar, agronom navbati, koordinatalar): `cd backend && python -m app.seed` (bazani tozalaydi).

## Ma'lumot himoyasi

- Fermerning moliyasi, ish xarajatlari va `raw_text` faqat fermerning o'ziga ko'rinadi.
- Tuman xodimi faqat o'z tumanini ko'radi; tekshiruv backend'da.
- Agroportal hisobotida (CSV/PDF) moliya yo'q.
- Tuman endpointlari moliya, `cost_uzs`, `raw_text`, xodimlar va maoshlarni qaytarmaydi (fermer kartochkasida ishlar summasiz va matnsiz).


## Suv moduli
- Ma'lumot: Open-Meteo (kalitsiz), tuman koordinatasi bo'yicha; `water_cache` jadvalida 1 soat keshlanadi, internet yo'q bo'lsa oxirgi kesh va "yangilangan vaqti" ko'rsatiladi.
- Hisob (`backend/app/services/water.py`): FAO-56. ETc = ET0 × Kc; tuman ehtiyoji = Σ maydon × ETc (keyingi 7 kun); mavjud suv = samarali yog'in + tuproq namligi zaxirasi; indeks = mavjud / ehtiyoj (<0.6 qizil, 0.6–0.9 sariq, >0.9 yashil).
- Qayta taqsimlash: faqat bitta kanal tizimi (kanal nomlari demo) ichida, yashil → qizil, m³/sutka. Respublika "havza boshqarmasiga yuborish" bossa `water_recommendations` ga saqlanadi (yuborildi → bajarildi).
- Fermer: 7 kunlik sug'orish jadvali; "Tavsiyaga amal qildim" bosilsa tejalgan suv `water_savings` ga yoziladi (subsidiya uchun). Botda ham: 💧 Sug'orish.
- Kirish: `republic@agro.demo` / `Demo2026!` (Respublika), `qibray@agro.demo` (Tuman).
- Sinov: `cd backend && venv/bin/python -m pytest tests -q` (vaqtinchalik bazada; agro.db ga tegmaydi).
