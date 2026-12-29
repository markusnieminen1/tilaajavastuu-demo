from typing import Annotated

from fastapi import APIRouter, Body, Depends

from app.api.dependencies import get_embedder, get_repo
from app.repository.chunk_repo import ChunkRepo
from app.schemas.response import SearchResults
from app.schemas.search import FILTERS_HELP, SEARCH_EXAMPLES, SearchRequest
from app.services.embeddings import Embedder
from app.services.search import keyword_search, semantic_search

router = APIRouter(prefix="/search", tags=["search"])

SearchBody = Annotated[SearchRequest, Body(openapi_examples=SEARCH_EXAMPLES)]
SEMANTIC_HELP = """
Finds the chunks closest in meaning to the query, best first. Works with whole questions.
`score` is the cosine similarity, and can't be compared with the score of a keyword search.
"""
KEYWORD_HELP = """
Finds the chunks with any of the words of the query, best first. Some inflected forms are missed:
`selvitys` does not find `selvitykset`. `score` is PostgreSQL's `ts_rank`.
"""


@router.post(
    "/semantic",
    summary="Search by meaning",
    description=f"{SEMANTIC_HELP}\n### Filters\n{FILTERS_HELP}",
    responses={503: {"description": "The embedding provider is not available"}},
)
def semantic(
    request: SearchBody,
    repo: ChunkRepo = Depends(get_repo),
    embedder: Embedder = Depends(get_embedder),
) -> SearchResults:
    return SearchResults(results=semantic_search(repo, embedder, request))


@router.post(
    "/keyword",
    summary="Search by words",
    description=f"{KEYWORD_HELP}\n### Filters\n{FILTERS_HELP}",
)
def keyword(request: SearchBody, repo: ChunkRepo = Depends(get_repo)) -> SearchResults:
    return SearchResults(results=keyword_search(repo, request))
