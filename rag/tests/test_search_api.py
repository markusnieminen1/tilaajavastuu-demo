import pytest

SEARCHES = ["/api/v1/search/semantic", "/api/v1/search/keyword"]


@pytest.fixture
def stored(client, embedder):
    embedder.vectors |= {
        "Tilaajan on pyydettävä selvitys verovelasta.": [1.0, 0.0, 0.0],
        "Laiminlyöntimaksu määrätään tilaajalle.": [0.6, 0.8, 0.0],
        "Selvitys työeläkevakuutuksista.": [0.0, 1.0, 0.0],
    }
    metadata = [
        {"source": "laki", "section": "5 §", "year": 2006},
        {"source": "laki", "section": "9 §", "year": 2015},
        {"source": "ohje", "section": "5 §", "year": "2006"},
    ]
    body = [
        {"content": content, "metadata": item}
        for content, item in zip(embedder.vectors, metadata)
    ]
    assert client.post("/api/v1/chunks", json=body).status_code == 201


def sections(response):
    results = response.json()["results"]
    return [(item["metadata"]["source"], item["metadata"]["section"]) for item in results]


def search(client, path, query, **options):
    return client.post(path, json={"query": query, **options})


def test_semantic_results_are_ordered_by_closeness(client, embedder, stored):
    embedder.vectors["kysymys"] = [1.0, 0.0, 0.0]

    results = search(client, SEARCHES[0], "kysymys").json()["results"]

    assert [item["score"] for item in results] == pytest.approx([1.0, 0.6, 0.0])
    assert results[0]["content"].startswith("Tilaajan")
    assert set(results[0]) == {"id", "content", "metadata", "score"}


def test_semantic_search_only_sees_the_current_model(client, embedder, stored):
    embedder.model = "other-model"

    assert search(client, SEARCHES[0], "kysymys").json() == {"results": []}


def test_keyword_search_finds_inflected_words(client, stored):
    response = search(client, SEARCHES[1], "tilaaja")

    assert sorted(sections(response)) == [("laki", "5 §"), ("laki", "9 §")]


def test_keyword_search_needs_only_one_word_and_ranks_more_matches_first(client, stored):
    response = search(client, SEARCHES[1], "paljonko laiminlyöntimaksu on tilaajalle ja selvitys")

    assert len(sections(response)) == 3
    assert sections(response)[0] == ("laki", "9 §")


@pytest.mark.parametrize("query", ["kissa", "?!", "ja on", "' | ! & <-> :*", "'); DROP TABLE x;--"])
def test_keyword_search_without_a_match_is_empty(client, stored, query):
    response = search(client, SEARCHES[1], query)

    assert (response.status_code, response.json()) == (200, {"results": []})


@pytest.mark.parametrize("path", SEARCHES)
@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        ({"source": "ohje"}, [("ohje", "5 §")]),
        ({"section": "5 §", "source": "laki"}, [("laki", "5 §")]),
        ({"section": ["9 §", "12 §"]}, [("laki", "9 §")]),
        ({"year": 2006}, [("laki", "5 §")]),
        ({"year": "2006"}, [("ohje", "5 §")]),
        ({"source": []}, []),
        ({"missing": "x"}, []),
        ({"source": "laki' OR '1'='1"}, []),
        ({"source') OR ('1'='1": "x"}, []),
    ],
)
def test_filters(client, stored, path, filters, expected):
    response = search(client, path, "selvitys tilaaja laiminlyöntimaksu", filters=filters)

    assert response.status_code == 200
    assert sorted(sections(response)) == expected


@pytest.mark.parametrize("path", SEARCHES)
def test_limit_and_its_bounds(client, stored, path):
    query = "selvitys laiminlyöntimaksu"

    assert len(sections(search(client, path, query, limit=1))) == 1
    assert search(client, path, query, limit=20).status_code == 200
    assert search(client, path, query, limit=0).status_code == 422
    assert search(client, path, query, limit=21).status_code == 422


def test_default_limit_is_five(client):
    client.post(
        "/api/v1/chunks",
        json=[{"content": "selvitys", "metadata": {"source": "x"}}] * 6,
    )

    for path in SEARCHES:
        assert len(search(client, path, "selvitys").json()["results"]) == 5


@pytest.mark.parametrize("path", SEARCHES)
@pytest.mark.parametrize(
    "body",
    [{}, {"query": ""}, {"query": "a\x00"}, {"query": "a", "filters": []}, {"query": "a", "x": 1}],
)
def test_bad_search_is_refused(client, path, body):
    assert client.post(path, json=body).status_code == 422


def test_semantic_search_without_the_provider(client, embedder):
    embedder.broken = True

    assert search(client, SEARCHES[0], "a").status_code == 503
    assert search(client, SEARCHES[1], "a").status_code == 200
