import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, make_url, text
from sqlalchemy.exc import DBAPIError, OperationalError

from app.config import database_url

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture
def engine(monkeypatch):
    server = create_engine(database_url(), isolation_level="AUTOCOMMIT")
    name = f"test_{uuid.uuid4().hex}"
    try:
        with server.connect() as connection:
            connection.execute(text(f"CREATE DATABASE {name}"))
    except OperationalError:
        pytest.skip("PostgreSQL is not running: docker compose up -d")

    url = make_url(database_url()).set(database=name).render_as_string(hide_password=False)
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config(ALEMBIC_INI), "head")
    test_engine = create_engine(url)
    yield test_engine

    test_engine.dispose()
    with server.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name}"))
    server.dispose()


def add_event(connection):
    run_id = connection.execute(
        text("INSERT INTO runs (contract_type, code_version) VALUES ('subcontract', 'abc') RETURNING id")
    ).scalar_one()
    connection.execute(
        text("INSERT INTO trace_events (run_id, kind, payload) VALUES (:run_id, 'step', '{}')"),
        {"run_id": run_id},
    )


@pytest.mark.parametrize(
    "update",
    ["UPDATE runs SET code_version = 'def'", "UPDATE trace_events SET kind = 'other'"],
)
def test_traces_cannot_be_edited(engine, update):
    with engine.begin() as connection:
        add_event(connection)

    with pytest.raises(DBAPIError, match="append-only"), engine.begin() as connection:
        connection.execute(text(update))


def test_deleting_a_run_deletes_its_events(engine):
    with engine.begin() as connection:
        add_event(connection)
        connection.execute(text("DELETE FROM runs"))
        remaining = connection.execute(text("SELECT count(*) FROM trace_events")).scalar_one()

    assert remaining == 0


def test_downgrade_removes_the_tables(engine):
    command.downgrade(Config(ALEMBIC_INI), "base")

    assert inspect(engine).get_table_names() == ["alembic_version"]
