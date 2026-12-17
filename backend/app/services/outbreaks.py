"""Kasallik tarqalishini kuzatish: tumanda 14 kunda 3+ fermerda bir xil kasallik -> ogohlantirish (alerts)."""
from datetime import timedelta

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.db import now_tashkent
from app.models import Alert, Diagnosis, District, Farmer
from app.services.gemini import NO_PLANT

WINDOW = timedelta(days=14)
THRESHOLD = 3  # shuncha fermerda bo'lsa ogohlantirish chiqadi
HIGH_FROM = 5  # shuncha fermerdan boshlab daraja "high"
MIN_CONFIDENCE = 0.5  # juda noaniq diagnozlar hisobga olinmaydi
NOT_DISEASES = {"sog'lom", NO_PLANT}
SEVERITY_STATUS = {"high": "red", "medium": "yellow"}
STATUS_RANK = {"green": 0, "yellow": 1, "red": 2}


def is_disease(name: str) -> bool:
    """Bu haqiqiy kasallikmi ("sog'lom" yoki "o'simlik topilmadi" emas)."""
    return name.strip().lower() not in NOT_DISEASES


def raise_farmer_status(farmer: Farmer, severity: str) -> None:
    """Og'ir kasallik topilsa, fermer holatini sariq/qizilga ko'taradi (pasaytirmaydi)."""
    new_status = SEVERITY_STATUS.get(severity)
    if new_status and STATUS_RANK[new_status] > STATUS_RANK[farmer.status]:
        farmer.status = new_status


def check_outbreak(db: Session, district: District, disease: str) -> Alert | None:
    """Tumanda shu kasallik 14 kunda nechta fermerda topilganini sanaydi (bitta fermer ko'p rasm yuborsa
    ham bitta hisoblanadi). Chegaradan oshsa ogohlantirish yaratadi yoki borini yangilaydi."""
    disease = disease.strip().lower()
    since = now_tashkent() - WINDOW
    farmers = db.scalar(
        select(func.count(distinct(Diagnosis.farmer_id)))
        .join(Farmer, Farmer.id == Diagnosis.farmer_id)
        .where(Farmer.district_id == district.id, func.lower(Diagnosis.disease) == disease,
               Diagnosis.created_at >= since, Diagnosis.confidence >= MIN_CONFIDENCE))
    if farmers < THRESHOLD:
        return None

    alert = db.scalar(select(Alert).where(Alert.district_id == district.id, Alert.type == "disease",
                                          Alert.disease == disease, Alert.created_at >= since)
                      .order_by(Alert.id.desc()))
    if alert is None:
        alert = Alert(district_id=district.id, type="disease", disease=disease)
        db.add(alert)
    message = (f"{district.name}: so'nggi 14 kunda {farmers} ta fermerda {disease} aniqlandi. "
               f"Dalalarni tekshirish va profilaktika tavsiya etiladi.")
    if alert.message != message:  # yangi fermer qo'shildi: ogohlantirish yangilanadi va yuqoriga chiqadi
        alert.message = message
        alert.level = "high" if farmers >= HIGH_FROM else "medium"
        alert.status = "open"  # yangi holat chiqdi: tuman xodimi qaytadan ko'rishi kerak
        alert.created_at = now_tashkent()
    db.flush()
    return alert
