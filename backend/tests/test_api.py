import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

CHUNK_URL = "/api/v1/chunks/550e8400-e29b-41d4-a716-446655440000"


def test_health_reports_ok():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("POST", "/api/v1/chunks"),
        ("DELETE", CHUNK_URL),
        ("DELETE", "/api/v1/chunks?source=laki"),
        ("POST", "/api/v1/search/semantic"),
        ("POST", "/api/v1/search/keyword"),
    ],
)
def test_unfinished_route_answers_not_implemented(method, url):
    assert client.request(method, url).status_code == 501


@pytest.mark.parametrize(
    "url",
    ["/api/v1/chunks/not-a-uuid", "/api/v1/chunks", "/api/v1/chunks?source="],
)
def test_delete_rejects_invalid_input(url):
    assert client.delete(url).status_code == 422
