import uuid
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import OperationalError

from app.api.dependencies import (
    get_chat,
    get_document_texts,
    get_law_search,
    get_reader,
    get_store,
    get_verifier,
)
from app.config import database_url
from app.documents.reading import read_text
from app.documents.schemas import Extraction, ModelCall
from app.documents.texts import DocumentTexts
from app.llm.chat import ClaudeChat
from app.main import app
from app.rules.common import MIN_CONFIDENCE
from app.documents.schemas import Extracted
from examples.cases import CASES
from examples.generate import OUTPUT_DIR
from fakes import FakeClaude, FakeRag

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


class MemoryRunStore:
    def __init__(self):
        self.runs = {}

    def create(self, code_version):
        run_id = uuid.uuid4()
        self.runs[run_id] = []
        return run_id

    def add(self, run_id, kind, payload):
        event = {"kind": kind, "payload": payload, "created_at": datetime.now(UTC)}
        self.runs[run_id].append(event)

    def events(self, run_id):
        return list(self.runs.get(run_id, []))


def unsure(value) -> Extracted:
    return Extracted(value=value, confidence=MIN_CONFIDENCE - 0.01)


def make_pdf(text: str = "", pages: int = 1) -> bytes:
    buffer = BytesIO()
    canvas = Canvas(buffer, invariant=1)
    for _ in range(pages):
        if text:
            canvas.drawString(72, 700, text)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


@pytest.fixture
def store():
    return MemoryRunStore()


class FixedReader:
    """Stands in for the model: answers with the data each example PDF was written from."""

    def __init__(self):
        self.uploads = {}
        self.default = None

    def knows(self, content: bytes, upload):
        self.knows_text(read_text(content), upload)

    def knows_text(self, text: str, upload):
        self.uploads[text] = upload

    def extract(self, text):
        return Extraction(certificate=self._upload(text).certificate), self._call()

    def classify(self, text):
        return self._upload(text).check, self._call()

    def _upload(self, text):
        return self.uploads.get(text) or self.default or self.uploads[text]

    def _call(self):
        return ModelCall(
            output={}, model="fixed", prompt_version="test", input_tokens=0, output_tokens=0
        )


class FixedVerifier:
    """Gets the PDF itself, and answers from the fixed reader by its text."""

    def __init__(self, reader):
        self.reader = reader

    def extract(self, content):
        return self.reader.extract(read_text(content))

    def classify(self, content):
        return self.reader.classify(read_text(content))


def example_files(case: str) -> dict[str, bytes]:
    return {u.file: (OUTPUT_DIR / case / u.file).read_bytes() for u in CASES[case]}


@pytest.fixture
def reader():
    reader = FixedReader()
    for case, uploads in CASES.items():
        for upload in uploads:
            reader.knows(example_files(case)[upload.file], upload)
    return reader


@pytest.fixture
def verifier(reader):
    return FixedVerifier(reader)


@pytest.fixture
def texts():
    return DocumentTexts()


@pytest.fixture
def client(store, reader, verifier, texts):
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_reader] = lambda: reader
    app.dependency_overrides[get_verifier] = lambda: verifier
    app.dependency_overrides[get_document_texts] = lambda: texts
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def claude():
    return FakeClaude()


@pytest.fixture
def rag():
    return FakeRag()


@pytest.fixture
def chat_client(client, claude, rag):
    app.dependency_overrides[get_chat] = lambda: ClaudeChat(claude)
    app.dependency_overrides[get_law_search] = rag.law_search
    return client


@pytest.fixture
def engine(monkeypatch):
    server = create_engine(database_url(), isolation_level="AUTOCOMMIT")
    name = f"test_{uuid.uuid4().hex}"
    try:
        with server.connect() as connection:
            connection.execute(text(f"CREATE DATABASE {name}"))
    except OperationalError:
        pytest.skip("PostgreSQL is not running: docker compose -f local/docker-compose.yml up -d db")

    url = make_url(database_url()).set(database=name).render_as_string(hide_password=False)
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config(ALEMBIC_INI), "head")
    test_engine = create_engine(url)
    yield test_engine

    test_engine.dispose()
    with server.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name}"))
    server.dispose()
