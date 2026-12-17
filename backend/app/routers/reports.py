"""Oylik hisobotlar: qoralama, yuborish va Agroportal formatida yuklab olish (moliyasiz)."""
import json
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import CurrentUser, can_view_farmer, current_user, own_farmer, require_farmer
from app.models import Farmer, Report
from app.schemas import ReportOut
from app.services import report_export
from app.services.reports import build_summary, current_period

router = APIRouter(prefix="/api", tags=["hisobotlar"])

Period = Annotated[str, StringConstraints(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]


class DraftIn(BaseModel):
    """Qaysi oy uchun. Berilmasa joriy oy."""
    period: Period | None = None


@router.get("/farmers/{farmer_id}/reports", response_model=list[ReportOut])
def list_reports(farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Fermerning hisobotlari, yangisi birinchi."""
    return db.scalars(select(Report).where(Report.farmer_id == farmer.id)
                      .order_by(Report.period.desc(), Report.id.desc())).all()


@router.post("/farmers/{farmer_id}/reports/draft", response_model=ReportOut)
def make_draft(body: DraftIn | None = None, farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Oy ishlaridan hisobot qoralamasini tuzadi. Qoralama yoki qaytarilgan hisobot bo'lsa, yangilanadi."""
    period = (body.period if body else None) or current_period()
    if period > current_period():
        raise HTTPException(422, "Kelgusi oy uchun hisobot tuzib bo'lmaydi.")
    report = db.scalar(select(Report).where(Report.farmer_id == farmer.id, Report.period == period)
                       .order_by(Report.id.desc()))
    if report is not None and report.status in ("submitted", "approved"):
        raise HTTPException(409, "Bu oy hisoboti allaqachon tumanga yuborilgan.")
    if report is None:
        report = Report(farmer_id=farmer.id, period=period)
        db.add(report)
    report.summary_json = json.dumps(build_summary(db, farmer, period), ensure_ascii=False)
    report.status = "draft"
    report.created_at = now_tashkent()
    db.commit()
    return report


@router.post("/reports/{report_id}/submit", response_model=ReportOut)
def submit_report(report_id: int, user: CurrentUser = Depends(require_farmer), db: Session = Depends(get_db)):
    """Fermer qoralamani tasdiqlab tumanga yuboradi."""
    report = db.get(Report, report_id)
    if report is None or report.farmer_id != user.farmer.id:
        raise HTTPException(404, "Hisobot topilmadi.")
    if report.status not in ("draft", "returned"):
        raise HTTPException(409, "Bu hisobot allaqachon yuborilgan.")
    report.status = "submitted"
    db.commit()
    return report


@router.get("/reports/{report_id}/export")
def export_report(
    report_id: int,
    fmt: Annotated[Literal["csv", "pdf"], Query(alias="format")] = "pdf",
    user: CurrentUser = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Agroportal formatida CSV yoki PDF. Fermer o'zinikini; tuman/respublika faqat yuborilganlarini oladi."""
    report = db.get(Report, report_id)
    farmer = db.get(Farmer, report.farmer_id) if report else None
    is_owner = farmer is not None and user.farmer is not None and user.farmer.id == farmer.id
    staff_ok = farmer is not None and user.staff is not None and can_view_farmer(user, farmer) \
        and report.status != "draft"
    if not (is_owner or staff_ok):
        raise HTTPException(404, "Hisobot topilmadi.")

    summary = json.loads(report.summary_json)
    name = f"agroportal_hisobot_{report.period}_{report.farmer_id}.{fmt}"
    if fmt == "csv":
        content, media_type = report_export.to_csv(summary).encode("utf-8-sig"), "text/csv; charset=utf-8"
    else:
        content, media_type = report_export.to_pdf(summary, report.status), "application/pdf"
    return Response(content, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{name}"'})
