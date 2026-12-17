"""Fermerlar. Bu endpointlar finance ma'lumotini qaytarmaydi (Data Firewall)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import District, Farmer
from app.schemas import FarmerDetailOut, FarmerOut

router = APIRouter(prefix="/api/farmers", tags=["fermerlar"])


@router.get("", response_model=list[FarmerOut])
def list_farmers(district_id: int, db: Session = Depends(get_db)):
    """Bitta tuman fermerlari. district_id majburiy: tuman faqat o'z fermerlarini ko'radi."""
    if db.get(District, district_id) is None:
        raise HTTPException(404, "Bunday tuman topilmadi")
    query = select(Farmer).where(Farmer.district_id == district_id).order_by(Farmer.full_name)
    return db.scalars(query).all()


@router.get("/{farmer_id}", response_model=FarmerDetailOut)
def get_farmer(farmer_id: int, db: Session = Depends(get_db)):
    """Bitta fermer: tumani, hududi va dalalari bilan."""
    farmer = db.get(Farmer, farmer_id)
    if farmer is None:
        raise HTTPException(404, "Bunday fermer topilmadi")
    return FarmerDetailOut(
        **FarmerOut.model_validate(farmer).model_dump(),
        district=farmer.district,
        region=farmer.district.region,
        fields=farmer.fields,
    )
