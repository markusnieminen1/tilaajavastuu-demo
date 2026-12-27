import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError

from conftest import ALEMBIC_INI


def add_event(connection):
    run_id = connection.execute(
        text("INSERT INTO runs (code_version) VALUES ('abc') RETURNING id")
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


def run_columns(engine):
    return {column["name"] for column in inspect(engine).get_columns("runs")}


def test_runs_have_no_contract_type(engine):
    assert run_columns(engine) == {"id", "code_version", "created_at"}


def test_contract_type_comes_back_as_unknown_for_saved_runs(engine):
    with engine.begin() as connection:
        add_event(connection)

    command.downgrade(Config(ALEMBIC_INI), "0001")

    with engine.connect() as connection:
        assert connection.execute(text("SELECT contract_type FROM runs")).scalar_one() == "unknown"


def test_upgrade_keeps_saved_runs(engine):
    command.downgrade(Config(ALEMBIC_INI), "0001")
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO runs (contract_type, code_version) VALUES ('agency', 'abc')")
        )

    command.upgrade(Config(ALEMBIC_INI), "head")

    with engine.connect() as connection:
        assert connection.execute(text("SELECT code_version FROM runs")).scalar_one() == "abc"
    assert "contract_type" not in run_columns(engine)
