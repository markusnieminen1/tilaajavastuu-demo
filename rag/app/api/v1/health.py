from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import get_repo
from app.repository.chunk_repo import ChunkRepo
from app.schemas.response import Health

router = APIRouter()


@router.get(
    "/health",
    tags=["health"],
    summary="Check the service and its database",
    responses={503: {"description": "The database or its tables are missing"}},
)
def health(repo: ChunkRepo = Depends(get_repo)) -> Health:
    try:
        repo.ping()
    except SQLAlchemyError as error:
        raise HTTPException(503, "Database is not available") from error
    return Health(status="ok")
