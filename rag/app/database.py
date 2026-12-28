from functools import cache

from sqlalchemy import Engine, create_engine

from app.config import database_url


@cache
def get_engine() -> Engine:
    # A short timeout, so that the health check answers when the database is unreachable.
    return create_engine(database_url(), pool_pre_ping=True, connect_args={"connect_timeout": 5})
