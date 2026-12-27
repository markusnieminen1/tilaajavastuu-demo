"""Refuses an upload before a run is created."""

from fastapi import HTTPException, UploadFile

from app.documents.reading import (
    MAX_FILE_BYTES,
    MAX_FILES,
    MAX_PAGES,
    UnreadablePdf,
    count_pages,
)


def check_content(name: str, content: bytes) -> None:
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, f"Tiedosto {name} on yli 5 Mt.")
    try:
        pages = count_pages(content)
    except UnreadablePdf:
        raise HTTPException(415, f"Tiedosto {name} ei ole luettava PDF.")
    if pages > MAX_PAGES:
        raise HTTPException(415, f"Tiedostossa {name} on yli {MAX_PAGES} sivua.")


def read_uploads(files: list[UploadFile]) -> dict[str, bytes]:
    if len(files) > MAX_FILES:
        raise HTTPException(413, f"Voit lähettää enintään {MAX_FILES} tiedostoa.")
    contents = {}
    for file in files:
        if file.filename in contents:
            raise HTTPException(422, f"Kahdella tiedostolla on sama nimi: {file.filename}.")
        content = file.file.read(MAX_FILE_BYTES + 1)
        check_content(file.filename, content)
        contents[file.filename] = content
    return contents
