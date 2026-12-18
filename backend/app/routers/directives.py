"""Buyruq va e'lonlar zanjiri: Respublika -> Viloyat -> Tuman -> Fermer (Telegram bot).
Kim kimga: respublika viloyatlarga, viloyat tumanlarga, tuman fermerlarga. Har bir xodim faqat o'z birligining
kiruvchi/chiquvchi xabarlarini ko'radi (tekshiruv backend'da). Holat: Yangi -> O'qildi -> Bajarilmoqda -> Bajarildi.
DATA FIREWALL: bu yerda moliya, xodim va maosh ma'lumoti yo'q; yuqori daraja fermer ismini ko'rmaydi (faqat sanoq)."""
import json
import re
import uuid
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import CurrentUser, own_farmer, require_staff
from app.models import Directive, DirectiveRecipient, District, Farmer, Region
from app.schemas_district import AudienceIn
from app.security import DISTRICT, REGION, REPUBLIC
from app.services import directives as svc
from app.services.district_data import resolve_audience

router = APIRouter(prefix="/api/directives", tags=["buyruq va e'lonlar"])
farmer_router = APIRouter(prefix="/api/farmers/{farmer_id}/directives", tags=["buyruq va e'lonlar: fermer"])

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "directives"
MAX_FILE = 5 * 1024 * 1024
ALLOWED_EXT = {".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".xls", ".xlsx", ".txt"}
Kind = Literal["announcement", "order"]
Priority = Literal["normal", "important", "urgent"]


class StatusIn(BaseModel):
    """Qabul qiluvchi holati."""
    status: Literal["read", "in_progress", "done"]
    note: str | None = None


class ForwardIn(BaseModel):
    """Pastga uzatish: viloyat -> tumanlar (targets), tuman -> fermerlar (audience)."""
    targets: list[int] = []
    audience: AudienceIn | None = None
    comment: str | None = None
    due_date: date | None = None


def _save_file(file: UploadFile | None) -> tuple[str, str] | None:
    """Ilovani saqlaydi (5 MB gacha, ruxsat etilgan turlar). (asl nom, saqlangan yo'l)."""
    if file is None or not file.filename:
        return None
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(422, "Bu turdagi faylni yuklab bo'lmaydi (PDF, rasm, Word, Excel, matn).")
    data = file.file.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise HTTPException(422, "Fayl 5 MB dan katta.")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / f"{uuid.uuid4().hex}{ext}"
    path.write_bytes(data)
    name = re.sub(r"[^\w.\- ]", "_", Path(file.filename).name)[:150]
    return name, path.name


def _targets_for(db: Session, user: CurrentUser, targets: list[int], audience: AudienceIn | None) -> list[int]:
    """Yuboruvchi darajasiga mos qabul qiluvchilar id si. Ruxsatsiz birlik: 403."""
    staff = user.staff
    if user.role == REPUBLIC:
        known = set(db.scalars(select(Region.id).where(Region.id.in_(targets))))
        return [t for t in targets if t in known] if targets else []
    if user.role == REGION:
        rows = list(db.scalars(select(District).where(District.id.in_(targets))))
        if any(d.region_id != staff.region_id for d in rows):
            raise HTTPException(403, "Faqat o'z viloyatingiz tumanlariga yubora olasiz.")
        return [d.id for d in rows]
    farmers = resolve_audience(db, staff.district_id, audience or AudienceIn())
    return [f.id for f in farmers]


def _directive_out(db: Session, d: Directive) -> dict:
    """Buyruq/e'lon maydonlari (oluvchilarsiz)."""
    parent = db.get(DirectiveRecipient, d.parent_recipient_id) if d.parent_recipient_id else None
    return {"id": d.id, "kind": d.kind, "priority": d.priority, "title": d.title, "body": d.body, "comment": d.comment,
            "due_date": d.due_date, "attachment_name": d.attachment_name, "sender_level": d.sender_level,
            "sender_name": svc.sender_name(db, d), "created_at": d.created_at,
            "forwarded_from": parent.directive_id if parent else None}


def _recipient_out(db: Session, r: DirectiveRecipient, with_name: bool) -> dict:
    """Qabul qiluvchi qatori + quyi bosqichlar yig'masi."""
    return {"id": r.id, "target_type": r.target_type, "target_id": r.target_id,
            "name": svc.target_name(db, r) if with_name else None, "status": r.status, "report_note": r.report_note,
            "overdue": svc.is_overdue(r.directive, r.status), "delivery": r.delivery, "read_at": r.read_at,
            "updated_at": r.updated_at, "downstream": svc.downstream(db, r.id)}


def _owned_recipient(db: Session, user: CurrentUser, rid: int) -> DirectiveRecipient:
    """Qabul qiluvchi qatori shu xodimning birligiga tegishli bo'lsagina (aks holda 404)."""
    r = db.get(DirectiveRecipient, rid)
    if r is None or (r.target_type, r.target_id) != svc.entity(user.staff):
        raise HTTPException(404, "Xabar topilmadi.")
    return r


@router.get("/options")
def options(user: CurrentUser = Depends(require_staff), db: Session = Depends(get_db)):
    """Kimlarga yuborish mumkin (respublika: viloyatlar; viloyat: o'z tumanlari; tuman: fermerlar auditoriyasi bilan)."""
    if user.role == REPUBLIC:
        rows = [{"id": r.id, "name": r.name} for r in db.scalars(select(Region).order_by(Region.name))]
    elif user.role == REGION:
        rows = [{"id": d.id, "name": d.name} for d in db.scalars(
            select(District).where(District.region_id == user.staff.region_id).order_by(District.name))]
    else:
        rows = []
    return {"target_type": svc.LEVEL_TARGET[user.role], "targets": rows}


@router.get("/unread-count")
def unread_count(user: CurrentUser = Depends(require_staff), db: Session = Depends(get_db)):
    """Qo'ng'iroqcha uchun: yangi kelgan xabarlar va muddati o'tgan buyruqlar soni."""
    today = now_tashkent().date()
    me = svc.entity(user.staff)
    new = 0
    if me:
        new = db.scalar(select(func.count(DirectiveRecipient.id)).where(
            DirectiveRecipient.target_type == me[0], DirectiveRecipient.target_id == me[1],
            DirectiveRecipient.status == "new")) or 0
    q = (select(func.count(DirectiveRecipient.id)).join(Directive, Directive.id == DirectiveRecipient.directive_id)
         .where(Directive.kind == "order", Directive.due_date < today, DirectiveRecipient.status != "done",
                Directive.sender_level == user.role))
    if user.role == REGION:
        q = q.where(Directive.sender_region_id == user.staff.region_id)
    elif user.role == DISTRICT:
        q = q.where(Directive.sender_district_id == user.staff.district_id)
    overdue = db.scalar(q) or 0
    return {"new": new, "overdue": overdue, "count": new if me else overdue, "has_inbox": me is not None}


@router.get("/inbox")
def inbox(user: CurrentUser = Depends(require_staff), db: Session = Depends(get_db)):
    """Kiruvchi: shu birlikka yuborilgan buyruq va e'lonlar."""
    me = svc.entity(user.staff)
    if me is None:
        return []
    rows = db.scalars(select(DirectiveRecipient).join(Directive, Directive.id == DirectiveRecipient.directive_id)
                      .where(DirectiveRecipient.target_type == me[0], DirectiveRecipient.target_id == me[1])
                      .order_by(Directive.created_at.desc(), Directive.id.desc()).limit(100))
    out = []
    for r in rows:
        kids = svc.children_of(db, r.id)
        out.append({"recipient_id": r.id, "status": r.status, "report_note": r.report_note,
                    "overdue": svc.is_overdue(r.directive, r.status), "forwarded": bool(kids),
                    "downstream": svc.downstream(db, r.id), "directive": _directive_out(db, r.directive)})
    return out


@router.get("/outbox")
def outbox(user: CurrentUser = Depends(require_staff), db: Session = Depends(get_db)):
    """Chiquvchi: shu birlik yuborgan (yoki uzatgan) xabarlar va har bir qabul qiluvchining holati."""
    staff = user.staff
    q = select(Directive).where(Directive.sender_level == user.role)
    if user.role == REGION:
        q = q.where(Directive.sender_region_id == staff.region_id)
    elif user.role == DISTRICT:
        q = q.where(Directive.sender_district_id == staff.district_id)
    out = []
    for d in db.scalars(q.order_by(Directive.created_at.desc(), Directive.id.desc()).limit(100)):
        rows = [_recipient_out(db, r, with_name=True) for r in d.recipients]
        done = sum(r["status"] == "done" for r in rows)
        out.append({**_directive_out(db, d), "recipients": rows, "total": len(rows), "done": done,
                    "pct": round(done / len(rows) * 100) if rows else 0, "overdue": sum(r["overdue"] for r in rows)})
    return out


@router.post("")
def create(user: CurrentUser = Depends(require_staff), db: Session = Depends(get_db),
           kind: Annotated[Kind, Form()] = "announcement", priority: Annotated[Priority, Form()] = "normal",
           title: Annotated[str, Form(min_length=3, max_length=200)] = "", body: Annotated[str, Form(max_length=4000)] = "",
           due_date: Annotated[str | None, Form()] = None, targets: Annotated[str, Form()] = "[]",
           audience: Annotated[str | None, Form()] = None, file: Annotated[UploadFile | None, File()] = None):
    """Yangi buyruq yoki e'lon. Forma (multipart): ilova fayl ixtiyoriy. Tuman fermerlarga bot orqali yuboradi."""
    due = None
    if due_date:
        try:
            due = date.fromisoformat(due_date)
        except ValueError:
            raise HTTPException(422, "Muddat noto'g'ri.") from None
    if len(title.strip()) < 3:
        raise HTTPException(422, "Sarlavha kamida 3 belgi bo'lsin.")
    ids = [int(x) for x in _json(targets, "qabul qiluvchilar")]
    try:
        aud = AudienceIn.model_validate(_json(audience, "auditoriya")) if audience else None
    except ValueError:
        raise HTTPException(422, "Noto'g'ri ma'lumot: auditoriya") from None
    resolved = _targets_for(db, user, ids, aud)
    d = svc.create(db, user.staff, kind=kind, priority=priority, title=title, body=body, due=due, targets=resolved,
                   attachment=_save_file(file))
    counts = svc.deliver_to_farmers(db, d) if user.role == DISTRICT else None
    db.commit()
    return {"id": d.id, "recipients": len(d.recipients), "delivery": counts}


def _json(raw: str | None, what: str):
    """Forma ichidagi JSON."""
    try:
        return json.loads(raw or "[]")
    except ValueError:
        raise HTTPException(422, f"Noto'g'ri ma'lumot: {what}") from None


@router.post("/recipients/{recipient_id}/status")
def set_status(recipient_id: int, body: StatusIn, user: CurrentUser = Depends(require_staff), db: Session = Depends(get_db)):
    """Qabul qiluvchi (viloyat/tuman) o'z holatini o'zgartiradi. "Bajarildi" — hisobot izohi bilan."""
    r = _owned_recipient(db, user, recipient_id)
    svc.set_status(db, r, body.status, body.note)
    db.commit()
    return _recipient_out(db, r, with_name=False)


@router.post("/recipients/{recipient_id}/forward")
def forward(recipient_id: int, body: ForwardIn, user: CurrentUser = Depends(require_staff), db: Session = Depends(get_db)):
    """Kelgan buyruqni pastga uzatadi (izoh bilan): viloyat -> tumanlarga, tuman -> fermerlarga (bot)."""
    if user.role == REPUBLIC:
        raise HTTPException(403, "Respublika xabarni pastga uzatmaydi, yangi buyruq yuboradi.")
    r = _owned_recipient(db, user, recipient_id)
    if svc.children_of(db, r.id):
        raise HTTPException(409, "Bu xabar allaqachon uzatilgan.")
    parent = r.directive
    ids = _targets_for(db, user, body.targets, body.audience)
    d = svc.create(db, user.staff, kind=parent.kind, priority=parent.priority, title=parent.title, body=parent.body,
                   due=body.due_date or parent.due_date, targets=ids, parent=r, comment=body.comment,
                   attachment=(parent.attachment_name, parent.attachment_path) if parent.attachment_path else None)
    counts = svc.deliver_to_farmers(db, d) if user.role == DISTRICT else None
    db.commit()
    return {"id": d.id, "recipients": len(d.recipients), "delivery": counts}


@router.get("/{directive_id}/attachment")
def attachment(directive_id: int, user: CurrentUser = Depends(require_staff), db: Session = Depends(get_db)):
    """Ilova faylni yuklab oladi (yuboruvchi yoki qabul qiluvchi birlik xodimi)."""
    d = db.get(Directive, directive_id)
    if d is None or not d.attachment_path or not svc.can_access(db, d, user.staff):
        raise HTTPException(404, "Fayl topilmadi.")
    path = UPLOAD_DIR / d.attachment_path
    if not path.is_file():
        raise HTTPException(404, "Fayl topilmadi.")
    return FileResponse(path, filename=d.attachment_name)


# ---------------- Fermer ----------------

@farmer_router.get("")
def farmer_inbox(farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Fermerga kelgan buyruq va e'lonlar."""
    rows = db.scalars(select(DirectiveRecipient).join(Directive, Directive.id == DirectiveRecipient.directive_id)
                      .where(DirectiveRecipient.target_type == "farmer", DirectiveRecipient.target_id == farmer.id)
                      .order_by(Directive.created_at.desc()).limit(50))
    return [{"recipient_id": r.id, "status": r.status, "report_note": r.report_note,
             "overdue": svc.is_overdue(r.directive, r.status), "directive": _directive_out(db, r.directive)} for r in rows]


@farmer_router.post("/{recipient_id}/status")
def farmer_status(recipient_id: int, body: StatusIn, farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Fermer (sayt yoki bot tugmasi) holatni o'zgartiradi; izoh ixtiyoriy. Yuqori bosqichlar avtomatik yangilanadi."""
    r = db.get(DirectiveRecipient, recipient_id)
    if r is None or (r.target_type, r.target_id) != ("farmer", farmer.id):
        raise HTTPException(404, "Xabar topilmadi.")
    svc.set_status(db, r, body.status, body.note or "Fermer bajarilganini tasdiqladi.", require_note=False)
    db.commit()
    return {"id": r.id, "status": r.status}
