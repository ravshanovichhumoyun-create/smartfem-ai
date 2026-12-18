"""So'rovnoma hisob-kitobi: javob foizi, ekinlar bo'yicha maydon va bitta xavf ogohlantirishi."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Farmer, District, Survey, SurveyAnswer

# Talab ulushi, % (DEMO taxmin, rasmiy statistika emas). Reja ulushi shundan 1.5 baravar oshsa xavf.
DEMAND_SHARE_PCT = {"paxta": 25, "bug'doy": 25, "piyoz": 8, "sabzi": 10, "pomidor": 12, "kartoshka": 12, "bodring": 8}
RISK_RATIO = 1.5
CROPS = list(DEMAND_SHARE_PCT)


def current_survey(db: Session) -> Survey | None:
    """Joriy (oxirgi) so'rovnoma."""
    return db.scalar(select(Survey).order_by(Survey.id.desc()))


def results(db: Session, survey: Survey, district_ids: list[int] | None = None) -> dict:
    """Natijalar: district_ids berilsa shu tumanlar, aks holda butun respublika."""
    scope = select(Farmer.id)
    if district_ids is not None:
        scope = scope.where(Farmer.district_id.in_(district_ids))
    farmers = db.scalar(select(func.count()).select_from(scope.subquery()))
    rows = db.execute(select(SurveyAnswer.crop, func.sum(SurveyAnswer.area_ha), func.count())
                      .where(SurveyAnswer.survey_id == survey.id, SurveyAnswer.farmer_id.in_(scope))
                      .group_by(SurveyAnswer.crop)).all()
    answered = sum(n for _, _, n in rows)
    total_ha = sum(ha for _, ha, _ in rows)
    crops = sorted(({"crop": c, "planned_ha": round(ha, 1)} for c, ha, _ in rows), key=lambda r: -r["planned_ha"])
    risk = None
    for row in crops:
        share = row["planned_ha"] / total_ha * 100 if total_ha else 0
        ratio = share / DEMAND_SHARE_PCT.get(row["crop"], 100)
        if ratio >= RISK_RATIO and (risk is None or ratio > risk["ratio"]):
            risk = {"crop": row["crop"], "ratio": round(ratio, 1), "share_pct": round(share)}
    return {"survey_id": survey.id, "title": survey.title, "farmers": farmers, "answered": answered,
            "answered_pct": round(answered / farmers * 100) if farmers else 0,
            "total_ha": round(total_ha, 1), "crops": crops, "risk": risk}


def district_rows(db: Session, survey: Survey, district_ids: list[int] | None = None) -> list[dict]:
    """Yig'ma panellar uchun: javob bergan fermeri bor tumanlar (hudud ichida) va ularning javob foizi."""
    in_scope = [] if district_ids is None else [Farmer.district_id.in_(district_ids)]
    totals = dict(db.execute(select(Farmer.district_id, func.count()).where(*in_scope).group_by(Farmer.district_id)).all())
    rows = db.execute(select(Farmer.district_id, func.count()).join(SurveyAnswer, SurveyAnswer.farmer_id == Farmer.id)
                      .where(SurveyAnswer.survey_id == survey.id, *in_scope).group_by(Farmer.district_id)).all()
    names = {d.id: d.name for d in db.scalars(select(District).where(District.id.in_([r[0] for r in rows])))}
    return sorted(({"district": names[d], "answered": n, "farmers": totals[d], "answered_pct": round(n / totals[d] * 100)}
                   for d, n in rows), key=lambda r: -r["answered_pct"])
