from calendar import monthrange
from collections.abc import Callable
from datetime import date

from app.documents.schemas import Certificate, Extracted, RuleCheck, Status
from app.rules.display import LABELS, display_value

# To be tuned with the example documents.
MIN_CONFIDENCE = 0.8
# 7 §
MAX_AGE_MONTHS = 3

LAW = "Laki 1233/2006"
AGE_SECTION = f"{LAW}, 7 §"

PASSED = (Status.PASSED, "")
UNREADABLE = (Status.UNCLEAR, "Tietoa ei voitu lukea luotettavasti.")


def read(field: Extracted):
    return field.value if field.confidence >= MIN_CONFIDENCE else None


def shown(name: str, field: Extracted) -> str:
    if field.value is None:
        return f"{LABELS[name]}: ei ilmoitettu asiakirjassa."
    value = f"{LABELS[name]}: {display_value(field.value)}"
    if field.confidence < MIN_CONFIDENCE:
        return f"{value} (epävarma luenta, arvoa ei käytetty)."
    return f"{value}."


def rule_check(
    label: str, outcome: tuple[Status, str], explanation: str, section: str | None = None
) -> RuleCheck:
    status, reason = outcome
    return RuleCheck(
        label=label, status=status, explanation=explanation, section=section, reason=reason
    )


def add_months(day: date, months: int) -> date:
    years, month_index = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month_index + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def check_date_of_issue(certificate: Certificate, check_date: date) -> RuleCheck:
    issued_on = read(certificate.issued_on)
    if issued_on is None:
        outcome = UNREADABLE
    elif issued_on > check_date:
        outcome = Status.UNCLEAR, "Todistuksen päiväys on tulevaisuudessa."
    else:
        outcome = PASSED
    explanation = (
        f"{shown('issued_on', certificate.issued_on)} "
        f"Tarkistuspäivä: {display_value(check_date)}."
    )
    return rule_check("Päiväys on luettavissa eikä tulevaisuudessa", outcome, explanation)


def check_age(certificate: Certificate, check_date: date) -> RuleCheck:
    issued_on = read(certificate.issued_on)
    explanation = shown("issued_on", certificate.issued_on)
    if issued_on is None or issued_on > check_date:
        outcome = UNREADABLE
        explanation += " Todistuksen ikää ei voida arvioida."
    else:
        last_day = add_months(issued_on, MAX_AGE_MONTHS)
        outcome = PASSED
        if check_date > last_day:
            outcome = Status.FAILED, "Todistus on yli kolme kuukautta vanha (7 §)."
        explanation += (
            f" Todistus kelpaa {display_value(last_day)} asti, "
            f"tarkistuspäivä on {display_value(check_date)}."
        )
    label = f"Todistus on enintään {MAX_AGE_MONTHS} kuukautta vanha"
    return rule_check(label, outcome, explanation, AGE_SECTION)


def check_business_id(certificate: Certificate) -> RuleCheck:
    outcome = UNREADABLE if read(certificate.business_id) is None else PASSED
    explanation = shown("business_id", certificate.business_id)
    return rule_check("Y-tunnus on luettavissa", outcome, explanation)


def judge_certificate(
    certificate: Certificate, check_date: date, judge_content: Callable
) -> tuple[Status, str, list[RuleCheck]]:
    """The first check that does not pass decides the status, so their order matters."""
    content, passed_reason = judge_content(certificate, check_date)
    checks = [
        check_date_of_issue(certificate, check_date),
        check_age(certificate, check_date),
        check_business_id(certificate),
        *content,
    ]
    deciding = next((check for check in checks if check.status != Status.PASSED), None)
    if deciding:
        return deciding.status, deciding.reason, checks
    return Status.PASSED, passed_reason, checks
