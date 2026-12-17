"""AI endpointlarini haqiqiy Gemini bilan tekshiradi.

Ishga tushirish (backend papkasidan):  venv/bin/python test_ai.py
Rasm testi uchun rasmlarni tests/images/ papkasiga qo'ying (jpg, png, webp, heic).
Fayl nomi "pomidor_..." kabi boshlansa, birinchi so'z ekin nomi sifatida yuboriladi.
"""
import json
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import StaffUser
from app.security import TOKEN_TTL
from app.services.accounts import staff_token

IMAGES_DIR = Path(__file__).parent / "tests" / "images"
IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
CROPS = {"paxta", "bug'doy", "piyoz", "sabzi", "pomidor", "kartoshka", "bodring", "uzum", "olma"}

# Matn va AI qaytarishi kerak bo'lgan qiymatlar
ACTIVITY_CASES = [
    ("2-dalaga 150 kilo ammofos sepdik, 750 ming so'm ketdi",
     {"field_name": "2-dala", "type": "o'g'itlash", "quantity": 150, "unit": "kg", "cost_uzs": 750_000}),
    ("bugun uchinchi dalaga ikki soat suv berdik, nasos uchun 120 ming",
     {"field_name": "3-dala", "type": "sug'orish", "quantity": 2, "unit": "soat", "cost_uzs": 120_000}),
]
QUESTION = "pomidor barglari sarg'ayib qolyapti, nima qilay?"

client = TestClient(app)


def login_headers() -> dict:
    """AI endpointlari kirishni talab qiladi: seed'dagi respublika xodimi nomidan token (fermer kontekstisiz)."""
    with SessionLocal() as db:
        staff = db.scalar(select(StaffUser).where(StaffUser.email == "respublika@agro.demo"))
    if staff is None:
        sys.exit("Avval bazani to'ldiring: python -m app.seed")
    return {"Authorization": f"Bearer {staff_token(staff, TOKEN_TTL).access_token}"}


HEADERS = login_headers()
failures: list[str] = []


def show(title: str, response, seconds: float) -> dict | None:
    """So'rov natijasini chiroyli chiqaradi. Xato bo'lsa None qaytaradi."""
    print(f"\n=== {title}  ({seconds:.1f} s, HTTP {response.status_code})")
    body = response.json()
    print(json.dumps(body, ensure_ascii=False, indent=2))
    if response.status_code != 200:
        failures.append(f"{title}: {body.get('detail')}")
        return None
    return body


def call(title: str, url: str, **kwargs) -> dict | None:
    """Endpointni chaqiradi va vaqtini o'lchaydi."""
    started = time.time()
    response = client.post(url, headers=HEADERS, **kwargs)
    return show(title, response, time.time() - started)


def check(title: str, body: dict, expected: dict) -> None:
    """AI javobini kutilgan qiymatlar bilan solishtiradi."""
    for key, value in expected.items():
        if body.get(key) != value:
            failures.append(f"{title}: {key} = {body.get(key)!r}, kutilgan {value!r}")
    if body["escalate"] != (body["confidence"] < 0.75):
        failures.append(f"{title}: escalate confidence'ga mos emas")


def test_activities() -> None:
    """Matndan dala ishini ajratish."""
    for number, (text, expected) in enumerate(ACTIVITY_CASES, start=1):
        title = f"parse-activity #{number}: {text}"
        body = call(title, "/api/ai/parse-activity", data={"text": text})
        if body:
            check(title, body, expected)


def test_question() -> None:
    """Agronomga savol."""
    body = call(f"ask: {QUESTION}", "/api/ai/ask", json={"question": QUESTION})
    if body and len(body["answer"]) < 50:
        failures.append("ask: javob juda qisqa")


def test_images() -> None:
    """tests/images/ dagi har bir rasm uchun diagnoz."""
    images = sorted(p for p in IMAGES_DIR.iterdir() if p.suffix.lower() in IMAGE_TYPES)
    if not images:
        print(f"\n=== diagnose: {IMAGES_DIR} da rasm yo'q, rasm testi o'tkazib yuborildi")
        return
    for path in images:
        crop = path.stem.split("_")[0].lower()
        data = {"crop_hint": crop} if crop in CROPS else {}
        title = f"diagnose: {path.name}" + (f" (ekin: {crop})" if data else "")
        body = call(title, "/api/ai/diagnose", files={"image": (path.name, path.read_bytes())}, data=data)
        if body:
            check(title, body, {})


if __name__ == "__main__":
    test_activities()
    test_question()
    test_images()
    print("\n" + ("HAMMASI O'TDI" if not failures else "XATOLAR:\n- " + "\n- ".join(failures)))
    sys.exit(1 if failures else 0)
