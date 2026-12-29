from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.schemas.validation import storable


FILTERS_HELP = """
Limits the search to chunks whose metadata matches. Leave it out to search everything.

- `{"section": "5 §"}`: the value must be exactly the same, spaces and `§` included.
- `{"section": ["5 §", "5 a §"]}`: a list matches any of its values. An empty list matches nothing.
- `{"source": "Tilaajavastuulaki 1233/2006", "section": "9 §"}`: every key must match.

The type counts: `2006` is not `"2006"`. An unknown key or value is no error, it finds nothing.
At most 20 keys.

Keys of the Act: `source`, `section`, `subsection` (such as `1 mom.`, only in sections with
several), `title`, `source_url`, `type`, `language` and `version`. `GET /api/v1/chunks/sources`
and `GET /api/v1/chunks/citations` list the values in use.
"""

SEARCH_EXAMPLES = {
    "everything": {
        "summary": "No filter",
        "value": {"query": "Kuinka vanha todistus saa olla?"},
    },
    "source": {
        "summary": "One source",
        "value": {
            "query": "Kuinka vanha todistus saa olla?",
            "filters": {"source": "Tilaajavastuulaki 1233/2006"},
        },
    },
    "sections": {
        "summary": "Any of several sections",
        "value": {
            "query": "selvitykset ennen sopimusta",
            "limit": 3,
            "filters": {"section": ["5 §", "5 a §"]},
        },
    },
    "subsection": {
        "summary": "One subsection: every key must match",
        "value": {
            "query": "laiminlyöntimaksu",
            "filters": {
                "source": "Tilaajavastuulaki 1233/2006",
                "section": "9 §",
                "subsection": "2 mom.",
            },
        },
    },
}


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: Annotated[
        str,
        Field(min_length=1, max_length=1000, description="What to look for, in Finnish"),
        AfterValidator(storable),
    ]
    limit: int = Field(default=5, ge=1, le=20, strict=True, description="Most results to return")
    filters: Annotated[
        dict, Field(max_length=20, description=FILTERS_HELP), AfterValidator(storable)
    ] = {}
