import pytest
from fastapi.testclient import TestClient

from app.main import app

TOKEN = "test-token"
PATHS = [
    ("POST", "/api/v1/chunks"),
    ("DELETE", "/api/v1/chunks?source=x"),
    ("DELETE", "/api/v1/chunks/00000000-0000-0000-0000-000000000000"),
    ("POST", "/api/v1/search/semantic"),
    ("POST", "/api/v1/search/keyword"),
    ("GET", "/api/v1/health"),
    ("GET", "/docs"),
    ("GET", "/redoc"),
    ("GET", "/openapi.json"),
]


@pytest.fixture(autouse=True)
def token(monkeypatch):
    monkeypatch.setenv("RAG_API_TOKEN", TOKEN)


def get_docs(address="172.18.0.5", authorization=None):
    headers = {"Authorization": authorization} if authorization else {}
    return TestClient(app, client=(address, 50000)).get("/openapi.json", headers=headers)


@pytest.mark.parametrize(("method", "path"), PATHS)
def test_every_route_needs_the_token_from_elsewhere(method, path):
    response = TestClient(app, client=("172.18.0.5", 50000)).request(method, path)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("authorization", [f"Bearer {TOKEN}", f"bearer {TOKEN}"])
def test_the_right_token_is_let_in(authorization):
    assert get_docs(authorization=authorization).status_code == 200


@pytest.mark.parametrize(
    "authorization",
    ["Bearer wrong", f"Bearer {TOKEN}x", f"Bearer {TOKEN[:-1]}", "Bearer", TOKEN, f"Basic {TOKEN}"],
)
def test_anything_else_is_refused(authorization):
    assert get_docs(authorization=authorization).status_code == 401


@pytest.mark.parametrize("unset", ["", "  "])
def test_without_a_configured_token_nobody_from_elsewhere_gets_in(monkeypatch, unset):
    monkeypatch.setenv("RAG_API_TOKEN", unset)

    assert get_docs(authorization="Bearer ").status_code == 401


@pytest.mark.parametrize("address", ["127.0.0.1", "::1"])
def test_the_same_machine_needs_no_token(address):
    assert get_docs(address=address).status_code == 200
