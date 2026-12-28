"""Chunks of the sources with their embeddings.

Revision ID: 0001
"""

from alembic import op

revision = "0001"
down_revision = None

# The vector has no fixed length, so that the model can be changed. That rules out a vector
# index, which the few hundred chunks of a law don't need.
TABLE = """
CREATE TABLE rag.chunks (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    content text NOT NULL,
    metadata jsonb NOT NULL,
    model text NOT NULL,
    embedding vector NOT NULL,
    search tsvector GENERATED ALWAYS AS (to_tsvector('finnish', content)) STORED
)
"""


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute(TABLE)
    op.execute("CREATE INDEX chunks_search ON rag.chunks USING gin (search)")


def downgrade():
    op.execute("DROP TABLE rag.chunks")
