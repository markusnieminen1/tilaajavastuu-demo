from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from conftest import ALEMBIC_INI


def test_tables_and_version_live_in_the_rag_schema(engine):
    inspector = inspect(engine)

    assert set(inspector.get_table_names(schema="rag")) == {"alembic_version", "chunks"}
    assert inspector.get_table_names(schema="public") == []


def test_backend_version_table_is_left_alone(database):
    with database.begin() as connection:
        connection.execute(text("CREATE TABLE alembic_version (version_num varchar(32))"))
        connection.execute(text("INSERT INTO alembic_version VALUES ('0002')"))

    command.upgrade(Config(ALEMBIC_INI), "head")

    with database.connect() as connection:
        query = text("SELECT version_num FROM public.alembic_version")
        assert connection.execute(query).scalar_one() == "0002"


def test_downgrade_and_upgrade_again(engine):
    command.downgrade(Config(ALEMBIC_INI), "base")
    assert inspect(engine).get_table_names(schema="rag") == ["alembic_version"]

    command.upgrade(Config(ALEMBIC_INI), "head")
    assert "chunks" in inspect(engine).get_table_names(schema="rag")
