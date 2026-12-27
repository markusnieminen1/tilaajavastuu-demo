from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

router = APIRouter(prefix="/chunks")


@router.post("")
def create_chunks():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED)


@router.delete("/{chunk_id}")
def delete_chunk(chunk_id: UUID):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED)


@router.delete("")
def delete_chunks_by_source(source: Annotated[str, Query(min_length=1)]):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED)
