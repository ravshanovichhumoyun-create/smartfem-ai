"""Gemini bilan ishlash: ishni tushunish, o'simlik diagnozi, agronom maslahati (CLAUDE.md, 7-bo'lim)."""
import logging
import os
import re
import time
from functools import lru_cache
from pathlib import Path
from typing import TypeVar

import httpx2
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.db import now_tashkent
from app.services.ai_schemas import (AgronomistAnswer, AiResult, AssistantTurn, ParsedActivity, PlantDiagnosis,
                                     PlantDiagnosisLocal)

load_dotenv(Path(__file__).resolve().parents[3] / ".env")
log = logging.getLogger("uvicorn.error")

TIMEOUT_MS = 30_000  # bitta urinish uchun (Gemini 10 soniyadan kamini qabul qilmaydi)
RETRY_DELAYS = (2, 5)  # 2 marta qayta urinish, oraliq soniyalarda
NO_PLANT = "o'simlik topilmadi"
BUSY = "Hozir band, 1 daqiqadan keyin urinib ko'ring."
# AI turli tutuq belgisi yozishi mumkin, bazada esa hammasi oddiy ' bilan
APOSTROPHES = str.maketrans(dict.fromkeys("ʻʼ‘’", "'"))

Result = TypeVar("Result", bound=AiResult)
ORDINALS = ["birinchi", "ikkinchi", "uchinchi", "to'rtinchi", "beshinchi",
            "oltinchi", "yettinchi", "sakkizinchi", "to'qqizinchi", "o'ninchi"]

LANGUAGE_RULE = "Barcha matnlarni sodda o'zbek tilida, lotin yozuvida yoz. Kirill va boshqa tillarni ishlatma."

ACTIVITY_PROMPT = f"""Sen fermerning og'zaki yoki yozma gapidan bitta dala ishini ajratib olasan.
{LANGUAGE_RULE}
- Faqat aytilgan narsani yoz. Aytilmagan miqdor, narx yoki dalani o'ylab topma, null qoldir.
- field_name: "ikkinchi dala", "2 dalaga" -> "2-dala". Fermerning dalalari berilgan bo'lsa, aynan o'sha nomni yoz.
  Fermer faqat ekinni aytsa va shu ekin bitta dalada bo'lsa, o'sha dalani tanla. Bir nechta bo'lsa, null.
- quantity va unit: kilo -> kg; tonna -> kg (x1000); sentner -> kg (x100); sotix -> ga (x0.01); kub -> m³.
  Mos birlik bo'lmasa, quantity va unit null, miqdorni description ichida yoz.
- cost_uzs: shu ishga ketgan jami pul, to'liq so'mda ("750 ming" -> 750000, "bir yarim million" -> 1500000).
  Sotuvdan tushgan pul xarajat emas: cost_uzs null bo'lsin va buni explanation'da ayt.
- Gap dala ishi haqida bo'lmasa yoki tushunarsiz bo'lsa: type "boshqa", confidence 0.3 dan past."""

DIAGNOSIS_PROMPT = f"""Sen tajribali fitopatologsan va rasm bo'yicha o'simlik kasalligini aniqlaysan.
{LANGUAGE_RULE}
- Rasmda o'simlik bo'lmasa: is_plant false, crop "noma'lum", disease "{NO_PLANT}", actions bo'sh.
- O'simlik sog'lom bo'lsa: disease "sog'lom", severity "low".
- crop uchun imkon bo'lsa shu nomlardan foydalan: paxta, bug'doy, piyoz, sabzi, pomidor, kartoshka, bodring, uzum, olma.
- disease uchun mos kelsa aynan shu nomlardan foydalan: fitoftoroz, alternarioz, peronosporoz, un shudring, oidium,
  sariq zang, vilt (so'lish), parsha (qo'tir). Aks holda o'zbekchada keng tarqalgan nomini yoz.
- Fermer aytgan ekin nomi faqat yordamchi ma'lumot. Rasm unga zid bo'lsa, rasmga ishon.
- actions: 3-5 ta aniq qadam, eng shoshilinchi birinchi. Dori kerak bo'lsa ta'sir etuvchi moddasini ayt,
  me'yor uchun yorliqdagi ko'rsatmaga yo'naltir.
- Rasm xira bo'lsa yoki belgilar bir nechta kasallikka o'xshasa, confidence'ni halol pasaytir."""

AGRONOMIST_PROMPT = f"""Sen O'zbekiston sharoitini yaxshi biladigan amaliyotchi agronomsan.
{LANGUAGE_RULE}
- answer: 5-6 jumla. Avval eng ehtimoliy sabab, keyin fermer bugun nima qilishi, oxirida nimani kuzatishi kerak.
- Fermer ma'lumotlari berilgan bo'lsa, javobni uning ekinlari va mavsumga mosla.
- Dori me'yorini o'ylab topma, yorliqdagi ko'rsatmaga yo'naltir.
- Savol bir nechta sababga ega bo'lsa yoki ma'lumot yetmasa, confidence'ni halol pasaytir.
- Savol qishloq xo'jaligiga aloqasiz bo'lsa, faqat dehqonchilik bo'yicha yordam berishingni ayt."""


LANG_RULES = {
    "uz": LANGUAGE_RULE,
    "ru": "Тексты для фермера (reply, explanation) пиши простым русским языком.",
    "en": "Write the farmer-facing texts (reply, explanation) in simple English.",
}

ASSISTANT_PROMPT = f"""Sen fermerning yagona AI yordamchisisan. Fermer matn yoki ovozli xabar yuboradi.
Avval niyatni aniqla (intent), keyin shu niyatga kerak maydonlarni to'ldir, qolganlarini null qoldir:
- "ish_yozish": fermer dalada bajargan ishini aytyapti (sug'ordim, o'g'it berdim, dori sepdim, ekdim...).
  To'ldir: activity_type, description, field_name, quantity, unit, cost_uzs.
- "xarajat": fermer faqat pul sarflaganini aytyapti, dala ishi emas (o'g'it sotib oldim, yoqilg'i, texnika ta'miri...).
  To'ldir: amount_uzs, expense_category, description, field_name.
- "savol": fermer qishloq xo'jaligi bo'yicha savol beryapti. reply: 5-6 jumla. Avval eng ehtimoliy sabab,
  keyin bugun nima qilish, oxirida nimani kuzatish. Fermerning tumani, ekinlari va ob-havosini hisobga ol.
  Dori me'yorini o'ylab topma, yorliqdagi ko'rsatmaga yo'naltir.
- "sugorish": fermer sug'orish haqida so'rayapti (bugun sug'orsammi, qachon sug'orish). Boshqa maydon kerak emas.
- "boshqa": salomlashish, qishloq xo'jaligiga aloqasiz yoki tushunarsiz gap. reply: 1-2 jumla, dehqonchilik
  bo'yicha yordam bera olishingni ayt.
Qoidalar:
- Faqat aytilgan narsani yoz. Aytilmagan miqdor, narx yoki dalani o'ylab topma, null qoldir.
- description va activity_type, expense_category HAR DOIM o'zbek tilida (lotin), fermer qaysi tilda gapirmasin.
- reply va explanation fermer tilida yoziladi.
- field_name: "ikkinchi dala", "2 dalaga" -> "2-dala". Fermerning dalalari berilgan bo'lsa, aynan o'sha nomni yoz.
  Fermer faqat ekinni aytsa va shu ekin bitta dalada bo'lsa, o'sha dalani tanla. Bir nechta bo'lsa, null.
- quantity va unit: kilo -> kg; tonna -> kg (x1000); sentner -> kg (x100); sotix -> ga (x0.01); kub -> m³.
- Pul to'liq so'mda: "750 ming" -> 750000, "bir yarim million" -> 1500000. Sotuvdan tushgan pul xarajat emas.
- transcript: fermer aytgan gap so'zma-so'z (ovoz bo'lsa eshitganingni yoz).
- confidence: natijaga halol ishonch. Gap tushunarsiz yoki ma'lumot yetmasa, 0.75 dan past qil."""


class AIError(Exception):
    """AI ishlamadi. Matni foydalanuvchiga ko'rsatiladigan o'zbekcha xabar; code: sababi (busy, config, ...)."""

    def __init__(self, message: str, code: str = "busy"):
        super().__init__(message)
        self.code = code


@lru_cache
def _client() -> genai.Client:
    """Bitta umumiy Gemini klienti. Qayta urinishni o'zimiz boshqaramiz, SDK'niki o'chirilgan."""
    key = os.getenv("GEMINI_API_KEY")
    if not key or not os.getenv("GEMINI_MODEL"):
        log.error("Gemini: .env da GEMINI_API_KEY yoki GEMINI_MODEL yo'q")
        raise AIError("AI xizmati sozlanmagan. Administratorga murojaat qiling.", "config")
    options = types.HttpOptions(timeout=TIMEOUT_MS, retry_options=types.HttpRetryOptions(attempts=1))
    return genai.Client(api_key=key, http_options=options)


def _retry_after(error: errors.APIError) -> float:
    """429 javobidagi "necha soniyadan keyin urining" qiymati (RetryInfo). Topilmasa 0."""
    details = (error.details or {}).get("error", {}).get("details", []) if isinstance(error.details, dict) else []
    for item in details:
        if str(item.get("@type", "")).endswith("RetryInfo"):
            try:
                return float(str(item.get("retryDelay", "0")).rstrip("s"))
            except ValueError:
                return 0
    return 0


def _text_model() -> str:
    """Matn, ovoz va savollar uchun model."""
    return os.environ["GEMINI_MODEL"]


def _vision_model() -> str:
    """Rasm diagnozi uchun model. Berilmagan bo'lsa, oddiy model ishlatiladi."""
    return os.getenv("GEMINI_VISION_MODEL") or _text_model()


def _generate(prompt: str, contents: list, schema: type[Result], model: str,
              quota_fallback: str | None = None) -> Result:
    """So'rov yuboradi va javobni sxema bo'yicha tekshiradi. Xato bo'lsa 2 marta qayta urinadi.

    quota_fallback: model limiti tugasa (429) yoki band bo'lsa (503/504), so'rov shu modelga qaytadan yuboriladi.
    """
    client = _client()
    config = types.GenerateContentConfig(
        system_instruction=prompt,
        response_mime_type="application/json",
        response_schema=schema,
    )
    message, code = "", "busy"
    for delay in (*RETRY_DELAYS, None):
        try:
            response = client.models.generate_content(
                model=model, contents=contents, config=config)
            return schema.model_validate_json((response.text or "").translate(APOSTROPHES))
        except errors.APIError as error:
            log.warning("Gemini xatosi (%s): %s %s", model, error.code, " ".join((error.message or "").split())[:160])
            if error.code in (429, 503, 504) and quota_fallback and quota_fallback != model:
                log.warning("Gemini: %s ishlamadi (%s), so'rov %s modeliga o'tkazildi", model, error.code, quota_fallback)
                return _generate(prompt, contents, schema, quota_fallback)
            if error.code == 429 and _retry_after(error) > 60:  # kunlik limit: qayta urinish foydasiz
                raise AIError(BUSY, "busy") from error
            if error.code == 429 or error.code == 408 or error.code >= 500:
                message, code = BUSY, "busy"
            else:  # kalit, model yoki so'rov xatosi: qayta urinish foydasiz
                raise AIError("AI so'rovni qabul qilmadi. Administratorga murojaat qiling.", "rejected") from error
        except httpx2.HTTPError as error:
            log.warning("Gemini bilan aloqa xatosi: %r", error)
            message, code = "AI xizmatiga ulanib bo'lmadi. Internetni tekshirib, qayta urinib ko'ring.", "network"
        except ValidationError as error:
            log.warning("Gemini noto'g'ri JSON qaytardi: %s", error)
            message, code = "AI javobini tushunib bo'lmadi. Iltimos, qayta urinib ko'ring.", "bad_json"
        if delay is not None:
            time.sleep(delay)
    raise AIError(message, code)


def normalize_field_name(name: str | None) -> str | None:
    """Dala nomini bazadagi ko'rinishga keltiradi: "uchinchi dala", "3 chi dalaga" -> "3-dala"."""
    if not name:
        return None
    text = name.strip().lower()
    for number, word in enumerate(ORDINALS, start=1):
        text = text.replace(word, str(number))
    match = re.fullmatch(r"(\d+)\s*-?\s*(?:chi\s*)?dala(?:si|ga|da|ning)?", text)
    return f"{match.group(1)}-dala" if match else name.strip()


def parse_activity(*, text: str | None = None, audio: bytes | None = None, fields: str = "") -> ParsedActivity:
    """Matn yoki ogg ovozdan dala ishini ajratadi. fields: fermer dalalari ro'yxati (ixtiyoriy)."""
    if (text is None) == (audio is None):
        raise ValueError("text yoki audio dan aynan bittasi kerak")
    contents = [f"Fermerning dalalari: {fields}"] if fields else []
    if audio is not None:
        contents += ["Fermerning ovozli xabari:", types.Part.from_bytes(data=audio, mime_type="audio/ogg")]
    else:
        contents.append(f"Fermerning xabari: {text}")
    result = _generate(ACTIVITY_PROMPT, contents, ParsedActivity, _text_model())
    result.field_name = normalize_field_name(result.field_name)
    if text is not None:
        result.raw_text = text
    return result


def diagnose_plant(image: bytes, mime_type: str, crop_hint: str | None = None) -> PlantDiagnosis:
    """Rasm bo'yicha kasallikni aniqlaydi (vision model, limiti tugasa oddiy model). O'simlik bo'lmasa, ishonch past."""
    contents = [types.Part.from_bytes(data=image, mime_type=mime_type)]
    contents.append(f"Fermer aytgan ekin: {crop_hint}" if crop_hint else "Ekin nomi aytilmagan.")
    result = _generate(DIAGNOSIS_PROMPT, contents, PlantDiagnosis, _vision_model(), quota_fallback=_text_model())
    if not result.is_plant:
        result.disease, result.actions, result.severity = NO_PLANT, [], "low"
        result.confidence = min(result.confidence, 0.1)
    return result


def ask_agronomist(question: str, context: str = "") -> AgronomistAnswer:
    """Fermer savoliga qisqa amaliy javob beradi. context: fermer haqida ma'lumot (moliyasiz)."""
    contents = [f"Bugungi sana: {now_tashkent():%Y-%m-%d}"]
    if context:
        contents.append(f"Fermer haqida:\n{context}")
    contents.append(f"Savol: {question}")
    return _generate(AGRONOMIST_PROMPT, contents, AgronomistAnswer, _text_model())


def _lang(lang: str) -> str:
    """Til kodi: uz, ru yoki en (boshqasi uz deb olinadi)."""
    return lang if lang in LANG_RULES else "uz"


def assistant_turn(*, text: str | None = None, audio: bytes | None = None, audio_mime: str = "audio/ogg",
                   lang: str = "uz",
                   context: str = "", fields: str = "", hint: str | None = None) -> AssistantTurn:
    """Matn yoki ovozdan niyatni aniqlab, kerakli maydonlarni BITTA so'rovda ajratadi (limitni tejash uchun).
    hint: ilova qaysi bo'limdan yuborayotgani (masalan bot "Agronomga savol" tugmasi) — niyatni shunga yo'naltiradi."""
    if (text is None) == (audio is None):
        raise ValueError("text yoki audio dan aynan bittasi kerak")
    lang = _lang(lang)
    contents = [f"Bugungi sana: {now_tashkent():%Y-%m-%d}", f"Fermer tili: {lang}"]
    if context:
        contents.append(f"Fermer haqida:\n{context}")
    if fields:
        contents.append(f"Fermerning dalalari: {fields}")
    if hint:
        contents.append(f"Eslatma: fermer bu xabarni «{hint}» bo'limidan yubordi, niyat shunga mos bo'lishi ehtimoli katta.")
    if audio is not None:
        contents += ["Fermerning ovozli xabari:", types.Part.from_bytes(data=audio, mime_type=audio_mime or "audio/ogg")]
    else:
        contents.append(f"Fermerning xabari: {text}")
    result = _generate(f"{ASSISTANT_PROMPT}\n{LANG_RULES[lang]}", contents, AssistantTurn, _text_model(),
                       quota_fallback=_vision_model())
    result.field_name = normalize_field_name(result.field_name)
    if text is not None:
        result.transcript = text
    return result


def diagnose_plant_localized(image: bytes, mime_type: str, crop_hint: str | None = None,
                             lang: str = "uz") -> PlantDiagnosis:
    """diagnose_plant + fermer tiliga tarjima (uz bo'lmasa PlantDiagnosisLocal qaytadi). Bazaga o'zbekcha yoziladi."""
    lang = _lang(lang)
    if lang == "uz":
        return diagnose_plant(image, mime_type, crop_hint)
    contents = [types.Part.from_bytes(data=image, mime_type=mime_type)]
    contents.append(f"Fermer aytgan ekin: {crop_hint}" if crop_hint else "Ekin nomi aytilmagan.")
    prompt = (f"{DIAGNOSIS_PROMPT}\nAsl maydonlar (crop, disease, actions, explanation) o'zbekcha bo'lsin. "
              f"*_local maydonlarga shularning tarjimasini yoz. {LANG_RULES[lang]}")
    result = _generate(prompt, contents, PlantDiagnosisLocal, _vision_model(), quota_fallback=_text_model())
    if not result.is_plant:
        result.disease, result.actions, result.severity = NO_PLANT, [], "low"
        result.confidence = min(result.confidence, 0.1)
        result.actions_local = []
    return result
