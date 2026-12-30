import pytest

from app.documents.schemas import Extraction, Status
from app.rules.check import check_uploads
from app.rules.second_reading import check_second_reading
from examples.cases import (
    CHECK_DATE,
    accident_insurance,
    pension_insurance,
    tax,
    trade_register,
)


def read_twice(first, second):
    return check_second_reading(first.certificate, Extraction(certificate=second.certificate))


@pytest.mark.parametrize("upload", [accident_insurance, tax, pension_insurance, trade_register])
def test_same_reading_passes(upload):
    assert read_twice(upload(), upload()).status == Status.PASSED


def test_name_is_compared_without_case_and_spacing():
    second = tax(company_name="ESIMERKKI  INFRA OY")

    assert read_twice(tax(), second).status == Status.PASSED


@pytest.mark.parametrize(
    ("value", "shown"),
    [(500, "Verovelka: 0,00 € / 500,00 €"), (None, "Verovelka: 0,00 € / ei ilmoitettu")],
)
def test_different_value_is_unclear_and_shows_both(value, shown):
    check = read_twice(tax(), tax(tax_debt=value))

    assert check.status == Status.UNCLEAR
    assert shown in check.explanation


@pytest.mark.parametrize("certificate", [None, pension_insurance().certificate])
def test_another_document_is_unclear(certificate):
    check = check_second_reading(tax().certificate, Extraction(certificate=certificate))

    assert check.status == Status.UNCLEAR


@pytest.mark.parametrize(
    ("first", "status"),
    [
        (pension_insurance(), Status.UNCLEAR),
        (pension_insurance(insured=False), Status.FAILED),
    ],
)
def test_disagreement_stops_a_pass_but_keeps_a_failure(first, status):
    second = Extraction(certificate=pension_insurance(unpaid_premiums=1800).certificate)
    upload = first.model_copy(update={"second_reading": second})

    result = check_uploads([upload], CHECK_DATE).requirements[2]

    assert result.status == status
    assert result.checks[-1].status == Status.UNCLEAR
