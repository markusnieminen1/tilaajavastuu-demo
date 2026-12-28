import pytest
from fastapi.testclient import TestClient

from app.main import app

TOKEN = "test-token"
PATHS = [
    ("POST", "/api/v1/chunks"),
    ("GET", "/api/v1/chunks/sources"),
    ("GET", "/api/v1/chunks/citations"),
    ("DELETE", "/api/v1/chunks?source=x"),
    ("DELETE", "/api/v1/chunks/00000000-0000-0000-0000-000000000000"),
    ("POST", "/api/v1/search/semantic"),
    ("POST", "/api/v1/search/keyword"),
    ("GET", "/api/v1/health"),
    ("GET", "/redoc"),
]


@pytest.fixture(autouse=True)
def token(monkeypatch):
    monkeypatch.setenv("RAG_API_TOKEN", TOKEN)


def get_protected(address="172.18.0.5", authorization=None):
    headers = {"Authorization": authorization} if authorization else {}
    return TestClient(app, client=(address, 50000)).get("/redoc", headers=headers)


@pytest.mark.parametrize(("method", "path"), PATHS)
def test_every_route_needs_the_token_from_elsewhere(method, path):
    response = TestClient(app, client=("172.18.0.5", 50000)).request(method, path)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("authorization", [f"Bearer {TOKEN}", f"bearer {TOKEN}"])
def test_the_right_token_is_let_in(authorization):
    assert get_protected(authorization=authorization).status_code == 200


@pytest.mark.parametrize(
    "authorization",
    ["Bearer wrong", f"Bearer {TOKEN}x", f"Bearer {TOKEN[:-1]}", "Bearer", TOKEN, f"Basic {TOKEN}"],
)
def test_anything_else_is_refused(authorization):
    assert get_protected(authorization=authorization).status_code == 401


@pytest.mark.parametrize("unset", ["", "  "])
def test_without_a_configured_token_nobody_from_elsewhere_gets_in(monkeypatch, unset):
    monkeypatch.setenv("RAG_API_TOKEN", unset)

    assert get_protected(authorization="Bearer ").status_code == 401


@pytest.mark.parametrize("address", ["127.0.0.1", "::1"])
def test_the_same_machine_needs_no_token(address):
    assert get_protected(address=address).status_code == 200


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
@pytest.mark.parametrize("root_path", ["", "/rag"])
def test_the_docs_open_without_a_token(root_path, path):
    client = TestClient(app, client=("172.18.0.5", 50000), root_path=root_path)

    assert client.get(root_path + path).status_code == 200


def test_the_docs_offer_to_send_the_token():
    schema = TestClient(app).get("/openapi.json").json()

    assert schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
    assert schema["paths"]["/api/v1/chunks"]["post"]["security"] == [{"HTTPBearer": []}]
