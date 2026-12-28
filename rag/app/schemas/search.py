from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.schemas.validation import storable


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: Annotated[str, Field(min_length=1, max_length=1000), AfterValidator(storable)]
    limit: int = Field(default=5, ge=1, le=20, strict=True)
    filters: Annotated[dict, Field(max_length=20), AfterValidator(storable)] = {}
