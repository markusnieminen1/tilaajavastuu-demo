"""Reads the text layer of an uploaded PDF."""

from io import BytesIO

from pypdf import PdfReader

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_FILES = 10
MAX_PAGES = 10


class UnreadablePdf(Exception):
    pass


def open_pdf(content: bytes) -> PdfReader:
    if not content.startswith(b"%PDF-"):
        raise UnreadablePdf
    # A broken file can make pypdf raise almost any exception.
    try:
        reader = PdfReader(BytesIO(content))
        page_count = len(reader.pages)
    except Exception as error:
        raise UnreadablePdf from error
    if not page_count:
        raise UnreadablePdf
    return reader


def count_pages(content: bytes) -> int:
    return len(open_pdf(content).pages)


def read_pages(content: bytes) -> list[str]:
    reader = open_pdf(content)
    try:
        return [page.extract_text().strip() for page in reader.pages]
    except Exception as error:
        raise UnreadablePdf from error


def read_text(content: bytes) -> str:
    return "\n".join(read_pages(content)).strip()


def pages_without_text(content: bytes) -> list[int]:
    return [number for number, text in enumerate(read_pages(content), start=1) if not text]
