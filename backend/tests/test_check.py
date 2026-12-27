from datetime import date
from decimal import Decimal

import pytest

from app.documents.schemas import Extracted, FileCheck, DocumentType, Status, Verdict
from app.rules.applicability import is_agency_work_covered, is_subcontract_covered
from app.rules.check import check_uploads, get_verdict
from examples.cases import (
    CASES,
    CHECK_DATE,
    INVOICE,
    OTHER_BUSINESS_ID,
    WRONG_ISSUER_TAX,
    accident_insurance,
    complete_uploads,
    sure,
    tax,
)


def statuses(uploads):
    return {r.name: r.status for r in check_uploads(uploads, CHECK_DATE).requirements}


def doubtful(upload, document_type=DocumentType.TAX):
    check = FileCheck(
        document_type=Extracted(value=document_type, confidence=0.5),
        issuer=sure("Verohallinto"),
    )
    return upload.model_copy(update={"file": "epaselva.pdf", "check": check})


@pytest.mark.parametrize(
    ("case", "verdict"),
    [
        ("kaikki_kunnossa", Verdict.PASSED),
        ("vanhentunut_todistus", Verdict.INCOMPLETE),
        ("tapaturmavakuutus_puuttuu", Verdict.INCOMPLETE),
        ("elakemaksut_maksusopimus", Verdict.PASSED),
        ("verovelka_maksujarjestely", Verdict.UNCLEAR),
        ("ytunnus_ei_tasmaa", Verdict.UNCLEAR),
        ("vaara_tiedosto", Verdict.PASSED),
        ("vaara_antaja", Verdict.INCOMPLETE),
    ],
)
def test_case(case, verdict):
    assert get_verdict(check_uploads(CASES[case], CHECK_DATE).requirements) == verdict


def test_all_in_order_case_still_passes_on_the_demo_deadline():
    result = check_uploads(CASES["kaikki_kunnossa"], date(2027, 1, 17))

    assert get_verdict(result.requirements) == Verdict.PASSED


def test_rejected_file_is_listed_and_not_used():
    result = check_uploads(complete_uploads(tax=WRONG_ISSUER_TAX), CHECK_DATE)

    assert [rejected.file for rejected in result.rejected_files] == ["verotodistus.pdf"]
    assert result.requirements[1].status == Status.MISSING
    assert result.requirements[1].source_file is None


def test_rejected_file_does_not_affect_the_business_id_check():
    other = tax(business_id=OTHER_BUSINESS_ID).model_copy(update={"check": INVOICE.check})

    assert set(statuses([*complete_uploads(), other]).values()) == {Status.PASSED}


def test_business_id_mismatch_keeps_failures():
    uploads = complete_uploads(
        accident_insurance=accident_insurance(
            business_id=OTHER_BUSINESS_ID, issued_on=date(2026, 1, 1)
        )
    )

    assert list(statuses(uploads).values()) == [Status.FAILED, *[Status.UNCLEAR] * 3]


def test_doubtful_file_turns_a_pass_into_unclear():
    result = check_uploads([*complete_uploads(), doubtful(tax())], CHECK_DATE)

    assert result.requirements[1].status == Status.UNCLEAR
    assert result.requirements[1].source_file == "epaselva.pdf"


def test_doubtful_file_alone_is_unclear_not_missing():
    assert statuses([doubtful(tax())])["Verovelka"] == Status.UNCLEAR


def test_doubtful_file_of_no_known_type_is_still_listed():
    unknown = doubtful(tax(), DocumentType.OTHER).model_copy(update={"certificate": None})

    result = check_uploads([*complete_uploads(), unknown], CHECK_DATE)

    assert [rejected.file for rejected in result.rejected_files] == ["epaselva.pdf"]


@pytest.mark.parametrize("order", [1, -1])
def test_newest_of_two_certificates_counts(order):
    old = tax(issued_on=date(2026, 11, 1), tax_debt=500)

    assert statuses([old, tax()][::order])["Verovelka"] == Status.PASSED


@pytest.mark.parametrize("issued_on", [date(2026, 12, 1), None])
def test_worst_counts_when_newest_is_not_known(issued_on):
    other = tax(issued_on=issued_on, tax_debt=500)

    assert statuses([tax(), other])["Verovelka"] == Status.UNCLEAR


def test_results_are_in_the_order_the_ui_shows():
    assert list(statuses([])) == [
        "Tapaturmavakuutus",
        "Verovelka",
        "Eläkevakuutus",
        "Kaupparekisteriote",
    ]
    assert set(statuses([]).values()) == {Status.MISSING}


@pytest.mark.parametrize(("value", "covered"), [("8999.99", False), ("9000", True)])
def test_subcontract_limit(value, covered):
    assert is_subcontract_covered(Decimal(value)) is covered


@pytest.mark.parametrize(("days", "covered"), [(10, False), (11, True)])
def test_agency_work_limit(days, covered):
    assert is_agency_work_covered(days) is covered
