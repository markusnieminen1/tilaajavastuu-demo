"""create trace tables"""

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE runs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            contract_type text NOT NULL,
            code_version text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE trace_events (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            run_id uuid NOT NULL REFERENCES runs (id) ON DELETE CASCADE,
            kind text NOT NULL,
            payload jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX trace_events_run ON trace_events (run_id, id)")
    # Traces are only added to. Deleting stays possible for removing old runs.
    op.execute("""
        CREATE FUNCTION reject_update() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'traces are append-only';
        END
        $$
    """)
    for table in ("runs", "trace_events"):
        op.execute(f"""
            CREATE TRIGGER {table}_append_only BEFORE UPDATE ON {table}
            FOR EACH ROW EXECUTE FUNCTION reject_update()
        """)


def downgrade() -> None:
    op.execute("DROP TABLE trace_events, runs")
    op.execute("DROP FUNCTION reject_update()")
