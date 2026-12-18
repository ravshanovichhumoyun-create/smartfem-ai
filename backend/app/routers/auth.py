"""Kirish: fermer Telegram kodi bilan, davlat xodimi email + parol bilan (CLAUDE.md, 8.1)."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import config
from app.db import get_db, now_tashkent
from app.deps import CurrentUser, current_user, is_bot
from app.models import District, Farmer, LoginCode, Shop, StaffUser
from app.schemas_auth import (CodeRequestOut, MeOut, PhoneIn, RegisterIn, RegisterOut, StaffLoginIn, TokenOut,
                              VerifyCodeIn)
from app.security import (REMEMBER_TTL, TOKEN_TTL, hash_code, hmac_equal, new_login_code, normalize_phone,
                          verify_password)
from app.services import telegram
from app.services.accounts import attach_telegram, farmer_by_phone, farmer_token, shop_token, staff_token

router = APIRouter(prefix="/api/auth", tags=["kirish"])

CODE_TTL = timedelta(minutes=5)
MAX_ATTEMPTS = 5
RESEND_AFTER = timedelta(seconds=60)
MAX_CODES_PER_HOUR = 5


def phone_or_422(raw: str) -> str:
    """Telefonni tekshiradi va +998XXXXXXXXX ko'rinishiga keltiradi."""
    phone = normalize_phone(raw)
    if phone is None:
        raise HTTPException(422, "Telefon raqam noto'g'ri. Masalan: +998 90 123 45 67")
    return phone


def check_code_limits(db: Session, phone: str) -> None:
    """Kodni tez-tez so'rashni cheklaydi: 60 soniyada 1 ta, soatiga 5 ta."""
    now = now_tashkent()
    last = db.scalar(select(func.max(LoginCode.created_at)).where(LoginCode.phone == phone))
    if last and now - last < RESEND_AFTER:
        wait = int((RESEND_AFTER - (now - last)).total_seconds()) + 1
        raise HTTPException(429, f"Yangi kodni {wait} soniyadan keyin so'rang.")
    hourly = db.scalar(select(func.count(LoginCode.id))
                       .where(LoginCode.phone == phone, LoginCode.created_at > now - timedelta(hours=1)))
    if hourly >= MAX_CODES_PER_HOUR:
        raise HTTPException(429, "Kod juda ko'p so'raldi. 1 soatdan keyin qayta urinib ko'ring.")


@router.post("/request-code", response_model=CodeRequestOut)
def request_code(body: PhoneIn, db: Session = Depends(get_db)):
    """Fermerning Telegramiga 6 xonali kod yuboradi (5 daqiqa, 5 urinish)."""
    phone = phone_or_422(body.phone)
    farmer = farmer_by_phone(db, phone)
    if farmer is None:
        return CodeRequestOut(status="not_registered", phone=phone,
                              message="Bu raqam ro'yxatdan o'tmagan. Avval ro'yxatdan o'ting.")
    if farmer.telegram_id is None:
        return CodeRequestOut(status="need_bot", phone=phone, bot_url=config.BOT_LOGIN_URL,
                              message="Avval Telegram botimizga kiring va raqamingizni yuboring.")

    check_code_limits(db, phone)
    # Oldingi ishlatilmagan kodlar bekor bo'ladi: faqat eng oxirgisi amal qiladi
    db.execute(update(LoginCode).where(LoginCode.phone == phone, LoginCode.used.is_(False)).values(used=True))
    code = new_login_code()
    entry = LoginCode(phone=phone, code_hash=hash_code(phone, code), expires_at=now_tashkent() + CODE_TTL)
    db.add(entry)
    db.commit()

    if not telegram.send_login_code(farmer.telegram_id, code) and not config.LOG_LOGIN_CODES:
        entry.used = True
        db.commit()
        raise HTTPException(503, "Kodni Telegram'ga yuborib bo'lmadi. Botda /start bosib, qayta urinib ko'ring.")
    return CodeRequestOut(status="code_sent", phone=phone, expires_in=int(CODE_TTL.total_seconds()),
                          message="Kod Telegram botga yuborildi. 5 daqiqa amal qiladi.")


@router.post("/verify-code", response_model=TokenOut)
def verify_code(body: VerifyCodeIn, db: Session = Depends(get_db)):
    """Kodni tekshiradi va fermerga token beradi."""
    phone = phone_or_422(body.phone)
    entry = db.scalar(select(LoginCode).where(LoginCode.phone == phone, LoginCode.used.is_(False))
                      .order_by(LoginCode.id.desc()))
    if entry is None or entry.expires_at < now_tashkent():
        raise HTTPException(400, "Kod eskirgan yoki topilmadi. Yangi kod so'rang.")

    entry.attempts += 1
    if not hmac_equal(entry.code_hash, hash_code(phone, body.code)):
        left = MAX_ATTEMPTS - entry.attempts
        if left <= 0:
            entry.used = True
        db.commit()
        if left <= 0:
            raise HTTPException(400, "Kod noto'g'ri. Urinishlar tugadi, yangi kod so'rang.")
        raise HTTPException(400, f"Kod noto'g'ri. Yana {left} ta urinish qoldi.")

    entry.used = True
    db.commit()
    farmer = farmer_by_phone(db, phone)
    if farmer is None:
        raise HTTPException(404, "Fermer topilmadi. Qaytadan ro'yxatdan o'ting.")
    return farmer_token(farmer, REMEMBER_TTL if body.remember_me else TOKEN_TTL)


@router.post("/register", response_model=RegisterOut, status_code=201)
def register(body: RegisterIn, from_bot: bool = Depends(is_bot), db: Session = Depends(get_db)):
    """Yangi fermer. Saytdan kelsa, raqam keyin bot orqali tasdiqlanadi; botdan kelsa, darhol ulanadi."""
    phone = phone_or_422(body.phone)
    if body.telegram_id is not None and not from_bot:
        raise HTTPException(403, "Telegram akkauntni faqat bot ulay oladi.")
    if db.get(District, body.district_id) is None:
        raise HTTPException(404, "Bunday tuman topilmadi")
    if farmer_by_phone(db, phone) is not None:
        raise HTTPException(409, "Bu raqam allaqachon ro'yxatdan o'tgan. Kirish sahifasidan kiring.")

    farmer = Farmer(district_id=body.district_id, full_name=body.full_name, farm_name=body.farm_name or None,
                    phone=phone, producer_type=body.producer_type)
    db.add(farmer)
    db.flush()
    if body.telegram_id is not None:
        attach_telegram(db, farmer, body.telegram_id)
    db.commit()

    if farmer.telegram_id is not None:
        return RegisterOut(status="linked", farmer_id=farmer.id,
                           message="Ro'yxatdan o'tdingiz. Telegram akkauntingiz ulandi.")
    return RegisterOut(status="need_bot", farmer_id=farmer.id, bot_url=config.BOT_LOGIN_URL,
                       message="Ro'yxatdan o'tdingiz. Endi botimizga kiring va raqamingizni yuboring.")


@router.post("/staff-login", response_model=TokenOut)
def staff_login(body: StaffLoginIn, db: Session = Depends(get_db)):
    """Davlat xodimi email va parol bilan kiradi."""
    staff = db.scalar(select(StaffUser).where(StaffUser.email == body.email))
    if staff is None:  # do'kon akkaunti ham shu yerdan kiradi
        shop = db.scalar(select(Shop).where(Shop.email == body.email))
        if shop is not None and verify_password(body.password, shop.password_hash):
            return shop_token(shop, REMEMBER_TTL if body.remember_me else TOKEN_TTL)
    if not verify_password(body.password, staff.password_hash if staff else None):
        raise HTTPException(401, "Email yoki parol noto'g'ri.")
    return staff_token(staff, REMEMBER_TTL if body.remember_me else TOKEN_TTL)


@router.get("/me", response_model=MeOut)
def me(user: CurrentUser = Depends(current_user)):
    """Kim kirgan: ism, rol, tuman."""
    if user.farmer:
        farmer = user.farmer
        return MeOut(role=user.role, user_id=farmer.id, full_name=farmer.full_name, farmer_id=farmer.id,
                     farm_name=farmer.farm_name, phone=farmer.phone, telegram_linked=farmer.telegram_id is not None,
                     district_id=farmer.district_id, district_name=farmer.district.name,
                     region_id=farmer.district.region_id, region_name=farmer.district.region.name)
    if user.shop:
        shop = user.shop
        return MeOut(role=user.role, user_id=shop.id, full_name=shop.name, email=shop.email,
                     district_id=shop.district_id, district_name=shop.district.name,
                     region_id=shop.district.region_id, region_name=shop.district.region.name)
    staff = user.staff
    district = staff.district
    region = district.region if district else staff.region
    return MeOut(role=user.role, user_id=staff.id, full_name=staff.full_name, email=staff.email,
                 district_id=staff.district_id, district_name=district.name if district else None,
                 region_id=region.id if region else None, region_name=region.name if region else None)
