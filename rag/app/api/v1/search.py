from fastapi import APIRouter, Depends

from app.api.dependencies import get_embedder, get_repo
from app.repository.chunk_repo import ChunkRepo
from app.schemas.response import SearchResults
from app.schemas.search import SearchRequest
from app.services.embeddings import Embedder
from app.services.search import keyword_search, semantic_search

router = APIRouter(prefix="/search")


@router.post("/semantic")
def semantic(
    request: SearchRequest,
    repo: ChunkRepo = Depends(get_repo),
    embedder: Embedder = Depends(get_embedder),
) -> SearchResults:
    return SearchResults(results=semantic_search(repo, embedder, request))


@router.post("/keyword")
def keyword(request: SearchRequest, repo: ChunkRepo = Depends(get_repo)) -> SearchResults:
    return SearchResults(results=keyword_search(repo, request))
