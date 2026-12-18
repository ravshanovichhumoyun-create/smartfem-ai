"""DEMO so'rovnoma. Fermer javob beradi; tuman va respublika faqat yig'ma natijani ko'radi (ekin va gektar, fermer nomisiz)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import CurrentUser, gov_scope, own_farmer, require_district
from app.services.scope import Scope
from app.models import Farmer, SurveyAnswer
from app.services import survey_calc as calc

router = APIRouter(tags=["so'rovnoma (demo)"])


class AnswerIn(BaseModel):
    """Fermer javobi."""
    crop: str
    area_ha: float = PField(gt=0, le=10000)


def survey_or_404(db: Session):
    """Joriy so'rovnoma (yo'q bo'lsa 404)."""
    survey = calc.current_survey(db)
    if survey is None:
        raise HTTPException(404, "Hozircha so'rovnoma yo'q.")
    return survey


@router.get("/api/farmers/{farmer_id}/survey")
def farmer_survey(farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """So'rovnoma, ekin variantlari va fermerning javobi (bo'lsa)."""
    survey = survey_or_404(db)
    mine = db.scalar(select(SurveyAnswer).where(SurveyAnswer.survey_id == survey.id, SurveyAnswer.farmer_id == farmer.id))
    return {"id": survey.id, "title": survey.title, "crops": calc.CROPS,
            "answer": {"crop": mine.crop, "area_ha": mine.area_ha} if mine else None}


@router.post("/api/farmers/{farmer_id}/survey")
def answer_survey(body: AnswerIn, farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Javobni saqlaydi (qayta yuborilsa yangilanadi)."""
    survey = survey_or_404(db)
    if body.crop not in calc.CROPS:
        raise HTTPException(422, "Bunday ekin ro'yxatda yo'q.")
    mine = db.scalar(select(SurveyAnswer).where(SurveyAnswer.survey_id == survey.id, SurveyAnswer.farmer_id == farmer.id))
    if mine is None:
        mine = SurveyAnswer(survey_id=survey.id, farmer_id=farmer.id, crop=body.crop, area_ha=body.area_ha)
        db.add(mine)
    else:
        mine.crop, mine.area_ha = body.crop, body.area_ha
    db.commit()
    return {"crop": mine.crop, "area_ha": mine.area_ha}


@router.get("/api/district/survey")
def district_survey(user: CurrentUser = Depends(require_district), db: Session = Depends(get_db)):
    """Tuman natijalari (tumani token'dan olinadi)."""
    return calc.results(db, survey_or_404(db), [user.staff.district_id])


@router.get("/api/gov/survey")
def gov_survey(scope: Scope = Depends(gov_scope), db: Session = Depends(get_db)):
    """Viloyat/respublika natijalari (filtr bo'yicha) va tumanlar kesimi."""
    survey = survey_or_404(db)
    return {**calc.results(db, survey, scope.district_ids), "districts": calc.district_rows(db, survey, scope.district_ids)}
