from datetime import date, timedelta

import pytest
from conftest import unsure

from app.documents.schemas import DocumentType, Extracted, FileCheck, Status, TaxCertificateKind
from app.rules.check import check_uploads
from app.rules.common import MIN_CONFIDENCE, judge_certificate
from app.rules.requirements import REQUIREMENTS
from examples.cases import (
    CASES,
    CHECK_DATE,
    accident_insurance,
    pension_insurance,
    sure,
    tax,
    trade_register,
)

PASSED, FAILED, UNCLEAR = Status.PASSED, Status.FAILED, Status.UNCLEAR
NOT_CHECKED = Status.NOT_CHECKED
DAY = timedelta(days=1)
LAW = "Laki 1233/2006"

DATE = "Päiväys on luettavissa eikä tulevaisuudessa"
AGE = "Todistus on enintään 3 kuukautta vanha"
BUSINESS_ID = "Y-tunnus on luettavissa"
INSURED = "Tapaturmavakuutus on otettu"
VALID = "Vakuutus on voimassa tarkistuspäivänä"
DEBT = "Ei verovelkaa"
RETURNS = "Veroilmoitukset on annettu"
PENSION = "Eläkevakuutus on otettu"
PREMIUMS = "Maksut on maksettu tai niistä on maksusopimus"
REMOVAL = "Yritystä ei ole poistettu kaupparekisteristä"
BANKRUPTCY = "Ei konkurssimerkintää"
LIQUIDATION = "Ei selvitystilamerkintää"
RESTRUCTURING = "Ei saneerausmerkintää"


def checks_of(upload):
    certificate = upload.certificate
    judge = next(r.judge for r in REQUIREMENTS if r.document_type == certificate.document_type)
    return {c.label: c for c in judge_certificate(certificate, CHECK_DATE, judge)[2]}


@pytest.mark.parametrize(
    ("upload", "label", "status", "texts"),
    [
        (tax(), DATE, PASSED, ["1.12.2026", "15.12.2026"]),
        (tax(issued_on=CHECK_DATE), DATE, PASSED, ["15.12.2026"]),
        (tax(issued_on=CHECK_DATE + DAY), DATE, UNCLEAR, ["16.12.2026"]),
        (tax(issued_on=None), DATE, UNCLEAR, ["ei ilmoitettu"]),
        (tax(issued_on=date(2026, 9, 15)), AGE, PASSED, ["kelpaa 15.12.2026 asti"]),
        (tax(issued_on=date(2026, 9, 14)), AGE, FAILED, ["14.9.2026", "14.12.2026", "15.12.2026"]),
        (tax(issued_on=None), AGE, UNCLEAR, ["ei voida arvioida"]),
        (tax(issued_on=CHECK_DATE + DAY), AGE, UNCLEAR, ["ei voida arvioida"]),
        (tax(), BUSINESS_ID, PASSED, ["1234567-8"]),
        (tax(business_id=None), BUSINESS_ID, UNCLEAR, ["ei ilmoitettu"]),
        (accident_insurance(), INSURED, PASSED, ["Kyllä"]),
        (accident_insurance(insured=False), INSURED, FAILED, ["Ei."]),
        (accident_insurance(insured=None), INSURED, UNCLEAR, ["ei ilmoitettu"]),
        (accident_insurance(), VALID, PASSED, ["1.1.2026", "31.12.2027", "15.12.2026"]),
        (accident_insurance(valid_from=CHECK_DATE), VALID, PASSED, ["15.12.2026"]),
        (accident_insurance(valid_until=CHECK_DATE), VALID, PASSED, ["15.12.2026"]),
        (accident_insurance(valid_from=CHECK_DATE + DAY), VALID, FAILED, ["16.12.2026"]),
        (accident_insurance(valid_until=CHECK_DATE - DAY), VALID, FAILED, ["14.12.2026"]),
        (accident_insurance(valid_until=None), VALID, UNCLEAR, ["Voimassa asti: ei ilmoitettu"]),
        (
            accident_insurance(valid_until=None, until_further_notice=True),
            VALID,
            PASSED,
            ["Voimassa toistaiseksi: Kyllä"],
        ),
        (tax(), DEBT, PASSED, ["0,00 €", "Todistus verojen maksamisesta"]),
        (tax(tax_debt="0.01"), DEBT, UNCLEAR, ["0,01 €", "Maksujärjestely: Ei"]),
        (tax(tax_debt=None, kind=None), DEBT, UNCLEAR, ["Verovelka: ei ilmoitettu"]),
        (tax(), RETURNS, PASSED, ["puuttuu: Ei"]),
        (tax(returns_missing=True), RETURNS, UNCLEAR, ["puuttuu: Kyllä"]),
        (
            tax(returns_missing=None, kind=TaxCertificateKind.TAX_DEBT),
            RETURNS,
            UNCLEAR,
            ["Verovelkatodistus", "ei ilmoitettu"],
        ),
        (pension_insurance(), PENSION, PASSED, ["Kyllä"]),
        (pension_insurance(insured=False), PENSION, FAILED, ["Ei."]),
        (pension_insurance(insured=None), PENSION, UNCLEAR, ["ei ilmoitettu"]),
        (pension_insurance(), PREMIUMS, PASSED, ["0,00 €"]),
        (
            pension_insurance(unpaid_premiums=1800, payment_agreement=True),
            PREMIUMS,
            PASSED,
            ["1 800,00 €", "Maksusopimus: Kyllä"],
        ),
        (pension_insurance(unpaid_premiums="0.01"), PREMIUMS, FAILED, ["0,01 €", "Ei."]),
        (pension_insurance(unpaid_premiums=None), PREMIUMS, UNCLEAR, ["ei ilmoitettu"]),
        (
            pension_insurance(unpaid_premiums=5, payment_agreement=None),
            PREMIUMS,
            UNCLEAR,
            ["Maksusopimus: ei ilmoitettu"],
        ),
        (trade_register(), REMOVAL, PASSED, ["Ei."]),
        (trade_register(removed=True), REMOVAL, FAILED, ["Kyllä"]),
        (trade_register(removed=None), REMOVAL, PASSED, ["ei merkintää otteella"]),
        (trade_register(removed=unsure(None)), REMOVAL, UNCLEAR, ["ei ilmoitettu"]),
        (trade_register(), BANKRUPTCY, PASSED, ["Konkurssi: Ei"]),
        (trade_register(bankruptcy=True), BANKRUPTCY, UNCLEAR, ["Konkurssi: Kyllä"]),
        (trade_register(bankruptcy=None), BANKRUPTCY, PASSED, ["ei merkintää otteella"]),
        (trade_register(bankruptcy=unsure(None)), BANKRUPTCY, UNCLEAR, ["ei ilmoitettu"]),
        (trade_register(), LIQUIDATION, PASSED, ["Selvitystila: Ei"]),
        (trade_register(liquidation=True), LIQUIDATION, UNCLEAR, ["Kyllä"]),
        (trade_register(liquidation=None), LIQUIDATION, PASSED, ["ei merkintää otteella"]),
        (trade_register(liquidation=unsure(None)), LIQUIDATION, UNCLEAR, ["ei ilmoitettu"]),
        (trade_register(), RESTRUCTURING, PASSED, ["Saneerausmenettely: Ei"]),
        (trade_register(restructuring=True), RESTRUCTURING, UNCLEAR, ["Kyllä"]),
        (trade_register(restructuring=None), RESTRUCTURING, PASSED, ["ei merkintää otteella"]),
        (trade_register(restructuring=unsure(None)), RESTRUCTURING, UNCLEAR, ["ei ilmoitettu"]),
    ],
)
def test_check_explains_the_value_it_used(upload, label, status, texts):
    check = checks_of(upload)[label]

    assert check.status == status
    for text in texts:
        assert text in check.explanation


@pytest.mark.parametrize(
    ("confidence", "status", "noted"),
    [(MIN_CONFIDENCE, PASSED, False), (MIN_CONFIDENCE - 0.01, UNCLEAR, True)],
)
def test_unsure_value_says_so(confidence, status, noted):
    upload = tax()
    doubtful = Extracted(value=upload.certificate.business_id.value, confidence=confidence)
    certificate = upload.certificate.model_copy(update={"business_id": doubtful})

    check = checks_of(upload.model_copy(update={"certificate": certificate}))[BUSINESS_ID]

    assert check.status == status
    assert "1234567-8" in check.explanation
    assert ("epävarma" in check.explanation) is noted


def requirements(uploads):
    return {r.name: r for r in check_uploads(uploads, CHECK_DATE).requirements}


def test_checks_are_listed_in_order_with_the_law_behind_them():
    result = requirements(CASES["kaikki_kunnossa"])["Tapaturmavakuutus"]

    assert [(c.label, c.section) for c in result.checks] == [
        ("Todistus löytyi", f"{LAW}, 5 a § 1 mom."),
        ("Antaja voi antaa tällaisen todistuksen", None),
        (DATE, None),
        (AGE, f"{LAW}, 7 §"),
        (BUSINESS_ID, None),
        (INSURED, f"{LAW}, 5 a § 1 mom."),
        (VALID, f"{LAW}, 5 a § 1 mom."),
    ]
    assert "tapaturmavakuutus.pdf" in result.checks[0].explanation
    assert "Esimerkkivakuutus" in result.checks[1].explanation


def test_our_own_checks_name_no_section():
    results = requirements(CASES["kaikki_kunnossa"])
    sections = {c.label: c.section for r in results.values() for c in r.checks}

    own = [DATE, BUSINESS_ID, RETURNS, BANKRUPTCY, LIQUIDATION, RESTRUCTURING]
    assert [sections[label] for label in own] == [None] * len(own)


def test_old_certificate_still_fails_though_its_content_passes():
    result = requirements([tax(issued_on=date(2026, 8, 1))])["Verovelka"]
    statuses = {c.label: c.status for c in result.checks}

    assert result.status == FAILED
    assert (statuses[AGE], statuses[DEBT]) == (FAILED, PASSED)


def test_requirement_without_a_document_is_only_marked_not_checked():
    result = requirements([])["Verovelka"]

    assert [(c.label, c.status) for c in result.checks] == [("Todistus", NOT_CHECKED)]
    assert result.reason == "Tähän vaatimukseen ei ladattu todistusta."
    assert result.checks[0].section == "Laki 1233/2006, 5 § 1 mom. 3 kohta"


def doubtful_tax(file="epaselva.pdf"):
    check = FileCheck(
        document_type=Extracted(value=DocumentType.TAX, confidence=0.5),
        issuer=sure("Verohallinto"),
    )
    return tax().model_copy(update={"file": file, "check": check})


def test_doubtful_file_alone_is_explained_instead_of_not_checked():
    [check] = requirements([doubtful_tax()])["Verovelka"].checks

    assert check.status == UNCLEAR
    for text in ["epaselva.pdf", "Verotodistus (epävarma", "Verohallinto"]:
        assert text in check.explanation


def test_doubtful_file_is_added_after_the_accepted_one():
    result = requirements([tax(), doubtful_tax()])["Verovelka"]

    assert [c.status for c in result.checks[:-1]] == [PASSED] * 7
    assert result.checks[-1].status == UNCLEAR
    assert "epaselva.pdf" in result.checks[-1].explanation


def test_mismatch_names_the_numbers_and_files():
    results = requirements(CASES["ytunnus_ei_tasmaa"])

    for result in results.values():
        mismatch = result.checks[-1]
        assert (mismatch.status, mismatch.section) == (UNCLEAR, None)
        for text in ["elakevakuutus.pdf 7654321-0", "verotodistus.pdf 1234567-8"]:
            assert text in mismatch.explanation


def test_mismatch_is_not_listed_for_an_unchecked_requirement():
    uploads = [u for u in CASES["ytunnus_ei_tasmaa"] if u.file != "verotodistus.pdf"]

    assert [c.status for c in requirements(uploads)["Verovelka"].checks] == [NOT_CHECKED]


def test_reason_is_not_sent_with_a_check():
    check = requirements([tax()])["Verovelka"].checks[0]

    assert set(check.model_dump()) == {"label", "status", "explanation", "section"}


PAGES = "Kaikki sivut voitiin lukea"


@pytest.mark.parametrize(
    ("upload", "status"),
    [
        (trade_register(), UNCLEAR),
        (trade_register(removed=True), FAILED),
        (trade_register(bankruptcy=True), UNCLEAR),
    ],
    ids=["would pass", "fails anyway", "unclear anyway"],
)
def test_unread_page_stops_a_pass(upload, status):
    upload = upload.model_copy(update={"pages_without_text": [2, 4]})

    result = requirements([upload])["Kaupparekisteriote"]

    assert result.status == status
    check = result.checks[-1]
    assert (check.label, check.status, check.section) == (PAGES, UNCLEAR, None)
    assert "kaupparekisteriote.pdf sivuilta 2, 4" in check.explanation


def test_fully_read_file_has_no_page_check():
    result = requirements([trade_register()])["Kaupparekisteriote"]

    assert result.status == PASSED
    assert PAGES not in [check.label for check in result.checks]
