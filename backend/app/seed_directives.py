"""Demo buyruq zanjiri: Respublika -> Toshkent viloyati -> Qibray tumani. Qibray "bajarilmoqda"."""
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import now_tashkent
from app.models import DirectiveRecipient, District, Region, StaffUser
from app.services import directives as svc


def add_demo_directives(db: Session) -> None:
    """"Fitoftoroz xavfi: tekshiruv o'tkazilsin" — vazirlikdan Toshkent viloyatiga, viloyatdan Qibrayga uzatilgan."""
    republic = db.scalar(select(StaffUser).where(StaffUser.email == "republic@agro.demo"))
    region_staff = db.scalar(select(StaffUser).where(StaffUser.email == "toshkent.viloyat@agro.demo"))
    qibray_staff = db.scalar(select(StaffUser).where(StaffUser.email == "qibray@agro.demo"))
    tashkent = db.scalar(select(Region).where(Region.name == "Toshkent viloyati"))
    qibray = db.scalar(select(District).where(District.name == "Qibray tumani"))
    due = now_tashkent().date() + timedelta(days=5)

    top = svc.create(db, republic, kind="order", priority="urgent", title="Fitoftoroz xavfi: tekshiruv o'tkazilsin",
                     body="Pomidor va kartoshka dalalarida fitoftoroz belgilarini tekshiring, aniqlangan holatlarni "
                          "tizimga kiriting va fermerlarga profilaktika choralarini yetkazing.",
                     due=due, targets=[tashkent.id])
    db.flush()
    to_region = db.scalar(select(DirectiveRecipient).where(DirectiveRecipient.directive_id == top.id))
    svc.set_status(db, to_region, "read", None)
    mid = svc.create(db, region_staff, kind="order", priority="urgent", title=top.title, body=top.body, due=due,
                     targets=[qibray.id], parent=to_region, comment="Qibray tumanida fitoftoroz holatlari bor, birinchi navbatda shu yerni tekshiring.")
    db.flush()
    to_district = db.scalar(select(DirectiveRecipient).where(DirectiveRecipient.directive_id == mid.id))
    svc.set_status(db, to_district, "in_progress", None)
    # Yana bitta e'lon (ma'lumot uchun): hamma viloyatlarga, faqat Andijon o'qigan
    info = svc.create(db, republic, kind="announcement", priority="normal", title="Subsidiya arizalari qabuli davom etmoqda",
                      body="Suv tejovchi texnologiyalar bo'yicha subsidiya arizalari oyning oxirigacha qabul qilinadi.",
                      due=None, targets=[r.id for r in db.scalars(select(Region))])
    db.flush()
    row = db.scalar(select(DirectiveRecipient).where(DirectiveRecipient.directive_id == info.id,
                                                      DirectiveRecipient.target_id == db.scalar(select(Region.id).where(Region.name == "Andijon viloyati"))))
    svc.set_status(db, row, "read", None)
