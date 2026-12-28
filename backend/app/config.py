import os
import subprocess
from functools import cache
from pathlib import Path

from dotenv import dotenv_values

BACKEND_DIR = Path(__file__).resolve().parents[1]
# The keys are in the .env of the repo root; a backend/.env fills in what it lacks
ENV_FILES = (BACKEND_DIR.parent / ".env", BACKEND_DIR / ".env")
LOCAL_DATABASE_URL = "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/tilaajavastuu"


def load_env(files: tuple[Path, ...] = ENV_FILES) -> None:
    """The environment wins over the files, and an earlier file over a later one."""
    for file in files:
        for name, value in dotenv_values(file).items():
            if value and not os.environ.get(name):
                os.environ[name] = value


def rag_url() -> str:
    return os.environ.get("RAG_URL", "http://127.0.0.1:8001")


def rag_headers() -> dict[str, str]:
    token = os.environ.get("RAG_API_TOKEN", "").strip()
    return {"Authorization": f"Bearer {token}"} if token else {}


def database_url() -> str:
    return os.environ.get("DATABASE_URL", LOCAL_DATABASE_URL)


def anthropic_api_key() -> str | None:
    # Names are case-sensitive on macOS and Linux, and either spelling is in use.
    return os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("anthropic_api_key")


@cache
def code_version() -> str:
    # The Docker image has no git.
    if version := os.environ.get("CODE_VERSION"):
        return version
    command = ["git", "-C", str(BACKEND_DIR), "rev-parse", "--short", "HEAD"]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()
