import re

import pytest

from app.config import anthropic_api_key, code_version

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


@pytest.fixture
def uncached_code_version():
    code_version.cache_clear()
    yield
    code_version.cache_clear()


def test_code_version_is_read_from_the_environment(monkeypatch, uncached_code_version):
    monkeypatch.setenv("CODE_VERSION", "abc1234")

    assert code_version() == "abc1234"


def test_code_version_is_the_git_commit_by_default(monkeypatch, uncached_code_version):
    monkeypatch.delenv("CODE_VERSION", raising=False)

    assert re.fullmatch("[0-9a-f]{7,}", code_version())
