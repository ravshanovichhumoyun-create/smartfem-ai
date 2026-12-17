"""Fermer diagnozlari: tarix va yangi rasm (AI tahlil + saqlash + tuman ogohlantirishi + chegirma)."""
import json
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import own_farmer
from app.models import Diagnosis, Farmer
from app.routers.ai import image_type, read_file
from app.routers.farmer_data import own_field
from app.schemas import AlertOut, DiagnosisOut, DiagnosisSavedOut
from app.services import gemini, outbreaks
from app.services.partners import medicine_offer

router = APIRouter(prefix="/api/farmers/{farmer_id}/diagnoses", tags=["fermer kabineti"])

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "diagnoses"
EXTENSIONS = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/heic": "heic"}


def save_image(content: bytes, mime_type: str) -> str:
    """Rasmni uploads/diagnoses/ ga tasodifiy nom bilan saqlaydi, backend/ ga nisbatan yo'lini qaytaradi."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / f"{uuid.uuid4().hex}.{EXTENSIONS[mime_type]}"
    path.write_bytes(content)
    return str(path.relative_to(UPLOAD_DIR.parents[1]))


@router.get("", response_model=list[DiagnosisOut])
def list_diagnoses(farmer: Farmer = Depends(own_farmer), db: Session = Depends(get_db)):
    """AI diagnozlar tarixi, yangisi birinchi."""
    return db.scalars(select(Diagnosis).where(Diagnosis.farmer_id == farmer.id)
                      .order_by(Diagnosis.created_at.desc(), Diagnosis.id.desc())).all()


@router.post("", response_model=DiagnosisSavedOut, status_code=201)
def create_diagnosis(
    image: Annotated[UploadFile, File(description="O'simlik rasmi")],
    field_id: Annotated[int | None, Form()] = None,
    crop_hint: Annotated[str | None, Form(max_length=50)] = None,
    farmer: Farmer = Depends(own_farmer),
    db: Session = Depends(get_db),
):
    """Rasmni AI'ga beradi va natijani saqlaydi. Tumanda 14 kunda 3+ fermerda shu kasallik bo'lsa,
    ogohlantirish yoziladi. Kasallik topilsa, yaqin do'kondagi dori chegirmasi qo'shiladi."""
    content = read_file(image)
    mime_type = image_type(content)
    field = own_field(farmer, field_id)
    result = gemini.diagnose_plant(content, mime_type, crop_hint or (field.crop if field else None))

    diagnosis = Diagnosis(
        farmer_id=farmer.id, field_id=field.id if field else None, crop=result.crop, disease=result.disease,
        confidence=result.confidence, severity=result.severity,
        actions_json=json.dumps(result.actions, ensure_ascii=False), escalate=result.escalate,
        explanation=result.explanation,
        image_path=save_image(content, mime_type))
    db.add(diagnosis)
    db.flush()

    alert, offer = None, None
    if outbreaks.is_disease(result.disease):
        outbreaks.raise_farmer_status(farmer, result.severity)
        alert = outbreaks.check_outbreak(db, farmer.district, result.disease)
        offer = medicine_offer(db, farmer)
    db.commit()
    return DiagnosisSavedOut(**DiagnosisOut.model_validate(diagnosis).model_dump(),
                             explanation=result.explanation,
                             alert=AlertOut.model_validate(alert) if alert else None, partner_offer=offer)
