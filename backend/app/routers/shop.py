"""Do'kon paneli (SHOP roli): mahsulotlar, buyurtmalar, tumandagi talab.
DATA FIREWALL: bu yerda fermer ismi, telefoni yoki id'si HECH QACHON qaytarilmaydi."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db, now_tashkent
from app.deps import CurrentUser, require_shop
from app.models import Order, Product
from app.schemas_shop import (DemandOut, OrderStatusIn, ProductIn, ProductOut, ProductPatch, ShopOrderOut)
from app.services import shop as shop_service

router = APIRouter(prefix="/api/shop", tags=["do'kon"])
NEXT_STATUS = {"new": "ready", "ready": "given"}


def own_product(db: Session, user: CurrentUser, product_id: int) -> Product:
    """Faqat do'konning o'z mahsuloti."""
    product = db.get(Product, product_id)
    if product is None or product.shop_id != user.shop.id:
        raise HTTPException(404, "Mahsulot topilmadi.")
    return product


def clean_targets(text: str) -> str:
    """Kasallik/ekin ro'yxatini tartibga keltiradi: kichik harf, vergul bilan."""
    return ", ".join(t.strip().lower() for t in text.split(",") if t.strip())


@router.get("/products", response_model=list[ProductOut])
def list_products(user: CurrentUser = Depends(require_shop), db: Session = Depends(get_db)):
    """Mening mahsulotlarim."""
    return db.scalars(select(Product).where(Product.shop_id == user.shop.id).order_by(Product.kind, Product.name)).all()


@router.post("/products", response_model=ProductOut, status_code=201)
def add_product(body: ProductIn, user: CurrentUser = Depends(require_shop), db: Session = Depends(get_db)):
    """Yangi mahsulot qo'shish."""
    product = Product(shop_id=user.shop.id, **{**body.model_dump(), "targets": clean_targets(body.targets)})
    db.add(product)
    db.commit()
    return product


@router.patch("/products/{product_id}", response_model=ProductOut)
def edit_product(product_id: int, body: ProductPatch, user: CurrentUser = Depends(require_shop),
                 db: Session = Depends(get_db)):
    """Mahsulotni tahrirlash (narx, chegirma, qoldiq...)."""
    product = own_product(db, user, product_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        if value is None:
            continue
        setattr(product, key, clean_targets(value) if key == "targets" else value)
    db.commit()
    return product


@router.delete("/products/{product_id}")
def delete_product(product_id: int, user: CurrentUser = Depends(require_shop), db: Session = Depends(get_db)):
    """Mahsulotni o'chirish (eski buyurtmalar nomi bilan qoladi)."""
    product = own_product(db, user, product_id)
    for order in db.scalars(select(Order).where(Order.product_id == product.id)):
        order.product_id = None
    db.delete(product)
    db.commit()
    return {"ok": True}


def order_out(order: Order) -> ShopOrderOut:
    """Buyurtma ko'rinishi: fermer maydonlari ataylab yo'q."""
    return ShopOrderOut(id=order.id, code=order.code, product_name=order.product_name, quantity=order.quantity,
                        unit_price_uzs=order.unit_price_uzs, total_uzs=order.unit_price_uzs * order.quantity,
                        status=order.status, created_at=order.created_at)


@router.get("/orders", response_model=list[ShopOrderOut])
def list_orders(user: CurrentUser = Depends(require_shop), db: Session = Depends(get_db)):
    """Buyurtmalar: yangisi birinchi."""
    orders = db.scalars(select(Order).where(Order.shop_id == user.shop.id).order_by(Order.id.desc())).all()
    return [order_out(o) for o in orders]


@router.patch("/orders/{order_id}", response_model=ShopOrderOut)
def advance_order(order_id: int, body: OrderStatusIn, user: CurrentUser = Depends(require_shop),
                  db: Session = Depends(get_db)):
    """Buyurtmani oldinga suradi: yangi -> tayyor -> berildi."""
    order = db.get(Order, order_id)
    if order is None or order.shop_id != user.shop.id:
        raise HTTPException(404, "Buyurtma topilmadi.")
    if NEXT_STATUS.get(order.status) != body.status:
        raise HTTPException(409, "Buyurtma holatini faqat ketma-ket o'zgartirish mumkin.")
    order.status = body.status
    order.updated_at = now_tashkent()
    db.commit()
    return order_out(order)


@router.get("/demand", response_model=DemandOut)
def demand(user: CurrentUser = Depends(require_shop), db: Session = Depends(get_db)):
    """"Tumanda talab": kasalliklar bo'yicha faqat umumiy raqamlar."""
    return shop_service.district_demand(db, user.shop)


@router.get("/summary")
def summary(user: CurrentUser = Depends(require_shop), db: Session = Depends(get_db)):
    """Yangi buyurtmalar soni (menyu belgisi uchun)."""
    new = db.scalar(select(func.count(Order.id)).where(Order.shop_id == user.shop.id, Order.status == "new"))
    return {"new_orders": new}
