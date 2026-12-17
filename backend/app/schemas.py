"""API javoblari shakli. DIQQAT: bu yerda finance ma'lumoti yo'q (Data Firewall)."""
from pydantic import BaseModel, ConfigDict


class OrmModel(BaseModel):
    """SQLAlchemy obyektidan to'g'ridan-to'g'ri o'qiydigan asos."""
    model_config = ConfigDict(from_attributes=True)


class RegionOut(OrmModel):
    """Hudud."""
    id: int
    name: str


class DistrictOut(OrmModel):
    """Tuman."""
    id: int
    region_id: int
    name: str


class FieldOut(OrmModel):
    """Dala."""
    id: int
    name: str
    crop: str
    area_ha: float
    stage: str | None


class FarmerOut(OrmModel):
    """Fermer (ro'yxat uchun)."""
    id: int
    district_id: int
    full_name: str
    farm_name: str | None
    phone: str
    producer_type: str
    total_area_ha: float
    status: str


class FarmerDetailOut(FarmerOut):
    """Bitta fermer: tumani, hududi va dalalari bilan."""
    district: DistrictOut
    region: RegionOut
    fields: list[FieldOut]
