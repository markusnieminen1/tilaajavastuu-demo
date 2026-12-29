from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.repository.chunk_repo import MAX_LISTED

LAW = "Tilaajavastuulaki 1233/2006"


def chunk(content, source=LAW, **metadata):
    return {"content": content, "metadata": {"source": source, **metadata}}


def rows(engine):
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM rag.chunks")).scalar_one()


def test_adding_chunks_returns_their_ids_in_order(client, engine):
    response = client.post("/api/v1/chunks", json=[chunk("yksi"), chunk("kaksi")])

    assert response.status_code == 201
    ids = response.json()["ids"]
    with engine.connect() as connection:
        query = text("SELECT content, model FROM rag.chunks WHERE id = :id")
        saved = [connection.execute(query, {"id": item}).one() for item in ids]
    assert [tuple(row) for row in saved] == [("yksi", "fake-model"), ("kaksi", "fake-model")]


def test_metadata_keeps_any_extra_keys(client):
    metadata = {"section": "5 §", "version": "678/2015", "tags": ["a"], "number": 2}
    client.post("/api/v1/chunks", json=[chunk("verot", **metadata)])

    result = client.post("/api/v1/search/keyword", json={"query": "verot"}).json()["results"][0]

    assert result["metadata"] == {"source": LAW, **metadata}


@pytest.mark.parametrize(
    "body",
    [
        [],
        chunk("not a list"),
        [chunk("")],
        [{"content": "x"}],
        [{"content": "x", "metadata": {}}],
        [chunk("x", source="")],
        [chunk("x", section=5)],
        [chunk("x") | {"extra": 1}],
        [chunk("nul \x00")],
        [chunk("x", note="nul \x00")],
    ],
)
def test_bad_chunks_are_refused(client, engine, body):
    assert client.post("/api/v1/chunks", json=body).status_code == 422
    assert rows(engine) == 0


def test_text_that_only_looks_like_an_escaped_nul_is_kept(client, engine):
    assert client.post("/api/v1/chunks", json=[chunk("a \\u0000 b")]).status_code == 201


def test_nothing_is_saved_when_embedding_fails(client, embedder, engine):
    embedder.broken = True

    response = client.post("/api/v1/chunks", json=[chunk("yksi")])

    assert response.status_code == 503
    assert response.json() == {"detail": "Embeddings are not available"}
    assert rows(engine) == 0


def test_nothing_is_saved_when_one_chunk_cannot_be_stored(client, embedder, engine):
    embedder.vectors["kaksi"] = []

    with pytest.raises(DBAPIError):
        client.post("/api/v1/chunks", json=[chunk("yksi"), chunk("kaksi")])
    assert rows(engine) == 0


def test_deleting_one_chunk(client, engine):
    first, _ = client.post("/api/v1/chunks", json=[chunk("a"), chunk("b")]).json()["ids"]

    response = client.delete(f"/api/v1/chunks/{first}")

    assert (response.status_code, response.json()) == (200, {"deleted": 1})
    assert rows(engine) == 1


def test_deleting_an_unknown_chunk(client):
    assert client.delete(f"/api/v1/chunks/{uuid4()}").status_code == 404
    assert client.delete("/api/v1/chunks/not-an-id").status_code == 422


def test_deleting_a_source_leaves_the_others(client, engine):
    client.post("/api/v1/chunks", json=[chunk("a"), chunk("b"), chunk("c", source="Ohje")])

    response = client.delete("/api/v1/chunks", params={"source": LAW})

    assert response.json() == {"deleted": 2}
    assert rows(engine) == 1
    assert client.delete("/api/v1/chunks", params={"source": LAW}).json() == {"deleted": 0}


@pytest.mark.parametrize("params", [{}, {"source": ""}, {"source": "a\x00"}])
def test_deleting_without_a_source_deletes_nothing(client, engine, params):
    client.post("/api/v1/chunks", json=[chunk("a")])

    assert client.delete("/api/v1/chunks", params=params).status_code == 422
    assert rows(engine) == 1


def citation(content, source=LAW, **values):
    empty = dict.fromkeys(["section", "subsection", "title", "source_url"])
    return {"source": source, **empty, **values, "content": content}


def list_citations(client, **params):
    return client.get("/api/v1/chunks/citations", params=params).json()["citations"]


def test_listing_sources_gives_each_once(client):
    client.post("/api/v1/chunks", json=[chunk("a"), chunk("b"), chunk("c", source="Ohje")])

    response = client.get("/api/v1/chunks/sources")

    assert (response.status_code, response.json()) == (200, {"sources": ["Ohje", LAW]})


def test_listing_without_chunks_is_empty(client):
    assert client.get("/api/v1/chunks/sources").json() == {"sources": []}
    assert list_citations(client) == []


def test_citations_of_one_source_are_unique_and_in_the_order_of_the_law(client):
    wanted = [
        {"section": "10 §"},
        {"section": "5 a §"},
        {"section": "5 §", "subsection": "2 mom."},
        {"section": "5 §", "subsection": "1 mom.", "title": "Selvitykset", "source_url": "u"},
    ]
    chunks = [chunk("a", **values) for values in [*wanted, wanted[0]]]
    client.post("/api/v1/chunks", json=[*chunks, chunk("b", source="Ohje")])

    assert list_citations(client, source=LAW) == [
        citation("a", **wanted[3]),
        citation("a", **wanted[2]),
        citation("a", **wanted[1]),
        citation("a", **wanted[0]),
    ]


@pytest.mark.parametrize("params", [{}, {"source": ""}])
def test_citations_without_a_source_cover_all_sources(client, params):
    client.post("/api/v1/chunks", json=[chunk("a"), chunk("b", source="Ohje")])

    assert list_citations(client, **params) == [citation("b", "Ohje"), citation("a")]


def test_different_texts_with_the_same_metadata_are_all_listed(client):
    client.post("/api/v1/chunks", json=[chunk("b"), chunk("a")])

    assert list_citations(client) == [citation("a"), citation("b")]


def test_citations_of_an_unknown_source(client):
    client.post("/api/v1/chunks", json=[chunk("a")])

    assert list_citations(client, source="Muu") == []


def test_citations_of_a_source_with_a_nul_are_refused(client):
    response = client.get("/api/v1/chunks/citations", params={"source": "a\x00"})

    assert response.status_code == 422


@pytest.mark.parametrize("count", [MAX_LISTED, MAX_LISTED + 1])
def test_lists_stop_at_the_limit(client, count):
    chunks = [chunk("a", source=f"s{n:04}", section=f"{n} §") for n in range(count)]
    client.post("/api/v1/chunks", json=chunks)

    assert len(client.get("/api/v1/chunks/sources").json()["sources"]) == MAX_LISTED
    assert len(list_citations(client)) == MAX_LISTED
