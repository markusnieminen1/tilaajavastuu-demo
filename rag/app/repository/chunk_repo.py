"""The only place with SQL. Values, filter keys included, are always bound parameters."""

import json
from uuid import UUID

from sqlalchemy import Engine, text

MAX_LISTED = 1000


def as_vector(values: list[float]) -> str:
    return json.dumps(values)


def filter_sql(filters: dict) -> tuple[str, dict]:
    """Every key must match; a list matches any of its values."""
    clauses, parameters = [], {}
    for number, (key, value) in enumerate(filters.items()):
        values = value if isinstance(value, list) else [value]
        clauses.append(
            f" AND metadata -> CAST(:key_{number} AS text)"
            f" = ANY(CAST(CAST(:values_{number} AS text[]) AS jsonb[]))"
        )
        parameters[f"key_{number}"] = key
        parameters[f"values_{number}"] = [json.dumps(item) for item in values]
    return "".join(clauses), parameters


class ChunkRepo:
    def __init__(self, engine: Engine):
        self.engine = engine

    def add(self, chunks: list[dict], vectors: list[list[float]], model: str) -> list[UUID]:
        query = text(
            "INSERT INTO rag.chunks (content, metadata, model, embedding)"
            " VALUES (:content, CAST(:metadata AS jsonb), :model, CAST(:embedding AS vector))"
            " RETURNING id"
        )
        with self.engine.begin() as connection:
            return [
                connection.execute(
                    query,
                    {
                        "content": chunk["content"],
                        "metadata": json.dumps(chunk["metadata"]),
                        "model": model,
                        "embedding": as_vector(vector),
                    },
                ).scalar_one()
                for chunk, vector in zip(chunks, vectors, strict=True)
            ]

    def search_semantic(
        self, vector: list[float], model: str, limit: int, filters: dict
    ) -> list[dict]:
        where, parameters = filter_sql(filters)
        query = text(
            "SELECT id, content, metadata,"
            " 1 - (embedding <=> CAST(:vector AS vector)) AS score"
            f" FROM rag.chunks WHERE model = :model{where}"
            " ORDER BY score DESC, id LIMIT :limit"
        )
        parameters |= {"vector": as_vector(vector), "model": model, "limit": limit}
        return self._rows(query, parameters)

    def search_keyword(self, words: str, limit: int, filters: dict) -> list[dict]:
        where, parameters = filter_sql(filters)
        # Any word may match: a whole question rarely has all its words in one chunk.
        query = text(
            "SELECT id, content, metadata, ts_rank(search, wanted, 1) AS score"
            " FROM rag.chunks,"
            " CAST(replace(CAST(plainto_tsquery('finnish', :words) AS text), '&', '|')"
            " AS tsquery) AS wanted"
            f" WHERE search @@ wanted{where}"
            " ORDER BY score DESC, id LIMIT :limit"
        )
        parameters |= {"words": words, "limit": limit}
        return self._rows(query, parameters)

    def list_sources(self) -> list[str]:
        query = text(
            "SELECT DISTINCT metadata ->> 'source' AS source FROM rag.chunks"
            " ORDER BY source LIMIT :limit"
        )
        return [row["source"] for row in self._rows(query, {"limit": MAX_LISTED})]

    def list_citations(self, source: str | None) -> list[dict]:
        where = " WHERE metadata ->> 'source' = :source" if source else ""
        # By the leading number first, so that 9 § comes before 10 §.
        query = text(
            "SELECT source, section, subsection, title, source_url, content FROM ("
            "SELECT DISTINCT metadata ->> 'source' AS source,"
            " metadata ->> 'section' AS section,"
            " metadata ->> 'subsection' AS subsection,"
            " metadata ->> 'title' AS title,"
            " metadata ->> 'source_url' AS source_url,"
            " content"
            f" FROM rag.chunks{where}) AS cited"
            " ORDER BY source,"
            " CAST(substring(section FROM '^[0-9]+') AS numeric), section,"
            " CAST(substring(subsection FROM '^[0-9]+') AS numeric), subsection,"
            " title, source_url, content LIMIT :limit"
        )
        return self._rows(query, {"source": source, "limit": MAX_LISTED})

    def delete(self, chunk_id: UUID) -> int:
        return self._delete("id = :value", chunk_id)

    def delete_source(self, source: str) -> int:
        return self._delete("metadata ->> 'source' = :value", source)

    def ping(self) -> None:
        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1 FROM rag.chunks LIMIT 1"))

    def _delete(self, condition: str, value) -> int:
        query = text(f"DELETE FROM rag.chunks WHERE {condition}")
        with self.engine.begin() as connection:
            return connection.execute(query, {"value": value}).rowcount

    def _rows(self, query, parameters: dict) -> list[dict]:
        with self.engine.connect() as connection:
            return [dict(row) for row in connection.execute(query, parameters).mappings()]
