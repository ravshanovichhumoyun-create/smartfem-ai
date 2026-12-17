"""Hisobotni Agroportal formatida CSV va PDF qilish. Faqat summary_json ishlatiladi: unda moliya yo'q."""
import csv
import io
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.reports import works_text

CSV_HEADERS = ["Xo'jalik", "Fermer", "Viloyat", "Tuman", "Davr", "Dala", "Ekin turi", "Maydon (ga)",
               "Bajarilgan ishlar", "Kutilayotgan hosil (t)"]
STATUS_TEXT = {"draft": "Qoralama", "submitted": "Tumanga yuborilgan", "approved": "Tasdiqlangan",
               "returned": "Qaytarilgan"}
SEVERITY_TEXT = {"low": "past", "medium": "o'rta", "high": "yuqori"}
# Dizayn ranglari (CLAUDE.md 9.1)
PRIMARY, PRIMARY_LIGHT = colors.HexColor("#1F7A4D"), colors.HexColor("#E8F5EE")
TEXT, MUTED, BORDER = colors.HexColor("#1C2421"), colors.HexColor("#6B7570"), colors.HexColor("#DDE3DF")
APOSTROPHES = str.maketrans(dict.fromkeys("ʻʼ‘’", "'"))


def number(value) -> str:
    """Raqamni ortiqcha nolsiz yozadi; yo'q bo'lsa bo'sh."""
    return "" if value is None else f"{value:g}"


def csv_rows(summary: dict) -> list[list[str]]:
    """Har bir dala bitta qator (tuman bo'yicha umumiy CSV ham shuni ishlatadi)."""
    farm = summary["farm"]
    base = [farm["farm_name"], farm["full_name"], farm["region"], farm["district"], summary["period"]]
    rows = [base + [f["name"], f["crop"], number(f["area_ha"]), works_text(f["works"]), number(f["expected_yield_t"])]
            for f in summary["fields"]]
    if summary["other_works"]:
        rows.append(base + ["umumiy", "-", "", works_text(summary["other_works"]), ""])
    return rows


def to_csv(summary: dict) -> str:
    """CSV matni (vergul bilan ajratilgan)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_HEADERS)
    writer.writerows(csv_rows(summary))
    return buffer.getvalue()


@lru_cache
def _fonts() -> tuple[str, str]:
    """reportlab bilan keladigan Vera shriftini ulaydi (o' g' va m³ ni to'g'ri ko'rsatadi)."""
    folder = Path(reportlab.__file__).parent / "fonts"
    pdfmetrics.registerFont(TTFont("Vera", str(folder / "Vera.ttf")))
    pdfmetrics.registerFont(TTFont("Vera-Bold", str(folder / "VeraBd.ttf")))
    return "Vera", "Vera-Bold"


def _styles() -> dict[str, ParagraphStyle]:
    """PDF matn uslublari."""
    regular, bold = _fonts()
    return {
        "title": ParagraphStyle("title", fontName=bold, fontSize=17, leading=22, textColor=PRIMARY),
        "subtitle": ParagraphStyle("subtitle", fontName=regular, fontSize=9.5, leading=13, textColor=MUTED),
        "h2": ParagraphStyle("h2", fontName=bold, fontSize=11.5, leading=15, textColor=TEXT, spaceBefore=10,
                             spaceAfter=5),
        "cell": ParagraphStyle("cell", fontName=regular, fontSize=8.5, leading=11, textColor=TEXT),
        "head": ParagraphStyle("head", fontName=bold, fontSize=8.5, leading=11, textColor=colors.white),
        "note": ParagraphStyle("note", fontName=regular, fontSize=8, leading=11, textColor=MUTED),
    }


def _p(text, style: ParagraphStyle) -> Paragraph:
    """Jadval katagi uchun xavfsiz paragraf (XML belgilari va tutuq belgilari tozalanadi)."""
    return Paragraph(escape(str(text).translate(APOSTROPHES)), style)


def _table(header: list[str], rows: list[list], widths: list[float], s: dict) -> Table:
    """Sarlavhasi yashil, qatorlari navbatma-navbat och yashil jadval."""
    data = [[_p(h, s["head"]) for h in header]] + [[_p(c, s["cell"]) for c in row] for row in rows]
    table = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    style += [("BACKGROUND", (0, i), (-1, i), PRIMARY_LIGHT) for i in range(2, len(data), 2)]
    table.setStyle(TableStyle(style))
    return table


def to_pdf(summary: dict, status: str) -> bytes:
    """Chiroyli A4 PDF: xo'jalik ma'lumoti, dalalar va ishlar, kasalliklar. Moliya kirmaydi."""
    s = _styles()
    farm, totals = summary["farm"], summary["totals"]
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title=f"Oylik hisobot {summary['period']}",
                            author="Agro Platforma")
    story = [
        _p(f"Oylik hisobot: {summary['period']}", s["title"]),
        _p(f"Agroportal formati  |  Holati: {STATUS_TEXT.get(status, status)}  |  "
           f"Tuzilgan: {summary['generated_at']}", s["subtitle"]),
        Spacer(1, 6 * mm),
        _table(["Xo'jalik", "Fermer", "Turi", "Viloyat, tuman"],
               [[farm["farm_name"], farm["full_name"], farm["producer_type"], f"{farm['region']}, {farm['district']}"]],
               [48, 40, 30, 60], s),
        Spacer(1, 3 * mm),
        _table(["Dalalar", "Jami maydon (ga)", "Bajarilgan ishlar", "Kutilayotgan hosil (t)"],
               [[totals["fields"], number(totals["area_ha"]), totals["activities"],
                 number(totals["expected_yield_t"])]], [40, 46, 46, 46], s),
        _p("Dalalar va bajarilgan ishlar", s["h2"]),
    ]
    field_rows = [[f["name"], f["crop"], number(f["area_ha"]), works_text(f["works"]), number(f["expected_yield_t"])]
                  for f in summary["fields"]]
    if summary["other_works"]:
        field_rows.append(["umumiy", "-", "", works_text(summary["other_works"]), ""])
    story.append(_table(["Dala", "Ekin", "Maydon (ga)", "Bajarilgan ishlar", "Kutilayotgan hosil (t)"],
                        field_rows or [["-", "-", "", "Bu oy ish yozilmagan", ""]], [24, 24, 22, 80, 28], s))
    if summary["diagnoses"]:
        story += [_p("Aniqlangan kasalliklar", s["h2"]),
                  _table(["Sana", "Dala", "Ekin", "Kasallik", "Darajasi"],
                         [[d["date"], d["field"] or "-", d["crop"], d["disease"],
                           SEVERITY_TEXT.get(d["severity"], d["severity"])] for d in summary["diagnoses"]],
                         [26, 26, 30, 66, 30], s)]
    story += [Spacer(1, 8 * mm),
              _p("Kutilayotgan hosil o'rtacha hosildorlik bo'yicha taxminiy hisoblangan. "
                 "Moliya ma'lumotlari hisobotga kiritilmaydi.", s["note"]),
              _p("Agro Platforma - startap prototipi", s["note"])]
    doc.build(story)
    return buffer.getvalue()


def to_csv_many(summaries: list[dict]) -> str:
    """Bir nechta hisobot bitta CSV da (tumanning tasdiqlangan hisobotlari). Moliyasiz."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_HEADERS)
    for summary in summaries:
        writer.writerows(csv_rows(summary))
    return buffer.getvalue()
