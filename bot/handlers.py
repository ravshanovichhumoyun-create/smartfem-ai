"""Bot buyruqlari va tugmalari. Barcha ma'lumot backend API orqali (api_client)."""
import logging
import uuid
from collections import OrderedDict
from contextlib import asynccontextmanager
from io import BytesIO

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, ErrorEvent, Message, ReplyKeyboardRemove

import texts as t
from api_client import Api, ApiError, NotLinked

log = logging.getLogger("bot")
router = Router()
api = Api()

MAX_VOICE_SECONDS = 120
MAX_PENDING = 500


class Flow(StatesGroup):
    """Menyu tugmasi bosilgandan keyin kutilayotgan xabar."""
    work = State()
    question = State()


# Tasdiqlanishini kutayotgan ish/xarajatlar: kalit -> (telegram_id, saqlash uchun ma'lumot)
pending: OrderedDict[str, tuple[int, dict]] = OrderedDict()


def remember(telegram_id: int, activity: dict) -> str:
    """Ishni yoki xarajatni tasdiqlanguncha eslab turadi (eng eskilari o'chadi)."""
    key = uuid.uuid4().hex[:10]
    pending[key] = (telegram_id, activity)
    while len(pending) > MAX_PENDING:
        pending.popitem(last=False)
    return key


@asynccontextmanager
async def progress(message: Message):
    """Uzoq jarayonda "Tahlil qilinyapti..." ko'rsatadi, tugagach o'chiradi."""
    note = await message.answer(t.ANALYZING)
    try:
        yield
    finally:
        try:
            await note.delete()
        except Exception:  # xabar allaqachon o'chgan bo'lishi mumkin
            pass


# --- /start va raqamni ulash ---

@router.message(Command("start"))
async def start(message: Message, command: CommandObject, state: FSMContext):
    """Salom. Ulangan bo'lsa menyu, aks holda raqam so'raydi. /start login ham shu yerga keladi."""
    await state.clear()
    try:
        await api.session(message.from_user.id)
    except NotLinked:
        await message.answer(t.WELCOME)
        await message.answer(t.ASK_PHONE, reply_markup=t.phone_keyboard())
        return
    if command.args == "login":
        await message.answer("✅ Telegramingiz ulangan. Saytga qayting va kodni so'rang.", reply_markup=t.main_menu())
    else:
        await message.answer(t.WELCOME, reply_markup=t.main_menu())


@router.message(F.contact)
async def contact(message: Message):
    """Fermer o'z kontaktini yubordi: raqam bo'yicha fermerga ulanadi."""
    shared = message.contact
    if shared.user_id != message.from_user.id:
        await message.answer("☝️ Faqat o'zingizning raqamingizni yuboring (tugma orqali).")
        return
    phone = shared.phone_number if shared.phone_number.startswith("+") else f"+{shared.phone_number}"
    try:
        result = await api.link_telegram(phone, message.from_user.id)
    except ApiError as error:
        if error.status == 404:
            await message.answer(t.NOT_REGISTERED, reply_markup=ReplyKeyboardRemove())
            return
        raise
    api._sessions.pop(message.from_user.id, None)
    await message.answer(f"✅ Ulandi, <b>{t.e(result['full_name'])}</b>!\nMenyudan foydalaning 👇",
                         reply_markup=t.main_menu())


# --- menyu tugmalari ---

@router.message(F.text == t.BTN_WORK)
async def work_button(message: Message, state: FSMContext):
    """🎤 Ish yozish."""
    await api.session(message.from_user.id)
    await state.set_state(Flow.work)
    await message.answer(t.TIP_WORK)


@router.message(F.text == t.BTN_DOCTOR)
async def doctor_button(message: Message, state: FSMContext):
    """📸 O'simlik doktori."""
    await api.session(message.from_user.id)
    await state.clear()
    await message.answer(t.TIP_DOCTOR)


@router.message(F.text == t.BTN_ASK)
async def ask_button(message: Message, state: FSMContext):
    """❓ Agronomga savol."""
    await api.session(message.from_user.id)
    await state.set_state(Flow.question)
    await message.answer(t.TIP_ASK)


@router.message(F.text == t.BTN_WATER)
async def water_button(message: Message, state: FSMContext):
    """💧 Ob-havo va sug'orish maslahati."""
    await state.clear()
    await message.answer(t.weather_text(await api.today(message.from_user.id)))
    plan = await api.irrigation(message.from_user.id)
    await message.answer(t.irrigation_text(plan), reply_markup=t.followed_keyboard() if plan.get("days") else None)


DIRECTIVE_REPLY = {"read": "👀 O'qildi deb belgilandi", "in_progress": "▶️ Bajarilmoqda deb belgilandi",
                   "done": "✅ Bajarildi deb belgilandi. Rahmat!"}


@router.callback_query(F.data.startswith("dr:"))
async def directive_button(query: CallbackQuery):
    """Tuman buyrug'i/e'lonidagi tugmalar: dr:<id>:<holat>. Holat backend orqali yangilanadi (yuqori bosqichlar ham)."""
    _, recipient_id, status = query.data.split(":")
    try:
        await api.directive_status(query.from_user.id, int(recipient_id), status)
    except ApiError as error:
        await query.answer(error.message, show_alert=True)
        return
    await query.answer(DIRECTIVE_REPLY.get(status, "Saqlandi"), show_alert=True)


@router.callback_query(F.data == "water_done")
async def water_done(query: CallbackQuery):
    """✅ Tavsiyaga amal qildim: bugungi tejalgan suv saqlanadi (subsidiya uchun hisob)."""
    try:
        result = await api.irrigation_followed(query.from_user.id)
    except ApiError as error:
        await query.answer(error.message, show_alert=True)
        return
    await query.answer(f"✅ Saqlandi. Bugun tejaldi: {result['saved_today_m3']:g} m³", show_alert=True)


@router.message(F.text == t.BTN_DISCOUNT)
async def discount_button(message: Message, state: FSMContext):
    """🎁 Hamkor do'konlar."""
    await state.clear()
    await message.answer(t.partners_text(await api.partners(message.from_user.id)))


@router.message(F.text == t.BTN_EXPENSES)
async def expenses_button(message: Message, state: FSMContext):
    """💰 Shu oydagi xarajatlar."""
    await state.clear()
    finance = await api.finance(message.from_user.id)
    try:
        workers = (await api.workers(message.from_user.id))["summary"]
    except Exception:  # xodimlar ma'lumoti chiqmasa ham xarajatlar ko'rsatilaveradi
        workers = None
    await message.answer(t.expenses_text(finance, workers))


@router.message(F.text == t.BTN_CABINET)
async def cabinet_button(message: Message, state: FSMContext):
    """🌐 Sayt login sahifasi."""
    await state.clear()
    text, markup = t.cabinet_link()
    await message.answer(text, reply_markup=markup, disable_web_page_preview=True)


@router.message(Command("test_morning"))
async def test_morning(message: Message):
    """Demo: ertalabki xabarni hoziroq yuboradi."""
    from morning import morning_message
    await message.answer(await morning_message(api, message.from_user.id, message.from_user.first_name))


# --- ish yozish: ovoz yoki matn -> tasdiqlash kartasi ---

async def show_result(message: Message, result: dict, source: str):
    """Yordamchi javobini turiga qarab ko'rsatadi: ish/xarajat kartasi (Saqlash/Bekor), diagnoz yoki matn."""
    reply = result["reply"]
    card, kind = reply.get("card") or {}, reply["kind"]
    if kind == "activity":
        activity = {"field_name": card.get("field_name"), "type": card["type"], "description": card["description"],
                    "quantity": card.get("quantity"), "unit": card.get("unit"), "cost_uzs": card.get("cost_uzs"),
                    "source": source, "raw_text": card.get("raw_text")}
        key = remember(message.from_user.id, {"kind": "activity", "data": activity, "msg": reply["id"]})
        parsed = {**card, "escalate": card.get("confidence", 1) < 0.75}
        await message.answer(t.activity_card(parsed), reply_markup=t.confirm_keyboard(key))
    elif kind == "expense":
        note = " · ".join(x for x in (card.get("note"), card.get("field_name")) if x) or None
        expense = {"category": card["category"], "amount_uzs": card.get("amount_uzs"), "note": note}
        if not expense["amount_uzs"]:
            await message.answer(t.expense_card(card) + "\n\n✏️ Summani aytib, qaytadan yuboring.")
            return
        key = remember(message.from_user.id, {"kind": "expense", "data": expense, "msg": reply["id"]})
        await message.answer(t.expense_card(card), reply_markup=t.confirm_keyboard(key))
    elif kind == "diagnosis":
        await message.answer(t.diagnosis_text(card))
    elif kind == "answer":
        await message.answer(t.answer_text({"answer": reply.get("text") or "", "escalate": result.get("escalate")}))
    else:  # irrigation va boshqalar: tayyor matn
        await message.answer(f"💧 {t.e(reply.get('text') or '')}")


@router.message(F.voice)
async def voice(message: Message, bot: Bot, state: FSMContext):
    """Ovozli xabar -> ish."""
    await api.session(message.from_user.id)
    if message.voice.duration > MAX_VOICE_SECONDS:
        await message.answer("⏱ Ovozli xabar juda uzun. 2 daqiqadan qisqa yuboring.")
        return
    async with progress(message):
        buffer = BytesIO()
        await bot.download(message.voice, destination=buffer)
        current = await state.get_state()
        result = await api.assistant(message.from_user.id, audio=buffer.getvalue(),
                                     hint="ish_yozish" if current == Flow.work.state else None)
    await state.clear()
    await show_result(message, result, "voice")


@router.message(Flow.work, F.text)
async def work_text(message: Message, state: FSMContext):
    """🎤 bosilgandan keyingi matn -> ish."""
    await state.clear()
    async with progress(message):
        result = await api.assistant(message.from_user.id, text=message.text, hint="ish_yozish")
    await show_result(message, result, "text")


@router.callback_query(F.data.startswith("save:"))
async def save(query: CallbackQuery):
    """✅ Saqlash: ish (va xarajat bo'lsa moliya) bazaga yoziladi."""
    entry = pending.get(query.data.split(":", 1)[1])
    if entry is None or entry[0] != query.from_user.id:
        await query.answer("Bu kartaning muddati o'tgan. Ishni qaytadan yuboring.", show_alert=True)
        return
    key = query.data.split(":", 1)[1]
    item = entry[1]
    try:
        if item["kind"] == "expense":
            await api.save_expense(query.from_user.id, item["data"])
            saved = {}
        else:
            saved = await api.save_activity(query.from_user.id, item["data"])
        await api.mark_card(query.from_user.id, item["msg"], "saved")
    except ApiError as error:
        await query.answer(error.message, show_alert=True)
        return
    pending.pop(key, None)
    note = "✅ <b>Saqlandi.</b> Saytda ko'rinadi."
    if saved.get("cost_uzs"):
        note += "\n💰 Xarajat hisobingizga ham yozildi."
    await query.message.edit_text(f"{query.message.html_text}\n\n{note}")
    await query.answer()


@router.callback_query(F.data.startswith("cancel:"))
async def cancel(query: CallbackQuery):
    """✖️ Bekor: hech narsa saqlanmaydi."""
    entry = pending.pop(query.data.split(":", 1)[1], None)
    if entry:
        await api.mark_card(query.from_user.id, entry[1]["msg"], "cancelled")
    await query.message.edit_text(f"{query.message.html_text}\n\n✖️ <b>Bekor qilindi.</b>")
    await query.answer()


# --- rasm: diagnoz ---

MAX_IMAGE_BYTES = 10 * 1024 * 1024
IMAGE_MIME = {"image/jpeg", "image/png"}


async def diagnose_file(message: Message, bot: Bot, state: FSMContext, file, size: int | None):
    """Rasm faylini yuklab, AI diagnozini ko'rsatadi (diagnoz saqlanadi)."""
    await api.session(message.from_user.id)
    if size and size > MAX_IMAGE_BYTES:
        await message.answer("📦 Rasm juda katta. 10 MB dan kichik rasm yuboring.")
        return
    await state.clear()
    async with progress(message):
        buffer = BytesIO()
        await bot.download(file, destination=buffer)
        result = await api.assistant(message.from_user.id, image=buffer.getvalue())
    await show_result(message, result, "text")


@router.message(F.photo)
async def photo(message: Message, bot: Bot, state: FSMContext):
    """Oddiy rasm -> AI diagnoz."""
    largest = message.photo[-1]
    await diagnose_file(message, bot, state, largest, largest.file_size)


@router.message(F.document.mime_type.in_(IMAGE_MIME))
async def image_document(message: Message, bot: Bot, state: FSMContext):
    """Fayl sifatida yuborilgan rasm (JPG/PNG) -> AI diagnoz."""
    await diagnose_file(message, bot, state, message.document, message.document.file_size)


# --- agronomga savol ---

@router.message(Flow.question, F.text)
async def question(message: Message, state: FSMContext):
    """❓ bosilgandan keyingi matn -> AI javobi."""
    await state.clear()
    async with progress(message):
        result = await api.assistant(message.from_user.id, text=message.text, hint="savol")
    await show_result(message, result, "text")


@router.message()
async def fallback(message: Message):
    """Tushunarsiz xabar: menyuga yo'naltiradi."""
    await api.session(message.from_user.id)
    await message.answer(t.TIP_IDLE, reply_markup=t.main_menu())


# --- xatolar: bot hech qachon jim qolmaydi ---

@router.error()
async def on_error(event: ErrorEvent):
    """Har qanday xatoda foydalanuvchiga o'zbekcha xabar."""
    error = event.exception
    if isinstance(error, NotLinked):
        text = t.NOT_LINKED
    elif isinstance(error, ApiError):
        text = error.message
    else:
        log.exception("Kutilmagan xato", exc_info=error)
        text = t.UNEXPECTED
    update = event.update
    if update.callback_query:
        await update.callback_query.answer(text, show_alert=True)
    elif update.message:
        await update.message.answer(text)
