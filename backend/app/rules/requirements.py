"""The content rule of each requirement and where the law sets it."""

from collections.abc import Callable
from datetime import date
from typing import NamedTuple

from app.documents.schemas import (
    AccidentInsuranceCertificate,
    DocumentType,
    Extracted,
    PensionInsuranceCertificate,
    RuleCheck,
    Status,
    TaxCertificate,
    TaxCertificateKind,
    TradeRegisterExtract,
)
from app.rules.common import (
    LAW,
    MIN_CONFIDENCE,
    PASSED,
    UNREADABLE,
    read,
    rule_check,
    shown,
)
from app.rules.display import LABELS, display_value


ACCIDENT_SECTION = "5 a § 1 mom."
TAX_SECTION = "5 § 1 mom. 3 kohta"
PENSION_SECTION = "5 § 1 mom. 4 kohta"
REGISTER_SECTION = "5 § 1 mom. 2 kohta"

Content = tuple[list[RuleCheck], str]


def check_accident_validity(
    certificate: AccidentInsuranceCertificate, check_date: date
) -> RuleCheck:
    valid_from = read(certificate.valid_from)
    valid_until = read(certificate.valid_until)
    continues = valid_until is not None or read(certificate.until_further_notice)
    if (valid_from and valid_from > check_date) or (valid_until and valid_until < check_date):
        outcome = Status.FAILED, "Vakuutus ei ole voimassa tarkistuspäivänä."
    elif valid_from is None or not continues:
        outcome = Status.UNCLEAR, "Todistus ei kerro, onko vakuutus voimassa tarkistuspäivänä."
    else:
        outcome = PASSED
    fields = ["valid_from", "valid_until", "until_further_notice"]
    values = " ".join(shown(name, getattr(certificate, name)) for name in fields)
    return rule_check(
        "Vakuutus on voimassa tarkistuspäivänä",
        outcome,
        f"{values} Tarkistuspäivä: {display_value(check_date)}.",
        f"{LAW}, {ACCIDENT_SECTION}",
    )


def judge_accident_insurance(
    certificate: AccidentInsuranceCertificate, check_date: date
) -> Content:
    insured = read(certificate.insured)
    if insured is None:
        outcome = UNREADABLE
    elif insured:
        outcome = PASSED
    else:
        outcome = Status.FAILED, "Vakuutusta ei ole otettu."
    checks = [
        rule_check(
            "Tapaturmavakuutus on otettu",
            outcome,
            shown("insured", certificate.insured),
            f"{LAW}, {ACCIDENT_SECTION}",
        ),
        check_accident_validity(certificate, check_date),
    ]
    return checks, "Vakuutus on voimassa."


def states_no_debt(certificate: TaxCertificate) -> bool:
    """A certificate of paid taxes, with nothing on it hinting otherwise, however unsurely read."""
    hints_at_a_problem = certificate.tax_debt.value or certificate.returns_missing.value
    return read(certificate.kind) == TaxCertificateKind.TAXES_PAID and not hints_at_a_problem


def check_tax_debt(certificate: TaxCertificate) -> RuleCheck:
    tax_debt = read(certificate.tax_debt)
    fields = ["kind", "tax_debt"]
    if tax_debt:
        fields.append("payment_arrangement")
        arranged = " ja maksujärjestely" if read(certificate.payment_arrangement) else ""
        reason = f"Yrityksellä on verovelkaa{arranged}. Arvioi, riittääkö selvitys."
        outcome = Status.UNCLEAR, reason
    elif tax_debt == 0 or states_no_debt(certificate):
        outcome = PASSED
    else:
        outcome = UNREADABLE
    values = " ".join(shown(name, getattr(certificate, name)) for name in fields)
    return rule_check("Ei verovelkaa", outcome, values, f"{LAW}, {TAX_SECTION}")


def check_tax_returns(certificate: TaxCertificate) -> RuleCheck:
    returns_missing = read(certificate.returns_missing)
    if returns_missing:
        outcome = Status.UNCLEAR, "Veroilmoituksia puuttuu."
    elif returns_missing is False or states_no_debt(certificate):
        outcome = PASSED
    else:
        outcome = UNREADABLE
    values = (
        f"{shown('kind', certificate.kind)} "
        f"{shown('returns_missing', certificate.returns_missing)}"
    )
    return rule_check("Veroilmoitukset on annettu", outcome, values)


def judge_tax(certificate: TaxCertificate, check_date: date) -> Content:
    checks = [check_tax_debt(certificate), check_tax_returns(certificate)]
    return checks, "Yrityksellä ei ole verovelkaa."


def check_premiums(certificate: PensionInsuranceCertificate) -> RuleCheck:
    unpaid = read(certificate.unpaid_premiums)
    fields = ["unpaid_premiums"]
    if unpaid is None:
        outcome = UNREADABLE
    elif unpaid == 0:
        outcome = PASSED
    else:
        fields.append("payment_agreement")
        agreement = read(certificate.payment_agreement)
        if agreement is None:
            outcome = UNREADABLE
        elif agreement:
            outcome = PASSED
        else:
            outcome = Status.FAILED, "Maksuja on rästissä eikä maksusopimusta ole."
    values = " ".join(shown(name, getattr(certificate, name)) for name in fields)
    label = "Maksut on maksettu tai niistä on maksusopimus"
    return rule_check(label, outcome, values, f"{LAW}, {PENSION_SECTION}")


def judge_pension_insurance(
    certificate: PensionInsuranceCertificate, check_date: date
) -> Content:
    insured = read(certificate.insured)
    if insured is None:
        outcome = UNREADABLE
    elif insured:
        outcome = PASSED
    else:
        outcome = Status.FAILED, "Eläkevakuutusta ei ole otettu."
    checks = [
        rule_check(
            "Eläkevakuutus on otettu",
            outcome,
            shown("insured", certificate.insured),
            f"{LAW}, {PENSION_SECTION}",
        ),
        check_premiums(certificate),
    ]
    if read(certificate.unpaid_premiums):
        return checks, "Erääntyneistä maksuista on tehty maksusopimus."
    return checks, "Vakuutus on otettu ja maksut on maksettu."


def read_entry(field: Extracted[bool]) -> bool | None:
    """An extract lists only what has happened, so being sure it says nothing means no entry."""
    if field.confidence < MIN_CONFIDENCE:
        return None
    return bool(field.value)


def shown_entry(name: str, field: Extracted[bool]) -> str:
    if field.value is None and read_entry(field) is False:
        return f"{LABELS[name]}: ei merkintää otteella."
    return shown(name, field)


def check_removal(extract: TradeRegisterExtract) -> RuleCheck:
    removed = read_entry(extract.removed)
    if removed is None:
        outcome = UNREADABLE
    elif removed:
        outcome = Status.FAILED, "Yritys on poistettu kaupparekisteristä."
    else:
        outcome = PASSED
    return rule_check(
        "Yritystä ei ole poistettu kaupparekisteristä",
        outcome,
        shown_entry("removed", extract.removed),
        f"{LAW}, {REGISTER_SECTION}",
    )


def check_proceeding(extract: TradeRegisterExtract, name: str, label: str) -> RuleCheck:
    entered = read_entry(getattr(extract, name))
    if entered is None:
        outcome = UNREADABLE
    elif entered:
        reason = "Otteella on merkintä konkurssista, selvitystilasta tai saneerauksesta."
        outcome = Status.UNCLEAR, reason
    else:
        outcome = PASSED
    return rule_check(label, outcome, shown_entry(name, getattr(extract, name)))


def judge_trade_register(extract: TradeRegisterExtract, check_date: date) -> Content:
    checks = [
        check_removal(extract),
        check_proceeding(extract, "bankruptcy", "Ei konkurssimerkintää"),
        check_proceeding(extract, "liquidation", "Ei selvitystilamerkintää"),
        check_proceeding(extract, "restructuring", "Ei saneerausmerkintää"),
    ]
    return checks, "Yritys on merkitty kaupparekisteriin."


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
        ACCIDENT_SECTION,
        judge_accident_insurance,
    ),
    Requirement(DocumentType.TAX, "Verovelka", TAX_SECTION, judge_tax),
    Requirement(
        DocumentType.PENSION_INSURANCE,
        "Eläkevakuutus",
        PENSION_SECTION,
        judge_pension_insurance,
    ),
    Requirement(
        DocumentType.TRADE_REGISTER,
        "Kaupparekisteriote",
        REGISTER_SECTION,
        judge_trade_register,
    ),
]
