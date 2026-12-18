"""Backend API bilan aloqa. Bot bazaga tegmaydi: hamma narsa shu yerdagi so'rovlar orqali.
Fermer nomidan ishlash uchun backend'dan qisqa muddatli token olinadi (X-Bot-Key bilan)."""
import logging
import time

import httpx

import config

log = logging.getLogger("bot.api")

TIMEOUT = httpx.Timeout(90.0, connect=10.0)  # AI javobi sekin bo'lishi mumkin
TOKEN_REFRESH_SECONDS = 11 * 3600  # backend tokeni 12 soat yashaydi


class ApiError(Exception):
    """Backend xatosi. Matni foydalanuvchiga ko'rsatishga tayyor (o'zbekcha)."""

    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.message = message
        self.status = status


class NotLinked(ApiError):
    """Bu Telegram akkaunt hech bir fermerga ulanmagan."""


class Api:
    """Backend mijozi: har bir Telegram foydalanuvchi uchun tokenni o'zi yangilab turadi."""

    def __init__(self) -> None:
        self.http = httpx.AsyncClient(base_url=config.BACKEND_URL, timeout=TIMEOUT)
        self._sessions: dict[int, tuple[str, int, float]] = {}  # telegram_id -> (token, farmer_id, olingan vaqt)

    async def close(self) -> None:
        """Ulanishlarni yopadi."""
        await self.http.aclose()

    async def _send(self, method: str, path: str, headers: dict, **kwargs) -> dict | list:
        """So'rov yuboradi va xatoni ApiError ga aylantiradi."""
        try:
            response = await self.http.request(method, path, headers=headers, **kwargs)
        except httpx.TimeoutException:
            raise ApiError("⏳ Server javob berishga ulgurmadi. Birozdan keyin qayta urinib ko'ring.") from None
        except httpx.HTTPError as error:
            log.warning("Backend'ga ulanib bo'lmadi: %s", type(error).__name__)
            raise ApiError("🔌 Serverga ulanib bo'lmadi. Birozdan keyin qayta urinib ko'ring.") from None
        if response.is_success:
            return response.json()
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = None
        message = detail if isinstance(detail, str) else "Kutilmagan xato. Birozdan keyin qayta urinib ko'ring."
        raise ApiError(message, response.status_code)

    async def _bot(self, method: str, path: str, **kwargs) -> dict | list:
        """Bot kaliti bilan so'rov (fermer tokenisiz)."""
        return await self._send(method, path, {"X-Bot-Key": config.BOT_API_KEY}, **kwargs)

    async def session(self, telegram_id: int, refresh: bool = False) -> tuple[str, int]:
        """(token, farmer_id). Ulanmagan bo'lsa NotLinked."""
        cached = self._sessions.get(telegram_id)
        if cached and not refresh and time.monotonic() - cached[2] < TOKEN_REFRESH_SECONDS:
            return cached[0], cached[1]
        try:
            data = await self._bot("POST", "/api/auth/bot-token", json={"telegram_id": telegram_id})
        except ApiError as error:
            if error.status == 404:
                self._sessions.pop(telegram_id, None)
                raise NotLinked(error.message, 404) from None
            raise
        self._sessions[telegram_id] = (data["access_token"], data["farmer_id"], time.monotonic())
        return data["access_token"], data["farmer_id"]

    async def _farmer(self, telegram_id: int, method: str, path: str, **kwargs) -> dict | list:
        """Fermer nomidan so'rov. {fid} o'rniga fermer id qo'yiladi. Token eskirgan bo'lsa, bir marta yangilaydi."""
        for attempt in (0, 1):
            token, farmer_id = await self.session(telegram_id, refresh=attempt == 1)
            try:
                return await self._send(method, path.format(fid=farmer_id),
                                        {"Authorization": f"Bearer {token}"}, **kwargs)
            except ApiError as error:
                if error.status != 401 or attempt == 1:
                    raise
        raise AssertionError("yetib bo'lmaydi")

    # --- bot uchun endpointlar ---

    async def link_telegram(self, phone: str, telegram_id: int) -> dict:
        """Fermer yuborgan raqamni bazadagi fermerga ulaydi."""
        return await self._bot("POST", "/api/farmers/link-telegram",
                               json={"phone": phone, "telegram_id": telegram_id})

    async def linked_farmers(self) -> list[dict]:
        """Telegramga ulangan barcha fermerlar (ertalabki xabar uchun)."""
        return await self._bot("GET", "/api/bot/farmers")

    # --- fermer nomidan ---

    async def today(self, telegram_id: int) -> dict:
        """Ob-havo, sug'orish maslahati, tuman ogohlantirishlari."""
        return await self._farmer(telegram_id, "GET", "/api/farmers/{fid}/today")

    async def irrigation(self, telegram_id: int) -> dict:
        """7 kunlik sug'orish jadvali va tejalgan suv."""
        return await self._farmer(telegram_id, "GET", "/api/farmers/{fid}/irrigation")

    async def directive_status(self, telegram_id: int, recipient_id: int, status: str) -> dict:
        """Tuman yuborgan buyruq/e'lon holatini o'zgartiradi (bot tugmasi)."""
        return await self._farmer(telegram_id, "POST", f"/api/farmers/{{fid}}/directives/{recipient_id}/status",
                                  json={"status": status})

    async def irrigation_followed(self, telegram_id: int) -> dict:
        """Fermer bugungi sug'orish tavsiyasiga amal qilganini tasdiqlaydi."""
        return await self._farmer(telegram_id, "POST", "/api/farmers/{fid}/irrigation/followed", json={})

    async def partners(self, telegram_id: int) -> list[dict]:
        """Hamkor do'konlar."""
        return await self._farmer(telegram_id, "GET", "/api/farmers/{fid}/partners")

    async def finance(self, telegram_id: int) -> dict:
        """Shu oylik moliya (months=1)."""
        return await self._farmer(telegram_id, "GET", "/api/farmers/{fid}/finance", params={"months": 1})

    async def workers(self, telegram_id: int) -> dict:
        """Xodimlar va shu oydagi ish haqi yig'indisi."""
        return await self._farmer(telegram_id, "GET", "/api/farmers/{fid}/workers")

    async def assistant(self, telegram_id: int, *, text: str | None = None, audio: bytes | None = None,
                        image: bytes | None = None, hint: str | None = None) -> dict:
        """Yagona AI yordamchi (saytdagi bilan bir xil): matn, ovoz yoki rasm -> niyatga mos javob."""
        data = {"lang": "uz", **({"text": text} if text else {}), **({"hint": hint} if hint else {})}
        files = {}
        if audio:
            files["audio"] = ("voice.ogg", audio, "audio/ogg")
        if image:
            files["image"] = ("photo.jpg", image, "image/jpeg")
        return await self._farmer(telegram_id, "POST", "/api/ai/assistant", data=data, files=files or None)

    async def mark_card(self, telegram_id: int, message_id: int, state: str) -> None:
        """Suhbatdagi kartani "saved" yoki "cancelled" deb belgilaydi (saytda ham shunday ko'rinadi)."""
        await self._farmer(telegram_id, "PATCH", f"/api/ai/assistant/messages/{message_id}", json={"state": state})

    async def save_expense(self, telegram_id: int, expense: dict) -> dict:
        """Tasdiqlangan xarajatni moliyaga yozadi."""
        return await self._farmer(telegram_id, "POST", "/api/farmers/me/expenses", json=expense)

    async def save_activity(self, telegram_id: int, activity: dict) -> dict:
        """Tasdiqlangan ishni saqlaydi (xarajat bo'lsa, moliyaga ham yoziladi)."""
        return await self._farmer(telegram_id, "POST", "/api/activities", json=activity)

