"""Writes the example PDFs: uv run python -m examples.generate"""

from datetime import date
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from app.rules.display import LABELS
from app.documents.schemas import DocumentType, TaxCertificateKind, Upload
from examples.cases import CASES
from examples.extract import EXTRACTS, Extract, write_extract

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
# The title of a tax certificate already tells its kind
PDF_LABELS = {name: label for name, label in LABELS.items() if name != "kind"} | {
    "tax_debt": "Verovelka (EUR)",
    "unpaid_premiums": "Erääntyneet maksamattomat maksut (EUR)",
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
        for name, label in PDF_LABELS.items()
        if name in fields and getattr(upload.certificate, name).value is not None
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


# Lines a case leaves out of a document, as a real extract without such entries does
LEFT_OUT = {
    "ote_ilman_merkintoja": ("Konkurssi:", "Selvitystila:", "Saneerausmenettely:", "Poistettu"),
}
# The field of a case that is written on a page of its own
SECOND_PAGE = {"konkurssi_toisella_sivulla": "Konkurssi:"}


def write_lines(canvas: Canvas, lines: list[str], top: int) -> None:
    for index, line in enumerate(lines):
        canvas.drawString(72, top - index * 20, line)


def write_pdf(
    path: Path, upload: Upload, moved: str | None = None, left_out: tuple[str, ...] = ()
) -> None:
    canvas = Canvas(str(path), pagesize=A4, invariant=1)
    draw_watermark(canvas)
    canvas.setFont("Helvetica-Bold", 16)
    canvas.drawString(72, 770, title_of(upload))
    canvas.setFont("Helvetica", 11)
    lines = [line for line in document_lines(upload) if not line.startswith(left_out)]
    later = [line for line in lines if moved and line.startswith(moved)]
    write_lines(canvas, [line for line in lines if line not in later], 730)
    if later:
        canvas.showPage()
        draw_watermark(canvas)
        canvas.setFont("Helvetica", 11)
        write_lines(canvas, later, 770)
    canvas.save()


def write_uploads(
    uploads: list[Upload],
    directory: Path,
    moved: str | None = None,
    left_out: tuple[str, ...] = (),
    extract: Extract | None = None,
) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for upload in uploads:
        path = directory / upload.file
        if extract and upload.check.document_type.value == DocumentType.TRADE_REGISTER:
            write_extract(path, upload, extract, draw_watermark)
        else:
            write_pdf(path, upload, moved, left_out)


if __name__ == "__main__":
    for case, uploads in CASES.items():
        moved, left_out = SECOND_PAGE.get(case), LEFT_OUT.get(case, ())
        write_uploads(uploads, OUTPUT_DIR / case, moved, left_out, EXTRACTS.get(case))
