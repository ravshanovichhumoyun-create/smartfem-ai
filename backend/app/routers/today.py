"""Fermer: bugungi holat (ob-havo + sug'orish maslahati) va hamkor do'konlar chegirmalari."""
from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import own_farmer
from app.models import Activity, Alert, Farmer
from app.schemas import PartnerOut, TodayOut
from app.services import weather
from app.services.outbreaks import WINDOW
from app.services.partners import nearby_partners

router = APIRouter(prefix="/api/farmers/{farmer_id}", tags=["fermer kabineti"])


@router.get("/today", response_model=TodayOut)
def today(farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Bugungi ob-havo, sug'orish maslahati, bugungi ishlar soni va tumandagi kasallik ogohlantirishlari."""
    district = farmer.district
    forecast = weather.get_forecast(district.lat, district.lon) if district.lat is not None else None
    now = now_tashkent()
    midnight = now.replace(hour=0, minute=0, second=0)
    activities_today = db.scalar(select(func.count(Activity.id))
                                 .where(Activity.farmer_id == farmer.id, Activity.created_at >= midnight))
    alerts = db.scalars(select(Alert).where(Alert.district_id == district.id, Alert.status != "closed", Alert.created_at >= now - WINDOW)
                        .order_by(Alert.created_at.desc())).all()
    return TodayOut(date=f"{now:%Y-%m-%d}", district_name=district.name, region_name=district.region.name,
                    weather=forecast, advice=weather.irrigation_advice(forecast),
                    activities_today=activities_today, district_alerts=alerts)


@router.get("/partners", response_model=list[PartnerOut])
def partners(
    category: Literal["urug'", "o'g'it", "dori", "texnika"] | None = None,
    farmer: Farmer = Depends(own_farmer),
    db: Session = Depends(get_db),
):
    """Chegirma beradigan hamkor do'konlar: avval fermerning tumanidagilar, keyin viloyatdagilar."""
    return nearby_partners(db, farmer, category)
