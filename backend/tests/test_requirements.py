from datetime import date, timedelta

import pytest
from conftest import unsure

from app.documents.schemas import Extracted, Status, TaxCertificateKind
from app.rules.common import MIN_CONFIDENCE, add_months, judge_certificate
from app.rules.requirements import REQUIREMENTS
from examples.cases import (
    CHECK_DATE,
    accident_insurance,
    pension_insurance,
    sure,
    tax,
    trade_register,
)

BUILDERS = {
    "accident_insurance": accident_insurance,
    "tax": tax,
    "pension_insurance": pension_insurance,
    "trade_register": trade_register,
}
DEBT = TaxCertificateKind.TAX_DEBT
TODAY_PLUS_ONE = CHECK_DATE + timedelta(days=1)
TODAY_MINUS_ONE = CHECK_DATE - timedelta(days=1)


def status_of(certificate):
    judge = next(
        r.judge for r in REQUIREMENTS if r.document_type == certificate.document_type
    )
    return judge_certificate(certificate, CHECK_DATE, judge)[0]


@pytest.mark.parametrize("name", BUILDERS)
def test_complete_certificate_passes(name):
    assert status_of(BUILDERS[name]().certificate) == Status.PASSED


@pytest.mark.parametrize("name", BUILDERS)
@pytest.mark.parametrize(
    ("issued_on", "status"),
    [
        (date(2026, 9, 15), Status.PASSED),
        (date(2026, 9, 14), Status.FAILED),
        (CHECK_DATE, Status.PASSED),
        (TODAY_PLUS_ONE, Status.UNCLEAR),
        (None, Status.UNCLEAR),
    ],
)
def test_certificate_date(name, issued_on, status):
    assert status_of(BUILDERS[name](issued_on=issued_on).certificate) == status


@pytest.mark.parametrize(
    ("name", "values", "status"),
    [
        ("accident_insurance", {"insured": False}, Status.FAILED),
        ("accident_insurance", {"insured": None}, Status.UNCLEAR),
        ("accident_insurance", {"valid_from": CHECK_DATE}, Status.PASSED),
        ("accident_insurance", {"valid_from": TODAY_PLUS_ONE}, Status.FAILED),
        ("accident_insurance", {"valid_from": None}, Status.UNCLEAR),
        ("accident_insurance", {"valid_until": CHECK_DATE}, Status.PASSED),
        ("accident_insurance", {"valid_until": TODAY_MINUS_ONE}, Status.FAILED),
        ("accident_insurance", {"valid_until": None}, Status.UNCLEAR),
        ("accident_insurance", {"valid_until": None, "until_further_notice": True}, Status.PASSED),
        ("tax", {"tax_debt": None, "returns_missing": None}, Status.PASSED),
        ("tax", {"kind": DEBT}, Status.PASSED),
        ("tax", {"kind": DEBT, "returns_missing": None}, Status.UNCLEAR),
        ("tax", {"kind": DEBT, "tax_debt": None}, Status.UNCLEAR),
        ("tax", {"kind": None, "tax_debt": None}, Status.UNCLEAR),
        ("tax", {"tax_debt": "0.01"}, Status.UNCLEAR),
        ("tax", {"tax_debt": 2400, "payment_arrangement": True}, Status.UNCLEAR),
        ("tax", {"returns_missing": True}, Status.UNCLEAR),
        ("pension_insurance", {"insured": False}, Status.FAILED),
        ("pension_insurance", {"insured": None}, Status.UNCLEAR),
        ("pension_insurance", {"unpaid_premiums": None}, Status.UNCLEAR),
        ("pension_insurance", {"unpaid_premiums": "0.01"}, Status.FAILED),
        ("pension_insurance", {"unpaid_premiums": 50, "payment_agreement": True}, Status.PASSED),
        ("pension_insurance", {"unpaid_premiums": 50, "payment_agreement": None}, Status.UNCLEAR),
        ("trade_register", {"removed": True}, Status.FAILED),
        ("trade_register", {"removed": None}, Status.PASSED),
        ("trade_register", {"bankruptcy": True}, Status.UNCLEAR),
        ("trade_register", {"liquidation": True}, Status.UNCLEAR),
        ("trade_register", {"restructuring": True}, Status.UNCLEAR),
        ("trade_register", {"bankruptcy": None}, Status.PASSED),
            ("trade_register", {"bankruptcy": unsure(None)}, Status.UNCLEAR),
            ("trade_register", {"removed": unsure(False)}, Status.UNCLEAR),
    ],
)
def test_certificate_content(name, values, status):
    assert status_of(BUILDERS[name](**values).certificate) == status


def test_doubtful_debt_amount_is_not_read_as_no_debt():
    certificate = tax().certificate.model_copy(
        update={"tax_debt": Extracted(value=500, confidence=0.5)}
    )

    assert status_of(certificate) == Status.UNCLEAR


@pytest.mark.parametrize(
    ("confidence", "status"),
    [(MIN_CONFIDENCE, Status.PASSED), (MIN_CONFIDENCE - 0.01, Status.UNCLEAR)],
)
@pytest.mark.parametrize("field", ["issued_on", "business_id", "insured"])
def test_confidence_limit(field, confidence, status):
    certificate = accident_insurance().certificate
    value = getattr(certificate, field).value
    changed = certificate.model_copy(update={field: Extracted(value=value, confidence=confidence)})

    assert status_of(changed) == status


def test_negative_amount_is_rejected():
    certificate = tax().certificate
    values = certificate.model_dump() | {"tax_debt": sure(-1).model_dump()}

    with pytest.raises(ValueError):
        type(certificate).model_validate(values)


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2026, 11, 30), date(2027, 2, 28)),
        (date(2027, 11, 30), date(2028, 2, 29)),
        (date(2026, 10, 5), date(2027, 1, 5)),
    ],
)
def test_add_months_stops_at_month_end(day, expected):
    assert add_months(day, 3) == expected


@pytest.mark.parametrize(
    ("confidence", "status"),
    [(MIN_CONFIDENCE, Status.PASSED), (MIN_CONFIDENCE - 0.01, Status.UNCLEAR)],
)
def test_silence_about_an_entry_counts_only_when_sure(confidence, status):
    silent = Extracted(value=None, confidence=confidence)

    assert status_of(trade_register(bankruptcy=silent).certificate) == status
