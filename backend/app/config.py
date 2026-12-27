import os

LOCAL_DATABASE_URL = "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/tilaajavastuu"


def database_url() -> str:
    return os.environ.get("DATABASE_URL", LOCAL_DATABASE_URL)
