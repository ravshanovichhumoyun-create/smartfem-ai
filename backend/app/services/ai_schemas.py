"""AI javoblari shakli. Shu modellar Gemini'ga response_schema bo'lib ham, API javobi bo'lib ham ketadi."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, computed_field

ESCALATE_BELOW = 0.75  # ishonch shundan past bo'lsa, agronomga yuborish tavsiya etiladi

ActivityType = Literal[
    "sug'orish", "o'g'itlash", "dorilash", "kultivatsiya", "o'toq qilish", "ekish", "hosil yig'ish", "boshqa",
]
Unit = Literal["kg", "litr", "m³", "ga", "soat", "kishi-kun", "dona"]
Severity = Literal["low", "medium", "high"]
Explanation = Annotated[str, Field(description="Natija uchun qisqa izoh, 1-2 gap")]
Confidence = Annotated[float, Field(ge=0, le=1, description="Natijaga ishonch, 0 dan 1 gacha")]


class AiResult(BaseModel):
    """Umumiy asos: escalate'ni AI emas, server confidence bo'yicha hisoblaydi."""

    @computed_field
    @property
    def escalate(self) -> bool:
        """Ishonch past bo'lsa True."""
        return self.confidence < ESCALATE_BELOW


class ParsedActivity(AiResult):
    """Ovoz yoki matndan ajratib olingan dala ishi."""
    raw_text: str = Field(description="Fermer aytgan gap, so'zma-so'z")
    field_name: str | None = Field(description="Dala nomi, masalan '2-dala'. Aytilmagan bo'lsa null")
    type: ActivityType
    description: str = Field(description="Ish haqida bitta qisqa gap, pul summasisiz")
    quantity: float | None = Field(description="Miqdor. Aytilmagan bo'lsa null")
    unit: Unit | None = Field(description="Miqdor birligi. Miqdor bo'lmasa null")
    cost_uzs: int | None = Field(ge=0, description="Jami xarajat, so'mda. Aytilmagan bo'lsa null")
    explanation: Explanation
    confidence: Confidence


class PlantDiagnosis(AiResult):
    """Rasm bo'yicha o'simlik diagnozi."""
    is_plant: bool = Field(description="Rasmda o'simlik aniq ko'rinadimi")
    crop: str = Field(description="Ekin nomi, kichik harfda")
    disease: str = Field(description="Kasallik yoki zararkunanda nomi, kichik harfda")
    severity: Severity
    actions: list[str] = Field(description="Fermer bajaradigan amaliy qadamlar")
    explanation: Explanation
    confidence: Confidence


class AgronomistAnswer(AiResult):
    """Agronom savoliga javob."""
    answer: str = Field(description="Amaliy javob, 5-6 jumla")
    explanation: Explanation
    confidence: Confidence
