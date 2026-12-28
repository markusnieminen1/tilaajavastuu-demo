import os
import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import OperationalError

from app.api.dependencies import get_embedder, get_repo
from app.config import database_url
from app.main import app
from app.repository.chunk_repo import ChunkRepo
from app.services.embeddings import EmbeddingError

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture(autouse=True)
def no_real_key(monkeypatch):
    monkeypatch.delenv("FEATHERLESS_API_KEY", raising=False)


class FakeEmbedder:
    """Gives each text the vector a test chose for it, so that the closeness is known."""

    def __init__(self):
        self.model = "fake-model"
        self.vectors = {}
        self.broken = False

    def embed_documents(self, texts):
        return [self.embed_query(item) for item in texts]

    def embed_query(self, query):
        if self.broken:
            raise EmbeddingError("provider down")
        return self.vectors.get(query, [1.0, 0.0, 0.0])


def unavailable(reason):
    # In CI the database has to be there, so a skip would hide a broken job.
    if os.environ.get("CI"):
        pytest.fail(reason)
    pytest.skip(reason)


@pytest.fixture
def database(monkeypatch):
    """An empty database with pgvector available, and no tables yet."""
    server = create_engine(database_url(), isolation_level="AUTOCOMMIT")
    name = f"test_{uuid.uuid4().hex}"
    try:
        with server.connect() as connection:
            query = text("SELECT count(*) FROM pg_available_extensions WHERE name = 'vector'")
            if not connection.execute(query).scalar_one():
                unavailable("PostgreSQL has no pgvector: use the pgvector/pgvector:pg17 image")
            connection.execute(text(f"CREATE DATABASE {name}"))
    except OperationalError:
        unavailable("PostgreSQL is not running: docker compose -f local/docker-compose.yml up -d db")

    url = make_url(database_url()).set(database=name).render_as_string(hide_password=False)
    monkeypatch.setenv("RAG_DATABASE_URL", url)
    engine = create_engine(url)
    yield engine

    engine.dispose()
    with server.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
    server.dispose()


@pytest.fixture
def engine(database):
    command.upgrade(Config(ALEMBIC_INI), "head")
    return database


@pytest.fixture
def repo(engine):
    return ChunkRepo(engine)


@pytest.fixture
def embedder():
    return FakeEmbedder()


@pytest.fixture
def client(repo, embedder):
    app.dependency_overrides = {get_repo: lambda: repo, get_embedder: lambda: embedder}
    yield TestClient(app, client=("127.0.0.1", 50000))
    app.dependency_overrides = {}
