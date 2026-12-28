import os
import subprocess
from functools import cache
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"
LOCAL_DATABASE_URL = "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/tilaajavastuu"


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
