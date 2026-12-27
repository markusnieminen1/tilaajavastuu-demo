import pytest

from app.documents.schemas import Extracted
from evals import run
from examples.cases import CASES, INVOICE, tax


@pytest.mark.parametrize("case", CASES)
def test_right_answers_have_no_mismatches(reader, case):
    assert run.result_mismatches(case, run.run_case(reader, case)) == []


def test_wrong_result_is_reported(reader):
    result = run.run_case(reader, "kaikki_kunnossa")

    mismatches = run.result_mismatches("tapaturmavakuutus_puuttuu", result)

    assert "verdict: expected incomplete, got passed" in mismatches


def test_each_document_is_read_once(reader):
    cached = run.CachingReader(reader)

    run.run_case(cached, "kaikki_kunnossa")
    run.run_case(cached, "kaikki_kunnossa")

    assert len(cached.calls()) == 8


def test_wrong_and_missing_fields_are_told_apart():
    read = tax(tax_debt=5).model_copy(update={"certificate": None})

    rows = {name: (actual, confidence) for name, _, actual, confidence in run.compare_fields(tax(), read)}

    assert rows["tax_debt"] == (None, 0.0)
    assert rows["issuer"] == ("Verohallinto", 1.0)


def test_document_without_a_certificate_compares_type_and_issuer():
    assert [row[0] for row in run.compare_fields(INVOICE, INVOICE)] == ["type", "issuer"]


def test_issuer_is_compared_without_case():
    assert run.is_same("Verohallinto", "VEROHALLINTO")
    assert not run.is_same("Varma", "Elo")


def test_confidence_report_separates_right_and_wrong():
    rows = [("a", 1, 1, 0.9), ("b", 1, 2, 0.4), ("c", 1, 1, 0.95)]

    report = run.confidence_report(rows)

    assert "2 right values, lowest confidence 0.9" in report
    assert "1 wrong, highest 0.4" in report


def test_main_reports_and_fails_on_a_mismatch(reader, monkeypatch, capsys):
    monkeypatch.setattr(run, "load_dotenv", lambda path: None)
    monkeypatch.setattr(run, "ClaudeReader", lambda client: reader)
    monkeypatch.setattr(run.anthropic, "Anthropic", lambda api_key: None)
    first = run.documents(["kaikki_kunnossa"])
    text = next(t for t, upload in first.items() if upload.file == "verotodistus.pdf")
    reader.knows_text(text, tax(tax_debt=500).model_copy(
        update={"check": tax().check.model_copy(
            update={"issuer": Extracted(value="Verohallinto", confidence=0.5)}
        )}
    ))  # fmt: skip

    with pytest.raises(SystemExit) as exit:
        run.main(["kaikki_kunnossa"])

    output = capsys.readouterr().out
    assert exit.value.code == 1
    assert "FAIL kaikki_kunnossa" in output
    assert "verotodistus.pdf tax_debt" in output
    assert "8 calls" in output
