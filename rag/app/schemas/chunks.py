from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.schemas.validation import storable


# Far above a subsection of a law, and below what a search vector can hold.
MAX_CONTENT = 20_000


class Metadata(BaseModel):
    model_config = ConfigDict(extra="allow", strict=True)

    source: str = Field(min_length=1)
    section: str = None
    title: str = None
    source_url: str = None


class Chunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: Annotated[str, Field(min_length=1, max_length=MAX_CONTENT), AfterValidator(storable)]
    metadata: Metadata

    @model_validator(mode="after")
    def check_metadata(self):
        storable(self.metadata.model_dump(exclude_unset=True))
        return self


ChunkList = Annotated[list[Chunk], Field(min_length=1)]
