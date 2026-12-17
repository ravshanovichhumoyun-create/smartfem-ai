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


Intent = Literal["ish_yozish", "xarajat", "savol", "sugorish", "boshqa"]
ExpenseCategory = Literal["o'g'it", "dori", "urug'", "yoqilg'i", "texnika", "ish haqi", "boshqa"]


class AssistantTurn(AiResult):
    """Yagona yordamchining bitta javobi: niyat + shu niyatga kerak maydonlar (qolganlari null).
    description, type va category doim o'zbekcha (bazaga shunday yoziladi); reply va explanation fermer tilida."""
    intent: Intent
    transcript: str | None = Field(description="Fermer aytgan gap so'zma-so'z (ovoz bo'lsa matnga aylantirilgan)")
    field_name: str | None = Field(description="Dala nomi, masalan '2-dala'. Aytilmagan bo'lsa null")
    activity_type: ActivityType | None = Field(description="Faqat ish_yozish uchun, aks holda null")
    description: str | None = Field(description="ish_yozish/xarajat uchun o'zbekcha bitta qisqa gap, pul summasisiz")
    quantity: float | None = Field(description="Miqdor. Aytilmagan bo'lsa null")
    unit: Unit | None = Field(description="Miqdor birligi. Miqdor bo'lmasa null")
    cost_uzs: int | None = Field(ge=0, description="ish_yozish: ishga ketgan jami pul, so'mda. Aytilmagan bo'lsa null")
    amount_uzs: int | None = Field(ge=0, description="xarajat: summa so'mda, aks holda null")
    expense_category: ExpenseCategory | None = Field(description="xarajat: turi, aks holda null")
    reply: str | None = Field(description="savol va boshqa uchun javob matni (fermer tilida), aks holda null")
    explanation: Explanation
    confidence: Confidence


class PlantDiagnosisLocal(PlantDiagnosis):
    """Diagnoz + fermer tiliga tarjimasi (uz bo'lmasa). Asl (o'zbekcha) maydonlar bazaga yoziladi."""
    crop_local: str = Field(description="Ekin nomi fermer tilida")
    disease_local: str = Field(description="Kasallik nomi fermer tilida")
    actions_local: list[str] = Field(description="actions ro'yxatining fermer tilidagi tarjimasi (xuddi shu tartibda)")
    explanation_local: str = Field(description="explanation ning fermer tilidagi tarjimasi")
