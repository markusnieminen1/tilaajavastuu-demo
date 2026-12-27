from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter

from app.documents.reading import UnreadablePdf, count_pages, read_text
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
