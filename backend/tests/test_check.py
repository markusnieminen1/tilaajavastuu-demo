from datetime import date

import pytest

from app.documents.schemas import Extracted, FileCheck, DocumentType, Status, Verdict
from app.rules.check import check_uploads, get_verdict
from examples.cases import (
    CASES,
    CHECK_DATE,
    INVOICE,
    OTHER_BUSINESS_ID,
    WRONG_ISSUER_TAX,
    accident_insurance,
    complete_uploads,
    pension_insurance,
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
        ("tapaturmavakuutus_puuttuu", Verdict.PASSED),
        ("elakemaksut_maksusopimus", Verdict.PASSED),
        ("verovelka_maksujarjestely", Verdict.UNCLEAR),
        ("ytunnus_ei_tasmaa", Verdict.INCOMPLETE),
        ("nimi_ei_tasmaa", Verdict.PASSED),
        ("vaara_tiedosto", Verdict.PASSED),
        ("vaara_antaja", Verdict.PASSED),
        ("ote_monisivuinen", Verdict.PASSED),
        ("ote_konkurssi", Verdict.UNCLEAR),
        ("ote_selvitystila", Verdict.UNCLEAR),
        ("ote_saneeraus", Verdict.UNCLEAR),
        ("ote_poistettu", Verdict.INCOMPLETE),
        ("ote_vanhentunut", Verdict.INCOMPLETE),
        ("ote_ilman_paivaysta", Verdict.UNCLEAR),
        ("ote_paattynyt_selvitystila", Verdict.UNCLEAR),
        ("ote_ytunnus_ei_tasmaa", Verdict.INCOMPLETE),
        ("ote_entiset_nimet", Verdict.PASSED),
        ("ote_piiloteksti", Verdict.UNCLEAR),
        ("ote_skannattu_sivu", Verdict.UNCLEAR),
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
    assert result.requirements[1].status == Status.NOT_CHECKED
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

    assert list(statuses(uploads).values()) == [Status.FAILED] * 4


def test_doubtful_file_turns_a_pass_into_unclear():
    result = check_uploads([*complete_uploads(), doubtful(tax())], CHECK_DATE)

    assert result.requirements[1].status == Status.UNCLEAR
    assert result.requirements[1].source_file == "epaselva.pdf"


def test_doubtful_file_alone_is_unclear_not_left_unchecked():
    assert statuses([doubtful(tax())])["Verovelka"] == Status.UNCLEAR


def test_doubtful_file_of_no_known_type_is_still_listed():
    unknown = doubtful(tax(), DocumentType.OTHER).model_copy(update={"certificate": None})

    result = check_uploads([*complete_uploads(), unknown], CHECK_DATE)

    assert [rejected.file for rejected in result.rejected_files] == ["epaselva.pdf"]


def test_results_are_in_the_order_the_ui_shows():
    assert list(statuses([])) == [
        "Tapaturmavakuutus",
        "Verovelka",
        "Eläkevakuutus",
        "Kaupparekisteriote",
    ]
    assert set(statuses([]).values()) == {Status.NOT_CHECKED}


@pytest.mark.parametrize(
    ("statuses_in", "verdict"),
    [
        ([Status.NOT_CHECKED] * 4, Verdict.NOT_CHECKED),
        ([Status.PASSED, *[Status.NOT_CHECKED] * 3], Verdict.PASSED),
        ([Status.PASSED] * 4, Verdict.PASSED),
        ([Status.UNCLEAR, *[Status.NOT_CHECKED] * 3], Verdict.UNCLEAR),
        ([Status.FAILED, *[Status.NOT_CHECKED] * 3], Verdict.INCOMPLETE),
        ([Status.FAILED, Status.UNCLEAR, Status.PASSED, Status.NOT_CHECKED], Verdict.INCOMPLETE),
    ],
)
def test_verdict_covers_only_checked_requirements(statuses_in, verdict):
    result = check_uploads([], CHECK_DATE).requirements
    requirements = [r.model_copy(update={"status": s}) for r, s in zip(result, statuses_in)]

    assert get_verdict(requirements) == verdict


def test_upload_that_gives_nothing_to_check_does_not_pass():
    unknown = doubtful(tax(), DocumentType.OTHER).model_copy(update={"certificate": None})

    result = check_uploads([unknown], CHECK_DATE)

    assert get_verdict(result.requirements) == Verdict.NOT_CHECKED


def test_single_file_is_judged_alone():
    result = check_uploads([tax()], CHECK_DATE)

    assert [r.status for r in result.requirements] == [
        Status.NOT_CHECKED,
        Status.PASSED,
        Status.NOT_CHECKED,
        Status.NOT_CHECKED,
    ]
    assert get_verdict(result.requirements) == Verdict.PASSED


@pytest.mark.parametrize(
    ("name", "warned"),
    [
        ("Esimerkki Infra Oy", False),
        ("Esimerkki Infra OY", True),
        ("Esimerkki Rakennus Oy", True),
        (None, False),
    ],
    ids=["same", "differs in case", "differs", "not stated"],
)
def test_differing_company_name_only_warns(name, warned):
    uploads = complete_uploads(pension_insurance=pension_insurance(company_name=name))

    result = check_uploads(uploads, CHECK_DATE)

    assert get_verdict(result.requirements) == Verdict.PASSED
    assert bool(result.warnings) is warned
    if warned:
        assert f"elakevakuutus.pdf {name}" in result.warnings[0]
