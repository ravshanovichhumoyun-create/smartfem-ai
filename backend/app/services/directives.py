"""Buyruq va e'lonlar zanjiri: Respublika -> Viloyat -> Tuman -> Fermer (bot orqali).
Har bir qabul qiluvchida holat: new -> read -> in_progress -> done. Quyi bosqich bajarilsa, yuqoridagi qator ham
avtomatik yangilanadi ("qaytib keladi").
DATA FIREWALL: bu yerda faqat sarlavha, matn, muddat va holat. Moliya, xodimlar va maosh yo'q."""
from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import now_tashkent
from app.models import Directive, DirectiveRecipient, District, Farmer, Region, StaffUser
from app.security import DISTRICT, REGION, REPUBLIC
from app.services import telegram

ORDER_STATUSES = ("new", "read", "in_progress", "done")
RANK = {s: i for i, s in enumerate(ORDER_STATUSES)}
LEVEL_TARGET = {REPUBLIC: "region", REGION: "district", DISTRICT: "farmer"}  # kim kimga yuboradi
MINISTRY = "Qishloq xo'jaligi vazirligi"
PRIORITY_ICON = {"normal": "📄", "important": "⚠️", "urgent": "🚨"}


def entity(staff: StaffUser) -> tuple[str, int] | None:
    """Xodim qaysi qabul qiluvchi birlikka tegishli: viloyat yoki tuman (respublikada yo'q)."""
    if staff.role == REGION:
        return "region", staff.region_id
    if staff.role == DISTRICT:
        return "district", staff.district_id
    return None


def sender_name(db: Session, d: Directive) -> str:
    """Yuboruvchi nomi: vazirlik, viloyat yoki tuman."""
    if d.sender_level == REPUBLIC:
        return MINISTRY
    if d.sender_level == REGION:
        return db.get(Region, d.sender_region_id).name
    return db.get(District, d.sender_district_id).name


def target_name(db: Session, r: DirectiveRecipient) -> str:
    """Qabul qiluvchi nomi."""
    model = {"region": Region, "district": District, "farmer": Farmer}[r.target_type]
    obj = db.get(model, r.target_id)
    return (obj.full_name if r.target_type == "farmer" else obj.name) if obj else "—"


def is_overdue(d: Directive, status: str) -> bool:
    """Buyruq muddati o'tgan va hali bajarilmaganmi."""
    return d.kind == "order" and d.due_date is not None and d.due_date < now_tashkent().date() and status != "done"


def _check_due(parent: Directive | None, due: date | None) -> None:
    """Quyi bosqich muddati yuqoridagidan oshmasin."""
    if parent and parent.due_date and due and due > parent.due_date:
        raise HTTPException(422, "Muddat yuqori bosqich muddatidan oshmasligi kerak.")


def create(db: Session, staff: StaffUser, *, kind: str, priority: str, title: str, body: str, due: date | None,
           targets: list[int], parent: DirectiveRecipient | None = None, comment: str | None = None,
           attachment: tuple[str, str] | None = None) -> Directive:
    """Yangi buyruq/e'lon va uning qabul qiluvchilari. targets: yuboruvchi darajasiga mos id lar
    (respublika: viloyatlar, viloyat: tumanlar, tuman: fermerlar). Ruxsat tekshiruvi chaqiruvchida."""
    if kind == "order" and due is None:
        raise HTTPException(422, "Buyruq uchun muddat kerak.")
    if not targets:
        raise HTTPException(422, "Kamida bitta qabul qiluvchini tanlang.")
    _check_due(parent.directive if parent else None, due)
    d = Directive(kind=kind, priority=priority, title=title.strip(), body=body.strip(), due_date=due,
                  comment=(comment or "").strip() or None, sender_staff_id=staff.id, sender_level=staff.role,
                  sender_region_id=staff.region_id if staff.role == REGION else None,
                  sender_district_id=staff.district_id if staff.role == DISTRICT else None,
                  parent_recipient_id=parent.id if parent else None,
                  attachment_name=attachment[0] if attachment else None,
                  attachment_path=attachment[1] if attachment else None)
    db.add(d)
    db.flush()
    target_type = LEVEL_TARGET[staff.role]
    for tid in dict.fromkeys(targets):
        db.add(DirectiveRecipient(directive_id=d.id, target_type=target_type, target_id=tid))
    db.flush()
    if parent is not None:  # uzatilgan: yuqoridagi qator "o'qildi/bajarilmoqda" ga o'tadi
        step = "in_progress" if parent.directive.kind == "order" else "read"
        if RANK[parent.status] < RANK[step]:
            parent.status, parent.updated_at = step, now_tashkent()
    return d


def farmer_text(db: Session, d: Directive) -> str:
    """Fermerga boradigan Telegram matni."""
    head = "📋 BUYRUQ" if d.kind == "order" else "📢 E'LON"
    parts = [f"{PRIORITY_ICON[d.priority]} {head} · {sender_name(db, d)}", "", d.title]
    if d.body:
        parts += ["", d.body]
    if d.comment:
        parts += ["", f"💬 {d.comment}"]
    if d.due_date:
        parts += ["", f"⏰ Muddat: {d.due_date:%d.%m.%Y}"]
    return "\n".join(parts)


def keyboard(d: Directive, recipient_id: int) -> dict:
    """Botdagi inline tugmalar: callback_data = dr:<qabul qiluvchi id>:<holat>."""
    if d.kind == "announcement":
        row = [{"text": "👀 O'qidim", "callback_data": f"dr:{recipient_id}:read"}]
    else:
        row = [{"text": "▶️ Boshladim", "callback_data": f"dr:{recipient_id}:in_progress"},
               {"text": "✅ Bajardim", "callback_data": f"dr:{recipient_id}:done"}]
    return {"inline_keyboard": [row]}


def deliver_to_farmers(db: Session, d: Directive) -> dict:
    """Fermerlarga bot orqali yuboradi, har bir qator uchun delivery yozadi. Sanoq qaytaradi."""
    text = farmer_text(db, d)
    counts = {"sent": 0, "failed": 0, "no_telegram": 0}
    for r in d.recipients:
        farmer = db.get(Farmer, r.target_id)
        if farmer is None or farmer.telegram_id is None:
            r.delivery = "no_telegram"
        else:
            r.delivery = "sent" if telegram.send_message(farmer.telegram_id, text, keyboard(d, r.id)) else "failed"
        counts[r.delivery] += 1
    return counts


def children_of(db: Session, recipient_id: int) -> list[DirectiveRecipient]:
    """Shu qabul qiluvchi uzatgan (quyi bosqich) barcha qatorlar."""
    return list(db.scalars(select(DirectiveRecipient).join(Directive, Directive.id == DirectiveRecipient.directive_id)
                           .where(Directive.parent_recipient_id == recipient_id)))


def downstream(db: Session, recipient_id: int) -> dict:
    """Quyi bosqichlar bo'yicha yig'ma: {"district": {"total": 3, "done": 1}, "farmer": {...}} (rekursiv)."""
    out: dict[str, dict[str, int]] = {}
    for kid in children_of(db, recipient_id):
        row = out.setdefault(kid.target_type, {"total": 0, "done": 0})
        row["total"] += 1
        row["done"] += kid.status == "done"
        for kind, sub in downstream(db, kid.id).items():
            row = out.setdefault(kind, {"total": 0, "done": 0})
            row["total"] += sub["total"]
            row["done"] += sub["done"]
    return out


def rollup(db: Session, d: Directive) -> None:
    """Quyi bosqich holati o'zgarganda yuqoridagi qatorni yangilaydi: hammasi bajarilsa — bajarildi,
    kamida bittasi boshlangan bo'lsa — bajarilmoqda. Zanjir bo'ylab yuqoriga davom etadi."""
    if d.parent_recipient_id is None:
        return
    parent = db.get(DirectiveRecipient, d.parent_recipient_id)
    if parent.directive.kind != "order":
        return
    kids = children_of(db, parent.id)
    if kids and all(k.status == "done" for k in kids):
        if parent.status != "done":
            parent.status = "done"
            parent.report_note = parent.report_note or f"Quyi bosqich bajardi: {len(kids)}/{len(kids)}."
    elif any(RANK[k.status] >= RANK["in_progress"] for k in kids) and RANK[parent.status] < RANK["in_progress"]:
        parent.status = "in_progress"
    parent.updated_at = now_tashkent()
    db.flush()
    rollup(db, parent.directive)


def set_status(db: Session, r: DirectiveRecipient, status: str, note: str | None, require_note: bool = True) -> None:
    """Qabul qiluvchi o'z holatini oldinga suradi (orqaga qaytmaydi). Buyruqda "bajarildi" izoh bilan."""
    d = r.directive
    if d.kind == "announcement" and status in ("in_progress", "done"):
        raise HTTPException(422, "E'lon uchun faqat \"o'qildi\" holati bor.")
    if status == r.status:
        return
    if RANK[status] < RANK[r.status]:
        raise HTTPException(409, "Holatni orqaga qaytarib bo'lmaydi.")
    note = (note or "").strip()
    if status == "done":
        if require_note and not note:
            raise HTTPException(422, "\"Bajarildi\" uchun hisobot izohini yozing.")
        r.report_note = note or r.report_note
    r.status, r.updated_at = status, now_tashkent()
    if status != "new" and r.read_at is None:
        r.read_at = now_tashkent()
    db.flush()
    rollup(db, d)


def can_access(db: Session, d: Directive, staff: StaffUser) -> bool:
    """Xodim shu buyruqni ko'ra oladimi: yuboruvchi birligi yoki qabul qiluvchi birligi."""
    if staff.role == REPUBLIC:
        return d.sender_level == REPUBLIC
    me = entity(staff)
    if (staff.role == REGION and d.sender_region_id == staff.region_id) or \
            (staff.role == DISTRICT and d.sender_district_id == staff.district_id):
        return True
    return any((r.target_type, r.target_id) == me for r in d.recipients)
