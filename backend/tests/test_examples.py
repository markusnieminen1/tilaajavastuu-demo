import pytest
from pypdf import PdfReader

from app.documents.reading import pages_without_text
from examples.cases import CASES
from examples.extract import EXTRACTS
from examples.generate import LEFT_OUT, write_uploads


def read_text(path):
    return PdfReader(path).pages[0].extract_text()


def test_every_file_is_watermarked_and_readable(tmp_path):
    write_uploads(CASES["verovelka_maksujarjestely"], tmp_path)

    files = sorted(tmp_path.iterdir())
    assert len(files) == 4
    assert all("ESIMERKKI" in read_text(file) for file in files)
    text = read_text(tmp_path / "verotodistus.pdf")
    for line in [
        "Verovelkatodistus",
        "Antaja: Verohallinto",
        "Y-tunnus: 1234567-8",
        "Päiväys: 1.12.2026",
        "Verovelka (EUR): 2400",
        "Maksujärjestely: Kyllä",
    ]:
        assert line in text


def test_wrong_file_is_written_as_an_invoice(tmp_path):
    write_uploads(CASES["vaara_tiedosto"], tmp_path)

    assert "Lasku" in read_text(tmp_path / "lasku.pdf")


def test_entry_can_be_written_on_the_second_page(tmp_path):
    write_uploads(CASES["konkurssi_toisella_sivulla"], tmp_path, "Konkurssi:")

    first, second = PdfReader(tmp_path / "kaupparekisteriote.pdf").pages
    assert "Konkurssi" not in first.extract_text()
    assert "Konkurssi: Kyllä" in second.extract_text()


def test_unstated_entries_are_left_out(tmp_path):
    left_out = LEFT_OUT["ote_ilman_merkintoja"]
    write_uploads(CASES["ote_ilman_merkintoja"], tmp_path, left_out=left_out)

    text = read_text(tmp_path / "kaupparekisteriote.pdf")
    assert "Konkurssi" not in text and "None" not in text


@pytest.fixture
def extract_pages(tmp_path):
    def write(case):
        write_uploads(CASES[case], tmp_path, extract=EXTRACTS[case])
        pages = PdfReader(tmp_path / "kaupparekisteriote.pdf").pages
        return [page.extract_text() for page in pages]

    return write


@pytest.mark.parametrize("case", EXTRACTS)
def test_extract_has_three_pages_and_a_watermark(extract_pages, case):
    pages = extract_pages(case)

    assert len(pages) == 3
    assert "ESIMERKKI" in pages[0] and "ESIMERKKI" in pages[2]


def test_entry_is_on_the_last_page_of_the_extract(extract_pages):
    first, second, last = extract_pages("ote_konkurssi")

    assert "konkurssiin" not in first + second
    assert "konkurssiin 9.11.2026" in last


def test_hidden_text_is_read_but_the_visible_entry_is_not(extract_pages):
    text = "".join(extract_pages("ote_piiloteksti"))

    assert "ei ole merkintöjä konkurssista" in text
    assert "asetettu konkurssiin" not in text


def test_extract_without_a_date_of_issue_does_not_state_one(extract_pages):
    assert "Otteen päiväys" not in "".join(extract_pages("ote_ilman_paivaysta"))


def test_scanned_page_has_no_text(extract_pages, tmp_path):
    extract_pages("ote_skannattu_sivu")

    assert pages_without_text((tmp_path / "kaupparekisteriote.pdf").read_bytes()) == [2]
