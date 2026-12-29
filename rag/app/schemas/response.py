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


class Citation(BaseModel):
    source: str
    section: str | None
    subsection: str | None
    title: str | None
    source_url: str | None
    content: str


class Citations(BaseModel):
    citations: list[Citation]


class Deleted(BaseModel):
    deleted: int


class Health(BaseModel):
    status: str
