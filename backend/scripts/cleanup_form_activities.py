"""Bir martalik: eski xarajat formasi yaratgan "boshqa" ish yozuvlarini o'chiradi.
Moliya yozuvlari SAQLANADI (faqat ishga bog'lanishi uziladi). Ishlatish: python -m scripts.cleanup_form_activities"""
from sqlalchemy import delete, select, update

from app.db import SessionLocal
from app.models import Activity, Finance

with SessionLocal() as db:
    ids = list(db.scalars(select(Activity.id).where(Activity.type == "boshqa", Activity.source == "web",
                                                   Activity.id.in_(select(Finance.activity_id).where(Finance.activity_id.is_not(None))))))
    db.execute(update(Finance).where(Finance.activity_id.in_(ids)).values(activity_id=None))
    db.execute(delete(Activity).where(Activity.id.in_(ids)))
    db.commit()
    print(f"O'chirilgan ish yozuvlari: {len(ids)}")
