from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import get_embedder, get_repo
from app.repository.chunk_repo import ChunkRepo
from app.schemas.chunks import ChunkList
from app.schemas.response import Citations, CreatedChunks, Deleted, Sources
from app.services.chunks import add_chunks
from app.services.embeddings import Embedder

router = APIRouter(prefix="/chunks", tags=["chunks"])


@router.post(
    "",
    status_code=201,
    summary="Add chunks",
    description="Saves the chunks with their embeddings and returns their ids in the same order. "
    "Any extra metadata key is kept and can be used as a search filter.",
    responses={503: {"description": "The embedding provider is not available, nothing was saved"}},
)
def create_chunks(
    chunks: ChunkList,
    repo: ChunkRepo = Depends(get_repo),
    embedder: Embedder = Depends(get_embedder),
) -> CreatedChunks:
    wanted = [chunk.model_dump(exclude_unset=True) for chunk in chunks]
    return CreatedChunks(ids=add_chunks(repo, embedder, wanted))


@router.get(
    "/sources",
    summary="List the sources",
    description="The values the `source` filter can take, each once, at most 1000.",
)
def list_sources(repo: ChunkRepo = Depends(get_repo)) -> Sources:
    return Sources(sources=repo.list_sources())


@router.get(
    "/citations",
    summary="List the sections and their text",
    description="The section, subsection, title, address and text of each chunk, in the order of "
    "the law, at most 1000. The `section` and `subsection` values work as search filters.",
)
def list_citations(
    source: str | None = Query(
        None,
        pattern=r"^[^\x00]*$",
        description="Name of the source, exactly as in `GET /api/v1/chunks/sources`. Empty means all",
    ),
    repo: ChunkRepo = Depends(get_repo),
) -> Citations:
    return Citations(citations=repo.list_citations(source))


@router.delete(
    "/{chunk_id}",
    summary="Delete one chunk",
    responses={404: {"description": "No chunk has this id"}},
)
def delete_chunk(chunk_id: UUID, repo: ChunkRepo = Depends(get_repo)) -> Deleted:
    if not repo.delete(chunk_id):
        raise HTTPException(404, "Chunk not found")
    return Deleted(deleted=1)


@router.delete(
    "",
    summary="Delete a source",
    description="Deletes every chunk of the source. An unknown source deletes nothing.",
)
def delete_source(
    source: str = Query(
        min_length=1,
        pattern=r"^[^\x00]*$",
        description="Name of the source, exactly as in `GET /api/v1/chunks/sources`",
    ),
    repo: ChunkRepo = Depends(get_repo),
) -> Deleted:
    return Deleted(deleted=repo.delete_source(source))
