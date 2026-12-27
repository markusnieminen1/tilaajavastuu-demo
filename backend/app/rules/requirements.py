"""The content rule of each requirement and where the law sets it."""

from collections.abc import Callable
from datetime import date
from typing import NamedTuple

from app.documents.schemas import (
    AccidentInsuranceCertificate,
    DocumentType,
    PensionInsuranceCertificate,
    Status,
    TaxCertificate,
    TaxCertificateKind,
    TradeRegisterExtract,
)
from app.rules.common import UNREADABLE, read


def judge_accident_insurance(
    certificate: AccidentInsuranceCertificate, check_date: date
) -> tuple[Status, str]:
    insured = read(certificate.insured)
    if insured is None:
        return UNREADABLE
    if not insured:
        return Status.FAILED, "Vakuutusta ei ole otettu."
    valid_from = read(certificate.valid_from)
    valid_until = read(certificate.valid_until)
    if (valid_from and valid_from > check_date) or (valid_until and valid_until < check_date):
        return Status.FAILED, "Vakuutus ei ole voimassa tarkistuspäivänä."
    continues = valid_until is not None or read(certificate.until_further_notice)
    if valid_from is None or not continues:
        return Status.UNCLEAR, "Todistus ei kerro, onko vakuutus voimassa tarkistuspäivänä."
    return Status.PASSED, "Vakuutus on voimassa."


def judge_tax(certificate: TaxCertificate, check_date: date) -> tuple[Status, str]:
    tax_debt = read(certificate.tax_debt)
    returns_missing = read(certificate.returns_missing)
    if tax_debt:
        if read(certificate.payment_arrangement):
            return Status.UNCLEAR, "Yrityksellä on verovelkaa ja maksujärjestely. Arvioi, riittääkö selvitys."
        return Status.UNCLEAR, "Yrityksellä on verovelkaa. Arvioi, riittääkö selvitys."
    if returns_missing:
        return Status.UNCLEAR, "Veroilmoituksia puuttuu."
    hints_at_a_problem = certificate.tax_debt.value or certificate.returns_missing.value
    states_no_debt = read(certificate.kind) == TaxCertificateKind.TAXES_PAID and not hints_at_a_problem
    if states_no_debt or (tax_debt == 0 and returns_missing is False):
        return Status.PASSED, "Yrityksellä ei ole verovelkaa."
    return UNREADABLE


def judge_pension_insurance(
    certificate: PensionInsuranceCertificate, check_date: date
) -> tuple[Status, str]:
    insured = read(certificate.insured)
    if insured is None:
        return UNREADABLE
    if not insured:
        return Status.FAILED, "Eläkevakuutusta ei ole otettu."
    unpaid = read(certificate.unpaid_premiums)
    if unpaid is None:
        return UNREADABLE
    if unpaid == 0:
        return Status.PASSED, "Vakuutus on otettu ja maksut on maksettu."
    agreement = read(certificate.payment_agreement)
    if agreement is None:
        return UNREADABLE
    if not agreement:
        return Status.FAILED, "Maksuja on rästissä eikä maksusopimusta ole."
    return Status.PASSED, "Erääntyneistä maksuista on tehty maksusopimus."


def judge_trade_register(extract: TradeRegisterExtract, check_date: date) -> tuple[Status, str]:
    if read(extract.removed):
        return Status.FAILED, "Yritys on poistettu kaupparekisteristä."
    proceedings = [read(extract.bankruptcy), read(extract.liquidation), read(extract.restructuring)]
    if any(proceedings):
        return Status.UNCLEAR, "Otteella on merkintä konkurssista, selvitystilasta tai saneerauksesta."
    if None in [*proceedings, read(extract.removed)]:
        return UNREADABLE
    return Status.PASSED, "Yritys on merkitty kaupparekisteriin."


class Requirement(NamedTuple):
    document_type: DocumentType
    name: str
    section: str
    judge: Callable


# In the order the UI shows them
REQUIREMENTS = [
    Requirement(
        DocumentType.ACCIDENT_INSURANCE,
        "Tapaturmavakuutus",
        "5 a § 1 mom.",
        judge_accident_insurance,
    ),
    Requirement(DocumentType.TAX, "Verovelka", "5 § 1 mom. 3 kohta", judge_tax),
    Requirement(
        DocumentType.PENSION_INSURANCE,
        "Eläkevakuutus",
        "5 § 1 mom. 4 kohta",
        judge_pension_insurance,
    ),
    Requirement(
        DocumentType.TRADE_REGISTER,
        "Kaupparekisteriote",
        "5 § 1 mom. 2 kohta",
        judge_trade_register,
    ),
]
