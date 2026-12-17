"""Do'kon moduli sxemalari. Do'kon javoblarida fermer shaxsi (ism, telefon, id) HECH QACHON bo'lmaydi."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["dori", "o'g'it", "urug'"]


class ProductIn(BaseModel):
    """Mahsulot qo'shish/tahrirlash."""
    name: str = Field(min_length=2, max_length=150)
    kind: Kind
    targets: str = Field(default="", max_length=300)  # vergul bilan: "fitoftoroz, pomidor"
    price_uzs: int = Field(gt=0, le=1_000_000_000)
    discount_percent: int = Field(default=0, ge=0, le=90)
    stock: int = Field(default=0, ge=0, le=1_000_000)
    unit: str = Field(default="dona", max_length=20)


class ProductPatch(BaseModel):
    """Mahsulotning bir qismini o'zgartirish."""
    name: str | None = Field(default=None, min_length=2, max_length=150)
    kind: Kind | None = None
    targets: str | None = Field(default=None, max_length=300)
    price_uzs: int | None = Field(default=None, gt=0, le=1_000_000_000)
    discount_percent: int | None = Field(default=None, ge=0, le=90)
    stock: int | None = Field(default=None, ge=0, le=1_000_000)
    unit: str | None = Field(default=None, max_length=20)


class ProductOut(BaseModel):
    """Mahsulot (do'kon panelida)."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    kind: str
    targets: str
    price_uzs: int
    discount_percent: int
    stock: int
    unit: str


class CatalogProductOut(ProductOut):
    """Fermer ko'radigan mahsulot: do'kon nomi va chegirmali narx bilan."""
    shop_name: str
    district_name: str
    same_district: bool
    final_price_uzs: int


class OrderIn(BaseModel):
    """Fermer buyurtmasi."""
    product_id: int
    quantity: int = Field(ge=1, le=1000)


class FarmerOrderOut(BaseModel):
    """Fermerning o'z buyurtmasi."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    product_name: str
    shop_name: str
    quantity: int
    unit_price_uzs: int
    status: str
    created_at: datetime
    updated_at: datetime | None = None


class ShopOrderOut(BaseModel):
    """Do'kon ko'radigan buyurtma: faqat kod, mahsulot, miqdor, narx, holat. Fermer ma'lumoti YO'Q."""
    id: int
    code: str
    product_name: str
    quantity: int
    unit_price_uzs: int
    total_uzs: int
    status: str
    created_at: datetime


class OrderStatusIn(BaseModel):
    """Buyurtma holatini oldinga surish."""
    status: Literal["ready", "given"]


class DemandItem(BaseModel):
    """Tumandagi talab: faqat umumiy raqam."""
    disease: str
    cases: int  # shu kasallik aniqlangan fermerlar soni (kimligi ko'rsatilmaydi)
    hint: str   # qaysi preparatlarga talab
    products: int  # shu do'konda mos mahsulotlar soni


class DemandOut(BaseModel):
    """"Tumanda talab" kartasi."""
    district_name: str
    days: int
    items: list[DemandItem]


class ProductOfferOut(BaseModel):
    """Diagnoz natijasida taklif qilinadigan mahsulot."""
    product_id: int
    name: str
    shop_name: str
    price_uzs: int
    discount_percent: int
    final_price_uzs: int
    unit: str
    same_district: bool
