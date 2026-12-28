import json

import pytest

from app.schemas.chunks import MAX_CONTENT
from app.schemas.validation import MAX_DEPTH

SEARCHES = ["/api/v1/search/semantic", "/api/v1/search/keyword"]


def nested(levels):
    value = 1
    for _ in range(levels):
        value = [value]
    return value


def post(client, path, body):
    """Sent as text, since NaN and lone surrogates are not what a client library writes."""
    return client.post(path, content=body, headers={"Content-Type": "application/json"})


@pytest.mark.parametrize("path", SEARCHES)
@pytest.mark.parametrize(
    "body",
    [
        r'''{"query": "\ud800"}''',
        r'''{"query": "a", "filters": {"\ud800": 1}}''',
        r'''{"query": "a", "filters": {"k": "\ud800"}}''',
        r'''{"query": "a", "\ud800": 1}''',
        '{"query": "a", "filters": {"k": NaN}}',
        '{"query": "a", "filters": {"k": 1e400}}',
        '{"query": "a", "limit": NaN}',
        '{"query": NaN}',
        '{"query": "a", "limit": true}',
        json.dumps({"query": "a" * 1001}),
        json.dumps({"query": "a", "filters": {str(key): 1 for key in range(21)}}),
        json.dumps({"query": "a", "filters": {"k": nested(MAX_DEPTH)}}),
        '{"query": "a", "filters": {"k": ' + "[" * 100_000 + "]" * 100_000 + "}}",
    ],
)
def test_odd_search_is_refused(client, path, body):
    assert post(client, path, body).status_code in (400, 422)


@pytest.mark.parametrize(
    "chunk",
    [
        r'''{"content": "\ud800", "metadata": {"source": "a"}}''',
        r'''{"content": "a", "metadata": {"source": "\ud800"}}''',
        '{"content": "a", "metadata": {"source": "a", "k": 1e400}}',
        json.dumps({"content": "a" * (MAX_CONTENT + 1), "metadata": {"source": "a"}}),
        json.dumps({"content": "a", "metadata": {"source": "a", "k": nested(MAX_DEPTH)}}),
    ],
)
def test_odd_chunk_is_refused(client, chunk):
    assert post(client, "/api/v1/chunks", f"[{chunk}]").status_code == 422


def test_the_largest_accepted_chunk_can_be_stored_and_found(client):
    words = " ".join(f"s{number}" for number in range(5000))[:MAX_CONTENT]
    metadata = {"source": "a", "k": nested(MAX_DEPTH - 1)}

    response = client.post("/api/v1/chunks", json=[{"content": words, "metadata": metadata}])

    assert response.status_code == 201
    for path in SEARCHES:
        found = client.post(path, json={"query": "s1", "filters": {}}).json()["results"]
        assert found[0]["metadata"] == metadata
