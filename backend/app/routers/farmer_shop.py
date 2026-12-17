"""Fermer: dori/o'g'it katalogi va buyurtmalar (faqat fermerning o'ziga)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import own_farmer
from app.models import Farmer, Order, Product
from app.schemas_shop import CatalogProductOut, FarmerOrderOut, Kind, OrderIn
from app.services import shop as shop_service

router = APIRouter(prefix="/api/farmers/{farmer_id}/shop", tags=["fermer: do'konlar"])


@router.get("/products", response_model=list[CatalogProductOut])
def products(kind: Kind | None = None, crop: str | None = None, farmer: Farmer = Depends(own_farmer),
             db: Session = Depends(get_db)):
    """Yaqin do'konlar mahsulotlari (tur va ekin bo'yicha filtr)."""
    return shop_service.catalog(db, farmer, kind, crop)


@router.get("/orders", response_model=list[FarmerOrderOut])
def my_orders(farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Mening buyurtmalarim va ularning holati."""
    orders = db.scalars(select(Order).where(Order.farmer_id == farmer.id).order_by(Order.id.desc())).all()
    return [FarmerOrderOut(id=o.id, code=o.code, product_name=o.product_name, shop_name=o.shop.name,
                           quantity=o.quantity, unit_price_uzs=o.unit_price_uzs, status=o.status,
                           created_at=o.created_at, updated_at=o.updated_at) for o in orders]


@router.post("/orders", response_model=FarmerOrderOut, status_code=201)
def create_order(body: OrderIn, farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """Buyurtma berish: do'kon panelida darhol paydo bo'ladi."""
    product = db.get(Product, body.product_id)
    visible = {p.id for p in shop_service.catalog(db, farmer)} if product else set()
    if product is None or product.id not in visible:
        raise HTTPException(404, "Mahsulot topilmadi.")
    if body.quantity > product.stock:
        raise HTTPException(409, f"Omborda faqat {product.stock} {product.unit} bor.")
    order = shop_service.place_order(db, farmer, product, body.quantity)
    db.commit()
    return FarmerOrderOut(id=order.id, code=order.code, product_name=order.product_name, shop_name=product.shop.name,
                          quantity=order.quantity, unit_price_uzs=order.unit_price_uzs, status=order.status,
                          created_at=order.created_at, updated_at=order.updated_at)
