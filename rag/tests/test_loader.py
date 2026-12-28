import json
import re
import xml.etree.ElementTree as ET

import httpx2
import pytest

from loader import tilaajavastuu
from loader.__main__ import fetch, main

AKN = tilaajavastuu.AKN


def chunk_of(section, subsection=None):
    return next(
        chunk
        for chunk in tilaajavastuu.chunks()
        if chunk["metadata"]["section"] == section
        and chunk["metadata"].get("subsection") == subsection
    )


def without_spaces(text):
    return "".join(text.split())


def test_no_text_of_the_act_is_lost():
    act = ET.parse(tilaajavastuu.XML_PATH).getroot()
    wrapper = act.find(f".//{AKN}hcontainer[@name='statuteProvisionsWrapper']")
    loaded = without_spaces("".join(chunk["content"] for chunk in tilaajavastuu.chunks()))
    position = 0
    for fragment in map(without_spaces, wrapper.itertext()):
        if re.fullmatch(r"\(\d+\.\d+\.\d{4}/\d+\)", fragment):
            continue
        found = loaded.find(fragment, position)
        assert found >= 0, fragment
        position = found + len(fragment)


def test_list_items_are_on_their_own_lines_under_the_heading():
    lines = chunk_of("4 §", "1 mom.")["content"].split("\n")

    assert lines[:2] == ["4 § Poikkeukset soveltamisalasta", "Tätä lakia ei sovelleta, jos:"]
    assert lines[2].startswith("1) vuokratun työntekijän")
    assert lines[3].startswith("2) 2 §:n 1 momentin")


def test_metadata_of_an_inserted_section():
    assert chunk_of("5 a §", "2 mom.")["metadata"] == {
        "source": "Tilaajavastuulaki 1233/2006",
        "section": "5 a §",
        "subsection": "2 mom.",
        "title": "Rakentamistoimintaan liittyvä tilaajan selvitysvelvollisuus",
        "source_url": "https://www.finlex.fi/fi/lainsaadanto/2006/1233",
        "type": "laki",
        "language": "fi",
        "version": "20250729",
    }


def test_section_with_one_subsection_has_no_subsection():
    assert "subsection" not in chunk_of("11 §")["metadata"]


def test_repealed_section_keeps_its_note():
    chunk = chunk_of("9 a §")

    assert chunk["content"] == "9 a §\n9 a § on kumottu L:lla 22.5.2015/678."
    assert "title" not in chunk["metadata"]


def test_amendment_marks_and_amending_acts_are_left_out():
    contents = "\n".join(chunk["content"] for chunk in tilaajavastuu.chunks())

    assert "(10.8.2012/469)" not in contents
    assert "viivästyskorkoon" not in contents


def test_load_deletes_the_source_and_posts_it_again(monkeypatch):
    monkeypatch.setenv("RAG_URL", "http://rag.test")
    requests = []

    def handle(request):
        requests.append(request)
        return httpx2.Response(201 if request.method == "POST" else 200, json={})

    main([], httpx2.MockTransport(handle))

    probe, delete, post = requests
    assert (probe.method, probe.url.path) == ("POST", "/api/v1/search/semantic")
    assert (delete.method, delete.url.path) == ("DELETE", "/api/v1/chunks")
    assert delete.url.params["source"] == tilaajavastuu.SOURCE
    assert (post.method, str(post.url)) == ("POST", "http://rag.test/api/v1/chunks")
    assert json.loads(post.content) == tilaajavastuu.chunks()


def test_nothing_is_deleted_while_embeddings_are_unavailable():
    requests = []

    def handle(request):
        requests.append(request.method)
        return httpx2.Response(503, json={"detail": "Embeddings are not available"})

    with pytest.raises(SystemExit):
        main([], httpx2.MockTransport(handle))

    assert requests == ["POST"]


def test_failed_request_exits_with_the_reason():
    def handle(request):
        return httpx2.Response(503, json={"detail": "Embedding failed"})

    with pytest.raises(SystemExit, match="(?s)503.*Embedding failed"):
        main([], httpx2.MockTransport(handle))


def test_unreachable_service_exits_with_its_address(monkeypatch):
    monkeypatch.delenv("RAG_URL", raising=False)

    def handle(request):
        raise httpx2.ConnectError("refused", request=request)

    with pytest.raises(SystemExit, match="127.0.0.1:8001.*refused"):
        main([], httpx2.MockTransport(handle))


def test_fetch_saves_the_xml(tmp_path, monkeypatch):
    monkeypatch.setattr(tilaajavastuu, "XML_PATH", tmp_path / "act.xml")

    def handle(request):
        assert str(request.url) == tilaajavastuu.XML_URL
        return httpx2.Response(200, content=b"<act/>")

    fetch(tilaajavastuu, httpx2.MockTransport(handle))

    assert (tmp_path / "act.xml").read_bytes() == b"<act/>"
