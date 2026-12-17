"""AI endpointlari. Bular faqat tahlil qiladi, bazaga yozmaydi. Finance ma'lumoti AI'ga yuborilmaydi.
Kirish shart: AI limiti cheklangan, begonalar uni sarflab qo'ymasin."""
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import CurrentUser, can_view_farmer, current_user
from app.models import Activity, Diagnosis, Farmer
from app.services import gemini
from app.services.ai_schemas import AgronomistAnswer, ParsedActivity, PlantDiagnosis

router = APIRouter(prefix="/api/ai", tags=["AI"])

MAX_FILE_BYTES = 10 * 1024 * 1024
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class AskIn(BaseModel):
    """Agronomga savol. farmer_id berilsa, javob fermerning ekinlariga moslanadi."""
    question: Text
    farmer_id: int | None = None


def read_file(file: UploadFile) -> bytes:
    """Yuklangan faylni o'qiydi: bo'sh yoki 10 MB dan katta bo'lsa rad etadi."""
    content = file.file.read(MAX_FILE_BYTES + 1)
    if not content:
        raise HTTPException(400, "Fayl bo'sh. Qaytadan yuboring.")
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, "Fayl juda katta. 10 MB dan kichik fayl yuboring.")
    return content


def image_type(content: bytes) -> str:
    """Rasm turini fayl boshidagi baytlardan aniqlaydi (yuborilgan nomga ishonmaymiz)."""
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    if content[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1"):
        return "image/heic"
    raise HTTPException(415, "Bu rasm emas yoki formati mos emas. JPG, PNG, WEBP yoki HEIC yuboring.")


def get_farmer(db: Session, user: CurrentUser, farmer_id: int | None) -> Farmer | None:
    """Kontekst uchun fermer. Fermer o'zi kirgan bo'lsa, farmer_id bermasa ham o'zi olinadi.
    Boshqa fermer ma'lumotini faqat ruxsati borlar (tuman/respublika) ishlata oladi."""
    if farmer_id is None:
        return user.farmer
    farmer = db.get(Farmer, farmer_id)
    if farmer is None or not can_view_farmer(user, farmer):
        raise HTTPException(404, "Bunday fermer topilmadi")
    return farmer


def fields_text(farmer: Farmer) -> str:
    """Fermer dalalari bitta qatorda: "1-dala (pomidor, 3.5 ga, gullash)"."""
    return "; ".join(f"{f.name} ({f.crop}, {f.area_ha:g} ga, {f.stage or 'bosqichi noaniq'})" for f in farmer.fields)


def farmer_context(db: Session, farmer: Farmer) -> str:
    """Agronom uchun kontekst: hudud, dalalar, oxirgi ishlar va diagnozlar. Ism, telefon va pul yo'q."""
    works = db.scalars(select(Activity).where(Activity.farmer_id == farmer.id)
                       .order_by(Activity.created_at.desc()).limit(5))
    diagnoses = db.scalars(select(Diagnosis).where(Diagnosis.farmer_id == farmer.id)
                           .order_by(Diagnosis.created_at.desc()).limit(3))
    return "\n".join([
        f"Hudud: {farmer.district.region.name}, {farmer.district.name}",
        f"Dalalar: {fields_text(farmer)}",
        "Oxirgi ishlar: " + "; ".join(f"{w.created_at:%Y-%m-%d} {w.description}" for w in works),
        "Oxirgi diagnozlar: " + "; ".join(f"{d.created_at:%Y-%m-%d} {d.crop}: {d.disease}" for d in diagnoses),
    ])


@router.post("/parse-activity", response_model=ParsedActivity)
def parse_activity(
    text: Annotated[Text | None, Form()] = None,
    audio: Annotated[UploadFile | None, File(description="Telegram ovozli xabari (ogg)")] = None,
    farmer_id: Annotated[int | None, Form()] = None,
    user: CurrentUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Matn yoki ovozdan dala ishini ajratadi. Saqlash fermer tasdiqlagandan keyin, alohida bajariladi."""
    if (text is None) == (audio is None):
        raise HTTPException(400, "Matn yoki ovozli xabardan bittasini yuboring.")
    content = None
    if audio is not None:
        content = read_file(audio)
        if not content.startswith(b"OggS"):
            raise HTTPException(415, "Ovoz formati mos emas. OGG formatidagi ovozli xabar yuboring.")
    farmer = get_farmer(db, user, farmer_id)
    return gemini.parse_activity(text=text, audio=content, fields=fields_text(farmer) if farmer else "")


@router.post("/diagnose", response_model=PlantDiagnosis)
def diagnose(
    image: Annotated[UploadFile, File(description="O'simlik rasmi")],
    crop_hint: Annotated[str | None, Form(max_length=50)] = None,
    _user: CurrentUser = Depends(current_user),
):
    """Rasm bo'yicha o'simlik kasalligini aniqlaydi (saqlamaydi; saqlash: POST /api/farmers/{id}/diagnoses)."""
    content = read_file(image)
    return gemini.diagnose_plant(content, image_type(content), crop_hint)


@router.post("/ask", response_model=AgronomistAnswer)
def ask(body: AskIn, user: CurrentUser = Depends(current_user), db: Session = Depends(get_db)):
    """Agronom savoliga qisqa amaliy javob."""
    farmer = get_farmer(db, user, body.farmer_id)
    return gemini.ask_agronomist(body.question, farmer_context(db, farmer) if farmer else "")
