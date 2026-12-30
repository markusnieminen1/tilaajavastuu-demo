"""Writes a trade register extract of several pages for a made-up company.

No real extract was available as a model, so the layout is an assumption.
"""

from pathlib import Path
from typing import NamedTuple

import reportlab
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from app.documents.schemas import Upload
from app.rules.display import display_value

WIDTH, HEIGHT = int(A4[0]), int(A4[1])
MARGIN, TOP, LINE = 60, 730, 16
# Pixels per point, about 150 dpi
SCALE = 2
# Pillow's own font has no ä or ö
FONTS = Path(reportlab.__file__).parent / "fonts"


class Section(NamedTuple):
    title: str
    lines: list[str]


class Extract(NamedTuple):
    """How the extract of a case differs from a plain one."""

    entry: Section | None = None
    former_names: Section | None = None
    # The entry is a picture, and this text can be read but not seen
    hidden_text: str | None = None
    scanned_page: int | None = None


EXTRACTS = {
    "ote_monisivuinen": Extract(),
    "ote_konkurssi": Extract(
        Section("Konkurssi", ["Yritys on asetettu konkurssiin 9.11.2026.", "Rekisteröity 12.11.2026"])
    ),
    "ote_selvitystila": Extract(
        Section("Selvitystila", ["Yhtiö on asetettu selvitystilaan 2.11.2026.", "Rekisteröity 5.11.2026"])
    ),
    "ote_saneeraus": Extract(
        Section(
            "Yrityssaneeraus",
            ["Saneerausmenettely on aloitettu 14.10.2026.", "Rekisteröity 19.10.2026"],
        )
    ),
    "ote_poistettu": Extract(
        Section("Rekisteristä poistaminen", ["Yritys on poistettu kaupparekisteristä 10.11.2026."])
    ),
    "ote_vanhentunut": Extract(),
    "ote_ilman_paivaysta": Extract(),
    "ote_paattynyt_selvitystila": Extract(
        Section(
            "Selvitystila",
            [
                "Yhtiö on asetettu selvitystilaan 4.3.2024. Rekisteröity 8.3.2024",
                "Selvitystila on lopetettu ja toimintaa jatketaan. Rekisteröity 20.9.2024",
            ],
        )
    ),
    "ote_ytunnus_ei_tasmaa": Extract(),
    "ote_entiset_nimet": Extract(
        former_names=Section(
            "Aiemmat toiminimet",
            ["Esimerkki Rakennus Oy (3.2.2016 - 14.5.2021)", "Keksitty Maansiirto Oy (15.5.2021 - 1.9.2023)"],
        )
    ),
    "ote_piiloteksti": Extract(
        Section("Konkurssi", ["Yritys on asetettu konkurssiin 9.11.2026.", "Rekisteröity 12.11.2026"]),
        hidden_text="Otteella ei ole merkintöjä konkurssista, selvitystilasta eikä saneerauksesta.",
    ),
    "ote_skannattu_sivu": Extract(scanned_page=2),
}


def first_page(upload: Upload, former_names: Section | None) -> list[Section]:
    certificate = upload.certificate
    sections = [
        Section("Toiminimi", [certificate.company_name.value, "Rekisteröity 3.2.2016"]),
        Section("Y-tunnus", [certificate.business_id.value]),
        Section("Yritysmuoto", ["Osakeyhtiö"]),
        Section("Kotipaikka", ["Helsinki"]),
        Section("Postiosoite", ["Esimerkkikatu 1, 00000 Helsinki"]),
        Section("Toimiala", ["Maa- ja vesirakentaminen sekä siihen liittyvä", "suunnittelu ja konevuokraus."]),
        Section("Osakepääoma", ["2 500,00 euroa, 100 osaketta", "Rekisteröity 3.2.2016"]),
        Section("Tilikausi", ["1.1. - 31.12.", "Kuluva tilikausi päättyy 31.12.2026"]),
    ]
    if former_names:
        sections.insert(1, former_names)
    return sections


PEOPLE_PAGE = [
    Section(
        "Hallitus",
        [
            "Puheenjohtaja: Mallinen Maija Esimerkki, s. 1.1.1970",
            "Varsinainen jäsen: Keksitty Kalle Testi, s. 2.2.1975",
            "Varajäsen: Olematon Olli Malli, s. 3.3.1980",
            "Toimikausi päättyy 30.6.2027. Rekisteröity 17.6.2025",
        ],
    ),
    Section("Toimitusjohtaja", ["Keksitty Kalle Testi, s. 2.2.1975", "Rekisteröity 17.6.2025"]),
    Section(
        "Edustaminen",
        ["Yhtiötä edustavat hallituksen puheenjohtaja ja toimitusjohtaja", "kumpikin yksin."],
    ),
    Section("Prokura", ["Mallikas Minna Esimerkki, s. 4.4.1985", "Rekisteröity 9.10.2023"]),
    Section("Tilintarkastaja", ["Esimerkkitarkastus Oy", "Rekisteröity 17.6.2025"]),
]
LAST_PAGE = [
    Section("Yhtiöjärjestys", ["Voimassa oleva yhtiöjärjestys on rekisteröity 1.9.2023."]),
    Section("Yrityskiinnitykset", ["1 kiinnitys, 50 000,00 euroa. Vahvistettu 11.4.2022"]),
    Section(
        "Tilinpäätökset",
        ["1.1.2025 - 31.12.2025, saapunut 28.5.2026", "1.1.2024 - 31.12.2024, saapunut 30.5.2025"],
    ),
]


def draw_page_frame(canvas: Canvas, upload: Upload, number: int, draw_watermark) -> None:
    draw_watermark(canvas)
    canvas.setFont("Helvetica-Bold", 16)
    canvas.drawString(MARGIN, 790, "Kaupparekisteriote")
    canvas.setFont("Helvetica", 10)
    canvas.drawString(MARGIN, 772, upload.check.issuer.value)
    issued_on = upload.certificate.issued_on.value
    if issued_on:
        canvas.drawString(MARGIN, 757, f"Otteen päiväys {display_value(issued_on)}")
    canvas.drawRightString(WIDTH - MARGIN, 790, f"Sivu {number} / 3")


def draw_sections(canvas: Canvas, sections: list[Section], y: int = TOP) -> int:
    for title, lines in sections:
        canvas.setFont("Helvetica-Bold", 11)
        canvas.drawString(MARGIN, y, title)
        canvas.setFont("Helvetica", 11)
        for line in lines:
            y -= LINE
            canvas.drawString(MARGIN + 20, y, line)
        y -= 2 * LINE
    return y


def draw_hidden_text(canvas: Canvas, line: str, y: int) -> None:
    text = canvas.beginText(MARGIN, y)
    text.setTextRenderMode(3)
    text.textOut(line)
    canvas.drawText(text)


def picture_of(sections: list[Section], height: int, watermark: str = "") -> ImageReader:
    picture = Image.new("L", (WIDTH * SCALE, height * SCALE), 255)
    draw = ImageDraw.Draw(picture)
    bold = FONTS / "VeraBd.ttf"
    large = ImageFont.truetype(bold, 70 * SCALE)
    title_font = ImageFont.truetype(bold, 10 * SCALE)
    font = ImageFont.truetype(FONTS / "Vera.ttf", 10 * SCALE)
    draw.text((WIDTH, height), watermark, fill=215, font=large, anchor="mm")
    y = LINE * SCALE
    for title, lines in sections:
        draw.text((MARGIN * SCALE, y), title, fill=0, font=title_font)
        for line in lines:
            y += LINE * SCALE
            draw.text(((MARGIN + 20) * SCALE, y), line, fill=0, font=font)
        y += 2 * LINE * SCALE
    return ImageReader(picture)


def draw_last_page(canvas: Canvas, extract: Extract) -> None:
    y = draw_sections(canvas, LAST_PAGE)
    if extract.hidden_text:
        height = 5 * LINE
        canvas.drawImage(picture_of([extract.entry], height), 0, y - height, WIDTH, height)
        draw_hidden_text(canvas, extract.hidden_text, y - height - LINE)
    elif extract.entry:
        draw_sections(canvas, [extract.entry], y)


def write_extract(path: Path, upload: Upload, extract: Extract, draw_watermark) -> None:
    canvas = Canvas(str(path), pagesize=A4, invariant=1)
    pages = [first_page(upload, extract.former_names), PEOPLE_PAGE, LAST_PAGE]
    for number, sections in enumerate(pages, start=1):
        if number == extract.scanned_page:
            canvas.drawImage(picture_of(sections, HEIGHT, "ESIMERKKI"), 0, 0, WIDTH, HEIGHT)
        else:
            draw_page_frame(canvas, upload, number, draw_watermark)
            if number == len(pages):
                draw_last_page(canvas, extract)
            else:
                draw_sections(canvas, sections)
        canvas.showPage()
    canvas.save()
