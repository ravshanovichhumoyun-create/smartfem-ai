"""Hudud va tumanlar."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import District, Region
from app.schemas import DistrictOut, RegionOut

router = APIRouter(prefix="/api", tags=["hududlar"])


@router.get("/regions", response_model=list[RegionOut])
def list_regions(db: Session = Depends(get_db)):
    """Barcha 14 ta hudud."""
    return db.scalars(select(Region).order_by(Region.id)).all()


@router.get("/districts", response_model=list[DistrictOut])
def list_districts(region_id: int | None = None, db: Session = Depends(get_db)):
    """Tumanlar. region_id berilsa, faqat shu hududniki."""
    query = select(District).order_by(District.region_id, District.name)
    if region_id is not None:
        if db.get(Region, region_id) is None:
            raise HTTPException(404, "Bunday hudud topilmadi")
        query = query.where(District.region_id == region_id)
    return db.scalars(query).all()
