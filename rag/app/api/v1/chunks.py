from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import get_embedder, get_repo
from app.repository.chunk_repo import ChunkRepo
from app.schemas.chunks import ChunkList
from app.schemas.response import Citations, CreatedChunks, Deleted, Sources
from app.services.chunks import add_chunks
from app.services.embeddings import Embedder

router = APIRouter(prefix="/chunks")


@router.post("", status_code=201)
def create_chunks(
    chunks: ChunkList,
    repo: ChunkRepo = Depends(get_repo),
    embedder: Embedder = Depends(get_embedder),
) -> CreatedChunks:
    wanted = [chunk.model_dump(exclude_unset=True) for chunk in chunks]
    return CreatedChunks(ids=add_chunks(repo, embedder, wanted))


@router.get("/sources")
def list_sources(repo: ChunkRepo = Depends(get_repo)) -> Sources:
    return Sources(sources=repo.list_sources())


@router.get("/citations")
def list_citations(
    source: str | None = Query(None, pattern=r"^[^\x00]*$"),
    repo: ChunkRepo = Depends(get_repo),
) -> Citations:
    return Citations(citations=repo.list_citations(source))


@router.delete("/{chunk_id}")
def delete_chunk(chunk_id: UUID, repo: ChunkRepo = Depends(get_repo)) -> Deleted:
    if not repo.delete(chunk_id):
        raise HTTPException(404, "Chunk not found")
    return Deleted(deleted=1)


@router.delete("")
def delete_source(
    source: str = Query(min_length=1, pattern=r"^[^\x00]*$"),
    repo: ChunkRepo = Depends(get_repo),
) -> Deleted:
    return Deleted(deleted=repo.delete_source(source))
