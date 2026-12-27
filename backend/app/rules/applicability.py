"""Thresholds of 4 § 1 mom. in Laki 1233/2006."""

from decimal import Decimal

MIN_SUBCONTRACT_VALUE = Decimal(9000)
MAX_EXEMPT_AGENCY_DAYS = 10


def is_subcontract_covered(value_excl_vat: Decimal) -> bool:
    return value_excl_vat >= MIN_SUBCONTRACT_VALUE


def is_agency_work_covered(working_days: int) -> bool:
    return working_days > MAX_EXEMPT_AGENCY_DAYS
