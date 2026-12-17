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
from app.services.ai_schemas import AgronomistAnswer, AiResult, ParsedActivity, PlantDiagnosis

load_dotenv(Path(__file__).resolve().parents[3] / ".env")
log = logging.getLogger("uvicorn.error")

TIMEOUT_MS = 30_000  # bitta urinish uchun (Gemini 10 soniyadan kamini qabul qilmaydi)
RETRY_DELAYS = (2, 5)  # 2 marta qayta urinish, oraliq soniyalarda
NO_PLANT = "o'simlik topilmadi"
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


class AIError(Exception):
    """AI ishlamadi. Matni foydalanuvchiga ko'rsatiladigan o'zbekcha xabar."""


@lru_cache
def _client() -> genai.Client:
    """Bitta umumiy Gemini klienti. Qayta urinishni o'zimiz boshqaramiz, SDK'niki o'chirilgan."""
    key = os.getenv("GEMINI_API_KEY")
    if not key or not os.getenv("GEMINI_MODEL"):
        log.error("Gemini: .env da GEMINI_API_KEY yoki GEMINI_MODEL yo'q")
        raise AIError("AI xizmati sozlanmagan. Administratorga murojaat qiling.")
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

    quota_fallback: model limiti tugasa (429), so'rov shu modelga qaytadan yuboriladi.
    """
    client = _client()
    config = types.GenerateContentConfig(
        system_instruction=prompt,
        response_mime_type="application/json",
        response_schema=schema,
    )
    message = ""
    for delay in (*RETRY_DELAYS, None):
        try:
            response = client.models.generate_content(
                model=model, contents=contents, config=config)
            return schema.model_validate_json((response.text or "").translate(APOSTROPHES))
        except errors.APIError as error:
            log.warning("Gemini xatosi (%s): %s %s", model, error.code, " ".join((error.message or "").split())[:160])
            if error.code == 429 and quota_fallback and quota_fallback != model:
                log.warning("Gemini: %s limiti tugadi, so'rov %s modeliga o'tkazildi", model, quota_fallback)
                return _generate(prompt, contents, schema, quota_fallback)
            if error.code == 429 and _retry_after(error) > 60:  # kunlik limit: qayta urinish foydasiz
                raise AIError("AI xizmatining bugungi limiti tugadi. Keyinroq qayta urinib ko'ring.") from error
            if error.code == 429:
                message = "AI xizmatiga so'rovlar juda ko'payib ketdi. Bir daqiqadan keyin qayta urinib ko'ring."
            elif error.code == 408 or error.code >= 500:
                message = "AI xizmati hozir band. Birozdan keyin qayta urinib ko'ring."
            else:  # kalit, model yoki so'rov xatosi: qayta urinish foydasiz
                raise AIError("AI so'rovni qabul qilmadi. Administratorga murojaat qiling.") from error
        except httpx2.HTTPError as error:
            log.warning("Gemini bilan aloqa xatosi: %r", error)
            message = "AI xizmatiga ulanib bo'lmadi. Internetni tekshirib, qayta urinib ko'ring."
        except ValidationError as error:
            log.warning("Gemini noto'g'ri JSON qaytardi: %s", error)
            message = "AI javobini tushunib bo'lmadi. Iltimos, qayta urinib ko'ring."
        if delay is not None:
            time.sleep(delay)
    raise AIError(message)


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
