from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from app.documents import reading
from app.documents.reading import (
    UnreadablePdf,
    count_pages,
    page_texts,
    pages_without_text,
    read_text,
)
from conftest import make_pdf


def encrypted_pdf():
    writer = PdfWriter(clone_from=PdfReader(BytesIO(make_pdf("salaista"))))
    writer.encrypt("salasana")
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_reads_the_text_of_every_page():
    assert read_text(make_pdf("Y-tunnus: 1234567-8", pages=2)).count("1234567-8") == 2


def test_page_without_text_reads_as_empty():
    assert read_text(make_pdf()) == ""


def mixed_pdf():
    """A page of text, then a drawing without text, like a scan, then an empty page."""
    buffer = BytesIO()
    canvas = Canvas(buffer, invariant=1)
    canvas.drawString(72, 700, "teksti")
    canvas.showPage()
    canvas.rect(72, 72, 100, 100, fill=1)
    canvas.showPage()
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("content", "pages"),
    [(make_pdf("teksti", pages=2), []), (mixed_pdf(), [2]), (make_pdf(), [])],
    ids=["all text", "one drawn without text", "empty page"],
)
def test_names_the_pages_without_text(content, pages):
    assert pages_without_text(content) == pages


def test_page_texts_has_every_page_in_order():
    assert page_texts(mixed_pdf()) == ["teksti", "", ""]


def test_page_texts_can_be_saved_in_postgresql(monkeypatch):
    monkeypatch.setattr(reading, "read_pages", lambda content: [(None, "a\0b"), (None, "\0 \0")])

    assert page_texts(b"") == ["ab", ""]


def test_counts_pages():
    assert count_pages(make_pdf(pages=3)) == 3


@pytest.mark.parametrize(
    "content",
    [b"", b"hello", b"%PDF-1.4\nnot really a pdf", encrypted_pdf()],
    ids=["empty", "text", "broken", "encrypted"],
)
def test_unreadable_file_is_refused(content):
    with pytest.raises(UnreadablePdf):
        count_pages(content)
