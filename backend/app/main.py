"""Agro Platforma backend: kirish nuqtasi."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import Base, engine, get_db
from app.models import Farmer
from app.routers import ai, farmers, locations
from app.services.gemini import AIError


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Server yonganda yetishmayotgan jadvallarni yaratadi."""
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Agro Platforma API", lifespan=lifespan)
app.include_router(locations.router)
app.include_router(farmers.router)
app.include_router(ai.router)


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
