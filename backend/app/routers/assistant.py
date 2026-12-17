"""Yagona AI yordamchi: matn, ovoz yoki rasm -> niyat aniqlanadi -> mos javob/karta. Suhbat saqlanadi.
Faqat fermerning o'ziga (token bo'yicha). Bot ham, sayt ham shu endpointdan foydalanadi."""
import json
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import CurrentUser, require_farmer
from app.models import AssistantMessage, Diagnosis, Farmer
from app.routers.ai import MAX_FILE_BYTES, farmer_context, fields_text, image_type, read_file
from app.routers.diagnoses import run_diagnosis
from app.routers.farmer_data import own_field
from app.routers.water import farmer_plan
from app.services import assistant_texts as texts
from app.services import gemini, weather
from app.services.ai_schemas import ESCALATE_BELOW

router = APIRouter(prefix="/api/ai/assistant", tags=["AI yordamchi"])

Lang = Literal["uz", "ru", "en"]
HISTORY_LIMIT = 60
UNCLEAR = {
    "uz": "Buni tushunolmadim. Ishingizni, xarajatingizni yoki savolingizni qaytadan yozing.",
    "ru": "Не понял. Напишите работу, расход или вопрос ещё раз.",
    "en": "I did not catch that. Please write your work, expense or question again.",
}


class MessageOut(BaseModel):
    """Suhbatdagi bitta xabar. card: ish/xarajat/diagnoz kartasi (state: pending/saved/cancelled)."""
    id: int
    role: str
    kind: str
    text: str | None = None
    card: dict | None = None
    has_image: bool = False
    diagnosis_id: int | None = None
    created_at: str


class AssistantOut(BaseModel):
    """Yordamchi javobi: foydalanuvchi xabari (matnga aylangan ovoz bilan) va yordamchi xabari."""
    user_message: MessageOut
    reply: MessageOut
    intent: str
    confidence: float
    escalate: bool


class StateIn(BaseModel):
    """Karta holati: saqlandi yoki bekor qilindi."""
    state: Literal["saved", "cancelled"]


def audio_type(content: bytes) -> str:
    """Ovoz turini fayl boshidan aniqlaydi (Gemini qabul qiladigan turlar)."""
    if content.startswith(b"OggS"):
        return "audio/ogg"
    if content[:4] == b"RIFF" and content[8:12] == b"WAVE":
        return "audio/wav"
    if content.startswith(b"ID3") or content[:2] in (b"\xff\xfb", b"\xff\xf3"):
        return "audio/mp3"
    if content[4:8] == b"ftyp":
        return "audio/mp4"
    if content.startswith(b"\x1aE\xdf\xa3"):
        return "audio/webm"
    raise HTTPException(415, "Ovoz formati mos emas. Qaytadan yozib yuboring.")


def to_out(m: AssistantMessage) -> MessageOut:
    """Bazadagi xabarni javob shakliga o'tkazadi."""
    card = json.loads(m.payload_json) if m.payload_json else None
    return MessageOut(id=m.id, role=m.role, kind=m.kind, text=m.text, card=card, has_image=bool(m.image_path),
                      diagnosis_id=card.get("id") if card and m.kind == "diagnosis" else None,
                      created_at=m.created_at.isoformat())


def save_message(db: Session, farmer: Farmer, role: str, kind: str, source: str, text: str | None = None,
                 card: dict | None = None, image_path: str | None = None) -> AssistantMessage:
    """Suhbat xabarini yozadi."""
    message = AssistantMessage(farmer_id=farmer.id, role=role, kind=kind, text=text, source=source,
                               payload_json=json.dumps(card, ensure_ascii=False, default=str) if card else None,
                               image_path=image_path)
    db.add(message)
    db.flush()
    return message


def weather_line(farmer: Farmer) -> str:
    """Savolga javob uchun qisqa ob-havo ma'lumoti (bo'lmasa bo'sh)."""
    district = farmer.district
    forecast = weather.get_forecast(district.lat, district.lon) if district.lat is not None else None
    if not forecast:
        return ""
    today = forecast["today"]
    return (f"Ob-havo: hozir {forecast['temperature_c']:g}°C, bugun {today['t_min']:g}..{today['t_max']:g}°C, "
            f"keyingi 48 soatda yog'in {forecast['rain_next_48h_mm']:g} mm")


def activity_card(turn, farmer: Farmer) -> dict:
    """ish_yozish kartasi: /api/activities ga yuboriladigan maydonlar."""
    field = own_field(farmer, name=turn.field_name)
    return {"state": "pending", "type": turn.activity_type, "description": turn.description or turn.transcript or "",
            "field_id": field.id if field else None, "field_name": field.name if field else turn.field_name,
            "quantity": turn.quantity, "unit": turn.unit if turn.quantity is not None else None,
            "cost_uzs": turn.cost_uzs, "raw_text": turn.transcript, "explanation": turn.explanation,
            "confidence": round(turn.confidence, 2)}


def expense_card(turn, farmer: Farmer) -> dict:
    """xarajat kartasi: /api/farmers/me/expenses ga yuboriladigan maydonlar."""
    field = own_field(farmer, name=turn.field_name)
    return {"state": "pending", "amount_uzs": turn.amount_uzs or turn.cost_uzs,
            "category": turn.expense_category or "boshqa", "note": turn.description or "",
            "field_id": field.id if field else None, "field_name": field.name if field else turn.field_name,
            "explanation": turn.explanation, "confidence": round(turn.confidence, 2)}


def diagnosis_reply(db: Session, farmer: Farmer, content: bytes, field_id: int | None, crop_hint: str | None,
                    lang: str, source: str) -> tuple[AssistantMessage, float, bool]:
    """Rasm -> diagnoz (saqlanadi, ishonch past bo'lsa agronom navbatiga tushadi) -> karta."""
    result = run_diagnosis(db, farmer, content, own_field(farmer, field_id), crop_hint, lang)
    card = json.loads(result.model_dump_json())
    card["state"] = "saved"
    card["queued"] = result.escalate
    path = db.get(Diagnosis, result.id).image_path
    message = save_message(db, farmer, "assistant", "diagnosis", source, card=card)
    message.image_path = path
    return message, result.confidence, result.escalate


@router.post("", response_model=AssistantOut)
def assistant(
    text: Annotated[str | None, Form(max_length=2000)] = None,
    audio: Annotated[UploadFile | None, File()] = None,
    image: Annotated[UploadFile | None, File()] = None,
    lang: Annotated[Lang, Form()] = "uz",
    hint: Annotated[Literal["ish_yozish", "savol"] | None, Form()] = None,
    field_id: Annotated[int | None, Form()] = None,
    user: CurrentUser = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    """Matn YOKI ovoz YOKI rasm qabul qiladi. Rasm -> diagnoz; matn/ovoz -> Gemini niyatni aniqlaydi
    (ish_yozish | xarajat | savol | sugorish | boshqa). Ish va xarajat kartasi fermer tasdiqlagandan keyin saqlanadi."""
    text = (text or "").strip() or None
    if sum(x is not None for x in (audio, image)) + (1 if text and image is None else 0) != 1:
        raise HTTPException(400, "Matn, ovoz yoki rasmdan bittasini yuboring.")
    farmer, source = user.farmer, ("bot" if user.via_bot else "web")
    try:
        if image is not None:
            content = read_file(image)
            image_type(content)
            user_msg = save_message(db, farmer, "user", "image", source, text)
            reply, confidence, escalate = diagnosis_reply(db, farmer, content, field_id, text, lang, source)
            user_msg.image_path = reply.image_path
            intent = "diagnoz"
        else:
            audio_bytes, mime = None, None
            if audio is not None:
                audio_bytes = read_file(audio)
                mime = audio_type(audio_bytes)
            context = "\n".join(x for x in (farmer_context(db, farmer), weather_line(farmer)) if x)
            turn = gemini.assistant_turn(text=text, audio=audio_bytes, audio_mime=mime, lang=lang, context=context,
                                         fields=fields_text(farmer), hint=hint)
            confidence, escalate, intent = turn.confidence, turn.escalate, turn.intent
            user_msg = save_message(db, farmer, "user", "voice" if audio else "text", source, turn.transcript or text)
            reply = build_reply(db, farmer, turn, lang, source)
    except gemini.AIError as error:
        db.rollback()
        raise HTTPException(503, texts.error_text(error.code, lang)) from error
    db.commit()
    return AssistantOut(user_message=to_out(user_msg), reply=to_out(reply), intent=intent,
                        confidence=round(confidence, 2), escalate=escalate)


def build_reply(db: Session, farmer: Farmer, turn, lang: str, source: str) -> AssistantMessage:
    """Niyatga qarab yordamchi xabarini yasaydi."""
    intent = turn.intent
    if intent == "ish_yozish" and turn.activity_type:
        return save_message(db, farmer, "assistant", "activity", source, card=activity_card(turn, farmer))
    if intent == "xarajat":
        return save_message(db, farmer, "assistant", "expense", source, card=expense_card(turn, farmer))
    if intent == "sugorish":
        plan = farmer_plan(db, farmer)
        card = {"days": [{k: d[k] for k in ("date", "irrigate", "m3", "reason")} for d in plan.get("days", [])]}
        return save_message(db, farmer, "assistant", "irrigation", source, texts.irrigation_text(plan, lang), card)
    if intent == "savol" and turn.reply:
        card = {"escalate": turn.escalate, "confidence": round(turn.confidence, 2)}
        return save_message(db, farmer, "assistant", "answer", source, turn.reply, card)
    return save_message(db, farmer, "assistant", "answer", source, turn.reply or UNCLEAR.get(lang, UNCLEAR["uz"]))


@router.get("/messages", response_model=list[MessageOut])
def history(limit: Annotated[int, Query(ge=1, le=200)] = HISTORY_LIMIT,
            user: CurrentUser = Depends(require_farmer), db: Session = Depends(get_db)):
    """Suhbat tarixi (eskisidan yangisiga). Faqat fermerning o'zi."""
    rows = db.scalars(select(AssistantMessage).where(AssistantMessage.farmer_id == user.farmer.id)
                      .order_by(AssistantMessage.id.desc()).limit(limit)).all()
    return [to_out(m) for m in reversed(rows)]


@router.patch("/messages/{message_id}", response_model=MessageOut)
def set_state(message_id: int, body: StateIn, user: CurrentUser = Depends(require_farmer),
              db: Session = Depends(get_db)):
    """Karta holatini yangilaydi (saqlandi / bekor qilindi), shunda qayta ochilganda tugmalar chiqmaydi."""
    message = db.get(AssistantMessage, message_id)
    if message is None or message.farmer_id != user.farmer.id or not message.payload_json:
        raise HTTPException(404, "Xabar topilmadi.")
    card = json.loads(message.payload_json)
    card["state"] = body.state
    message.payload_json = json.dumps(card, ensure_ascii=False)
    db.commit()
    return to_out(message)


@router.get("/messages/{message_id}/image")
def message_image(message_id: int, user: CurrentUser = Depends(require_farmer), db: Session = Depends(get_db)):
    """Suhbatdagi rasm (faqat egasi)."""
    from fastapi.responses import FileResponse

    from app.routers.diagnoses import UPLOAD_DIR
    message = db.get(AssistantMessage, message_id)
    if message is None or message.farmer_id != user.farmer.id or not message.image_path:
        raise HTTPException(404, "Rasm topilmadi.")
    path = UPLOAD_DIR.parents[1] / message.image_path
    if not path.is_file():
        raise HTTPException(404, "Rasm topilmadi.")
    return FileResponse(path)


@router.delete("/messages", status_code=204)
def clear_history(user: CurrentUser = Depends(require_farmer), db: Session = Depends(get_db)):
    """Suhbat tarixini tozalaydi (diagnozlar va saqlangan ishlar o'chmaydi)."""
    for m in db.scalars(select(AssistantMessage).where(AssistantMessage.farmer_id == user.farmer.id)):
        db.delete(m)
    db.commit()
