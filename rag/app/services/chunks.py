from uuid import UUID

from app.repository.chunk_repo import ChunkRepo
from app.services.embeddings import Embedder


def add_chunks(repo: ChunkRepo, embedder: Embedder, chunks: list[dict]) -> list[UUID]:
    # All embeddings first: if the provider fails, nothing is saved.
    vectors = embedder.embed_documents([chunk["content"] for chunk in chunks])
    return repo.add(chunks, vectors, embedder.model)
