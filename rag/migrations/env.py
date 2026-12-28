from alembic import context
from sqlalchemy import create_engine, text

from app.config import database_url

engine = create_engine(database_url())

# The schema holds the version table too, so it has to exist before alembic looks for it.
with engine.begin() as connection:
    connection.execute(text("CREATE SCHEMA IF NOT EXISTS rag"))

with engine.connect() as connection:
    context.configure(connection=connection, version_table_schema="rag")
    with context.begin_transaction():
        context.run_migrations()

engine.dispose()
