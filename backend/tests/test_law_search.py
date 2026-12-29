import httpx
import pytest

from app.law_search import (
    ALLOWED_SOURCES,
    MAX_CHUNKS,
    MAX_QUERY,
    SearchUnavailable,
    merge,
    section_name,
)
from evals.chat import law_chunks
from fakes import ACT, FakeRag, chunk


def ids(chunks):
    return [int(chunk["id"][-2:]) for chunk in chunks]


def test_keyword_hits_come_after_all_the_semantic_ones_without_duplicates():
    semantic = [chunk(1), chunk(2), chunk(3)]
    keyword = [chunk(4), chunk(1), chunk(5)]

    assert ids(merge([semantic, keyword])) == [1, 2, 3, 4, 5]


def test_keyword_hits_never_push_out_the_five_semantic_ones():
    semantic = [chunk(n) for n in range(10, 15)]
    keyword = [chunk(n) for n in range(20, 28)]

    assert ids(merge([semantic, keyword])) == [10, 11, 12, 13, 14, 20, 21, 22]
    assert MAX_CHUNKS == 8


@pytest.mark.parametrize(
    ("written", "section"),
    [
        ("5 §", "5 §"),
        ("5", "5 §"),
        ("5a §", "5 a §"),
        ("5 a §", "5 a §"),
        ("§ 5 A", "5 a §"),
        ("9 §:n 2 mom.", "9 §"),
        ("11 §", "11 §"),
        ("5 ja", "5 §"),
        ("laki", None),
        ("", None),
        (None, None),
        # The tool's schema asks for text, but the API does not enforce it
        (5, "5 §"),
    ],
)
def test_a_section_is_written_as_the_chunks_have_it(written, section):
    assert section_name(written) == section


def test_both_searches_get_the_query_and_the_filters():
    rag = FakeRag()

    rag.law_search().search("sakko", "9 §")

    body = {"query": "sakko", "filters": {"source": [ACT], "section": "9 §"}}
    assert rag.requests == [("semantic", body | {"limit": 5}), ("keyword", body | {"limit": 8})]


def test_without_a_section_only_the_sources_are_filtered():
    rag = FakeRag()

    rag.law_search().search("sakko")

    body = {"query": "sakko", "filters": {"source": [ACT]}}
    assert rag.requests == [("semantic", body | {"limit": 5}), ("keyword", body | {"limit": 8})]


def test_the_allowed_source_is_named_as_the_loader_names_it():
    assert {chunk["metadata"]["source"] for chunk in law_chunks()} == set(ALLOWED_SOURCES)


def test_a_long_query_is_cut_to_what_the_service_takes():
    rag = FakeRag()

    rag.law_search().search("a" * (MAX_QUERY + 1))

    assert len(rag.requests[0][1]["query"]) == 1000


@pytest.mark.parametrize(("down", "works"), [("semantic", "keyword"), ("keyword", "semantic")])
def test_one_search_is_enough(down, works):
    rag = FakeRag()
    setattr(rag, down, 503)
    setattr(rag, works, [chunk(7)])

    chunks, failed = rag.law_search().search("sakko")

    assert (ids(chunks), failed) == ([7], [down])


@pytest.mark.parametrize("down", [422, 500, httpx.ConnectError("refused")])
def test_no_working_search_is_unavailable(down):
    rag = FakeRag()
    rag.semantic = rag.keyword = down

    with pytest.raises(SearchUnavailable):
        rag.law_search().search("sakko")


@pytest.mark.parametrize("body", [b"not json", b"{}"])
def test_an_answer_that_is_not_results_is_unavailable(body):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=body))
    law_search = FakeRag().law_search()
    law_search.client = httpx.Client(transport=transport, base_url="http://rag")

    with pytest.raises(SearchUnavailable):
        law_search.search("sakko")
