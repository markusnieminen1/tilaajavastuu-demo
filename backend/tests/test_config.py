import os
import re

import pytest

from app.api.dependencies import get_law_search
from app.config import (
    BACKEND_DIR,
    ENV_FILES,
    anthropic_api_key,
    code_version,
    load_env,
    rag_headers,
    rag_url,
)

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


@pytest.fixture
def env_files(tmp_path, monkeypatch):
    monkeypatch.setattr(os, "environ", {"SET": "environment", "EMPTY": ""})
    root, backend = tmp_path / "root.env", tmp_path / "backend.env"
    root.write_text("SET=root\nBOTH=root\nEMPTY=root\nBLANK=\n")
    backend.write_text("BOTH=backend\nBLANK=backend\nONLY=backend\n")
    return root, backend


def test_the_environment_wins_over_the_root_file_and_it_over_the_backend_one(env_files):
    load_env(env_files)

    assert os.environ.items() >= {
        "SET": "environment",
        "EMPTY": "root",
        "BOTH": "root",
        "BLANK": "backend",
        "ONLY": "backend",
    }.items()


def test_a_missing_env_file_is_skipped(tmp_path):
    load_env((tmp_path / "none",))


def test_the_root_env_file_is_read():
    assert ENV_FILES == (BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env")


def test_rag_url_has_a_local_default(monkeypatch):
    monkeypatch.delenv("RAG_URL", raising=False)
    assert rag_url() == "http://127.0.0.1:8001"

    monkeypatch.setenv("RAG_URL", "http://rag:8001")
    assert rag_url() == "http://rag:8001"


@pytest.mark.parametrize(
    ("token", "headers"),
    [("secret\n", {"Authorization": "Bearer secret"}), ("", {}), (None, {})],
)
def test_the_rag_token_is_sent_only_when_set(monkeypatch, token, headers):
    monkeypatch.delenv("RAG_API_TOKEN", raising=False)
    if token is not None:
        monkeypatch.setenv("RAG_API_TOKEN", token)

    assert rag_headers() == headers


def test_the_law_search_sends_the_token(monkeypatch):
    monkeypatch.setenv("RAG_API_TOKEN", "secret")
    get_law_search.cache_clear()

    assert get_law_search().client.headers["Authorization"] == "Bearer secret"
    get_law_search.cache_clear()
