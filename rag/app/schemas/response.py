from uuid import UUID

from pydantic import BaseModel


class CreatedChunks(BaseModel):
    ids: list[UUID]


class SearchResult(BaseModel):
    id: UUID
    content: str
    metadata: dict
    score: float


class SearchResults(BaseModel):
    results: list[SearchResult]


class Sources(BaseModel):
    sources: list[str]


class Deleted(BaseModel):
    deleted: int


class Health(BaseModel):
    status: str
