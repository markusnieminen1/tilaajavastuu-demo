"""Reads the text layer of an uploaded PDF."""

from io import BytesIO

from pypdf import PageObject, PdfReader

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_FILES = 10
MAX_PAGES = 10
# PDF operators that put something on the page: text, shapes, images
MARKS = {b"Tj", b"TJ", b"'", b'"', b"S", b"s", b"f", b"F", b"f*", b"B", b"B*", b"b", b"b*", b"sh", b"Do", b"INLINE IMAGE"}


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


def read_pages(content: bytes) -> list[tuple[PageObject, str]]:
    reader = open_pdf(content)
    try:
        return [(page, page.extract_text().strip()) for page in reader.pages]
    except Exception as error:
        raise UnreadablePdf from error


def is_empty(page: PageObject) -> bool:
    """A printout often ends in a page with nothing on it, which hides nothing."""
    content = page.get_contents()
    return content is None or not any(operator in MARKS for _, operator in content.operations)


def read_text(content: bytes) -> str:
    return "\n".join(text for _, text in read_pages(content)).strip()


def page_texts(content: bytes) -> list[str]:
    # A quote from a page is saved with the answer, and PostgreSQL saves no NUL
    return [text.replace("\0", "").strip() for _, text in read_pages(content)]


def pages_without_text(content: bytes) -> list[int]:
    pages = enumerate(read_pages(content), start=1)
    return [number for number, (page, text) in pages if not text and not is_empty(page)]
