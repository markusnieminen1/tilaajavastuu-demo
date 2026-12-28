from app.repository.chunk_repo import ChunkRepo
from app.schemas.search import SearchRequest
from app.services.embeddings import Embedder


def semantic_search(repo: ChunkRepo, embedder: Embedder, request: SearchRequest) -> list[dict]:
    vector = embedder.embed_query(request.query)
    return repo.search_semantic(vector, embedder.model, request.limit, request.filters)


def keyword_search(repo: ChunkRepo, request: SearchRequest) -> list[dict]:
    return repo.search_keyword(request.query, request.limit, request.filters)
