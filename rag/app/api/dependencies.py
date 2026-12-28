from functools import cache

import httpx2

from app.config import embedding_model, featherless_api_key
from app.database import get_engine
from app.repository.chunk_repo import ChunkRepo
from app.services.embeddings import Embedder


def get_repo() -> ChunkRepo:
    return ChunkRepo(get_engine())


@cache
def get_embedder() -> Embedder:
    return Embedder(embedding_model(), featherless_api_key(), httpx2.Client(timeout=60))
