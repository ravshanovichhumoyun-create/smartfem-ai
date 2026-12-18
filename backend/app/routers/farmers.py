"""Fermerlar. Bu endpointlar finance ma'lumotini qaytarmaydi (Data Firewall)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import CurrentUser, can_view_farmer, current_user, require_staff
from app.models import District, Farmer
from app.schemas import FarmerDetailOut, FarmerOut
from app.security import DISTRICT, REGION

router = APIRouter(prefix="/api/farmers", tags=["fermerlar"])


@router.get("", response_model=list[FarmerOut])
def list_farmers(district_id: int | None = None, user: CurrentUser = Depends(require_staff),
                 db: Session = Depends(get_db)):
    """Bitta tuman fermerlari. Tuman xodimi faqat o'z tumanini ko'radi (district_id bermasa ham)."""
    if user.role == DISTRICT:
        if district_id not in (None, user.district_id):
            raise HTTPException(403, "Siz faqat o'z tumaningiz fermerlarini ko'ra olasiz.")
        district_id = user.district_id
    if district_id is None:
        raise HTTPException(422, "Tumanni tanlang (district_id).")
    district = db.get(District, district_id)
    if district is None:
        raise HTTPException(404, "Bunday tuman topilmadi")
    if user.role == REGION and district.region_id != user.region_id:
        raise HTTPException(403, "Siz faqat o'z viloyatingiz fermerlarini ko'ra olasiz.")
    query = select(Farmer).where(Farmer.district_id == district_id).order_by(Farmer.full_name)
    return db.scalars(query).all()


@router.get("/{farmer_id}", response_model=FarmerDetailOut)
def get_farmer(farmer_id: int, user: CurrentUser = Depends(current_user), db: Session = Depends(get_db)):
    """Bitta fermer: tumani, hududi va dalalari bilan."""
    farmer = db.get(Farmer, farmer_id)
    if farmer is None or not can_view_farmer(user, farmer):
        raise HTTPException(404, "Bunday fermer topilmadi")
    return FarmerDetailOut(
        **FarmerOut.model_validate(farmer).model_dump(),
        district=farmer.district,
        region=farmer.district.region,
        fields=farmer.fields,
    )
