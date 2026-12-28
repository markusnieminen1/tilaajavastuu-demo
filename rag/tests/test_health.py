from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.api.dependencies import get_repo
from app.main import app
from app.repository.chunk_repo import ChunkRepo


def test_healthy(client):
    response = client.get("/api/v1/health")

    assert (response.status_code, response.json()) == (200, {"status": "ok"})


def test_database_down():
    nowhere = create_engine("postgresql+psycopg://postgres:postgres@127.0.0.1:1/none")
    app.dependency_overrides = {get_repo: lambda: ChunkRepo(nowhere)}

    try:
        assert TestClient(app, client=("127.0.0.1", 50000)).get("/api/v1/health").status_code == 503
    finally:
        app.dependency_overrides = {}


def test_tables_missing_is_not_healthy(database):
    app.dependency_overrides = {get_repo: lambda: ChunkRepo(database)}

    try:
        assert TestClient(app, client=("127.0.0.1", 50000)).get("/api/v1/health").status_code == 503
    finally:
        app.dependency_overrides = {}
