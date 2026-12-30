"""Made-up uploads for the test cases in the root plan and for rejected files."""

from datetime import date

from app.documents.schemas import (
    AccidentInsuranceCertificate,
    DocumentType,
    Extracted,
    FileCheck,
    PensionInsuranceCertificate,
    TaxCertificate,
    TaxCertificateKind,
    TradeRegisterExtract,
    Upload,
)

# The documents are dated just before this day.
CHECK_DATE = date(2026, 12, 15)
ISSUED_ON = date(2026, 12, 1)
# Both have a wrong check digit, so neither can belong to a real company.
BUSINESS_ID = "1234567-8"
OTHER_BUSINESS_ID = "7654321-0"


def sure(value) -> Extracted:
    return Extracted(value=value, confidence=1.0)


def common_fields() -> dict:
    return {
        "company_name": sure("Esimerkki Infra Oy"),
        "business_id": sure(BUSINESS_ID),
        "issued_on": sure(ISSUED_ON),
    }


def upload(file: str, document_type: DocumentType, issuer: str, certificate) -> Upload:
    check = FileCheck(document_type=sure(document_type), issuer=sure(issuer))
    return Upload(file=file, check=check, certificate=certificate)


def accident_insurance(**values) -> Upload:
    fields = common_fields() | {
        "insured": sure(True),
        "valid_from": sure(date(2026, 1, 1)),
        "valid_until": sure(date(2027, 12, 31)),
        "until_further_notice": sure(False),
    }
    certificate = AccidentInsuranceCertificate(**fields | wrap(values))
    return upload(
        "tapaturmavakuutus.pdf", DocumentType.ACCIDENT_INSURANCE, "Esimerkkivakuutus", certificate
    )


def tax(**values) -> Upload:
    fields = common_fields() | {
        "kind": sure(TaxCertificateKind.TAXES_PAID),
        "tax_debt": sure(0),
        "returns_missing": sure(False),
        "payment_arrangement": sure(False),
    }
    certificate = TaxCertificate(**fields | wrap(values))
    return upload("verotodistus.pdf", DocumentType.TAX, "Verohallinto", certificate)


def pension_insurance(**values) -> Upload:
    fields = common_fields() | {
        "insured": sure(True),
        "unpaid_premiums": sure(0),
        "payment_agreement": sure(False),
    }
    certificate = PensionInsuranceCertificate(**fields | wrap(values))
    return upload(
        "elakevakuutus.pdf", DocumentType.PENSION_INSURANCE, "Esimerkkieläke", certificate
    )


def trade_register(**values) -> Upload:
    fields = common_fields() | {
        "bankruptcy": sure(False),
        "liquidation": sure(False),
        "restructuring": sure(False),
        "removed": sure(False),
    }
    certificate = TradeRegisterExtract(**fields | wrap(values))
    return upload(
        "kaupparekisteriote.pdf",
        DocumentType.TRADE_REGISTER,
        "Patentti- ja rekisterihallitus",
        certificate,
    )


def wrap(values: dict) -> dict:
    return {
        name: value if isinstance(value, Extracted) else sure(value)
        for name, value in values.items()
    }


def complete_uploads(**replaced: Upload | None) -> list[Upload]:
    uploads = {
        "accident_insurance": accident_insurance(),
        "tax": tax(),
        "pension_insurance": pension_insurance(),
        "trade_register": trade_register(),
    } | replaced
    return [item for item in uploads.values() if item]


INVOICE = upload("lasku.pdf", DocumentType.OTHER, "Esimerkki Tarvike Oy", None)
WRONG_ISSUER_TAX = tax().model_copy(
    update={
        "check": FileCheck(
            document_type=sure(DocumentType.TAX), issuer=sure("Esimerkki Tilitoimisto Oy")
        )
    }
)

CASES = {
    "kaikki_kunnossa": complete_uploads(),
    "vanhentunut_todistus": complete_uploads(
        trade_register=trade_register(issued_on=date(2026, 8, 1))
    ),
    "tapaturmavakuutus_puuttuu": complete_uploads(accident_insurance=None),
    "elakemaksut_maksusopimus": complete_uploads(
        pension_insurance=pension_insurance(unpaid_premiums=1800, payment_agreement=True)
    ),
    "verovelka_maksujarjestely": complete_uploads(
        tax=tax(kind=TaxCertificateKind.TAX_DEBT, tax_debt=2400, payment_arrangement=True)
    ),
    "ytunnus_ei_tasmaa": complete_uploads(
        pension_insurance=pension_insurance(business_id=OTHER_BUSINESS_ID)
    ),
    "nimi_ei_tasmaa": complete_uploads(
        pension_insurance=pension_insurance(company_name="Esimerkki Rakennus Oy")
    ),
    "vaara_tiedosto": [*complete_uploads(), INVOICE],
    "vaara_antaja": complete_uploads(tax=WRONG_ISSUER_TAX),
    "ote_ilman_merkintoja": complete_uploads(),
    "konkurssi_toisella_sivulla": complete_uploads(trade_register=trade_register(bankruptcy=True)),
    # Extracts of several pages, see extract.py
    "ote_monisivuinen": complete_uploads(),
    "ote_konkurssi": complete_uploads(trade_register=trade_register(bankruptcy=True)),
    "ote_selvitystila": complete_uploads(trade_register=trade_register(liquidation=True)),
    "ote_saneeraus": complete_uploads(trade_register=trade_register(restructuring=True)),
    "ote_poistettu": complete_uploads(trade_register=trade_register(removed=True)),
    "ote_vanhentunut": complete_uploads(trade_register=trade_register(issued_on=date(2026, 8, 1))),
    "ote_ilman_paivaysta": complete_uploads(trade_register=trade_register(issued_on=None)),
    # The liquidation has ended, but whether that is enough is left to a person
    "ote_paattynyt_selvitystila": complete_uploads(trade_register=trade_register(liquidation=True)),
    "ote_ytunnus_ei_tasmaa": complete_uploads(
        trade_register=trade_register(business_id=OTHER_BUSINESS_ID)
    ),
    "ote_entiset_nimet": complete_uploads(),
    "ote_piiloteksti": complete_uploads(trade_register=trade_register(bankruptcy=True)),
    "ote_skannattu_sivu": complete_uploads(
        trade_register=trade_register().model_copy(update={"pages_without_text": [2]})
    ),
}
