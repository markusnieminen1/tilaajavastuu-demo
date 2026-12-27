"""Refuses an upload before a run is created."""

import logging

from fastapi import HTTPException, UploadFile

from app.agent.gate import Answer, checks_of, classify_files
from app.documents.reading import (
    MAX_FILE_BYTES,
    MAX_FILES,
    MAX_PAGES,
    UnreadablePdf,
    count_pages,
    read_text,
)
from app.rules.gate import refused_files

NOT_CLASSIFIED = "Asiakirjoja ei voitu tunnistaa juuri nyt. Yritä hetken kuluttua uudelleen."


def check_content(name: str, content: bytes) -> None:
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, f"Tiedosto {name} on yli 5 Mt.")
    try:
        pages = count_pages(content)
        if pages <= MAX_PAGES:
            read_text(content)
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


def classify_uploads(reader, contents: dict[str, bytes]) -> dict[str, Answer]:
    try:
        answers = classify_files(reader, contents)
    # A missing key, the API or an unusable answer: the caller learns none of it.
    except Exception:
        logging.getLogger("uvicorn.error").exception("classifying an upload failed")
        raise HTTPException(503, NOT_CLASSIFIED)
    refused = refused_files(checks_of(answers))
    if refused:
        raise HTTPException(422, "\n".join(f"{file.file}: {file.reason}" for file in refused))
    return answers
