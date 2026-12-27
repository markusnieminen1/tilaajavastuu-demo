import pytest

from app.documents.reading import MAX_FILE_BYTES
from conftest import make_pdf


def post(client, files, contract_type="subcontract", below_limit="false"):
    return client.post(
        "/api/v1/runs",
        data={"contract_type": contract_type, "below_limit": below_limit},
        files=[("files", (name, content, "application/pdf")) for name, content in files],
    )


def pdf_of_size(size):
    """Pads with a comment before startxref, which moves no object."""
    head, separator, tail = make_pdf("x").rpartition(b"startxref")
    padding = size - len(head + separator + tail) - 2
    return head + b"%" + b"x" * padding + b"\n" + separator + tail


def test_valid_upload_creates_a_run(client, store):
    response = post(client, [("a.pdf", make_pdf("x"))])

    assert response.status_code == 201
    assert [str(run_id) for run_id in store.runs] == [response.json()["id"]]


@pytest.mark.parametrize(
    ("contract_type", "limit"), [("subcontract", "9000"), ("agency", "10 työpäivää")]
)
def test_contract_under_the_limit_is_refused(client, store, contract_type, limit):
    response = post(client, [("a.pdf", b"never read")], contract_type, below_limit="true")

    assert response.status_code == 422
    assert limit in response.json()["detail"]
    assert store.runs == {}


@pytest.mark.parametrize(
    "data",
    [{"contract_type": "other", "below_limit": "false"}, {"below_limit": "false"}],
)
def test_bad_input_is_refused(client, store, data):
    files = [("files", ("a.pdf", make_pdf("x")))]

    assert client.post("/api/v1/runs", data=data, files=files).status_code == 422
    assert store.runs == {}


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


def test_two_files_with_one_name_are_refused(client, store):
    response = post(client, [("a.pdf", make_pdf("x")), ("a.pdf", make_pdf("y"))])

    assert response.status_code == 422
    assert store.runs == {}
