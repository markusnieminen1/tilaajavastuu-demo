import pytest

from app.main import app
from app.schemas.search import SEARCH_EXAMPLES, SearchRequest
from loader import tilaajavastuu

EXAMPLES = [example["value"] for example in SEARCH_EXAMPLES.values()]


def matches(metadata, filters):
    return all(
        metadata.get(key) in (value if isinstance(value, list) else [value])
        for key, value in filters.items()
    )


@pytest.mark.parametrize("example", EXAMPLES)
def test_every_search_example_is_valid_and_its_filters_match_the_act(example):
    request = SearchRequest.model_validate(example)

    assert any(matches(chunk["metadata"], request.filters) for chunk in tilaajavastuu.chunks())


@pytest.mark.parametrize("kind", ["semantic", "keyword"])
def test_the_docs_explain_the_filters_of_both_searches(kind):
    operation = app.openapi()["paths"][f"/api/v1/search/{kind}"]["post"]

    assert "### Filters" in operation["description"]
    assert operation["requestBody"]["content"]["application/json"]["examples"] == SEARCH_EXAMPLES
