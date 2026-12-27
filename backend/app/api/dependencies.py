from functools import cache

from app.config import database_url
from app.database import PostgresRunStore


@cache
def get_store() -> PostgresRunStore:
    return PostgresRunStore(database_url())
