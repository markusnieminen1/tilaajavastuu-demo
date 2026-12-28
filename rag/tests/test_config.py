import pytest

from app import config


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for name in ("RAG_DATABASE_URL", "DATABASE_URL", "EMBEDDING_MODEL"):
        monkeypatch.delenv(name, raising=False)


def test_defaults_also_for_empty_values(monkeypatch):
    for name in ("RAG_DATABASE_URL", "DATABASE_URL", "EMBEDDING_MODEL"):
        monkeypatch.setenv(name, "")

    assert config.database_url() == config.LOCAL_DATABASE_URL
    assert config.embedding_model() == "Qwen/Qwen3-Embedding-4B"


def test_rag_database_url_wins(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "shared")
    assert config.database_url() == "shared"

    monkeypatch.setenv("RAG_DATABASE_URL", "own")
    assert config.database_url() == "own"


@pytest.mark.parametrize(("value", "key"), [(" abc\n", "abc"), ("\n", None), ("", None)])
def test_key_is_stripped(monkeypatch, value, key):
    monkeypatch.setenv("FEATHERLESS_API_KEY", value)

    assert config.featherless_api_key() == key


def test_env_file_is_searched_upwards(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "__file__", str(tmp_path / "rag" / "app" / "config.py"))
    (tmp_path / ".env").write_text("")

    assert config.env_file() == tmp_path / ".env"
