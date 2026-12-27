import uuid
from datetime import UTC, datetime
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas

from app.api.dependencies import get_store
from app.main import app


class MemoryRunStore:
    def __init__(self):
        self.runs = {}

    def create(self, contract_type, code_version):
        run_id = uuid.uuid4()
        self.runs[run_id] = []
        return run_id

    def add(self, run_id, kind, payload):
        event = {"kind": kind, "payload": payload, "created_at": datetime.now(UTC)}
        self.runs[run_id].append(event)

    def events(self, run_id):
        return list(self.runs.get(run_id, []))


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


@pytest.fixture
def client(store):
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()
