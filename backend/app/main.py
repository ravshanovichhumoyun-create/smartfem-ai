"""Agro Platforma backend: kirish nuqtasi."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db
from app.models import Farmer
from app import config
from app.routers import ai, auth, bot, diagnoses, district, farmer_data, farmers, locations, profile, reports, today, workers
from app.services.gemini import AIError


def add_missing_columns() -> None:
    """Eski bazaga yangi ustunlarni qo'shadi (create_all mavjud jadvalni o'zgartirmaydi)."""
    columns = {c["name"] for c in inspect(engine).get_columns("farmers")}
    if "morning_enabled" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE farmers ADD COLUMN morning_enabled BOOLEAN NOT NULL DEFAULT 1"))
    if "status" not in {c["name"] for c in inspect(engine).get_columns("alerts")}:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE alerts ADD COLUMN status VARCHAR(10) NOT NULL DEFAULT 'open'"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Server yonganda JWT kalitini tekshiradi va yetishmayotgan jadvallarni yaratadi."""
    config.jwt_secret()
    Base.metadata.create_all(engine)
    add_missing_columns()
    yield


app = FastAPI(title="Agro Platforma API", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(bot.router)
app.include_router(locations.router)
app.include_router(profile.router)  # farmers'dan oldin: /farmers/me
app.include_router(farmers.router)
app.include_router(ai.router)
app.include_router(farmer_data.router)
app.include_router(diagnoses.router)
app.include_router(reports.router)
app.include_router(today.router)
app.include_router(workers.router)
app.include_router(district.router)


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
