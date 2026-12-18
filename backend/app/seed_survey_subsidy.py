"""DEMO: so'rovnoma va subsidiya ma'lumotlari. Alohida: python -m app.seed_survey_subsidy
(bazani tozalamaydi; so'rovnoma bor bo'lsa hech narsa qilmaydi). python -m app.seed ham shuni chaqiradi."""
import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal, now_tashkent
from app.models import District, Farmer, Survey, SurveyAnswer, SubsidyApplication, SubsidyProgram
from app.services.survey_calc import CROPS

SURVEY_TITLE = "Kuzgi mavsum 2027: nima ekasiz?"
SURVEY_DISTRICTS = ["Qibray", "Zangiota", "Asaka", "Chust"]  # javoblar shu 4 tumanda
MIN_FARMERS = 5  # so'rovnoma tumanlarida kamida shuncha fermer (seed.py rejasida ajratiladi): javob foizi 60-70%
ANSWER_SHARE = 0.65
CROP_WEIGHTS = [10, 12, 30, 12, 14, 12, 10]  # piyoz ko'p: "talabdan ko'p" xavfi chiqadi

PROGRAMS = [  # (kod, nomi, tavsif, eng kam maydon ga)
    ("water", "Suv tejovchi texnologiya (demo)",
     "Tomchilatib sug'orish uchun natijaviy subsidiya: tejalgan suv hajmiga qarab to'lanadi.", 1.0),
    ("diesel", "Dizel yoqilg'isi (demo)", "Dala ishlari uchun yoqilg'i xarajatining bir qismi qoplanadi.", 3.0),
    ("seed", "Urug' (demo)", "Sertifikatlangan urug' narxining bir qismi qoplanadi.", 0.5),
]


def add_survey_demo(db: Session) -> int:
    """Dasturlar, bitta so'rovnoma, 4 tumanda ~65% javob va Qibray'da 3 ta ariza. Qo'shilgan javoblar soni qaytadi."""
    if db.scalar(select(Survey.id)):
        return 0
    rng = random.Random(2027)
    for code, name, description, min_area in PROGRAMS:
        db.add(SubsidyProgram(code=code, name=name, description=description, min_area_ha=min_area))
    survey = Survey(title=SURVEY_TITLE)
    db.add(survey)
    db.flush()
    added = 0
    for name in SURVEY_DISTRICTS:
        district = db.scalar(select(District).where(District.name == f"{name} tumani"))
        if district is None:
            continue
        farmers = db.scalars(select(Farmer).where(Farmer.district_id == district.id).order_by(Farmer.id)).all()
        for farmer in farmers[:int(len(farmers) * ANSWER_SHARE + 0.5)]:
            db.add(SurveyAnswer(survey_id=survey.id, farmer_id=farmer.id, created_at=now_tashkent(),
                                crop=rng.choices(CROPS, CROP_WEIGHTS)[0], area_ha=round(rng.uniform(0.5, 5), 1)))
            added += 1
    qibray = db.scalars(select(Farmer).join(District).where(District.name == "Qibray tumani")
                        .order_by(Farmer.id).limit(3)).all()
    programs = db.scalars(select(SubsidyProgram).order_by(SubsidyProgram.id)).all()
    for farmer, program, status in zip(qibray, programs, ("submitted", "review", "approved")):
        db.add(SubsidyApplication(farmer_id=farmer.id, program_id=program.id, status=status,
                                  area_ha=min(farmer.total_area_ha, 2.0) or 1.0))
    return added


if __name__ == "__main__":
    with SessionLocal.begin() as session:
        n = add_survey_demo(session)
    print(f"{n} ta demo javob qo'shildi" if n else "O'tkazib yuborildi: so'rovnoma allaqachon bor")
