import os
from pathlib import Path

LOCAL_DATABASE_URL = "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/tilaajavastuu"
DEFAULT_EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-4B"


def env_file() -> Path | None:
    """The nearest .env at or above this file, which is the one in the repo root."""
    candidates = (folder / ".env" for folder in Path(__file__).resolve().parents)
    return next((path for path in candidates if path.is_file()), None)


# An empty value, as in a copied .example.env, means the default.
def database_url() -> str:
    return (
        os.environ.get("RAG_DATABASE_URL")
        or os.environ.get("DATABASE_URL")
        or LOCAL_DATABASE_URL
    )


def embedding_model() -> str:
    return os.environ.get("EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL


def api_token() -> str | None:
    return os.environ.get("RAG_API_TOKEN", "").strip() or None


def featherless_api_key() -> str | None:
    # A stray newline would make the header invalid, and the error would log the key.
    return os.environ.get("FEATHERLESS_API_KEY", "").strip() or None
