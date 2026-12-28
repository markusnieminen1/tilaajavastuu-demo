from pypdf import PdfReader

from examples.cases import CASES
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
