import pytest

from pypdf import PageObject

from app.api.uploads import NOT_CLASSIFIED
from app.documents.reading import MAX_FILE_BYTES
from app.documents.schemas import DocumentType, Extracted
from app.rules.common import MIN_CONFIDENCE
from app.rules.gate import NO_TEXT
from conftest import example_files, make_pdf
from examples.cases import CASES, sure, tax


def post(client, files):
    return client.post(
        "/api/v1/runs",
        files=[("files", (name, content, "application/pdf")) for name, content in files],
    )


def pdf_of_size(size):
    """Pads with a comment before startxref, which moves no object."""
    head, separator, tail = make_pdf("x").rpartition(b"startxref")
    padding = size - len(head + separator + tail) - 2
    return head + b"%" + b"x" * padding + b"\n" + separator + tail


@pytest.fixture(autouse=True)
def doubtful_by_default(reader):
    """Reads any made-up file as a doubtful one, which the gate lets through."""
    check = tax().check.model_copy(
        update={"issuer": Extracted(value="Verohallinto", confidence=0.5)}
    )
    reader.default = tax().model_copy(update={"check": check})


def test_valid_upload_creates_a_run(client, store):
    response = post(client, [("a.pdf", make_pdf("x"))])

    assert response.status_code == 201
    assert [str(run_id) for run_id in store.runs] == [response.json()["id"]]


def test_upload_without_files_is_refused(client, store):
    assert client.post("/api/v1/runs").status_code == 422
    assert store.runs == {}


def refused(response):
    return [(file["file"], file["reason"]) for file in response.json()["files"]]


@pytest.mark.parametrize(("size", "status"), [(MAX_FILE_BYTES, 201), (MAX_FILE_BYTES + 1, 413)])
def test_file_size_limit(client, size, status):
    content = pdf_of_size(size)

    assert len(content) == size
    assert post(client, [("a.pdf", content)]).status_code == status


@pytest.mark.parametrize(("count", "status"), [(10, 201), (11, 413)])
def test_file_count_limit(client, count, status):
    files = [(f"{number}.pdf", make_pdf("x")) for number in range(count)]

    assert post(client, files).status_code == status


@pytest.mark.parametrize(("pages", "status"), [(10, 201), (11, 415)])
def test_page_limit(client, pages, status):
    assert post(client, [("a.pdf", make_pdf("x", pages))]).status_code == status


@pytest.mark.parametrize(
    "content", [b"GIF89a", b"%PDF-1.4\nbroken"], ids=["wrong type", "broken pdf"]
)
def test_unreadable_file_refuses_the_whole_upload(client, store, content):
    response = post(client, [("good.pdf", make_pdf("x")), ("bad.pdf", content)])

    assert response.status_code == 415
    assert "bad.pdf" in response.json()["detail"]
    assert store.runs == {}


@pytest.mark.parametrize(
    ("content", "status", "reason"),
    [
        (pdf_of_size(MAX_FILE_BYTES + 1), 413, "Tiedosto on yli 5 Mt."),
        (b"GIF89a", 415, "Tiedosto ei ole luettava PDF."),
        (make_pdf("x", 11), 415, "Tiedostossa on yli 10 sivua."),
    ],
    ids=["too large", "unreadable", "too many pages"],
)
def test_refusal_of_one_file_names_it(client, content, status, reason):
    response = post(client, [("good.pdf", make_pdf("x")), ("bad.pdf", content)])

    assert response.status_code == status
    assert refused(response) == [("bad.pdf", reason)]
    assert "bad.pdf" in response.json()["detail"]


def test_too_many_files_is_about_no_single_file(client):
    files = [(f"{number}.pdf", make_pdf("x")) for number in range(11)]

    assert "files" not in post(client, files).json()


def test_two_files_with_one_name_are_refused(client, store):
    response = post(client, [("a.pdf", make_pdf("x")), ("a.pdf", make_pdf("y"))])

    assert response.status_code == 422
    assert refused(response) == [("a.pdf", "Kahdella tiedostolla on sama nimi.")]
    assert store.runs == {}


def example_upload(case):
    return list(example_files(case).items())


def known_file(reader, name, document_type=DocumentType.TAX, issuer="Verohallinto", confidence=1.0):
    content = make_pdf(name)
    check = tax().check.model_copy(
        update={
            "document_type": Extracted(value=document_type, confidence=confidence),
            "issuer": sure(issuer),
        }
    )
    reader.knows(content, tax().model_copy(update={"check": check}))
    return name, content


def test_the_four_documents_are_taken(client, store):
    assert post(client, example_upload("kaikki_kunnossa")).status_code == 201
    assert len(store.runs) == 1


@pytest.mark.parametrize(
    ("case", "file", "reason"),
    [
        ("vaara_tiedosto", "lasku.pdf", "ei ole mikään"),
        ("vaara_antaja", "verotodistus.pdf", "Antaja ei voi"),
    ],
)
def test_wrong_document_refuses_the_whole_upload(client, store, case, file, reason):
    response = post(client, example_upload(case))

    assert response.status_code == 422
    [line] = response.json()["detail"].split("\n")
    assert line.startswith(f"{file}: ") and reason in line
    assert store.runs == {}


@pytest.mark.parametrize(
    ("document_type", "issuer", "reason"),
    [
        (DocumentType.OTHER, "Verohallinto", "ei ole mikään"),
        (None, "Verohallinto", "tyyppiä ei tunnistettu"),
        (DocumentType.TAX, None, "ei löytynyt antajaa"),
        (DocumentType.TAX, "Varma", "Antaja ei voi"),
    ],
)
def test_each_reason_for_refusal(client, reader, store, document_type, issuer, reason):
    response = post(client, [known_file(reader, "a.pdf", document_type, issuer)])

    assert response.status_code == 422
    assert reason in response.json()["detail"]
    assert store.runs == {}


def test_every_bad_file_is_named_on_its_own_line(client, reader):
    files = [
        known_file(reader, "lasku.pdf", DocumentType.OTHER),
        ("skannaus.pdf", make_pdf()),
        known_file(reader, "vero.pdf"),
    ]

    response = post(client, files)

    lines = response.json()["detail"].split("\n")
    assert [line.split(":")[0] for line in lines] == ["lasku.pdf", "skannaus.pdf"]
    assert lines[1] == f"skannaus.pdf: {NO_TEXT}"
    assert [f"{file}: {reason}" for file, reason in refused(response)] == lines


def test_no_model_is_asked_about_a_file_without_text(client, reader, monkeypatch):
    monkeypatch.setattr(reader, "classify", lambda text: pytest.fail("asked"))

    assert post(client, [("skannaus.pdf", make_pdf())]).status_code == 422


@pytest.mark.parametrize("confidence", [MIN_CONFIDENCE, 1.0])
def test_two_documents_of_one_type_are_refused(client, reader, store, confidence):
    files = [known_file(reader, name, confidence=confidence) for name in ("a.pdf", "b.pdf")]

    response = post(client, files)

    assert response.status_code == 422
    lines = response.json()["detail"].split("\n")
    assert [line.split(":")[0] for line in lines] == ["a.pdf", "b.pdf"]
    assert all("a.pdf, b.pdf" in line for line in lines)
    assert store.runs == {}


def test_doubtful_file_is_not_a_duplicate(client, reader):
    files = [
        known_file(reader, "a.pdf"),
        known_file(reader, "b.pdf", confidence=MIN_CONFIDENCE - 0.01),
    ]

    assert post(client, files).status_code == 201


def test_doubtful_wrong_document_is_not_refused(client, reader):
    file = known_file(reader, "a.pdf", DocumentType.OTHER, confidence=MIN_CONFIDENCE - 0.01)

    assert post(client, [file]).status_code == 201


def test_checker_is_asked_once_per_file_and_traced(client, reader, store, monkeypatch):
    asked = []
    classify = reader.classify
    monkeypatch.setattr(reader, "classify", lambda text: asked.append(text) or classify(text))

    run_id = post(client, example_upload("kaikki_kunnossa")).json()["id"]

    assert len(asked) == len(set(asked)) == len(CASES["kaikki_kunnossa"])
    trace = client.get(f"/api/v1/runs/{run_id}/trace").json()
    roles = [e["payload"]["role"] for e in trace if e["kind"] == "model_call"]
    assert (roles.count("checker"), roles.count("extractor")) == (4, 4)


def test_model_failure_gives_503_without_details_or_a_run(client, reader, store, monkeypatch):
    def fail(text):
        raise TypeError("secret detail")

    monkeypatch.setattr(reader, "classify", fail)

    response = post(client, [("a.pdf", make_pdf("x"))])

    assert response.status_code == 503
    assert response.json() == {"detail": NOT_CLASSIFIED}
    assert store.runs == {}


def test_text_that_cannot_be_extracted_is_unreadable(client, store, monkeypatch):
    def fail(page):
        raise KeyError("broken page")

    content = make_pdf("x")
    monkeypatch.setattr(PageObject, "extract_text", fail)

    assert post(client, [("a.pdf", content)]).status_code == 415
    assert store.runs == {}
