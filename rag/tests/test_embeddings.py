import json

import httpx2
import pytest

from app.api.dependencies import get_embedder
from app.services.embeddings import BATCH_SIZE, URL, Embedder, EmbeddingError

MODEL = "Qwen/Qwen3-Embedding-4B"


def answer(request):
    texts = json.loads(request.content)["input"]
    data = [{"index": index, "embedding": [float(item[1:])]} for index, item in enumerate(texts)]
    return httpx2.Response(200, json={"data": data[::-1]})


def embedder(handler, model=MODEL, key="test-key"):
    return Embedder(model, key, httpx2.Client(transport=httpx2.MockTransport(handler)))


def test_documents_are_sent_in_batches_without_an_instruction():
    requests = []

    def handler(request):
        requests.append(request)
        return answer(request)

    texts = [f"t{number}" for number in range(1, BATCH_SIZE + 2)]
    vectors = embedder(handler).embed_documents(texts)

    assert vectors == [[float(number)] for number in range(1, BATCH_SIZE + 2)]
    assert [len(json.loads(request.content)["input"]) for request in requests] == [BATCH_SIZE, 1]
    assert str(requests[0].url) == URL
    assert requests[0].headers["Authorization"] == "Bearer test-key"
    assert json.loads(requests[0].content)["model"] == MODEL


@pytest.mark.parametrize(
    ("model", "prefixed"), [(MODEL, True), ("Qwen/Qwen3-Embedding-8B", True), ("other", False)]
)
def test_only_queries_to_qwen3_get_an_instruction(model, prefixed):
    sent = []

    def handler(request):
        sent.extend(json.loads(request.content)["input"])
        return httpx2.Response(200, json={"data": [{"index": 0, "embedding": [1]}]})

    embedder(handler, model).embed_query("Kuka vastaa?")

    assert sent[0].startswith("Instruct: ") == prefixed
    assert sent[0].endswith("\nQuery:Kuka vastaa?" if prefixed else "Kuka vastaa?")


@pytest.mark.parametrize(
    "response",
    [
        httpx2.Response(429),
        httpx2.Response(500),
        httpx2.Response(200, text="not json"),
        httpx2.Response(200, json={}),
        httpx2.Response(200, json=[]),
        httpx2.Response(200, json={"data": []}),
        httpx2.Response(200, json={"data": [{"index": 1, "embedding": [1]}]}),
        httpx2.Response(200, json={"data": [{"index": 0, "embedding": []}]}),
        httpx2.Response(200, json={"data": [{"index": 0, "embedding": [None]}]}),
        httpx2.Response(200, json={"data": [{"index": 0, "embedding": [0, 0]}]}),
        httpx2.Response(200, json={"data": [{"index": 0, "embedding": ["nan"]}]}),
        httpx2.Response(200, json={"data": [{"index": 0, "embedding": ["inf"]}]}),
    ],
)
def test_bad_answers_are_errors(response):
    with pytest.raises(EmbeddingError):
        embedder(lambda request: response).embed_query("q")


def test_vectors_of_different_lengths_are_an_error():
    def handler(request):
        count = len(json.loads(request.content)["input"])
        size = 2 if count == 1 else 3
        data = [{"index": index, "embedding": [1] * size} for index in range(count)]
        return httpx2.Response(200, json={"data": data})

    with pytest.raises(EmbeddingError, match="lengths"):
        embedder(handler).embed_documents(["a"] * (BATCH_SIZE + 1))


def test_network_failure_is_an_error():
    def handler(request):
        raise httpx2.ConnectError("no network")

    with pytest.raises(EmbeddingError):
        embedder(handler).embed_query("q")


@pytest.mark.parametrize("key", [None, ""])
def test_nothing_is_sent_without_a_key(key):
    def handler(request):
        raise AssertionError("sent")

    with pytest.raises(EmbeddingError, match="FEATHERLESS_API_KEY"):
        embedder(handler, key=key).embed_query("q")


def test_the_service_builds_its_embedder_from_the_environment(monkeypatch):
    monkeypatch.setenv("FEATHERLESS_API_KEY", "test-key")
    monkeypatch.setenv("EMBEDDING_MODEL", "some/model")
    get_embedder.cache_clear()

    built = get_embedder()
    get_embedder.cache_clear()

    assert (built.model, built.api_key) == ("some/model", "test-key")
