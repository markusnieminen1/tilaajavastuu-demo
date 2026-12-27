"""Asks the checker what each file is, before there is a run."""

from concurrent.futures import ThreadPoolExecutor

from app.documents.reading import read_text
from app.documents.schemas import FileCheck, ModelCall

Answer = tuple[FileCheck, ModelCall]


def classify_files(reader, files: dict[str, bytes]) -> dict[str, Answer | None]:
    """None for a file without text, which no model is asked about."""
    texts = {name: read_text(content) for name, content in files.items()}
    with ThreadPoolExecutor() as pool:
        asked = {name: pool.submit(reader.classify, text) for name, text in texts.items() if text}
    return {name: asked[name].result() if name in asked else None for name in files}


def checks_of(answers: dict[str, Answer | None]) -> dict[str, FileCheck | None]:
    return {name: answer[0] if answer else None for name, answer in answers.items()}
