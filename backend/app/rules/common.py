from calendar import monthrange
from collections.abc import Callable
from datetime import date

from app.documents.schemas import Certificate, Extracted, Status

# To be tuned with the example documents.
MIN_CONFIDENCE = 0.8
# 7 §
MAX_AGE_MONTHS = 3

UNREADABLE = (Status.UNCLEAR, "Tietoa ei voitu lukea luotettavasti.")


def read(field: Extracted):
    return field.value if field.confidence >= MIN_CONFIDENCE else None


def add_months(day: date, months: int) -> date:
    years, month_index = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month_index + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def judge_certificate(
    certificate: Certificate, check_date: date, judge_content: Callable
) -> tuple[Status, str]:
    issued_on = read(certificate.issued_on)
    if issued_on is None:
        return UNREADABLE
    if issued_on > check_date:
        return Status.UNCLEAR, "Todistuksen päiväys on tulevaisuudessa."
    if check_date > add_months(issued_on, MAX_AGE_MONTHS):
        return Status.FAILED, "Todistus on yli kolme kuukautta vanha (7 §)."
    if read(certificate.business_id) is None:
        return UNREADABLE
    return judge_content(certificate, check_date)
