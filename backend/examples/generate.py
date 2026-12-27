"""Writes the example PDFs: uv run python -m examples.generate"""

from datetime import date
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from app.documents.schemas import DocumentType, TaxCertificateKind, Upload
from examples.cases import CASES

OUTPUT_DIR = Path(__file__).resolve().parent / "pdf"

TITLES = {
    DocumentType.ACCIDENT_INSURANCE: "Todistus työtapaturma- ja ammattitautivakuutuksesta",
    DocumentType.PENSION_INSURANCE: "Todistus työeläkevakuutuksesta",
    DocumentType.TRADE_REGISTER: "Kaupparekisteriote",
    DocumentType.OTHER: "Lasku",
}
TAX_TITLES = {
    TaxCertificateKind.TAXES_PAID: "Todistus verojen maksamisesta",
    TaxCertificateKind.TAX_DEBT: "Verovelkatodistus",
}
LABELS = {
    "company_name": "Yritys",
    "business_id": "Y-tunnus",
    "issued_on": "Päiväys",
    "insured": "Vakuutus otettu",
    "valid_from": "Voimassa alkaen",
    "valid_until": "Voimassa asti",
    "until_further_notice": "Voimassa toistaiseksi",
    "tax_debt": "Verovelka (EUR)",
    "returns_missing": "Veroilmoituksia puuttuu",
    "payment_arrangement": "Maksujärjestely",
    "unpaid_premiums": "Erääntyneet maksamattomat maksut (EUR)",
    "payment_agreement": "Maksusopimus",
    "bankruptcy": "Konkurssi",
    "liquidation": "Selvitystila",
    "restructuring": "Saneerausmenettely",
    "removed": "Poistettu rekisteristä",
}


def format_value(value) -> str:
    if isinstance(value, bool):
        return "Kyllä" if value else "Ei"
    if isinstance(value, date):
        return f"{value.day}.{value.month}.{value.year}"
    return str(value)


def title_of(upload: Upload) -> str:
    document_type = upload.check.document_type.value
    if document_type == DocumentType.TAX:
        return TAX_TITLES[upload.certificate.kind.value]
    return TITLES[document_type]


def document_lines(upload: Upload) -> list[str]:
    issuer = f"Antaja: {upload.check.issuer.value}"
    if upload.certificate is None:
        return [issuer]
    fields = type(upload.certificate).model_fields
    return [issuer] + [
        f"{label}: {format_value(getattr(upload.certificate, name).value)}"
        for name, label in LABELS.items()
        if name in fields
    ]


def draw_watermark(canvas: Canvas) -> None:
    width, height = A4
    canvas.saveState()
    canvas.setFillGray(0.85)
    canvas.setFont("Helvetica-Bold", 90)
    canvas.translate(width / 2, height / 2)
    canvas.rotate(45)
    canvas.drawCentredString(0, 0, "ESIMERKKI")
    canvas.restoreState()


def write_pdf(path: Path, upload: Upload) -> None:
    canvas = Canvas(str(path), pagesize=A4, invariant=1)
    draw_watermark(canvas)
    canvas.setFont("Helvetica-Bold", 16)
    canvas.drawString(72, 770, title_of(upload))
    canvas.setFont("Helvetica", 11)
    for index, line in enumerate(document_lines(upload)):
        canvas.drawString(72, 730 - index * 20, line)
    canvas.save()


def write_uploads(uploads: list[Upload], directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for upload in uploads:
        write_pdf(directory / upload.file, upload)


if __name__ == "__main__":
    for case, uploads in CASES.items():
        write_uploads(uploads, OUTPUT_DIR / case)
