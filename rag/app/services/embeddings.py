"""Embeddings from Featherless, in the shape of OpenAI's API."""

import math

import httpx2

URL = "https://api.featherless.ai/v1/embeddings"
BATCH_SIZE = 32
# Qwen3 wants an instruction before a query and none before a document:
# https://huggingface.co/Qwen/Qwen3-Embedding-4B
QUERY_TASK = (
    "Given a question about the Finnish Contractor's Liability Act,"
    " retrieve the passages of the law that answer it"
)


class EmbeddingError(Exception):
    pass


class Embedder:
    def __init__(self, model: str, api_key: str | None, client: httpx2.Client):
        self.model = model
        self.api_key = api_key
        self.client = client

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        batches = (texts[start : start + BATCH_SIZE] for start in range(0, len(texts), BATCH_SIZE))
        vectors = [vector for batch in batches for vector in self._embed(batch)]
        if len({len(vector) for vector in vectors}) > 1:
            raise EmbeddingError("embeddings of different lengths")
        return vectors

    def embed_query(self, query: str) -> list[float]:
        if "Qwen3" in self.model:
            query = f"Instruct: {QUERY_TASK}\nQuery:{query}"
        return self._embed([query])[0]

    def _embed(self, texts: list[str]) -> list[list[float]]:
        if not self.api_key:
            raise EmbeddingError("FEATHERLESS_API_KEY is not set")
        try:
            response = self.client.post(
                URL,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "input": texts, "encoding_format": "float"},
            )
            response.raise_for_status()
            return read_vectors(response.json(), len(texts))
        except (httpx2.HTTPError, ValueError, KeyError, TypeError) as error:
            raise EmbeddingError(f"{type(error).__name__}: {error}") from error


def read_vectors(body: dict, expected: int) -> list[list[float]]:
    items = sorted(body["data"], key=lambda item: item["index"])
    vectors = [[float(value) for value in item["embedding"]] for item in items]
    if [item["index"] for item in items] != list(range(expected)):
        raise ValueError(f"expected {expected} embeddings")
    if not all(map(usable, vectors)):
        raise ValueError("unusable embedding")
    return vectors


def usable(vector: list[float]) -> bool:
    """Cosine distance is undefined for a zero vector, and pgvector stores no NaN."""
    return any(vector) and all(map(math.isfinite, vector))
