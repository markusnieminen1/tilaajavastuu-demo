import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

def test_health_reports_ok():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["chunks", "search/semantic", "search/keyword"])
def test_the_rag_api_is_not_part_of_the_backend(path):
    assert client.post(f"/api/v1/{path}").status_code == 404
