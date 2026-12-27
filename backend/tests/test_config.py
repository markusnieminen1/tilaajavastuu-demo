import pytest

from app.config import anthropic_api_key

NAMES = ["ANTHROPIC_API_KEY", "anthropic_api_key"]


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    for name in NAMES:
        monkeypatch.delenv(name, raising=False)


@pytest.mark.parametrize("name", NAMES)
def test_key_is_read_in_either_spelling(monkeypatch, name):
    monkeypatch.setenv(name, "test-key")

    assert anthropic_api_key() == "test-key"


def test_no_key_is_none():
    assert anthropic_api_key() is None
