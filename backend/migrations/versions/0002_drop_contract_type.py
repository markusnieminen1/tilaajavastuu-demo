"""drop the contract type of runs"""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute("ALTER TABLE runs DROP COLUMN contract_type")


def downgrade() -> None:
    # The types of earlier runs are gone, so they read as unknown.
    op.execute("ALTER TABLE runs ADD COLUMN contract_type text NOT NULL DEFAULT 'unknown'")
    op.execute("ALTER TABLE runs ALTER COLUMN contract_type DROP DEFAULT")
