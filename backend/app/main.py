"""SmartFem AI backend: kirish nuqtasi."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, engine, get_db
from app.models import District, Farmer, Field
from app import config
from app.routers import gov, ai, assistant, auth, bot, diagnoses, district, district_agronomist, directives, district_messages, farmer_data, farmer_shop, farmers, locations, profile, public, reports, shop, subsidies, survey, today, water, workers
from app.services import geo, water as water_service
from app.water_data import DISTRICT_CANAL
from app.services.gemini import AIError


def add_column(table: str, name: str, ddl: str) -> None:
    """Jadvalda ustun yo'q bo'lsa qo'shadi (create_all mavjud jadvalni o'zgartirmaydi)."""
    if name not in {c["name"] for c in inspect(engine).get_columns(table)}:
        with engine.begin() as conn:
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))


def add_missing_columns() -> None:
    """Eski bazaga yangi ustunlarni qo'shadi va eski qiymatlarni yangilaydi."""
    add_column("farmers", "morning_enabled", "BOOLEAN NOT NULL DEFAULT 1")
    add_column("alerts", "status", "VARCHAR(10) NOT NULL DEFAULT 'open'")
    add_column("alerts", "note", "TEXT")
    add_column("alerts", "updated_at", "DATETIME")
    add_column("districts", "basin", "VARCHAR(50)")
    add_column("districts", "canal_system", "VARCHAR(100)")
    add_column("districts", "canal_limit_m3_day", "INTEGER")
    add_column("fields", "lat", "FLOAT")
    add_column("fields", "lon", "FLOAT")
    add_column("diagnoses", "explanation", "TEXT")
    add_column("diagnoses", "agronomist_reply", "TEXT")
    add_column("diagnoses", "agronomist_confirmed", "BOOLEAN NOT NULL DEFAULT 0")
    add_column("diagnoses", "reviewed_by", "INTEGER REFERENCES staff_users(id)")
    add_column("diagnoses", "reviewed_at", "DATETIME")
    add_column("staff_users", "region_id", "INTEGER REFERENCES regions(id)")
    add_column("reports", "review_note", "TEXT")
    add_column("reports", "reviewed_at", "DATETIME")
    with engine.begin() as conn:  # eski "resolved" holati endi "chora ko'rildi" (action)
        conn.execute(text("UPDATE alerts SET status = 'action' WHERE status = 'resolved'"))


def backfill_field_coords() -> None:
    """Koordinatasiz dalalarga tuman markazi atrofida nuqta beradi (xaritada ko'rinsin)."""
    with SessionLocal.begin() as db:
        for field in db.scalars(select(Field).where(Field.lat.is_(None))):
            district = db.get(Farmer, field.farmer_id).district
            if district.lat is not None:
                field.lat, field.lon = geo.field_point(field.id, district.lat, district.lon)


def backfill_canals() -> None:
    """Havza va kanal tizimi yo'q tumanlarga demo qiymat beradi (seed qayta ishlatilmasa ham suv moduli ishlaydi)."""
    with SessionLocal.begin() as db:
        for district in db.scalars(select(District).where(District.canal_system.is_(None))):
            pair = DISTRICT_CANAL.get(district.name.removesuffix(" tumani"))
            if pair:
                district.basin, district.canal_system = pair
        water_service.assign_canal_limits(db)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Server yonganda JWT kalitini tekshiradi va yetishmayotgan jadvallarni yaratadi."""
    config.jwt_secret()
    Base.metadata.create_all(engine)
    add_missing_columns()
    backfill_field_coords()
    backfill_canals()
    yield


app = FastAPI(title="SmartFem AI API", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(bot.router)
app.include_router(locations.router)
app.include_router(profile.router)  # farmers'dan oldin: /farmers/me
app.include_router(farmers.router)
app.include_router(ai.router)
app.include_router(assistant.router)
app.include_router(farmer_data.router)
app.include_router(diagnoses.router)
app.include_router(reports.router)
app.include_router(today.router)
app.include_router(workers.router)
app.include_router(district.router)
app.include_router(district_messages.router)
app.include_router(district_agronomist.router)
app.include_router(water.router)
app.include_router(gov.router)
app.include_router(directives.router)
app.include_router(directives.farmer_router)
app.include_router(survey.router)
app.include_router(subsidies.router)
app.include_router(public.router)
app.include_router(shop.router)
app.include_router(farmer_shop.router)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    """Noto'g'ri yoki yetishmayotgan parametr haqida o'zbekcha xabar qaytaradi."""
    names = ", ".join(sorted({str(e["loc"][-1]) for e in exc.errors()}))
    return JSONResponse({"detail": f"Noto'g'ri yoki kiritilmagan ma'lumot: {names}"}, status_code=422)


@app.exception_handler(AIError)
async def ai_error(_request: Request, exc: AIError):
    """AI ishlamasa, foydalanuvchiga o'zbekcha sababini qaytaradi."""
    return JSONResponse({"detail": str(exc)}, status_code=503)


@app.get("/api/health", tags=["tizim"])
def health(db: Session = Depends(get_db)):
    """Server va baza ishlayotganini tekshiradi."""
    return {"status": "ok", "farmers": db.scalar(select(func.count(Farmer.id)))}
