"""Refuses an upload before a run is created."""

import logging

from fastapi import HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

from app.agent.gate import Answer, checks_of, classify_files
from app.documents.reading import (
    MAX_FILE_BYTES,
    MAX_FILES,
    MAX_PAGES,
    UnreadablePdf,
    count_pages,
    read_text,
)
from app.documents.schemas import RejectedFile
from app.rules.gate import refused_files

NOT_CLASSIFIED = "Asiakirjoja ei voitu tunnistaa juuri nyt. Yritä hetken kuluttua uudelleen."


class FilesRefused(HTTPException):
    """A refusal that names the files at fault, so that the upload page can mark them."""

    def __init__(self, status_code: int, files: list[RejectedFile], detail: str):
        super().__init__(status_code, detail)
        self.files = files


def answer_files_refused(request: Request, refusal: FilesRefused) -> JSONResponse:
    files = [file.model_dump() for file in refusal.files]
    return JSONResponse({"detail": refusal.detail, "files": files}, refusal.status_code)


def refuse_file(status_code: int, name: str, reason: str, detail: str) -> FilesRefused:
    return FilesRefused(status_code, [RejectedFile(file=name, reason=reason)], detail)


def check_content(name: str, content: bytes) -> None:
    if len(content) > MAX_FILE_BYTES:
        raise refuse_file(413, name, "Tiedosto on yli 5 Mt.", f"Tiedosto {name} on yli 5 Mt.")
    try:
        pages = count_pages(content)
        if pages <= MAX_PAGES:
            read_text(content)
    except UnreadablePdf:
        reason = "Tiedosto ei ole luettava PDF."
        raise refuse_file(415, name, reason, f"Tiedosto {name} ei ole luettava PDF.")
    if pages > MAX_PAGES:
        reason = f"Tiedostossa on yli {MAX_PAGES} sivua."
        raise refuse_file(415, name, reason, f"Tiedostossa {name} on yli {MAX_PAGES} sivua.")


def read_uploads(files: list[UploadFile]) -> dict[str, bytes]:
    if len(files) > MAX_FILES:
        raise HTTPException(413, f"Voit lähettää enintään {MAX_FILES} tiedostoa.")
    contents = {}
    for file in files:
        if file.filename in contents:
            reason = "Kahdella tiedostolla on sama nimi."
            detail = f"Kahdella tiedostolla on sama nimi: {file.filename}."
            raise refuse_file(422, file.filename, reason, detail)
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
        detail = "\n".join(f"{file.file}: {file.reason}" for file in refused)
        raise FilesRefused(422, refused, detail)
    return answers
