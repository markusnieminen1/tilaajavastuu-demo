import pytest

from app.documents.reading import read_text
from app.documents.schemas import Extracted
from app.rules.common import MIN_CONFIDENCE
from conftest import FixedReader, example_files
from evals import run
from examples.cases import CASES, INVOICE, tax


@pytest.mark.parametrize("case", CASES)
def test_right_answers_have_no_mismatches(reader, case):
    assert run.result_mismatches(case, run.run_case(reader, case)) == []


def test_wrong_result_is_reported(reader):
    result = run.run_case(reader, "kaikki_kunnossa")

    mismatches = run.result_mismatches("vanhentunut_todistus", result)

    assert "verdict: expected incomplete, got passed" in mismatches


def test_checked_requirement_that_should_not_be_is_reported(reader):
    result = run.run_case(reader, "kaikki_kunnossa")

    assert run.result_mismatches("tapaturmavakuutus_puuttuu", result) == [
        "Tapaturmavakuutus: expected not_checked, got passed"
    ]


def test_each_document_is_read_once(reader):
    cached = run.CachingReader(reader)

    run.run_case(cached, "kaikki_kunnossa")
    run.run_case(cached, "kaikki_kunnossa")

    assert len(cached.calls()) == 8


@pytest.mark.parametrize(
    ("case", "file"), [("vaara_tiedosto", "lasku.pdf"), ("vaara_antaja", "verotodistus.pdf")]
)
def test_wrong_document_case_is_expected_to_be_refused(reader, case, file):
    assert [refused.file for refused in run.run_case(reader, case)] == [file]


def test_accepting_a_document_that_should_be_refused_is_reported(reader):
    accepted = run.run_case(reader, "kaikki_kunnossa")

    assert run.result_mismatches("vaara_tiedosto", accepted) == [
        "refused files: expected ['lasku.pdf'], got []"
    ]


def test_wrong_and_missing_fields_are_told_apart():
    read = tax(tax_debt=5).model_copy(update={"certificate": None})

    rows = {name: (actual, confidence) for name, _, actual, confidence in run.compare_fields(tax(), read)}

    assert rows["tax_debt"] == (None, None)
    assert rows["issuer"] == ("Verohallinto", 1.0)


def test_document_without_a_certificate_compares_type_and_issuer():
    assert [row[0] for row in run.compare_fields(INVOICE, INVOICE)] == ["type", "issuer", "certificate"]


def test_issuer_is_compared_without_case():
    assert run.is_same("Verohallinto", "VEROHALLINTO")
    assert not run.is_same("Varma", "Elo")


def test_confidence_report_separates_right_and_wrong():
    rows = [("a", 1, 1, 0.9), ("b", 1, 2, 0.4), ("c", 1, 1, 0.95)]

    report = run.confidence_report(rows)

    assert "2 right values, lowest confidence 0.9" in report
    assert "1 wrong, highest 0.4" in report


def test_agreeing_readings_give_no_disagreement():
    rows = run.compare_fields(tax(), tax(tax_debt=500))

    assert run.disagreements(rows, rows) == []


@pytest.mark.parametrize(
    ("first", "second", "wrong"),
    [
        (500, 0, "extractor"),
        (0, 500, "verifier"),
        (500, 700, "extractor and verifier"),
    ],
)
def test_disagreement_tells_who_differs_from_the_truth(first, second, wrong):
    lines = run.disagreements(
        run.compare_fields(tax(), tax(tax_debt=first)),
        run.compare_fields(tax(), tax(tax_debt=second)),
    )

    assert len(lines) == 1
    assert lines[0].startswith("tax_debt:")
    assert lines[0].endswith(f"(differs from truth: {wrong})")


def test_certificate_found_in_a_document_that_has_none_is_a_disagreement():
    found = INVOICE.model_copy(update={"certificate": tax().certificate})

    lines = run.disagreements(
        run.compare_fields(INVOICE, INVOICE), run.compare_fields(INVOICE, found)
    )

    assert [line.split(":")[0] for line in lines] == ["certificate"]


def test_values_without_a_stated_confidence_stay_out_of_the_report():
    no_certificate = tax().model_copy(update={"certificate": None})
    rows = run.compare_fields(tax(), no_certificate)

    report = run.confidence_report(rows)

    assert ("certificate", "tax", None, None) in rows
    assert "2 right values, lowest confidence 1.0" in report
    assert "0 wrong, highest None" in report


@pytest.mark.parametrize(
    ("confidence", "unsure"),
    [(None, False), (MIN_CONFIDENCE, False), (MIN_CONFIDENCE - 0.01, True)],
)
def test_only_a_stated_low_confidence_is_unsure(confidence, unsure):
    assert run.is_unsure(confidence) is unsure


class FixedVerifier:
    """Gets the PDF itself, and answers from the fixed reader by its text."""

    def __init__(self, reader):
        self.reader = reader

    def extract(self, content):
        return self.reader.extract(read_text(content))

    def classify(self, content):
        return self.reader.classify(read_text(content))


@pytest.fixture
def run_main(monkeypatch, capsys):
    """Runs the eval of one case without a key or a model, and returns what it printed."""

    def run_with(reader, verifier, case="kaikki_kunnossa"):
        monkeypatch.setattr(run, "load_dotenv", lambda path: None)
        monkeypatch.setattr(run.anthropic, "Anthropic", lambda api_key: None)
        monkeypatch.setattr(run, "ClaudeReader", lambda client: reader)
        monkeypatch.setattr(run, "ClaudeVerifier", lambda client: verifier)
        with pytest.raises(SystemExit) as exit:
            run.main([case])
        return exit.value.code, capsys.readouterr().out

    return run_with


def misread_tax(reader):
    """Makes the reader see a debt, unsurely read, in the tax certificate."""
    text = read_text(example_files("kaikki_kunnossa")["verotodistus.pdf"])
    check = tax().check.model_copy(
        update={"issuer": Extracted(value="Verohallinto", confidence=0.5)}
    )
    reader.knows_text(text, tax(tax_debt=500).model_copy(update={"check": check}))
    return reader


def test_main_passes_when_both_readings_are_right(reader, run_main):
    code, output = run_main(reader, FixedVerifier(reader))

    assert code == 0
    assert "DISAGREE" not in output
    assert "extractor and checker: 8 calls" in output
    assert "verifier: 8 calls" in output


def test_main_fails_on_a_wrong_extractor_and_shows_the_disagreement(reader, run_main):
    right = FixedReader()
    right.uploads = dict(reader.uploads)

    code, output = run_main(misread_tax(reader), FixedVerifier(right))

    assert code == 1
    assert "FAIL kaikki_kunnossa" in output
    assert "DISAGREE verotodistus.pdf tax_debt" in output
    assert "(differs from truth: extractor)" in output


def test_wrong_verifier_is_reported_but_does_not_fail_the_eval(reader, run_main):
    wrong = FixedReader()
    wrong.uploads = dict(reader.uploads)

    code, output = run_main(reader, FixedVerifier(misread_tax(wrong)))

    assert code == 0
    assert "(differs from truth: verifier)" in output


def test_main_compares_the_readings_of_a_refused_case(reader, run_main):
    code, output = run_main(reader, FixedVerifier(reader), "vaara_tiedosto")

    assert code == 0
    assert "ok   vaara_tiedosto" in output
    assert "extractor and checker: 10 calls" in output
    assert "verifier: 10 calls" in output
