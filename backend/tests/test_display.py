from datetime import date
from decimal import Decimal

import pytest

from app.documents.display import display_value
from app.documents.schemas import TaxCertificateKind


@pytest.mark.parametrize(
    ("value", "shown"),
    [
        (True, "Kyllä"),
        (False, "Ei"),
        (date(2026, 12, 1), "1.12.2026"),
        (Decimal(0), "0,00 €"),
        (Decimal("2400"), "2 400,00 €"),
        (Decimal("1234567.5"), "1 234 567,50 €"),
        (TaxCertificateKind.TAX_DEBT, "Verovelkatodistus"),
        ("1234567-8", "1234567-8"),
    ],
)
def test_value_is_shown_in_finnish(value, shown):
    assert display_value(value) == shown
