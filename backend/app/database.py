"""Saves runs and their trace events. Events are only ever added."""

import json
from uuid import UUID

from sqlalchemy import create_engine, text


class PostgresRunStore:
    def __init__(self, url: str):
        self.engine = create_engine(url)

    def create(self, contract_type: str, code_version: str) -> UUID:
        query = text(
            "INSERT INTO runs (contract_type, code_version)"
            " VALUES (:contract_type, :code_version) RETURNING id"
        )
        with self.engine.begin() as connection:
            values = {"contract_type": contract_type, "code_version": code_version}
            return connection.execute(query, values).scalar_one()

    def add(self, run_id: UUID, kind: str, payload: dict) -> None:
        query = text(
            "INSERT INTO trace_events (run_id, kind, payload)"
            " VALUES (:run_id, :kind, CAST(:payload AS jsonb))"
        )
        with self.engine.begin() as connection:
            values = {"run_id": run_id, "kind": kind, "payload": json.dumps(payload)}
            connection.execute(query, values)

    def events(self, run_id: UUID) -> list[dict]:
        query = text(
            "SELECT kind, payload, created_at FROM trace_events"
            " WHERE run_id = :run_id ORDER BY id"
        )
        with self.engine.connect() as connection:
            rows = connection.execute(query, {"run_id": run_id}).mappings()
            return [dict(row) for row in rows]
