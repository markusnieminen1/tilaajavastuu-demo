"""How extracted values are shown to the user, in Finnish."""

from datetime import date
from decimal import Decimal

from app.documents.schemas import DocumentType, TaxCertificateKind

LABELS = {
    "document_type": "Asiakirjan tyyppi",
    "issuer": "Antaja",
    "company_name": "Yritys",
    "business_id": "Y-tunnus",
    "issued_on": "Päiväys",
    "kind": "Todistuksen tyyppi",
    "insured": "Vakuutus otettu",
    "valid_from": "Voimassa alkaen",
    "valid_until": "Voimassa asti",
    "until_further_notice": "Voimassa toistaiseksi",
    "tax_debt": "Verovelka",
    "returns_missing": "Veroilmoituksia puuttuu",
    "payment_arrangement": "Maksujärjestely",
    "unpaid_premiums": "Erääntyneet maksamattomat maksut",
    "payment_agreement": "Maksusopimus",
    "bankruptcy": "Konkurssi",
    "liquidation": "Selvitystila",
    "restructuring": "Saneerausmenettely",
    "removed": "Poistettu rekisteristä",
}
TAX_KINDS = {
    TaxCertificateKind.TAXES_PAID: "Todistus verojen maksamisesta",
    TaxCertificateKind.TAX_DEBT: "Verovelkatodistus",
}


TYPE_NAMES = {
    DocumentType.ACCIDENT_INSURANCE: "Tapaturmavakuutustodistus",
    DocumentType.TAX: "Verotodistus",
    DocumentType.PENSION_INSURANCE: "Työeläkevakuutustodistus",
    DocumentType.TRADE_REGISTER: "Kaupparekisteriote",
    DocumentType.OTHER: "Muu asiakirja",
}


def display_value(value) -> str:
    if isinstance(value, bool):
        return "Kyllä" if value else "Ei"
    if isinstance(value, date):
        return f"{value.day}.{value.month}.{value.year}"
    if isinstance(value, Decimal):
        return f"{value:,.2f} €".replace(",", " ").replace(".", ",")
    if isinstance(value, TaxCertificateKind):
        return TAX_KINDS[value]
    if isinstance(value, DocumentType):
        return TYPE_NAMES[value]
    return str(value)
