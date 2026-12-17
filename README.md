# Agro Platforma

Fermerlar uchun aqlli yordamchi (Telegram bot + AI) va davlat uchun monitoring paneli. Startap prototipi.

## Ishga tushirish

```
cp .env.example .env      # kalitlarni to'ldiring (JWT_SECRET va BOT_API_KEY ni yarating)
cd backend && python -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python -m app.seed                          # bazani tozalab, demo ma'lumot bilan to'ldiradi
venv/bin/uvicorn app.main:app --reload --port 8000   # API hujjati: http://127.0.0.1:8000/docs
```

## Demo akkauntlar (davlat xodimlari)

| Email | Parol | Rol |
|---|---|---|
| qibray@agro.demo | Demo2026! | Tuman (Qibray) |
| zangiota@agro.demo | Demo2026! | Tuman (Zangiota) |
| respublika@agro.demo | Demo2026! | Respublika |

`POST /api/auth/staff-login` → `{"email": "...", "password": "..."}`.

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

## Ma'lumot himoyasi

- Fermerning moliyasi, ish xarajatlari va `raw_text` faqat fermerning o'ziga ko'rinadi.
- Tuman xodimi faqat o'z tumanini ko'radi; tekshiruv backend'da.
- Agroportal hisobotida (CSV/PDF) moliya yo'q.
